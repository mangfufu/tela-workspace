"""Single-user local Tela UI, Python 3.10+, no pip dependencies."""
import host, latent_chain
import struct, select, upscale, production as pro, runtime, compat, updates
import json, mimetypes, os, re, secrets, shutil, socket, subprocess
import sys, tempfile, threading, time, traceback, urllib.parse, webbrowser
from datetime import datetime
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from catalog import indexed, ENGINE, MODELS, ROOTS, PLANS, scan, reference_plan, installed_defaults, is_blackwell

HERE=Path(__file__).resolve().parent
HOME=HERE.parent
EXE=ENGINE/host.PROGRAM
OUT=HOME/'projects'
DATA=HOME/'local-ui'
IN=DATA/'inputs'
JOBS=DATA/'jobs'
PORT=host.PORT
URL=host.LOCAL_URL
TOKEN=secrets.token_hex(24)
desk=None
VERSION=GPU=''
GPU_CC=None
CAPS=None
SIZES=['1024x576','1280x704','1280x736','1280x768','1344x768','1536x864','1152x480','768x768','576x1024']
SIZE_STEP=32
SAMPLERS=['piflow','euler','lcm','res_multistep','res_2s','er_sde','euler_ancestral','dpmpp_2m','dpmpp_2m_sde','dpmpp_3m_sde']
KNOTS={'pikaref':(6,'1.0,0.972973,0.923077,0.8,0.571429,0.333333,0.0'),
       'flowref':(4,'1.0,0.968944,0.905660,0.705882,0.0'),
       'flowfl':(4,'1.0,0.967742,0.900000,0.666667,0.0'),
       'l8':(8,'1.0,0.976744,0.947368,0.909091,0.857143,0.782609,0.666667,0.461538,0.0')}
kinds={'latent':{'.safetensors'},'image':{'.png','.jpg','.jpeg','.webp'},'video':{'.mp4','.mov','.webm','.mkv','.avi','.m4v'},'audio':{'.mp3','.wav','.m4a','.flac'}}
lock=threading.RLock()
active=None
process=None
def check(ok,msg):
    if not ok: raise ValueError(msg)
def option(v,choices,label):
    check(v in choices,'请检查'+label)
    return v
def resolution(value):
    check(isinstance(value,str) and re.fullmatch(r'[1-9][0-9]{0,9}x[1-9][0-9]{0,9}',value),'分辨率格式无效')
    check(all(int(n)<2**31 and int(n)%SIZE_STEP==0 for n in value.split('x')),f'宽度和高度需为 {SIZE_STEP} 的正整数倍')
    return value
def number(v,low,high,label,integer=False):
    check(type(v) in (int,float) and low<=v<=high and (not integer or type(v)==int),'请检查'+label)
    return str(v)
def output_dir():
    return Path(desk.db.get('outputDir') or OUT) if desk else OUT

def checked_output(raw,probe=False):
    check(isinstance(raw,str),'输出目录无效')
    value=raw.strip().strip('"')
    path=Path(value)
    check(path.is_absolute() and (os.name!='nt' or re.fullmatch('[A-Za-z]:',path.drive)),
          '请输入本机文件夹的完整路径')
    try:
        path=path.resolve(strict=True)
        check(path.is_dir(),'请选择文件夹')
        if probe:
            with tempfile.NamedTemporaryFile(dir=path,prefix='.tela-write-') as f:
                f.write(b'1')
    except (OSError,RuntimeError) as exc:
        raise ValueError('输出目录不存在或无法写入，请重新选择') from exc
    return path

# File locations belong to individual jobs. Never use today's preference for old clips.
def job_dir(j):
    if j.get('outputDir'):return Path(j['outputDir'])
    legacy=HOME/'outputs'/'videos'
    return legacy if (legacy/pro.label_file(j)).is_file() else OUT

def clip_path(name):
    check(isinstance(name,str) and re.fullmatch(r'H3_[0-9a-f_]+\.(?:mp4|png|wav|safetensors)',name),'输出编号无效')
    key=Path(name).stem
    with lock:
        meta=JOBS/(key+'.json')
        if not meta.is_file():return job_dir(dict(outputName=name))/name
        j=json.loads(meta.read_text(encoding='utf8'))
        check(j['id']==key,'生成记录不匹配')
        root=job_dir(j)
        check(root.is_absolute(),'输出目录无效')
        check(pro.target(j.get('params',{}),key)==name,'输出类型不匹配')
        filename=pro.label_file(j)
        check(pro.valid_output_filename(filename,pro.extension(j.get('params',{}))),'输出名称无效')
        return root/filename

picker_lock=threading.Lock()
def pick_output(title='选择视频输出目录',weight=False):
    if not host.desktop():return dict(manual=True,path='',title=title)
    check(picker_lock.acquire(blocking=False),'文件夹选择窗口已打开')
    try:
        result=subprocess.run([sys.executable,'-I','-B',str(HERE/'pick_folder.py'),str(MODELS if weight else output_dir()),title,'weight' if weight else 'folder'],
            capture_output=True,creationflags=host.NO_WINDOW)
        if result.returncode and host.LINUX:return dict(manual=True,path='',title=title)
        check(result.returncode==0,'无法打开选择窗口，请直接输入路径')
        return dict(path=result.stdout.decode('utf8').strip())
    finally:picker_lock.release()

