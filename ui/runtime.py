"""Local Tela process bridge. Keep binary preview packets out of job logs."""
import subprocess,os,re,base64,io,time,atexit,secrets,json,urllib.request,urllib.error,shutil,socket
from pathlib import Path
from collections import deque
from hashlib import blake2s
worker=None
signature=None
frame=None
recent_frames=deque(maxlen=16)
# A synchronous image request has no progress endpoint. Never read markers
# belonging to the previous request in the same resident process.
image_log=None

def image_stage(job_id):
    current=image_log
    if not current or current[0]!=job_id:return ''
    _,path,offset=current
    try:
        with path.open('rb') as f:
            end=f.seek(0,2)
            if end<=offset:return ''
            f.seek(max(offset,end-8192))
            lines=f.read(8192).splitlines()
    except OSError:return ''
    for line in reversed(lines):
        if line.startswith(b'stages prompt'):return '导出'
        if line.startswith(b'decode video'):return '解码'
        if line.startswith(b'dit_stream '):return '采样'
        if line.startswith(b'text_encoder prefix'):return '编码提示词'
    return ''

def stop():
    global worker,signature
    if worker and worker.poll() is None:
        worker.terminate()
        try:worker.wait(timeout=6)
        except subprocess.TimeoutExpired:worker.kill();worker.wait()
    worker=signature=None
atexit.register(stop)

def release():
    # Called under the workspace lock after checking that no job is active.
    global frame,image_log
    stop()
    frame=image_log=None
    recent_frames.clear()

def capture(pipe,log,key):
    global frame
    from PIL import Image
    pending=b'';chunks=[];w=h=0;seq=0
    recent_frames.clear()
    seen=deque(maxlen=128)
    def publish(rgb,width,height):
        nonlocal seq
        global frame
        digest=blake2s(rgb,digest_size=16).digest()
        if digest in seen:return
        seen.append(digest)
        buf=io.BytesIO()
        Image.frombytes('RGB',(width,height),rgb).save(buf,'JPEG',quality=85)
        seq+=1
        packet=(key,seq,buf.getvalue())
        if len(packet[2])<=262144:recent_frames.append(packet)
        frame=packet
    # Redirected Windows consoles can emit RGB half-block rows instead of Kitty packets.
    cell=re.compile(rb'\x1b\[38;2;(\d{1,3};\d{1,3};\d{1,3})m\x1b\[48;2;(\d{1,3};\d{1,3};\d{1,3})m\xe2\x96\x80')
    cursor=re.compile(rb'\x1b\[(\d+)A')
    height=12;labels=[]
    line=b'';rows=[];previous=None;kitty=False;last_flush=0.0;last_written=b''
    def write_text(data,final=False):
        nonlocal line,rows,previous,height,last_flush,last_written
        lines=(line+data).split(b'\n')
        line=b'' if final else lines.pop()
        if len(line)>131072:
            log.write(line);line=b'';rows=[]
        wrote=False
        for index,raw in enumerate(lines):
            pixels=cell.findall(raw)
            if pixels:
                start=cursor.search(raw)
                if start or (rows and len(rows[0])!=len(pixels)):
                    rows=[];labels.clear()
                    if start:height=int(start[1][:4])
                labels.append(raw[-340:])
                rows.append(pixels)
                raw=cell.sub(b'',raw)
                if len(rows)>512:rows=[];labels.clear();continue
                # Each cell encodes the upper and lower pixel of the preview.
                if not kitty and len(rows)==height and len(pixels)<=2048:
                    # Ignore the dark checkerboard shown before the first sampling result.
                    checker=len({v for row in rows for pair in row for v in pair})<=2 and len(pixels)>=16
                    if not checker and rows!=previous and any(b'step ' in x or b'decode ' in x for x in labels):
                        try:
                            rgb=bytes(int(v) for row in rows for half in zip(*row) for color in half for v in color.split(b';'))
                            publish(rgb,len(pixels),2*height)
                            previous=rows
                        except (ValueError,OSError):pass
                    rows=[];labels.clear()
            elif rows:rows=[];labels.clear()
            # Collapse terminal carriage-return spinner redraws so logs stay compact.
            crlf=raw.endswith(b'\r')
            clean=raw[:-1] if crlf else raw
            if b'\r' in clean:
                segs=[seg for seg in clean.split(b'\r') if seg.strip()]
                clean=segs[-1] if segs else b''
            out=clean+(b'\r' if crlf else b'')
            if out and out==last_written and (b'loading' in out or b'encode' in out or b'vram' in out or b'\xe2\x86\x92' in out):
                continue
            if out:last_written=out
            log.write(out if final and index==len(lines)-1 else out+b'\n')
            wrote=True
        now=time.monotonic()
        if wrote and (final or now-last_flush>=0.4):
            log.flush();last_flush=now
    while True:
        block=pipe.read1(65536)
        if not block:break
        pending+=block
        while pending:
            i=pending.find(b'\x1b_G')
            if i<0:
                if len(pending)>2:write_text(pending[:-2]);pending=pending[-2:]
                break
            write_text(pending[:i]);pending=pending[i:]
            end=pending.find(b'\x1b\\')
            if end<0:
                if len(pending)>65536:pending=b'';chunks=[]
                break
            packet=pending[3:end];pending=pending[end+2:]
            try:
                head,raw=packet.split(b';',1)
                meta=dict(f.split(b'=',1) for f in head.split(b','))
                if b's' in meta:
                    w,h=int(meta[b's']),int(meta[b'v']);chunks=[]
                if len(chunks)>2048:chunks=[];w=0
                chunks.append(raw)
                if meta.get(b'm')!=b'1' and 0<w*h<=2048**2:
                    pixels=base64.b64decode(b''.join(chunks),validate=True)
                    if len(pixels)==3*w*h:
                        kitty=True
                        publish(pixels,w,h)
                    chunks=[]
            except (ValueError,KeyError,OSError):chunks=[]
    write_text(pending,True)

