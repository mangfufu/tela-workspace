"""Local Tela process bridge. Keep binary preview packets out of job logs."""
import host
from contextlib import ExitStack,closing
import http.client
import tempfile
import threading,subprocess,os,re,base64,io,time,atexit,secrets,json,urllib.request,urllib.error,shutil,socket
from pathlib import Path
from collections import deque
from hashlib import blake2s
worker=None
signature=None
frame=None
recent_frames=deque(maxlen=16)
_preview_changed=threading.Condition()
_stream_lock=threading.Lock()
_stream_sockets={}

def clear_preview():
    global frame
    with _preview_changed:
        frame=None
        recent_frames.clear()
        _preview_changed.notify_all()

def next_preview(job,after):
    # A late subscriber starts at the current frame. Connected tabs consume
    # bursts in order while they fit in the bounded JPEG buffer.
    with _preview_changed:
        if not frame or frame[0]!=job or frame[1]<=after:
            _preview_changed.wait(timeout=1)
        if not frame or frame[0]!=job or frame[1]<=after:return None
        if after:
            for packet in recent_frames:
                if packet[0]==job and packet[1]>after:return packet
        return frame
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

# The render queue is serial. Keep one reusable process per native transport.
_parked={}
_slot='h3'

def loaded():
    procs=[worker]+[p for p,_ in _parked.copy().values()]
    return any(p is not None and p.poll() is None and getattr(p,'weights_loaded',True) for p in procs)

def monitor_idle(proc,epoch,seconds):
    # Never block the workspace snapshot on a model health check.
    time.sleep(seconds)
    while proc.poll() is None and proc.render_epoch==epoch:
        status=health(proc)
        if proc.render_epoch!=epoch:return
        if status and status.get('vram_loaded') is False:
            proc.weights_loaded=False
            return
        time.sleep(2)

def performance():
    proc=worker if _slot=='h3' else _parked.get('h3',(None,None))[0]
    data=health(proc)
    if data and isinstance(data.get('perf'),dict):return data['perf']

def health(proc):
    """Query only our existing H3 service. Do not load models or follow redirects."""
    import http.client
    port=getattr(proc,'tela_port',None)
    if not port or proc.poll() is not None:return None
    conn=http.client.HTTPConnection('127.0.0.1',port,timeout=2)
    try:
        conn.request('GET','/health',headers={'Authorization':'Bearer '+proc.auth})
        response=conn.getresponse()
        if response.status==200:
            data=json.loads(response.read(1024*1024))
            if isinstance(data,dict):return data
    except (OSError,http.client.HTTPException,ValueError):pass
    finally:conn.close()

def select_slot(kind):
    global _slot,worker,signature
    if kind==_slot:return
    if worker is not None and worker.poll() is None:_parked[_slot]=(worker,signature)
    worker,signature=_parked.pop(kind,(None,None))
    _slot=kind

def terminate(proc):
    if proc and proc.poll() is None:
        proc.terminate()
        try:proc.wait(timeout=6)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()

def stop_current():
    global worker,signature
    terminate(worker)
    worker=signature=None

def stop():
    stop_current()
    while _parked:terminate(_parked.popitem()[1][0])

def cancel(job,proc):
    # Queue, segment and API requests may all target the same render.
    # Only a one-shot process belongs to the job. Shared workers outlive it.
    if job.get('cancel'):return
    job['cancel']=True
    # Wake a blocked reader without closing the shared worker. Image streams
    # cancel on disconnect, video streams still need a DELETE on their job ID.
    with _stream_lock:
        sock=_stream_sockets.get(job.get('id'))
        if sock is not None:
            try:sock.shutdown(socket.SHUT_RDWR)
            except OSError:pass
    if proc is None or proc is worker or any(proc is p for p,_ in _parked.copy().values()):return
    if proc.poll() is None:proc.terminate()

atexit.register(stop)

def release():
    # Called under the workspace lock after checking that no job is active.
    global image_log
    stop()
    image_log=None
    clear_preview()