def resolve_input(name):
    if not isinstance(name,str) or not re.fullmatch(r'[a-f0-9]{32}\.[a-z0-9]+',name):return None
    if desk:
        path=desk.resolve_asset(name)
        if path is not None:return path
    f=IN/name
    try:
        if f.is_file() and not f.is_symlink() and f.resolve(strict=True).parent==IN.resolve(strict=True):return f
    except OSError:return None
    return None

def media(name,kind):
    if isinstance(name,str) and re.fullmatch(r'H3_[0-9a-f_]+\.(?:mp4|png|wav)',name) and Path(name).suffix in kinds[kind]:
        f=clip_path(name)
        check(f.is_file() and f.resolve()==f,'视频不存在')
        return str(f)
    check(isinstance(name,str) and re.fullmatch(r'[a-f0-9]{32}\.[a-z0-9]+',name),'素材编号无效')
    f=resolve_input(name)
    check(f and f.suffix.lower() in kinds[kind],'请重新选择素材')
    return str(f)
def relay_files():
    return upscale.pair(MODELS,'relayvsr',{})

UPSCALERS={'relayvsr':'RelayVSR','relayvsr-x4':'RelayVSR','seedvr2-3b':'SeedVR2 3B','seedvr2-7b':'SeedVR2 7B Sharp'}
def seed_files(mode):
    return upscale.pair(MODELS,mode,{})

def upscale_files(mode,opts):
    if mode==upscale.RELAY4 or any(opts.get(k) for k in upscale.PAIRS[mode]):
        return upscale.pair(MODELS,mode,opts)
    return seed_files(mode) if mode in upscale.SEED_WEIGHTS else relay_files()

def upscale_params(file,name,draft):
    mode=option(draft['upscaleModel'],UPSCALERS,'超清模型')
    if Path(file).suffix in kinds['image']:draft=dict(draft,upscaleBatch=1,upscaleOverlap=0,upscaleInterval=1)
    settings=upscale.params(mode,draft,draft=True)
    scale=settings['scale']
    if Path(file).suffix in kinds['image']:
        from PIL import Image
        with Image.open(media(file,'image')) as im:
            width,height=im.size
            im.verify()
        def edge(n):return max(1,int(n*scale+.5))
        return dict(mode=mode,source=file,**settings,label=UPSCALERS[mode]+f' ×{scale:g} '+name[:64],
                    pro={'tool':'relay' if upscale.family(mode)==upscale.RELAY else 'seed'},size=f'{edge(width)}x{edge(height)}',frames=1)
    source=media(file,'video')
    try:
        data=subprocess.check_output(['ffprobe','-v','error','-protocol_whitelist','file',
            '-select_streams','v:0','-show_entries','stream=width,height,nb_frames,avg_frame_rate,duration',
            '-of','json',source],timeout=12,creationflags=host.NO_WINDOW)
        stream=json.loads(data)['streams'][0]
        width,height=int(stream['width']),int(stream['height'])
    except (OSError,subprocess.SubprocessError,IndexError,KeyError,TypeError,ValueError) as exc:
        raise ValueError('无法读取视频，请检查视频文件和 ffprobe') from exc
    check(width>0 and height>0,'视频尺寸无效')
    # Match Tela's float32 scale, round-to-nearest and even video dimensions.
    factor=struct.unpack('f',struct.pack('f',scale))[0]
    def edge(n):return max(2,int(n*factor+.5)&~1)
    return dict(mode=mode,source=file,**settings,label=UPSCALERS[mode]+f' ×{scale:g} '+name[:64],
                size=f'{edge(width)}x{edge(height)}',fps=stream.get('avg_frame_rate'),
                frames=int(stream['nb_frames']) if str(stream.get('nb_frames')).isdigit() else 0,
                duration=float(stream['duration']) if stream.get('duration') not in (None,'N/A') else 0)