def env_for(s,j):
    opt=j['params'].get('engine',{})
    env=dict(os.environ,TELA_MODELS=str(s.MODELS),TELA_OVERWRITE='0',TELA_PREVIEW_PROTO='kitty')
    if opt.get('cache'):env['TELA_CACHE']=opt['cache']
    if opt.get('offline'):env['TELA_OFFLINE']='1' if opt['offline']=='on' else '0'
    env.pop('NO_COLOR',None)
    return env

def use_service(j,s=None):
    import compat
    p=j['params'];e=p.get('engine',{})
    pro=p.get('pro') or {}
    if e.get('resident')!='serve' or p['mode'] not in ('ref','text') or not compat.resident_pro(s,pro):
        return False
    if pro.get('tool') in compat.IMAGE_TOOLS:return True
    if e.get('preview','off')!='off':
        return False
    if e.get('metadata')=='embed' and not shutil.which('ffmpeg'):
        return False
    return True

def _write_serve_metadata(s,j,args,dst,log):
    mode=j['params'].get('engine',{}).get('metadata','sidecar')
    if mode=='none':return
    p=j['params']
    opts=[]
    i=2
    while i<len(args)-2:
        k=args[i][2:];i+=1
        if k=='offline':continue
        v=args[i];i+=1
        if k in ('checkpoint','lora','sampler','steps','shift','knots','spark','spectral','quant'):
            if k in ('checkpoint','lora'):
                # Export file names, keeping any :weight:mode suffix intact.
                v=v.replace('\\','/').rsplit('/',1)[-1]
            opts.append(f'{k}={v}')
    payload=dict(tela_version=getattr(s,'VERSION','') or 'tela',prompt=p.get('prompt',''),
                 size=p.get('size',''),frames=p.get('frames',0),seed=p.get('seed',0),
                 cfg=p.get('cfg',1),options=opts)
    if dst.suffix.lower()=='.png':
        width,height=map(int,p['size'].split('x'))
        payload.update(frames=1,width=width,height=height,model=Path(args[args.index('--checkpoint')+1]).name)
    blob=json.dumps(payload,ensure_ascii=False)
    if mode=='embed' and dst.suffix.lower()=='.png':
        import struct,zlib
        # Insert UTF-8 iTXt without re-encoding the pixels.
        chunk=b'iTXttela\0\0\0\0\0'+blob.encode('utf8')
        with dst.open('r+b') as out:
            out.seek(-12,2)
            tail=out.read()
            if tail[4:8]!=b'IEND':raise ValueError('Invalid PNG')
            out.seek(-12,2)
            out.write(struct.pack('>I',len(chunk)-4)+chunk+struct.pack('>I',zlib.crc32(chunk))+tail)
        return
    if mode=='embed' and dst.suffix.lower()=='.mp4' and shutil.which('ffmpeg'):
        tmp=dst.with_name(dst.stem+'.meta.tmp.mp4')
        try:
            subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',str(dst),'-c','copy',
                            '-metadata','comment='+blob,'-movflags','+faststart',str(tmp)],
                           check=True,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
            tmp.replace(dst)
        except (OSError,subprocess.SubprocessError):
            if tmp.exists():tmp.unlink(missing_ok=True)
            dst.with_suffix('.json').write_text(blob,encoding='utf8')
    else:
        dst.with_suffix('.json').write_text(blob,encoding='utf8')