def publish_png(key,seq,png):
    global frame
    from PIL import Image
    buf=io.BytesIO()
    with Image.open(io.BytesIO(png),formats=['PNG']) as im:
        im.convert('RGB').save(buf,'JPEG',quality=85)
    with _preview_changed:
        frame=(key,seq,buf.getvalue())
        if len(frame[2])<=262144:recent_frames.append(frame)
        _preview_changed.notify_all()


def capture(pipe,log,key):
    from PIL import Image
    pending=b'';chunks=[];w=h=0;seq=0
    clear_preview()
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
        with _preview_changed:
            if len(packet[2])<=262144:recent_frames.append(packet)
            frame=packet
            _preview_changed.notify_all()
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
    import compat
    if compat.supports(s,'strict-fastpath') and opt.get('strict-fastpath') in ('on','off'):
        env['TELA_STRICT_FASTPATH']='1' if opt['strict-fastpath']=='on' else '0'
    env.pop('NO_COLOR',None)
    return env

def shot_paths_supported(s,args):
    # 0.5.26's HTTP shot runner resolves each checkpoint by basename
    # and reverts to the default encoder. Keep explicit paths on CLI.
    import compat
    if '--shots' not in args or compat.version_at_least(s,(0,5,27)):return True
    for flag,folder in (('--checkpoint','diffusion_models'),('--text-encoder','text_encoders'),
                        ('--video-vae','vae'),('--video-vae-decode','vae'),('--audio-vae','vae')):
        if flag not in args:continue
        path=Path(args[args.index(flag)+1])
        if path.is_absolute() and path.parent!=s.MODELS/folder:return False
    return True

def use_service(j,s=None,preview=None):
    import compat
    p=j['params'];e=p.get('engine',{})
    pro=p.get('pro') or {}
    modes=('ref','text','frames','dub','extend') if compat.version_at_least(s,(0,5,24)) else ('ref','text')
    if j.get('segment',{}).get('latent') or p['mode']=='decode':return False
    if e.get('resident')!='serve' or p['mode'] not in modes or not compat.resident_pro(s,pro):
        return False
    if pro.get('tool') in compat.IMAGE_TOOLS:
        return not preview or (compat.supports(s,'serve-image-preview') and not e.get('previewPath'))
    if pro.get('shots') and not shot_paths_supported(s,j.get('argv',[])):return False
    if preview or e.get('preview','off')!='off':
        if e.get('previewPath') or not compat.supports(s,'serve-preview'):return False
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
        if k in ('offline','facefix'):continue
        v=args[i];i+=1
        if k in ('checkpoint','lora','sampler','steps','shift','knots','spark','spectral','quant','vae','text-encoder','video-vae','audio-vae','guidance','slg','denoise','ref-tokens','pins','first-frame','last-frame','extend','dub','canvas','mask','ref'):
            if k in ('checkpoint','lora','vae','text-encoder','video-vae','audio-vae','first-frame','last-frame','extend','dub','canvas','mask','ref'):
                # Export file names, keeping any :weight:mode suffix intact.
                v=v.replace('\\','/').rsplit('/',1)[-1]
            opts.append(f'{k}={v}')
    payload=dict(tela_version=getattr(s,'VERSION','') or 'tela',prompt=j.get('enginePrompt',p.get('prompt','')),
                 size=p.get('size',''),frames=p.get('frames',0),seed=p.get('seed',0),
                 cfg=p.get('cfg',1),options=opts)
    if '--prompt-neg' in args:payload['prompt_neg']=p.get('pro',{}).get('negative','')
    refs=[o[4:] for o in opts if o.startswith('ref=')]
    if refs:
        payload['refs']=refs
        payload['options']=[o for o in opts if not o.startswith('ref=')]
    if dst.suffix.lower()=='.png':
        import struct
        with dst.open('rb') as png:width,height=struct.unpack('>II',png.read(24)[16:24])
        payload.update(size=f'{width}x{height}',frames=1)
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
                           check=True,stdout=log,stderr=subprocess.STDOUT,creationflags=host.NO_WINDOW)
            tmp.replace(dst)
        except (OSError,subprocess.SubprocessError):
            if tmp.exists():tmp.unlink(missing_ok=True)
            dst.with_suffix('.json').write_text(blob,encoding='utf8')
    else:
        dst.with_suffix('.json').write_text(blob,encoding='utf8')