def build(p,job,files,destination=None):
    dst=(destination or OUT)/pro.target(p,job)
    if p.get('mode')=='decode':
        return latent_chain.standalone(sys.modules[__name__],p,files,dst)
    tool=p.get('pro',{}).get('tool')
    if tool in ('relay','seed','refmod','quantize','request') and p.get('mode') not in UPSCALERS:
        return pro.decorate(sys.modules[__name__],p,job,files,[],dst)
    if p.get('mode') in UPSCALERS:
        seed=p['mode'] in upscale.SEED_WEIGHTS
        model,decoder=upscale_files(p['mode'],p.get('engine',{}))
        check(upscale.usable(model) and upscale.usable(decoder),'缺少 '+UPSCALERS[p['mode']]+' 模型或 VAE')
        image=pro.extension(p)=='.png'
        src=media(p['source'],'image' if image else 'video')
        # Keep Windows drive colons out of Tela's colon-separated modifier list.
        mods,args=upscale.switches(p['mode'],p)
        if not image:pro.video_encoding(sys.modules[__name__],args,pro.validate(p.get('engine',{}),True))
        scale=p.get('scale',2) if seed else (4 if p['mode']==upscale.RELAY4 else 2)
        spec=upscale.model_arg(MODELS,model)+f':x{scale:g}:vae='+upscale.model_arg(MODELS,decoder)
        return [str(EXE),'render','-i',src,'--upscaler',spec+mods,*args,'--offline','-o',str(dst)]
    def pick(field,kind):
        obj=files.get(p.get(field))
        accepted={'dit':('dit','extra'),'video':('video','audio'),'audio':('audio','video')}
        check(obj and obj['installed'] and obj['kind'] in accepted.get(kind,(kind,)),'请检查已选文件 '+field)
        return obj
    mode=option(p.get('mode'),['text','frames','ref','dub','extend'],'生成模式')
    if mode=='ref' and tool in ('still','image','ideogram'):
        pro_args=p.get('pro',{})
        check(p.get('refs') or any(pro_args.get(k) for k in ('canvas','refmod','modules','control','latentCanvas')),'请先添加参考图')
    if tool=='ideogram':
        check(mode in ('ref','text'),'请选择图片生成模式')
        check(isinstance(p.get('prompt'),str) and p['prompt'].strip() and '\0' not in p['prompt'],'请输入提示词')
        resolution(p['size'])
        number(p['seed'],-1,4294967295,'种子',True)
        number(p['steps'],1,2147483647,'步数',True)
        number(p['cfg'],0,3.4028234e38,'CFG')
        option(p['sampler'],SAMPLERS,'采样器')
        check(isinstance(p.get('refs',[]),list),'参考列表无效')
        return pro.decorate(sys.modules[__name__],p,job,files,[],dst)
    # Dedicated checkpoints are selected and validated in production.decorate.
    dedicated=tool in ('image','remake')
    dit={} if dedicated else pick('dit','dit')
    if dedicated:check(not p.get('lora') and not p['pro'].get('extraLoras'),'请关闭视频 LoRA，再使用专用底模')
    components=[]
    for field,flags in [('text',('text-encoder',)),('video',('video-vae','video-vae-decode')),('audio',('audio-vae',))]:
        if not p.get(field):continue
        if tool in ('image','still') and not files.get(p[field],{}).get('installed'):continue
        for flag in flags:components+=['--'+flag,pick(field,field)['path']]
    check(isinstance(p.get('prompt'),str) and p['prompt'].strip() and '\0' not in p['prompt'],'请输入提示词')
    steps=number(p['steps'],1,2147483647,'步数',True)
    checkpoint=[] if dedicated else ['--checkpoint',dit['path']]
    args=[str(EXE),'render',*checkpoint,*components,
          '--size',resolution(p['size']),'--frames',number(p['frames'],2,2147483629,'帧数',True),
          '--seed',number(p['seed'],-1,4294967295,'种子',True),'--steps',steps,
          '--sampler',option(p['sampler'],SAMPLERS,'采样器'),'--cfg',number(p['cfg'],0,3.4028234e38,'CFG'),
          '--shift',option(p['shift'],['6/3','12/3','3/3'],'Shift'),
          '--vram-budget',pro.budget(p['vram']),
          '--audio','forced' if mode=='ref' and p.get('forceAudio') else 'generate' if p.get('sound') else 'none']
    if compat.supports(sys.modules[__name__],'spark'):args+=['--spark','on' if p.get('spark') else 'off']
    if p.get('lora'):
        l=pick('lora','lora')
        lora_mode=option(p.get('loraMode','branch'),('branch','fold','ref'),'LoRA 加载方式')
        if lora_mode=='fold':compat.check_fold(dit)
        args+=['--lora',l['path']+':'+number(p['strength'],-3.4028234e38,3.4028234e38,'LoRA 强度')+':'+lora_mode+pro.lora_suffix(sys.modules[__name__],lora_mode,p.get('pro',{}).get('loraGate',{}))]
        k=KNOTS.get(p['lora'])
        if k and p.get('schedule') and int(steps)==k[0]: args+=['--knots',k[1]]
    else: args+=['--lora','none']
    if mode=='frames':
        check(p.get('first') or p.get('last'),'请选择首帧或尾帧')
        check(p['frames']>=5,'首尾帧至少需要 5 帧')
        for k in ['first','last']:
            if p.get(k): args+=['--'+k+'-frame',media(p[k],'image')]
    if mode=='ref':
        refs=p.get('refs',[])
        check(isinstance(refs,list) and (len(refs)>=1 or (not refs and (tool in ('image','ideogram','still') or any(p.get('pro',{}).get(k) for k in ('refmod','modules','first','last','canvas','latentCanvas','control','shots','extendSources'))))),'请添加参考素材')
        if p.get('forceAudio') and not p.get('pro',{}).get('audioFile'):
            audio=sum(x['type']=='audio' for x in refs)
            videos=sum(x['type']=='video' for x in refs)
            check(audio==1 or not audio and videos==1,'沿用原声需要一条带声音的视频或音频参考')
        for ref in refs:
            typ=option(ref['type'],('image','video','audio'),'素材类型')
            args+=['--ref',media(ref['file'],typ)]
    if mode in ('dub','extend'):
        source=latent_chain.extension_source(sys.modules[__name__],p.get('source')) if mode=='extend' else media(p.get('source'),'video')
        if mode=='dub':
            args+=['--dub',source]
            args[args.index('--audio')+1]='generate'
            for flag in ('--size','--frames'):
                i=args.index(flag)
                del args[i:i+2]
        else:
            anchor=int(number(p.get('anchor',39),1,2147483629,'延续帧数',True))
            check(anchor<p['frames'],'延续帧数必须少于总帧数')
            for flag in ('--size',):
                i=args.index(flag)
                del args[i:i+2]
            suffix='' if p.get('keepAudio') else ':no-audio'
            args+=['--extend',source+':'+str(anchor)+suffix]
    return pro.decorate(sys.modules[__name__],p,job,files,args,dst)

def persist(j):
    if desk:
        project=desk.db['projects'].get(j.get('pid','local'),{})
        if project.get('documentId'):j.setdefault('documentId',project['documentId'])
    f=JOBS/(j['id']+'.json')
    tmp=f.with_suffix('.tmp')
    tmp.write_text(json.dumps(j,ensure_ascii=False,indent=2),encoding='utf8')
    tmp.replace(f)
    if desk:
        desk.documents.observe(j)
        desk.notify_tasks()
