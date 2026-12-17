"""Local Tela process bridge. Keep binary preview packets out of job logs."""
import subprocess,os,re,base64,io,time,atexit,secrets,json,urllib.request,urllib.error,shutil,socket
from pathlib import Path
from collections import deque
from hashlib import blake2s
worker=None
signature=None
frame=None
recent_frames=deque(maxlen=16)
def stop():
    global worker,signature
    if worker and worker.poll() is None:
        worker.terminate()
        try:worker.wait(timeout=6)
        except subprocess.TimeoutExpired:worker.kill();worker.wait()
    worker=signature=None
atexit.register(stop)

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
            opts.append(f'{k}={Path(v).name if k=="checkpoint" else v}')
    payload=dict(tela_version=getattr(s,'VERSION','') or 'tela',prompt=p.get('prompt',''),
                 size=p.get('size',''),frames=p.get('frames',0),seed=p.get('seed',0),
                 cfg=p.get('cfg',1),options=opts)
    blob=json.dumps(payload,ensure_ascii=False)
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
    per_request_lora=compat.supports(s,'serve-lora')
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
    for k,v in pairs:
        if k in ('first-frame','last-frame'):
            # Keyframes vary per job. Keep both the image and its path out of the worker signature.
            image=Path(v)
            mime={'.jpg':'jpeg','.jpeg':'jpeg','.webp':'webp','.png':'png'}[image.suffix.lower()]
            body[k]=f'data:image/{mime};base64,'+base64.b64encode(image.read_bytes()).decode('ascii')
        elif k=='ref':body['refs'].append(v)
        elif k in ('size','audio','spectral'):body[k]=v
        elif k in ('seed','frames'):body[k]=int(v)
        elif per_request_lora and k=='lora':continue
        elif per_request_lora and k in ('steps','sampler','cfg','shift','knots','spark'):
            if k=='steps':body['steps']=int(v)
            elif k=='cfg':body['cfg']=float(v)
            elif k=='sampler':body['sampler']=v
            else:options.append(k+'='+v)
        elif k not in ('metadata','preview','prompt'):launch+=['--'+k,v]
    if not body['refs']:del body['refs']
    if options:body['options']=options
    return port,launch,body

def serve(s,j,args,dst,log):
    global worker,signature
    opts=j['params']['engine']
    port,launch,body=serve_plan(s,j,args)
    config=(launch,opts.get('cache'),opts.get('offline'),str(s.MODELS))
    url=f'http://127.0.0.1:{port}'
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def request(path,payload=None,method='GET',file=None):
        req=urllib.request.Request(url+path,None if payload is None else json.dumps(payload).encode(),
            {'Authorization':'Bearer '+worker.auth,'Content-Type':'application/json'},method=method)
        try:
            with opener.open(req,timeout=60) as res:
                if file:
                    with file.open('xb') as f:shutil.copyfileobj(res,f)
                    return
                return json.load(res) if method!='DELETE' else None
        except urllib.error.HTTPError as ex:raise ValueError(ex.read(2000).decode('utf8','replace'))
    if config!=signature or not worker or worker.poll()!=None:
        stop()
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
            if worker.poll()!=None:raise ValueError('常驻引擎启动失败，请查看 local-ui/resident.log')
            try:
                if request('/health').get('status')=='ok':break
            except OSError:pass
            time.sleep(.5)
        else:raise ValueError('等待常驻引擎超时')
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