class RequestModels:
    """Give the HTTP worker bare identifiers without touching model libraries."""
    def __init__(self,s):
        import tempfile
        self.temp=tempfile.TemporaryDirectory(prefix='serve-',dir=s.DATA,ignore_cleanup_errors=True)
        self.root=Path(self.temp.name)
        (self.root/'loras').mkdir()
        (self.root/'diffusion_models').mkdir()
        self.primary=s.MODELS
        self.copies={}
        # A private secondary root must not hide automatic encoder/VAE lookup.
        import catalog
        for base in list(catalog.model_roots(s.MODELS))[1:]:
            for folder in ('vae','text_encoders','plato_keys'):
                source=base/folder
                if not source.is_dir():continue
                target=self.root/folder
                if target.is_symlink():continue
                if not target.exists():
                    try:
                        target.symlink_to(source,target_is_directory=True)
                        continue
                    except OSError:
                        if os.name=='nt':
                            # Junctions also work between local drives without developer mode.
                            import _winapi
                            try:
                                _winapi.CreateJunction(str(source),str(target))
                                continue
                            except OSError:pass
                        target.mkdir(exist_ok=True)
                for f in source.glob('*.safetensors'):
                    if (self.primary/folder/f.name).exists() or not f.is_file():continue
                    try:os.link(f,target/f.name)
                    except FileExistsError:continue
                    except OSError as error:
                        raise OSError(f'无法接入模型目录 {source}，请检查权限或将其设为模型根目录') from error

    @staticmethod
    def copy_key(path):
        stat=path.stat()
        return (stat.st_ino,stat.st_size,stat.st_mtime_ns)

    def asset(self,folder,path,*,allow_copy=True):
        suffix=Path(path).suffix  # HF snapshot links point to extensionless blobs.
        path=Path(path).resolve(strict=True)
        stat=path.stat()
        token=blake2s(str((str(path),stat.st_mtime_ns,stat.st_size,stat.st_ino)).encode(),digest_size=16).hexdigest()
        name='tw_'+token+suffix
        if (self.primary/folder/name).exists():raise FileExistsError(name)
        dest=self.root/folder/name
        dest.parent.mkdir(exist_ok=True)
        if dest.exists():
            if not dest.samefile(path) and self.copies.get(dest)!=self.copy_key(dest):
                raise FileExistsError(name)
        else:
            try:os.link(path,dest)
            except OSError:
                try:dest.symlink_to(path)
                except OSError:
                    if not allow_copy:raise
                    # Cross-volume copy only when both types of link are unavailable.
                    try:
                        shutil.copyfile(path,dest)
                        self.copies[dest]=self.copy_key(dest)
                    except OSError:
                        dest.unlink(missing_ok=True)
                        raise
        return name

def _bare_lora(s,value,models=None):
    if value in ('none','off'):return 'none'
    # Strip only the optional range suffix for path resolution. Retain the drive prefix.
    base=re.split(r':(?:sigma|blocks)=',value,maxsplit=1)[0]
    parts=base.rsplit(':',2)
    if len(parts)!=3:return None
    path=Path(parts[0])
    if path.parent.resolve()==(s.MODELS/'loras').resolve() and '..' not in path.name:name=path.name
    elif models is not None:name=models.asset('loras',path)
    else:return None
    return name+value[len(parts[0]):]