def tail(key,limit=5200):
    fn=JOBS/(key+'.log')
    if not fn.is_file(): return ''
    with fn.open('rb') as f:
        if limit:f.seek(max(0,fn.stat().st_size-limit))
        return re.sub(r'\x1b\[[\d;?]*[a-zA-Z]','',f.read().decode('utf8','replace')).strip()
def relay_audio(source,dst,log,audio='copy'):
    # Use the actual rendered picture as the duration limit. A short soundtrack
    # must not truncate it, and an overlong soundtrack must not extend it.
    import segments
    with tempfile.TemporaryDirectory(dir=dst.parent,prefix='relay-') as tmp:
        fixed=Path(tmp)/'final.mp4'
        cmd=['ffmpeg','-nostdin','-v','error','-y','-copyts','-start_at_zero','-i',str(dst)]
        if audio=='copy':
            duration=segments.probe(dst,details=True)['seconds']
            cmd+=['-i',str(source),'-map','0:v:0','-map','1:a?','-t',str(duration)]
        else:cmd+=['-map','0:v:0','-an']
        def mux(*codec):
            subprocess.run([*cmd,'-c:v','copy',*codec,'-movflags','+faststart',str(fixed)],
                           check=True,stdout=log,stderr=subprocess.STDOUT,creationflags=host.NO_WINDOW)
        try:
            mux('-c:a','copy')
            message=b'source audio copied' if audio=='copy' else b'muted'
        except subprocess.CalledProcessError:
            if audio!='copy':raise
            # Some AVI/MKV codecs cannot be stream-copied into MP4.
            mux('-c:a','aac','-b:a','192k')
            message=b'source audio converted to AAC'
        fixed.replace(dst)
    log.write(b'\nUpscale: '+message+b'.\n')

def failure_reason(path,rc):
    if not rc:return '引擎已退出，但没有生成有效文件'
    try:
        with path.open('rb') as f:
            f.seek(max(0,path.stat().st_size-16384))
            lines=f.read().decode('utf8','replace').splitlines()
        for line in reversed(lines):
            if any(x in line.lower() for x in ('error','failed','exception','out of memory','fatal','invalid','unsupported','失败','错误')):
                return line.strip()[:350]
    except OSError:pass
    return f'Tela exit code {rc}'


pull_lock=threading.Lock()

def pull_recipe(p):
    recipe=p.get('recipe')
    check(recipe in pro.pull_recipes(sys.modules[__name__]),'未知模型配方')
    gpu=option(p.get('gpu'),('auto','off'),'GPU')
    check(p.get('mode') in ('verify','download'),'请选择操作')
    check(p.get('mode')=='verify' or p.get('confirmed') is True,'请确认下载')
    check(pull_lock.acquire(False),'正在处理模型配方')
    try:
        root=MODELS
        check(p.get('root')==str(root),'模型目录已变更')
        args=[str(EXE),'pull',recipe,'--models',str(root),'--gpu',gpu,
              '--offline' if p['mode']=='verify' else '--yes']
        result=subprocess.run(args,cwd=ENGINE,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT,creationflags=host.NO_WINDOW)
        import catalog
        catalog.clear_index()
        return dict(ok=result.returncode==0,log=result.stdout.decode('utf8','replace')[-3000:])
    finally:pull_lock.release()

# Local opt-in only. No fallback rule is bundled with Workspace.
failed_reference_engine=None

def local_reference_error():
    try:
        rule=json.loads((DATA/'engine-retry.json').read_text(encoding='utf8'))
        if isinstance(rule,dict) and rule.get('version') in VERSION.split():
            match=rule.get('referenceError')
            if isinstance(match,str) and match.strip():return match
    except (OSError,ValueError):
        pass
    return None

def run_cli(j,args,log,preview=False):
    workdir=MODELS if '--upscaler' in args and MODELS.is_dir() else ENGINE
    target=Path(args[-1])
    if (os.name!='nt' or args[1]!='render' or args[-2]!='-o'
            or target.suffix.lower()!='.safetensors' or str(target).isascii()):
        return _run_cli(j,args,log,preview,workdir)
    # Windows Tela 0.6.1 can interpret render -o as an ANSI path. Pass an
    # ASCII leaf in a private working directory, then let Python move the
    # completed tensor on the same volume. Input paths remain absolute.
    folder=Path(tempfile.mkdtemp(prefix='.tela-',dir=target.parent))
    out=folder/'clip.safetensors'
    try:
        rc=_run_cli(j,[*args[:-1],out.name],log,preview,folder)
        if rc:return rc
        check(out.is_file() and not out.is_symlink() and out.stat().st_size,'未生成潜空间文件')
        out.rename(target)
        meta=out.with_suffix('.json')
        if meta.is_file() and not target.with_suffix('.json').exists():meta.rename(target.with_suffix('.json'))
        return 0
    finally:
        # Preserve an unclaimed result if another file appeared during sampling.
        try:folder.rmdir()
        except OSError:log.write(f'\nTemporary output retained in {folder}\n'.encode())

def _run_cli(j,args,log,preview,workdir):
    global process
    with lock:
        if j.get('cancel'):return 1
        process=subprocess.Popen(args,cwd=workdir,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE if preview else log,
            stderr=subprocess.STDOUT,env=runtime.env_for(sys.modules[__name__],j),creationflags=host.NO_WINDOW)
    if preview:runtime.capture(process.stdout,log,j['id'])
    return process.wait()