def _bare_lora(s,value):
    if value in ('none','off'):return 'none'
    parts=value.rsplit(':',2)
    if len(parts)!=3:return None
    path=Path(parts[0])
    try:
        if path.parent.resolve()!=(s.MODELS/'loras').resolve():return None
    except OSError:
        return None
    if any(ch in path.name for ch in ('/','\\',':')):return None
    return path.name+':'+parts[1]+':'+parts[2]

def serve_plan(s,j,args):
    import compat
    opts=j['params']['engine']
    image_job=j['params'].get('pro',{}).get('tool') in compat.IMAGE_TOOLS
    port=int(opts.get('port',8765))
    launch=[args[0],'serve','--listen',f'127.0.0.1:{port}','--allow-local-paths']
    body={'prompt':j['params']['prompt'],'refs':[]}
    options=[]
    pairs=[]
    i=2
    while i<len(args)-2:
        k=args[i][2:];i+=1
        if k=='offline':continue
        v=args[i];i+=1
        pairs.append((k,v))
    # H3 stills and videos share a worker. A nested LoRA needs a startup
    # path, but that does not make the sampler and schedule startup options.
    shared_h3=compat.version_at_least(s,(0,5,24)) and j['params'].get('pro',{}).get('tool') in (None,'','still')
    per_request_lora=compat.supports(s,'serve-lora') and (not image_job or shared_h3)
    request_sampling=image_job or (shared_h3 and per_request_lora)
    lora_specs=[]
    if per_request_lora:
        for k,v in pairs:
            if k!='lora':continue
            spec=_bare_lora(s,v)
            if spec is None:
                per_request_lora=False
                break
            lora_specs.append(spec)
    if per_request_lora:
        # Keep --lora none on startup so default.txt never auto-injects LoRAs and switches stay hot.
        launch+=['--lora','none']
        options.append('lora=none')
        for spec in lora_specs:
            if spec!='none':options.append('lora='+spec)
    elif shared_h3:
        # Sampling flags move to the request, so a matching checkpoint can
        # trigger default.txt at startup. Reset its stack before adding paths.
        if any(k=='lora' and v not in ('none','off') for k,v in pairs):
            launch+=['--lora','none']
        for k,v in pairs:
            if k=='lora':launch+=['--lora',v]
    for k,v in pairs:
        if image_job and k in ('frames','audio'):continue
        if image_job and k=='prompt-neg':body[k]=j['params']['pro']['negative']
        elif image_job and k=='snapback':body[k]=v=='on'
        elif image_job and k=='mask':
            pro=j['params']['pro']
            body['mask']=v.split(':invert')[0].split(':grow=')[0].split(':feather=')[0]
            if pro.get('invert')=='on':body['mask_invert']=True
            for key in ('grow','feather'):
                if pro.get(key):body['mask_'+key]=int(pro[key])
        elif image_job and k=='denoise':body[k]=float(v)
        elif image_job and k in ('canvas','diff-diffusion','guidance','slg'):body[k]=v
        elif k in ('first-frame','last-frame'):
            # Keyframes vary per job. Keep both the image and its path out of the worker signature.
            image=Path(v)
            mime={'.jpg':'jpeg','.jpeg':'jpeg','.webp':'webp','.png':'png'}[image.suffix.lower()]
            body[k]=f'data:image/{mime};base64,'+base64.b64encode(image.read_bytes()).decode('ascii')
        elif k=='ref':body['refs'].append(v)
        elif k in ('size','audio','spectral'):body[k]=v
        elif k in ('seed','frames'):body[k]=int(v)
        elif (per_request_lora or shared_h3) and k=='lora':continue
        elif (per_request_lora or request_sampling) and k in ('steps','sampler','cfg','shift','knots','spark'):
            if k=='steps':body['steps']=int(v)
            elif k=='cfg':body['cfg']=float(v)
            elif k=='sampler':body['sampler']=v
            else:options.append(k+'='+v)
        elif k not in ('metadata','preview','prompt'):launch+=['--'+k,v]
    if image_job:body.update(output_format='png',response_format='b64_json')
    if not body['refs']:del body['refs']
    if options:body['options']=options
    return port,launch,body