def serve_plan(s,j,args,models=None,temps=None):
    import compat
    opts=j['params']['engine']
    image_job=j['params'].get('pro',{}).get('tool') in compat.IMAGE_TOOLS
    port=int(opts.get('port',8765))
    launch=[args[0],'serve','--listen',f'127.0.0.1:{port}','--allow-local-paths']
    native_video=compat.supports(s,'serve-preview')
    # Open the model with the first request's complete LoRA stack and sampler settings.
    if compat.supports(s,'start-free') and (opts.get('start-free') or compat.DEFAULT_START_FREE)=='on':
        launch.append('--start-free')
    if compat.supports(s,'idle-unload-seconds') and int(opts.get('idle-unload-seconds') or 0):
        launch+=['--idle-unload-seconds',str(opts['idle-unload-seconds'])]
    body={'prompt':j.get('enginePrompt',j['params']['prompt']),'refs':[]}
    options=[]
    pairs=[]
    i=2
    while i<len(args)-2:
        k=args[i][2:];i+=1
        if k=='offline':continue
        if k=='facefix':
            pairs.append((k,'on'))
            continue
        v=args[i];i+=1
        pairs.append((k,v))
    modern=compat.version_at_least(s,(0,5,24))
    shared_h3=modern and j['params'].get('pro',{}).get('tool') in (None,'','still')
    per_request_lora=compat.supports(s,'serve-lora') and (modern or not image_job)
    request_sampling=image_job or (shared_h3 and per_request_lora)
    lora_specs=[]
    if per_request_lora:
        for k,v in pairs:
            if k!='lora':continue
            spec=_bare_lora(s,v,models)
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
        if native_video and not image_job and k=='preview':body[k]=v
        elif native_video and not image_job and k=='shots':
            body.pop('prompt',None)
            body['shots']=j['params']['pro']['shots']
        elif k=='prompt-neg':body[k]=j['params']['pro']['negative']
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
        elif k=='audio':
            # The HTTP field is a mode. Only the CLI accepts a file path here.
            # Keep a time lock on the mode and pass the track as an audio ref.
            path,sep,window=v.rpartition(':')
            if not sep or not window.endswith('s') or 's-' not in window:
                path,sep,window=v,'',''
            if path not in ('forced','generate','none'):
                if Path(path).suffix.lower() in s.kinds['video']:
                    # Tela identifies refs by extension. A video used only for
                    # sound must not become a second visual guide.
                    if temps is None:raise ValueError('指定视频音轨需要提取音频')
                    import segments
                    folder=temps.enter_context(tempfile.TemporaryDirectory(dir=s.DATA))
                    wav=Path(folder)/'track.wav'
                    segments.audio_clip(path,wav,0,int(body['frames']))
                    path=str(wav)
                body['refs'].append(path)
                path='forced'
            body[k]=path+sep+window
        elif k in ('size','spectral'):body[k]=v
        elif k in ('seed','frames'):body[k]=int(v)
        elif (per_request_lora or shared_h3) and k=='lora':continue
        elif modern and k in ('crf','pix-fmt','video-codec','video-preset'):
            if not image_job:body[k]=int(v) if k=='crf' else v
        elif modern and k=='latent-upscaler' and v.startswith('none:'):options.append(k+'='+v)
        elif modern and k in ('dial','refmod','latent-upscaler','controlnet'):
            folder={'dial':'dials','refmod':'refmods','latent-upscaler':'latent_upscale_models','controlnet':'model_patches'}[k]
            i=v.lower().rindex('.safetensors')+len('.safetensors')
            if models is None:raise ValueError('Missing model resolver')
            options.append(k+'='+models.asset(folder,v[:i])+v[i:])
        elif modern and k in ('guidance','slg','prefix-noise-aug','window-frames','window-rope','window-overlap','window-blend',
                'ref-tokens','ref-vlm-drop','ref-mask','pins','keyframe-until','canvas','mask','facefix',
                'denoise','diff-diffusion','control','dub','extend','remake'):
            options.append(k+'='+v)
        elif (per_request_lora or request_sampling) and k in ('steps','sampler','cfg','shift','knots','spark'):
            if k=='steps':body['steps']=int(v)
            elif k=='cfg':body['cfg']=float(v)
            elif k=='sampler':body['sampler']=v
            else:options.append(k+'='+v)
        elif k not in ('metadata','preview','prompt'):launch+=['--'+k,v]
    if image_job:
        body.update(output_format='png',response_format='b64_json')
        if compat.supports(s,'serve-image-preview'):
            # Keep cancellation available when previews are disabled. A zero
            # budget makes Tela skip preview capture and stream only the result.
            previews=any(k=='preview' and v!='off' for k,v in pairs)
            body.update(stream=True,partial_images=min(64,body.get('steps') or 64) if previews else 0)
    if not body['refs']:del body['refs']
    if options:body['options']=options
    return port,launch,body