def run(j,args):
    global process,active,failed_reference_engine
    key=j['id']
    try:
        with (JOBS/(key+'.log')).open('wb') as log:
            with lock:
                if j.get('cancel'):return
                folder=job_dir(j)
                check(checked_output(str(folder),True)==folder,'输出目录已变更，请重新选择')
                dst=folder/pro.label_file(j)
                latent=j.get('segment',{}).get('latent')
                raw=latent_chain.sidecar(dst) if latent else dst
                check(Path(args[-1])==raw and dst.parent==folder and not dst.exists() and not raw.exists()
                      and not raw.is_symlink() and not dst.is_symlink(),'输出目标已存在或路径不匹配')
                if '--capture-hessians' in args:
                    (DATA/'hessians'/key).mkdir(parents=True,exist_ok=True)
                runtime.clear_preview()
                preview='--preview' in args and args[args.index('--preview')+1]!='off'
                service=runtime.use_service(j,sys.modules[__name__],preview) and compat.supports(sys.modules[__name__],'resident')
                if (pro.latent_output(j['params']) or latent or j['params'].get('engine',{}).get('resident')=='render'
                        or (j['params'].get('mode')=='decode' and dst.suffix!='.safetensors')):
                    service=False
                    runtime.release()
                engine_id=None
                retry_error=local_reference_error() if service and '--ref' in args else None
                if retry_error:
                    # A failure while reading a video does not implicate image-only jobs.
                    refs=tuple(sorted(r['type'] for r in j['params'].get('refs',[])))
                    engine_id=(EXE,EXE.stat().st_mtime_ns if EXE.is_file() else None,VERSION,refs)
                    if engine_id==failed_reference_engine:
                        service=False
                        runtime.release()
                        log.write(b'Local rule: standalone render for reference input\n')
                        log.flush()
            if service:
                try:rc=runtime.serve(sys.modules[__name__],j,args,dst,log)
                except ValueError as exc:
                    if not retry_error or retry_error not in str(exc) or dst.exists() or j.get('cancel'):raise
                    with lock:
                        failed_reference_engine=engine_id
                        runtime.release()
                    log.write(b'Local rule: reference error, retrying once via CLI\n')
                    log.flush()
                    rc=run_cli(j,args,log,preview)
            else:
                rc=run_cli(j,args,log,preview)
                if latent and not rc:
                    decode=latent_chain.decode_args(EXE,args,[str(latent_chain.checked(dst))],dst)
                    rc=run_cli(j,decode,log)
            if rc==0 and j['params'].get('mode')=='decode' and dst.is_file():
                if dst.suffix=='.safetensors':
                    j['params']['frames']=latent_chain.inspect_file(dst)['frames']
                elif dst.suffix=='.mp4' and not j['params']['frames']:
                    import segments
                    j['params']['frames']=segments.probe(dst)[0]
            if rc==0 and not j.get('cancel') and j.get('params',{}).get('mode') in UPSCALERS and dst.suffix.lower()=='.mp4':
                relay_audio(media(j['params']['source'],'video'),dst,log,j['params'].get('audio','copy'))
            j['status']='done' if rc==0 and dst.exists() and dst.stat().st_size else 'error'
            if j['status']=='error' and not j.get('cancel'):
                log.flush()
                j['error']=failure_reason(JOBS/(key+'.log'),rc)
    except Exception as ex:
        j.update(status='error',error=str(ex))
        with (JOBS/(key+'.log')).open('a',encoding='utf8') as log:log.write(str(ex)+'\n')
    finally:
        with lock:
            if j.get('cancel'):j['status']='cancelled'
            process=active=None
            if desk and desk.db.get('engine',{}).get('resident')=='render' and runtime.loaded():
                runtime.release()
            runtime.clear_preview()
            j['end']=time.time()
            persist(j)
            if desk:desk.finished(j)
def execute(p,dry=False):
    global active
    key=datetime.now().strftime('H3_%Y%m%d_%H%M%S_')+secrets.token_hex(3)
    if p['seed']==-1:p['seed']=secrets.randbelow(2147483647)
    args=build(p,key,scan())
    if dry:return {'cmd':host.command_line(args)}
    with lock:
        check(not active,'已有任务在生成')
        (JOBS/(key+'.txt')).write_text(p['prompt'],encoding='utf8')
        active=dict(id=key,params=p,start=time.time(),status='running',cmd=host.command_line(args))
        persist(active)
        threading.Thread(target=run,args=(active,args),daemon=True).start()
        return dict(active)
def job_record(key):
    if not re.fullmatch('H3_[0-9a-f_]+',key):return None
    try:
        f=JOBS/(key+'.json')
        if f.is_symlink():return None
        j=json.loads(f.read_text(encoding='utf8'))
        if j.get('id')!=key:return None
        if j['status']=='running' and (not active or active['id']!=key):j['status']='interrupted'
        if j['status']=='done' and not (job_dir(j)/pro.label_file(j)).is_file():j['status']='missing'
        return j
    except (ValueError,OSError,KeyError):return None

def history():
    with lock:
        return [j for f in sorted(JOBS.glob('H3_*.json'),reverse=True) if (j:=job_record(f.stem))]