def picture_request(j,args,dst):
    p=j['params']
    if p.get('pro',{}).get('tool')!='ideogram':return None
    w,h=map(int,p['size'].split('x'))
    req=dict(width=w,height=h,seed=int(p['seed']),cfg=float(p['cfg']),prompt=p['prompt'],
             negative='',refs=[],options=[],dst=str(dst))
    i=2
    while i<len(args)-2:
        flag=args[i];i+=1
        if flag=='--offline':continue
        if not flag.startswith('--') or i>=len(args)-2:return None
        k=flag[2:];v=args[i];i+=1
        if k in ('size','seed','cfg','frames','metadata','prompt','prompt-neg','preview','crf','pix-fmt'):continue
        if k=='ref':
            if not Path(v).is_file():return None
            req['refs'].append(v)
        else:req['options'].append(k+'='+v)
    return req

def picture_serve(s,j,args,dst,log):
    import sys
    global signature,worker
    dll=Path(s.ENGINE)/'bin'/'tela.dll'
    script=Path(__file__).with_name('image_worker.py')
    if not dll.is_file() or not script.is_file():return None
    req=picture_request(j,args,dst)
    if not req:return None
    env=env_for(s,j)
    config=('image-abi5',str(dll),dll.stat().st_mtime_ns,env.get('TELA_MODELS'),env.get('TELA_CACHE'),env.get('TELA_OFFLINE'))
    reuse=signature==config and worker and worker.poll() is None
    if not reuse:
        stop()
        with (s.DATA/'resident.log').open('wb') as out:
            worker=subprocess.Popen([sys.executable,'-X','utf8','-B','-u',str(script.resolve()),str(dll.resolve())],
                cwd=s.ENGINE,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=out,
                creationflags=subprocess.CREATE_NO_WINDOW)
        signature=config
    s.process=worker
    try:
        if not reuse:
            if worker.stdout.readline().strip()!=b'TW_IMAGE ready':
                stop()
                return None
        if j.get('cancel'):return 1
        log.write(f'ideogram pid={worker.pid} reuse={int(bool(reuse))}\n'.encode());log.flush()
        worker.stdin.write(json.dumps(req).encode()+b'\n');worker.stdin.flush()
        for raw in worker.stdout:
            if j.get('cancel'):stop();return 1
            if not raw.startswith(b'TW_IMAGE '):continue
            event=raw[9:].strip()
            if event==b'done':
                _write_serve_metadata(s,j,args,dst,log)
                return 0
            if event.startswith(b'error '):raise ValueError(event[6:].decode('utf8','replace'))
            log.write(event+b'\n');log.flush()
        if j.get('cancel'):return 1
        raise ValueError('图片引擎已退出，请查看 local-ui/resident.log')
    except Exception:
        stop()
        raise