def picture_request(j,args,dst):
    p=j['params']
    if p.get('pro',{}).get('tool')!='ideogram':return None
    w,h=map(int,p['size'].split('x'))
    req=dict(width=w,height=h,seed=int(p['seed']),cfg=float(p['cfg']),prompt=p['prompt'],
             negative=p.get('pro',{}).get('negative','') if '--prompt-neg' in args else '',refs=[],options=[],dst=str(dst))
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
    dll=Path(s.ENGINE)/host.LIBRARY
    script=Path(__file__).with_name('image_worker.py')
    if not dll.is_file() or not script.is_file():return None
    req=picture_request(j,args,dst)
    if not req:return None
    select_slot('ideogram')
    env=env_for(s,j)
    config=('image-abi5',str(dll),dll.stat().st_mtime_ns,env.get('TELA_MODELS'),env.get('TELA_CACHE'),env.get('TELA_OFFLINE'),env.get('TELA_STRICT_FASTPATH'))
    reuse=signature==config and worker and worker.poll() is None
    if not reuse:
        stop_current()
        with (s.DATA/'ideogram.log').open('wb') as out:
            worker=subprocess.Popen([sys.executable,'-X','utf8','-B','-u',str(script.resolve()),str(dll.resolve())],
                cwd=s.ENGINE,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=out,
                creationflags=host.NO_WINDOW)
        signature=config
    s.process=worker
    try:
        if not reuse:
            if worker.stdout.readline().strip()!=b'TW_IMAGE ready':
                stop_current()
                return None
        if j.get('cancel'):return 1
        log.write(f'ideogram pid={worker.pid} reuse={int(bool(reuse))}\n'.encode());log.flush()
        worker.stdin.write(json.dumps(req).encode()+b'\n');worker.stdin.flush()
        for raw in worker.stdout:
            if not raw.startswith(b'TW_IMAGE '):continue
            event=raw[9:].strip()
            if event==b'done':
                if j.get('cancel'):
                    dst.unlink(missing_ok=True)
                    return 1
                _write_serve_metadata(s,j,args,dst,log)
                return 0
            if event.startswith(b'error '):
                if j.get('cancel'):return 1
                raise ValueError(event[6:].decode('utf8','replace'))
            log.write(event+b'\n');log.flush()
        if j.get('cancel'):return 1
        raise ValueError('图片引擎已退出，请查看 local-ui/ideogram.log')
    except Exception:
        stop_current()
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

def check_serve_port(port):
    with socket.socket() as sock:
        # Linux keeps closed health-check connections in TIME_WAIT after a
        # restart. Match Tela's bind semantics without sharing a live listener.
        if host.LINUX:
            sock.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        sock.bind(('127.0.0.1',port))

def switch_checkpoint(previous,config,models,request):
    """Reuse the launch configuration only for a verified checkpoint-only change."""
    if not previous or previous[1:]!=config[1:] or models is None:return None
    old,new=previous[0],config[0]
    if old.count('--checkpoint')!=1 or new.count('--checkpoint')!=1:return None
    i=new.index('--checkpoint')+1
    if old[:i]!=new[:i] or old[i+1:]!=new[i+1:]:return None
    path=Path(new[i])
    try:
        # Use a unique ID even for same-named weights across roots. Never
        # duplicate a multi-GB checkpoint to optimize a process restart.
        name=models.asset('diffusion_models',path,allow_copy=False)
        entry=request('/v1/models/'+name)
        if isinstance(entry,dict) and entry.get('id') in (name,Path(name).stem):
            return entry['id']
    except (ValueError,OSError):
        pass
    return None


def _sse_data(response):
    parts=[]
    for line in response:
        line=line.rstrip(b'\r\n')
        if line.startswith(b'data:'):
            parts.append(line[5:].lstrip(b' '))
        elif not line and parts:
            data=b'\n'.join(parts)
            parts.clear()
            if data==b'[DONE]':return
            yield json.loads(data)