@indexed
def state():
    import flow_color
    files=scan()
    ram=host.memory_gib()
    found=upscale.discover(MODELS)
    opts=desk.db.get('engine',{}) if desk else {}
    models={}
    for mode,title in UPSCALERS.items():
        try:installed=all(map(upscale.usable,upscale.pair(MODELS,mode,opts,found)))
        except (ValueError,OSError,RuntimeError):installed=False
        models[mode]=dict(name=title,family=upscale.family(mode),installed=installed,factor=4 if mode==upscale.RELAY4 else 2)
    # Preserve details for historical probes without exposing unsupported weights.
    models['seedvr2-7b-tiny']=dict(name='SeedVR2 7B INT8 TinyVAE 测试',family=upscale.SEED,installed=False)
    return dict(clipImages=True,flowColor=flow_color.available(),studio=pro.settings(sys.modules[__name__]),h3Modes=compat.H3_MODES,upscalers=models,upscalePaths=found,upscaleFields=upscale.FIELDS,ramGiB=ram,files=files,installedDefaults=installed_defaults(files,is_blackwell(GPU,GPU_CC)),defaultRef=reference_plan(files),plans=PLANS,sizes=SIZES,sizeStep=SIZE_STEP,samplers=SAMPLERS,version=VERSION,gpu=GPU,
                folders={k:str(MODELS/v) for k,v in ROOTS.items()},outputs=str(output_dir()),defaultOutputs=str(OUT))