def startup_error(path):
    # Preserve the actual failure in the job log before the next worker
    # truncates resident.log. Do not copy the full model search paths.
    try:
        with path.open('rb') as f:
            f.seek(max(0,f.seek(0,2)-16384))
            lines=f.read().decode('utf8','replace').splitlines()
    except OSError:
        lines=[]
    for line in reversed(lines):
        if line.startswith('tela: '):
            reason=line[6:].partition(' (searched:')[0].strip()
            if reason:return '模型服务启动失败\n'+reason[:500]
    return '模型服务启动失败，请查看 local-ui/resident.log'

def serve(s,j,args,dst,log):
    global worker,signature,image_log
    opts=j['params']['engine']
    if dst.suffix.lower()=='.png':
        result=picture_serve(s,j,args,dst,log)
        if result is not None:return result
    port,launch,body=serve_plan(s,j,args)
    config=(launch,opts.get('cache'),opts.get('offline'),str(s.MODELS))
    url=f'http://127.0.0.1:{port}'
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def request(path,payload=None,method='GET',file=None):
        req=urllib.request.Request(url+path,None if payload is None else json.dumps(payload).encode(),
            {'Authorization':'Bearer '+worker.auth,'Content-Type':'application/json'},method=method)
        try:
            with opener.open(req,timeout=3600 if path.startswith('/v1/images/') else 60) as res:
                if file:
                    with file.open('xb') as f:shutil.copyfileobj(res,f)
                    return
                return json.load(res) if method!='DELETE' else None
        except urllib.error.HTTPError as ex:raise ValueError(ex.read(2000).decode('utf8','replace'))
    reuse=config==signature and worker is not None and worker.poll() is None
    if not reuse:
        stop()
        log.write(b'serve starting\n');log.flush()
        with socket.socket() as sock:sock.bind(('127.0.0.1',port))
        auth=secrets.token_urlsafe(30)
        with (s.DATA/'resident.log').open('wb') as out:
            worker=subprocess.Popen(launch,cwd=s.ENGINE,stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.STDOUT,
              env=dict(env_for(s,j),TELA_API_KEY=auth),creationflags=subprocess.CREATE_NO_WINDOW)
        worker.auth=auth;signature=config
    s.process=worker
    try:
        for _ in range(900):
            if j.get('cancel'):stop();return 1
            if worker.poll() is not None:raise ValueError(startup_error(s.DATA/'resident.log'))
            try:
                if request('/health').get('status')=='ok':break
            except OSError:pass
            time.sleep(.5)
        else:raise ValueError('等待模型服务超时')
        log.write(f"serve pid={worker.pid} reuse={int(reuse)}\n".encode());log.flush()
        if dst.suffix.lower()=='.png':
            endpoint='edits' if body.get('refs') or body.get('canvas') else 'generations'
            path=s.DATA/'resident.log'
            try:image_log=(j['id'],path,path.stat().st_size)
            except OSError:image_log=None
            try:result=request('/v1/images/'+endpoint,body,'POST')
            finally:image_log=None
            log.write(b'export png\n');log.flush()
            if j.get('cancel'):return 1
            raw=base64.b64decode(result['data'][0]['b64_json'],validate=True)
            if not raw.startswith(b'\x89PNG\r\n\x1a\n') or raw[-8:-4]!=b'IEND':raise ValueError('Invalid PNG response')
            with dst.open('xb') as out:out.write(raw)
            _write_serve_metadata(s,j,args,dst,log)
            return 0
        route='/v1/videos/'+request('/v1/videos',body,'POST')['id']
        last=None
        while not j.get('cancel'):
            state=request(route)
            if state['status']=='failed':raise ValueError(str(state.get('error')))
            if state['status']=='completed':
                request(route+'/content',file=dst)
                try:request(route,method='DELETE')
                except (ValueError,OSError):pass
                _write_serve_metadata(s,j,args,dst,log)
                return 0
            percent=int(state.get('progress') or 0)
            if last!=percent:
                log.write(f'serve {percent}%\n'.encode());log.flush();last=percent
            time.sleep(1)
        stop();return 1
    except Exception:
        stop()
        raise