def _events(j,port,auth,path,body=None):
    """One cancellable HTTP connection. Never replay an image POST on disconnect."""
    conn=http.client.HTTPConnection('127.0.0.1',port,timeout=3600 if body is not None else 75)
    key=j['id']
    try:
        conn.connect()
        with _stream_lock:
            if j.get('cancel'):return
            _stream_sockets[key]=conn.sock
        headers={'Authorization':'Bearer '+auth,'Accept':'text/event-stream','Content-Type':'application/json','Connection':'close'}
        conn.request('POST' if body is not None else 'GET',path,
                     None if body is None else json.dumps(body).encode(),headers)
        with conn.getresponse() as response:
            if response.status!=200:raise ValueError(response.read(2000).decode('utf8','replace'))
            if response.headers.get_content_type()!='text/event-stream':raise ValueError('引擎未返回事件流')
            yield from _sse_data(response)
    except (OSError,http.client.HTTPException,ValueError):
        if not j.get('cancel'):raise
    finally:
        with _stream_lock:_stream_sockets.pop(key,None)
        conn.close()

def _stream_image(j,events,log):
    seq=0
    for event in events:
        if j.get('cancel'):return
        kind=event.get('type')
        if kind=='error':
            error=event.get('error') or event
            raise ValueError(str(error.get('message',error) if isinstance(error,dict) else error))
        if kind in ('image_generation.completed','image_edit.completed'):
            return {'data':[event]}
        if kind in ('image_generation.partial_image','image_edit.partial_image'):
            seq+=1
            try:publish_png(j['id'],seq,base64.b64decode(event['b64_json'],validate=True))
            except (KeyError,ValueError,OSError):
                log.write(b'preview skipped\n')
            if event.get('steps'):
                percent=max(0,min(99,100*event['step']//event['steps']))
                log.write(f'serve {percent}%\n'.encode());log.flush()
    if not j.get('cancel'):raise ValueError('图片预览连接中断，未收到最终图片')

def _video_states(j,port,auth,route,request,stream,preview,log):
    # A progress subscription is read-only. Reconnect to the same job after
    # a dropped stream, then fall back to legacy status requests if necessary.
    if stream:
        for _ in range(2):
            if j.get('cancel'):break
            try:
                with closing(_events(j,port,auth,route+'/events')) as events:
                    for state in events:
                        if j.get('cancel'):break
                        yield state
            except (OSError,http.client.HTTPException,ValueError):pass
            if j.get('cancel'):break
            yield request(route)
        if not j.get('cancel'):log.write(b'serve events unavailable, using status\n')
    while True:
        if j.get('cancel'):
            try:
                request(route,method='DELETE')
                yield {'status':'cancelled'}
                return
            except (ValueError,OSError):
                # Older workers reject cancelling a running job. Wait for it
                # to finish before reusing this worker, without saving output.
                log.write(b'serve cancellation pending\n');log.flush()
                break
        yield request(route)
        time.sleep(.25 if preview else 1)
    while True:
        yield request(route)
        time.sleep(1)

def append_request_metrics(path,offset,log,final=True):
    """The H3 service writes all jobs to one file. Retain only this request's telemetry."""
    try:
        with path.open('rb') as f:
            end=f.seek(0,2)
            if end<=offset:return offset
            start=max(offset,end-65536)
            f.seek(start)
            data=f.read(end-start)
            if not final:data=data[:data.rfind(b'\n')+1]
            lines=data.splitlines()
        if start!=offset:lines=lines[1:]
        rows=[]
        for raw in lines:
            line=re.sub(r'\x1b\[[\d;?]*[a-zA-Z]','',raw.decode('utf8','replace')).strip()
            if re.fullmatch(r'codecs (?:dit_full_evict reason=encode_evict|dit_load_after_encode kind=(?:initial|reload) ms=\d+(?:\.\d+)?)',line):
                rows.append(line)
                continue
            prefix,_,rest=line.partition(' ')
            if prefix not in ('[tela:perf]','cache','dit_load','dit_stream','stages','text_encoder'):continue
            # Never inherit command lines, prompts, filenames or auth from the shared log.
            pairs=[]
            for field in rest.split():
                if re.fullmatch(r'(?:load|enc|dit|vae|total|peak_vram|resident|streamed|streamed_blocks|text_evictions|'
                                r'prompt_ms|sheet_ms|keyframe_ms|guide_ms|sound_ms|pack_ms|restore_ms|sample_ms|decode_ms)'
                                r'=\d+(?:\.\d+)?(?:s|GiB|/\d+)?',field) or re.fullmatch(
                                r'(?:prefix|prompt|sheet|guide|sound)=(?:hit|miss)|'
                                r'event=(?:weight_spill|heap_spill|host_pin_pageable|encode_evict|text_nvfp4_bf16_fallback)',field):
                    pairs.append(field)
            if pairs:rows.append(prefix+' '+' '.join(pairs))
        if rows:
            log.write(('\n'.join(rows)+'\n').encode())
            log.flush()
        return start+len(data)
    except OSError:return offset  # Telemetry is optional even if the service log was rotated.

def serve(s,j,args,dst,log):
    with ExitStack() as temps:
        return _serve(s,j,args,dst,log,temps)

def preload(s,j,args):
    """Open the same resident engine as a render, without submitting a render."""
    with ExitStack() as temps:
        try:
            _serve(s,j,args,Path(args[-1]),io.BytesIO(),temps,preload=True)
        finally:
            s.process=None

def _serve(s,j,args,dst,log,temps,*,preload=False):
    global worker,signature,image_log
    before=time.monotonic()
    opts=j['params']['engine']
    import compat
    if not preload and dst.suffix.lower()=='.png' and not compat.supports(s,'serve-image-preview'):
        result=picture_serve(s,j,args,dst,log)
        if result is not None:return result
    select_slot('h3')
    # The private read root lives exactly as long as the worker using it.
    models=None
    if compat.supports(s,'serve-lora'):
        models=getattr(worker,'request_models',None)
        if models is None or models.primary!=s.MODELS:models=RequestModels(s)
    port,launch,body=serve_plan(s,j,args,models,temps)
    env=env_for(s,j)
    # A startup-only preference must not evict an already running model.
    service_args=[arg for arg in launch if arg!='--start-free']
    config=(service_args,opts.get('cache'),opts.get('offline'),str(s.MODELS),env.get('TELA_STRICT_FASTPATH'))
    if preload:
        # Use the same resolved LoRA identifiers as the first HTTP request.
        # Each request resets the stack with lora=none, including after a switch.
        launch=service_args.copy()
        for opt in body.get('options',()):
            if opt.startswith('lora=') and opt!='lora=none':
                launch.extend(['--lora',opt[5:]])
    url=f'http://127.0.0.1:{port}'
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def request(path,payload=None,method='GET',file=None):
        req=urllib.request.Request(url+path,None if payload is None else json.dumps(payload).encode(),
            {'Authorization':'Bearer '+worker.auth,'Content-Type':'application/json'},method=method)
        try:
            with opener.open(req,timeout=3600 if path.startswith('/v1/images/') else 60) as res:
                if path.endswith('/preview'):return res.read()
                if file:
                    with file.open('xb') as f:shutil.copyfileobj(res,f)
                    return
                return json.load(res) if method!='DELETE' else None
        except urllib.error.HTTPError as ex:raise ValueError(ex.read(2000).decode('utf8','replace'))
    alive=worker is not None and worker.poll() is None
    reuse=alive and not preload and config==signature
    if (alive and not preload and not reuse and compat.version_at_least(s,(0,5,26))
            and models is not None and models is getattr(worker,'request_models',None)
            and 'shots' not in body):
        target=switch_checkpoint(signature,config,models,request)
        if target:
            # Leave the startup signature intact. An omitted model always
            # selects Tela's startup checkpoint, including on B -> A.
            body['model']=target
            reuse=True
            log.write(b'serve switching checkpoint\n')
    if not reuse:
        stop_current()
        log.write(b'serve starting\n');log.flush()
        check_serve_port(port)
        auth=secrets.token_urlsafe(30)
        with (s.DATA/'resident.log').open('wb') as out:
            env['TELA_API_KEY']=auth
            if models:env['COMFYUI_MODELS']=str(models.root)
            worker=subprocess.Popen(launch,cwd=s.ENGINE,stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.STDOUT,
                env=env,creationflags=host.NO_WINDOW)
        worker.request_models=models
        worker.auth=auth;worker.tela_port=port;signature=config
        worker.weights_loaded=False
    s.process=worker
    worker.render_epoch=object()
    try:
        for _ in range(900):
            if j.get('cancel'):return 1
            if worker.poll() is not None:raise ValueError(startup_error(s.DATA/'resident.log'))
            try:
                state=request('/health')
                if state.get('status')=='ok':
                    worker.weights_loaded=state.get('vram_loaded',True)
                    break
            except OSError:pass
            time.sleep(.5)
        else:raise ValueError('等待模型服务超时')
        if preload:
            if not worker.weights_loaded:raise ValueError('模型未装载')
            return
        if j.get('cancel'):return 1
        log.write(f"serve pid={worker.pid} reuse={int(reuse)}\n".encode());log.flush()
        log.write(f"serve ready_ms={round((time.monotonic()-before)*1000)}\n".encode());log.flush()
        path=s.DATA/'resident.log'
        try:
            with path.open('rb') as fp:offset=fp.seek(0,2)
        except OSError:offset=None
        def collect(final=True):
            nonlocal offset
            if offset is not None:offset=append_request_metrics(path,offset,log,final)
        temps.callback(collect)
        if dst.suffix.lower()=='.png':
            endpoint='edits' if body.get('refs') or body.get('canvas') else 'generations'
            image_log=(j['id'],path,offset) if offset is not None else None
            try:
                if body.get('stream'):
                    with closing(_events(j,port,worker.auth,'/v1/images/'+endpoint,body)) as events:
                        result=_stream_image(j,events,log)
                else:result=request('/v1/images/'+endpoint,body,'POST')
            finally:image_log=None
            if j.get('cancel'):return 1
            worker.weights_loaded=True
            log.write(b'export png\n');log.flush()
            raw=base64.b64decode(result['data'][0]['b64_json'],validate=True)
            if not raw.startswith(b'\x89PNG\r\n\x1a\n') or raw[-8:-4]!=b'IEND':raise ValueError('Invalid PNG response')
            with dst.open('xb') as out:out.write(raw)
            _write_serve_metadata(s,j,args,dst,log)
            return 0
        route='/v1/videos/'+request('/v1/videos',body,'POST')['id']
        last=None
        want_preview=body.get('preview','off')!='off'
        digest=None
        seq=0
        preview_seq=None
        states=temps.enter_context(closing(_video_states(j,port,worker.auth,route,request,
                    compat.version_at_least(s,(0,6,2)),want_preview,log)))
        for state in states:
            if state['status'] in ('cancelled','canceled'):return 1
            if state['status']=='failed':raise ValueError(str(state.get('error')))
            if state['status']=='completed':
                worker.weights_loaded=True
                downloading=not j.get('cancel')
                if downloading:request(route+'/content',file=dst)
                try:request(route,method='DELETE')
                except (ValueError,OSError):pass
                if j.get('cancel'):
                    if downloading:dst.unlink(missing_ok=True)
                    return 1
                _write_serve_metadata(s,j,args,dst,log)
                return 0
            percent=int(state.get('progress') or 0)
            if last!=percent:
                # Once at first progress for cache/weights, once on exit for final timings.
                if percent>0 and not last:collect(False)
                log.write(f'serve {percent}%\n'.encode());log.flush();last=percent
            if (want_preview and not j.get('cancel') and state.get('preview_available')
                    and (state.get('preview_seq') is None or state['preview_seq']!=preview_seq)):
                try:
                    png=request(route+'/preview')
                    preview_seq=state.get('preview_seq')
                    new=blake2s(png,digest_size=16).digest()
                    if new!=digest:
                        publish_png(j['id'],seq+1,png)
                        digest=new
                        seq+=1
                except (OSError,ValueError):
                    pass  # The job may finish between the status and preview requests.
        raise ValueError('视频任务状态连接中断')
    except Exception:
        if worker is not None and (preload or worker.poll() is not None):stop_current()
        raise
    finally:
        # A failed or cancelled first request can leave an empty server alive.
        if worker is not None and not worker.weights_loaded:
            worker.weights_loaded=(health(worker) or {}).get('vram_loaded',False)
        idle=int(opts.get('idle-unload-seconds') or 0)
        if worker is not None and idle and '--idle-unload-seconds' in launch:
            threading.Thread(target=monitor_idle,args=(worker,worker.render_epoch,idle),daemon=True).start()