def open_folder(key,pid=None):
    if key=='outputs':folder=desk.outputs_dir() if desk else output_dir()
    elif key=='packages':
        folder=output_dir()/'Tela Projects'
        check(folder.resolve()==folder,'项目包目录无效')
        folder.mkdir(exist_ok=True)
    elif key=='project':
        with lock:
            if pid is not None:
                check(desk and isinstance(pid,str) and pid in desk.db['projects'],'项目不存在')
                import project_files
                folder=project_files.folder(desk.db['projects'][pid])
                check(folder and folder.is_dir() and folder.resolve()==folder,'项目目录不存在或路径无效')
            else:folder=desk.project_dir() if desk else output_dir()
    elif key=='assets':folder=desk.assets_dir() if desk else IN
    elif key in ROOTS:folder=MODELS/ROOTS[key]
    else:
        f=scan().get(key)
        check(f and f['installed'],'找不到本机文件')
        folder=Path(f['path']).parent
    check(folder.is_dir(),'目录不存在')
    return {} if host.show_folder(folder) else dict(path=str(folder))


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def send(self,data,typ='application/json',status=200,headers=None):
        raw=data if isinstance(data,bytes) else json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status)
        for key,value in (headers or {}).items():self.send_header(key,value)
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Type',typ+'; charset=utf-8')
        self.send_header('Content-Length',str(len(raw)))
        self.send_header('Content-Security-Policy',"default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers()
        self.wfile.write(raw)
    def stream(self,f):
        total=f.stat().st_size
        r=re.fullmatch(r'bytes=(\d+)-(\d*)',self.headers.get('Range',''))
        start,end=(int(r[1]),min(total-1,int(r[2] or total-1))) if r else (0,total-1)
        if start>end:return self.send_error(416)
        self.send_response(206 if r else 200)
        self.send_header('Accept-Ranges','bytes')
        if r:self.send_header('Content-Range',f'bytes {start}-{end}/{total}')
        self.send_header('Content-Type',mimetypes.guess_type(str(f))[0] or 'application/octet-stream')
        self.send_header('X-Content-Type-Options','nosniff')
        length=end-start+1
        self.send_header('Content-Length',str(length))
        self.end_headers()
        with f.open('rb') as data:
            data.seek(start)
            while length:
                block=data.read(min(256*1024,length))
                if not block:break
                self.wfile.write(block)
                length-=len(block)
    def preview_stream(self):
        query=urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
        job=query.get('job',[''])[0]
        after=int(query.get('after',['0'])[0])
        if not job or (active or {}).get('id')!=job:return self.send(b'','application/octet-stream',204)
        self.close_connection=True
        self.send_response(200)
        self.send_header('Content-Type','application/octet-stream')
        self.send_header('Cache-Control','no-store, no-transform')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Connection','close')
        self.end_headers()
        self.connection.settimeout(10)
        try:
            while (active or {}).get('id')==job:
                if select.select([self.connection],[],[],0)[0]:break
                packet=runtime.next_preview(job,after)
                if not packet:continue
                _,after,jpeg=packet
                # Big-endian sequence and JPEG length. Socket writes never block capture.
                self.wfile.write(struct.pack('!II',after,len(jpeg))+jpeg)
                self.wfile.flush()
        except OSError:pass

    def handle_ui(self,post):
        if self.headers.get('Host')!=URL[7:] or self.headers.get('Origin',URL)!=URL or self.headers.get('Sec-Fetch-Site')=='cross-site':
            return self.send_error(403)
        path=urllib.parse.urlsplit(self.path).path
        if path in ('/mcp','/mcp/'):
            import tela_mcp
            return tela_mcp.http_request(self,URL,desk)
        if self.command=='DELETE':return self.send_error(405)
        client=urllib.parse.unquote(self.headers.get('X-Tela-Client','')).strip()
        who='手动' if client in ('','manual') else client
        if who!='手动' or client=='手动':
            check(who not in ('手动','系统','Tela') and re.fullmatch(r'[\w .@+()-]{1,40}',who),'客户端名称无效')
        if not post and path in ['/','/app.js','/diagnostics.js','/h3_prompt.js','/locale.js','/wipe.js','/poster.js','/style.css','/studio.js','/latents.js','/studio.css','/segments.css','/segments.js','/agent_bridge.js']:
            name=path[1:] or 'index.html'
            return self.send((HERE/name).read_bytes().replace(b'__KEY__',TOKEN.encode()),{'html':'text/html','css':'text/css','js':'application/javascript'}[name.split('.')[-1]])
        if not post and re.fullmatch('/(clip|input)/[a-zA-Z0-9_]+[.][a-z0-9]+',path):
            _,kind,name=path.split('/')
            f=clip_path(name) if kind=='clip' else resolve_input(name)
            if f and f.is_file() and not f.is_symlink() and (f.suffix.lower() in set.union(*kinds.values()) or (kind=='clip' and f.suffix=='.safetensors')) and (kind!='clip' or f.resolve()==f):return self.stream(f)
        if self.headers.get('X-Local-UI')!=TOKEN:return self.send_error(403)
        if not post:
            if path=='/api/preview-stream':return self.preview_stream()
            if path=='/api/preview':
                frame=runtime.frame
                if frame:
                    query=urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
                    if query.get('job',[frame[0]])[0]!=frame[0]:
                        return self.send(b'','image/jpeg',204)
                    requested=query.get('frame',[''])[0]
                    if requested.isdigit() and len(requested)<=9:
                        for packet in runtime.recent_frames.copy():
                            if packet[0]==frame[0] and packet[1]==int(requested):
                                frame=packet
                                break
                    return self.send(frame[2],'image/jpeg')
                return self.send(b'','image/jpeg',204)
            if path=='/api/latents':
                with lock:return self.send(latent_chain.choices(sys.modules[__name__]))
            if path=='/api/updates':
                query=urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
                return self.send(updates.check(VERSION,refresh=query.get('refresh')==['1']))
            if path=='/api/doctor':
                cmd=[str(EXE),'doctor','--json']
                if not compat.supports(sys.modules[__name__],'hf-cache'):cmd+=['--models',str(MODELS)]
                result=subprocess.run(cmd,env=dict(os.environ,TELA_MODELS=str(MODELS)),capture_output=True,timeout=65,creationflags=host.NO_WINDOW)
                info=json.loads(result.stdout)
                if compat.supports(sys.modules[__name__],'strict-fastpath'):
                    perf=runtime.performance()
                    if perf is not None:info={'perf':perf,**info}
                return self.send(info)
            if desk and path=='/api/agent-status':
                return self.send(desk.agent_status())
            if desk and path=='/api/agent-config':
                config=dict(command=sys.executable,args=['-X','utf8','-B',str(HERE/'tela_mcp.py')])
                if self.server.server_port!=17861:config['env']={'TELA_UI_PORT':str(self.server.server_port)}
                return self.send(config)
            if desk and path=='/api/live':
                count=urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get('recent',[''])[0]
                snap=desk.snapshot(int(count) if count.isdigit() and len(count)<10 else None)
                return self.send(snap)
            if path=='/api/guide':return self.send({'text':(HOME/'AGENTS.md').read_text(encoding='utf8').replace('{PROJECT_ROOT}',str(HOME))})
            if path=='/api/state':
                if urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get('rescan')==['1']:
                    pro.catalog.clear_index()
                return self.send(state())
            if path in ('/api/history','/api/tasks') and desk:
                query=urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
                pid=query.get('pid',[None])[0]
                if path=='/api/tasks' and pid:
                    since=query.get('since',[''])[0]
                    return self.send(desk.task_page(pid,int(since) if since else None))
                return self.send(desk.history(include_cleared=path=='/api/tasks',pid=pid))
            if path=='/api/history':return self.send(history())
            if re.fullmatch('/api/log/H3_[0-9a-f_]+',path):return self.send({'log':tail(path.split('/')[-1],None)})
            if path=='/api/current':
                with lock:return self.send({**active,'log':tail(active['id'])} if active else {})
        else:
            n=int(self.headers.get('Content-Length',0))
            if path.startswith('/upload/'):
                ext='.'+path.split('/')[-1].lower()
                check(ext in set.union(*kinds.values()) and n>0,'请选择支持的非空图片、视频或音频')
                if ext=='.safetensors':check(desk and compat.supports(sys.modules[__name__],'latentChain'),'潜空间文件需要 Tela 0.6.0+')
                ref_only=self.headers.get('X-Reference-Only')=='1'
                folder=''
                if desk:
                    pid=self.headers.get('X-Project',desk.db['current'])
                    desk.ensure(dict(pid=pid),who)
                    folder=urllib.parse.unquote(self.headers.get('X-Folder',''))
                    if folder:desk.validate_folder(folder)
                name=secrets.token_hex(16)+ext
                original=urllib.parse.unquote(self.headers.get('X-Name',name))
                def stream_to(fp):
                    import shutil
                    check(n<=shutil.disk_usage(Path(fp.name).parent).free,'目标磁盘空间不足')
                    rem=n
                    while rem:
                        part=self.rfile.read(min(rem,1024*1024))
                        check(part,'上传中断')
                        fp.write(part)
                        rem-=len(part)
                    if ext=='.safetensors':
                        fp.flush()
                        latent_chain.inspect_file(fp.name)
                if desk:
                    return self.send(desk.save_upload(pid,folder,original,ext,stream_to,who,ref_only))
                with (IN/name).open('xb') as fp:stream_to(fp)
                return self.send(dict(file=name,name=Path(original).name[:180],type=next(k for k,v in kinds.items() if ext in v)))
            # Mode switches can carry both old and new UTF-8 prompt banks.
            check(0<n<(64*1024*1024 if path in ('/api/edit','/api/studio','/api/segments','/api/ui','/api/h3-prompt') else 300000),'请求大小无效')
            p=json.loads(self.rfile.read(n))
            if desk:
                if path=='/api/agent-read':
                    import tela_mcp
                    return self.send(tela_mcp.read_project(desk,p))
                if path=='/api/agent-wait':
                    import agent_tasks
                    return self.send(agent_tasks.wait(desk,p,self.connection))
                if path in ('/api/agent-render','/api/agent-check'):
                    return self.send(desk.agent_render(p,who,dry=path=='/api/agent-check'))
                if path=='/api/h3-prompt':
                    desk.ensure(p,who)
                    check(who=='手动','请在工作台使用提示词工具')
                    return self.send(pro.h3_prompt.preview(sys.modules[__name__],p))
                if path=='/api/events':
                    import agent_bridge
                    return agent_bridge.stream(self,desk,p)
                if path=='/api/ui':
                    import agent_bridge
                    return self.send(agent_bridge.route(p,who,desk.db['current'],desk.project['rev']))
                if path=='/api/project-open':return self.send(desk.documents.open(p,who))
                if path=='/api/project-info':return self.send(desk.documents.info(p))
                if path=='/api/compare-export':
                    import compare_export
                    return compare_export.export(desk,p,self.stream)
                if path in ('/api/decode','/api/decode-check'):
                    return self.send(latent_chain.decode_job(desk,p,who,path=='/api/decode-check'))
                if path=='/api/segments':
                    import segments
                    return self.send(segments.edit(desk,p,who))
                if path=='/api/pull':return self.send(pull_recipe(p))
                if path=='/api/studio':return self.send(pro.ops(desk,p,who))
                if path=='/api/browse-weight':return self.send(pick_output('选择超分模型',True))
                if path=='/api/browse-output':return self.send(pick_output())
                if path=='/api/output-folder':
                    target=checked_output(p['path'] or str(OUT),True)
                    return self.send(desk.set_output(p,who,target))
                if path in ['/api/upscale-check','/api/upscale']:
                    return self.send(desk.submit(p,who,path=='/api/upscale-check',upscale=True))
                if path in ['/api/render','/api/check']:return self.send(desk.submit(p,who,path=='/api/check'))
                if path in ['/api/copy-result','/api/clear-history','/api/library','/api/bins','/api/edit','/api/project','/api/pause','/api/manual','/api/note','/api/cancel']:
                    return self.send(desk.action(path[5:],p,who))
            if path=='/api/folder':return self.send(open_folder(p['id'],p.get('pid')))
            if path in ['/api/render','/api/check']:return self.send(execute(p,path=='/api/check'))
            if path=='/api/cancel':
                with lock:
                    check(active and p['id']==active['id'],'任务已结束')
                    runtime.cancel(active,process)
                return self.send({})
        self.send_error(404)
    def dispatch(self):
        try:self.handle_ui(self.command=='POST')
        except (ConnectionError,BrokenPipeError):pass
        except (ValueError,KeyError,TypeError,OSError) as ex:self.send({'error':str(ex)},status=400)
        except Exception:
            traceback.print_exc()
            self.send({'error':'请求失败，请查看本地终端'},status=500)
    do_GET=do_POST=do_DELETE=dispatch
class LocalServer(ThreadingHTTPServer):
    allow_reuse_address=False
    allow_reuse_port=False
    def server_bind(self):
        if hasattr(socket,'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        super().server_bind()

if __name__=='__main__':
    open_browser=host.desktop() and '--quiet' not in sys.argv
    if not EXE.is_file():
        sys.exit(f'Tela missing. Install {host.PROGRAM} or set TELA_HOME. See README.md.')
    for folder in [OUT,IN,JOBS]:folder.mkdir(exist_ok=True,parents=True)
    VERSION=subprocess.check_output([EXE,'--version'],cwd=ENGINE,text=True,stderr=subprocess.STDOUT).split(' (')[0].strip()
    CAPS=compat.probe(EXE)
    import catalog
    catalog.HF_ENABLED=compat.supports(sys.modules[__name__],'hf-cache')
    try:
        line=subprocess.check_output(['nvidia-smi','--query-gpu=name,compute_cap','--format=csv,noheader'],text=True,timeout=6).splitlines()[0]
        parts=[p.strip() for p in line.split(',',1)]
        GPU=parts[0].replace('NVIDIA GeForce ','')
        GPU_CC=float(parts[1]) if len(parts)>1 and parts[1] else None
    except Exception:
        try:GPU=subprocess.check_output(['nvidia-smi','--query-gpu=name','--format=csv,noheader'],text=True,timeout=6).splitlines()[0].replace('NVIDIA GeForce ','')
        except Exception:GPU='本机 GPU'
    try:server=LocalServer(('127.0.0.1',PORT),Handler)
    except OSError:
        import urllib.request
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(URL,timeout=3) as response:
            if b'tela-local-ui' not in response.read():raise RuntimeError('Local port occupied')
        if open_browser:webbrowser.open(URL)
        print('Tela Workspace   '+URL+'   已在运行')
        sys.exit(0)
    from workspace import Desk
    desk=Desk(sys.modules[__name__],start_general=True)
    print('Tela Workspace   '+URL+'   Ctrl+C 结束服务 / Stop server',flush=True)
    if open_browser:threading.Timer(.5,webbrowser.open,args=[URL]).start()
    try:server.serve_forever()
    except KeyboardInterrupt:pass
