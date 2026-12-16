"""Local Tela process bridge. Keep binary preview packets out of job logs."""
import subprocess,os,re,base64,io,time,atexit,secrets,json,urllib.request,urllib.error,shutil,socket
from pathlib import Path
worker=None
signature=None
frame=None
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
    while True:
        block=pipe.read1(65536)
        if not block:break
        pending+=block
        while pending:
            i=pending.find(b'\x1b_G')
            if i<0:
                if len(pending)>2:log.write(pending[:-2]);log.flush();pending=pending[-2:]
                break
            log.write(pending[:i]);pending=pending[i:]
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
                        buf=io.BytesIO()
                        Image.frombytes('RGB',(w,h),pixels).save(buf,'JPEG',quality=88)
                        seq+=1;frame=(key,seq,buf.getvalue())
                    chunks=[]
            except (ValueError,KeyError,OSError):chunks=[]
    log.write(pending);log.flush()

def env_for(s,j):
    opt=j['params'].get('engine',{})
    env=dict(os.environ,TELA_MODELS=str(s.MODELS),TELA_OVERWRITE='0',TELA_PREVIEW_PROTO='kitty')
    if opt.get('cache'):env['TELA_CACHE']=opt['cache']
    if opt.get('offline'):env['TELA_OFFLINE']='1' if opt['offline']=='on' else '0'
    env.pop('NO_COLOR',None)
    return env

def use_service(j):
    p=j['params'];e=p.get('engine',{})
    return (e.get('resident')=='serve' and p['mode'] in ('ref','text') and
        not p.get('pro') and e.get('preview','off')=='off' and not e.get('metadata'))
def serve(s,j,args,dst,log):
    global worker,signature
    opts=j['params']['engine']
    port=int(opts.get('port',8765))
    launch=[args[0],'serve','--listen',f'127.0.0.1:{port}','--allow-local-paths']
    body={'prompt':j['params']['prompt'],'refs':[]}
    i=2
    while i<len(args)-2:
        k=args[i][2:];i+=1
        if k=='offline':continue
        v=args[i];i+=1
        if k=='ref':body['refs'].append(v)
        elif k in ('size','audio'):body[k]=v
        elif k in ('seed','frames'):body[k]=int(v)
        elif k not in ('metadata','preview','prompt'):launch+=['--'+k,v]
    if not body['refs']:del body['refs']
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
                return 0
            percent=int(state.get('progress') or 0)
            if last!=percent:
                log.write(f'serve {percent}%\n'.encode());log.flush();last=percent
            time.sleep(1)
        stop();return 1
    except Exception:
        stop()
        raise
