"""H3 latent continuity. Timeline positions are converted cumulatively, never per clip."""
import math
from pathlib import Path


def layout(parts, rate, overlap):
    # H3 encodes 5 + 17*k frames. Each additional latent span adds 17*k frames.
    room = math.floor(overlap * 24 / rate)
    if room < 5 and any(not p.get('hardCut') for p in parts[1:]):
        raise ValueError('潜空间续写至少需要 5 帧重叠（24 fps）')
    result = []
    previous = base = 0
    for i, part in enumerate(parts):
        # A hard cut starts its own latent sequence. Round only within
        # that sequence, so padding from the old shot never shifts the new one.
        if part.get('hardCut'):
            base = part['at']
            previous = 0
        end = 5 + 17 * max(0, math.ceil(((part['end']-base) * 24 / rate - 5) / 17))
        if end <= previous:
            raise ValueError(f'第 {i+1} 段太短，无法增加一个完整的 17 帧区间')
        carry = min(previous, 5 + 17 * ((room - 5) // 17)) if previous else 0
        result.append((round(base * 24 / rate) + previous - carry, end - previous + carry, carry))
        previous = end
    return result


def sidecar(path):
    return Path(path).with_suffix('.safetensors')


def checked(path):
    file = sidecar(path)
    if not file.is_file() or file.resolve() != file or not file.stat().st_size:
        raise ValueError('找不到潜空间文件，请重新生成对应片段')
    return file


def render_args(args, dest, previous=None, overlap=0, noise=0, audio=True):
    out = sidecar(dest)
    if out.exists() or out.is_symlink():
        raise ValueError('潜空间文件已存在')
    flags = list(args[:-2])
    if previous:
        flags += ['--extend', str(checked(previous)) + f':{overlap}' + ('' if audio else ':no-audio')]
        if noise:
            flags += ['--prefix-noise-aug', str(noise)]
    return flags + ['--decode','off','-o',str(out)]


def decode_args(exe, args, inputs, output, final=False):
    """Forward only decode options. Never execute an argv from an imported project."""
    cmd = [str(exe), 'decode', *inputs]
    allowed = {'--device','--models','--video-vae-decode','--audio-vae','--ram-budget','--vram-budget','--spill-dir'}
    if not final:
        allowed.update(('--crf','--video-codec','--video-preset','--pix-fmt'))
    for key, value in zip(args, args[1:]):
        if key in allowed or (key == '--quant' and value.startswith('vae-video-dec=')):
            cmd += [key, value]
    if final:
        cmd += ['--video-codec','libx264','--crf','0','--pix-fmt','yuv444p']
    return cmd + ['--offline', '-o', str(output)]


def inspect_file(path):
    """Read only the tensor header. Check the H3 layout before importing a model-sized file."""
    import json
    invalid = '请选择 Tela H3 潜空间文件，不能使用模型权重或 LoRA'
    with Path(path).open('rb') as f:
        size = int.from_bytes(f.read(8), 'little')
        if not 2 <= size <= 16*1024*1024:
            raise ValueError(invalid)
        try:
            data = json.loads(f.read(size))
            meta=data['__metadata__']
            family=str(meta.get('family','')).strip().lower()
            if family!='h3' and (family or meta.get('format')!='tela_av_latent_v1'):
                raise ValueError(invalid)
            video = data['video']
            channels, t, h, w = video['shape']
            start,end = video['data_offsets']
            stride = {'F32':4,'F16':2,'BF16':2}[video['dtype']]
            if (not all(type(n) is int and n > 0 for n in (channels,t,h,w))
                or channels != 24 or (t != 1 and (t-2)%5) or h%2 or w%2
                or type(start) is not int or type(end) is not int or start < 0
                or end-start != channels*t*h*w*stride or end+8+size > Path(path).stat().st_size):
                raise ValueError(invalid)
        except (TypeError, KeyError, ValueError, AttributeError, RecursionError):
            raise ValueError(invalid) from None
    if 'audio' in data:
        audio=data['audio']
        shape=audio.get('shape') if isinstance(audio,dict) else None
        if not isinstance(shape,list) or len(shape)!=3 or shape[:2]!=[32,2] or type(shape[-1]) is not int or shape[-1]<1:
            raise ValueError('潜空间文件音频格式无效')
    if 'audio_state' in data:
        raise ValueError('该潜空间文件尚未完成去噪')
    return dict(frames=1 if t==1 else 5+17*((t-2)//5),size=f'{w*16}x{h*16}',audio='audio' in data)


def sources(s, pid):
    """Map opaque project IDs, companion files and catalog names to trusted local paths."""
    import production as pro
    desk=s.desk
    project=desk.db['projects'][pid]
    hidden=set(project.get('hidden',[]))
    for item in project['media']:
        if item['type']=='latent' and (item['file'] not in hidden or item.get('referenceOnly')):
            path=s.resolve_input(item['file'])
            if path:yield item['file'],item['name'],path
    for j in list(desk.documents.jobs.get(pid,{}).values()):
        if j['status']!='done':continue
        companion=j.get('segment',{}).get('latent')
        if not companion and not (pro.latent_output(j['params']) or j['params'].get('pro',{}).get('tool')=='request'
                                 or j['params'].get('decodeFormat')=='safetensors'):continue
        try:
            path=s.clip_path(pro.target(j['params'],j['id']))
            if companion:path=sidecar(path)
            if path.is_file() and path.resolve()==path:
                yield j['id']+'.safetensors',path.name,path
        except (OSError, ValueError):continue
    for name,path in pro.inventory(s)['latentFiles'].items():
        yield 'model:'+name,name,Path(path)


def choices(s):
    results=[]
    for key,name,path in sources(s,s.desk.db['current']):
        try:info=inspect_file(path)
        except (ValueError,OSError):continue
        results.append(dict(file=key,name=name,**info))
    return results


def resolve(s, key, pid=None):
    import compat
    s.check(compat.supports(s,'latentChain'),'潜空间文件需要 Tela 0.6.0+')
    path=next((p for k,_,p in sources(s,pid or s.desk.db['current']) if k==key),None)
    s.check(path is not None,'找不到潜空间文件，请重新选择')
    return path,inspect_file(path)


def extension_source(s, key):
    if isinstance(key,str) and key.lower().endswith('.safetensors'):
        return str(resolve(s,key)[0])
    return s.media(key,'video')


def decode_job(desk, request, who, dry):
    import copy
    s=desk.s
    with s.lock:
        desk.ensure(request,who)
        s.check(request.get('rev')==desk.project['rev'],'草稿已更新，请重试')
        draft=desk.project['draft']
        fmt=request.get('format','mp4')
        s.check(fmt in ('mp4','png','safetensors'),'请检查导出格式')
        prefs={k:str(request[k]) for k in ('crf','video-codec','video-preset','pix-fmt') if k in request}
        params=dict(mode='decode',decodeFormat=fmt,decodeInputs=copy.deepcopy(request.get('inputs')),
                    decodeProject=request['pid'],pro={'renderOptions':prefs},video=draft.get('video'),
                    audio=draft.get('audio'),vram=draft.get('vram') or 'auto',size='',frames=0,steps=0,
                    seed=0,refs=[],prompt='H3 latent',label='潜空间拼接' if fmt=='safetensors' else '潜空间解码')
        return desk.submit(dict(pid=request['pid']),who,dry=dry,prepared=params)


def standalone(s,p,files,dst):
    import production as pro
    rows=p.get('decodeInputs')
    fmt=p['decodeFormat']
    s.check(isinstance(rows,list) and 1<=len(rows)<=64,'请选择 1 到 64 个潜空间文件')
    import compat
    s.check(compat.supports(s,'latentChain'),'潜空间文件需要 Tela 0.6.0+')
    wanted={r.get('file') for r in rows if isinstance(r,dict) and isinstance(r.get('file'),str)}
    paths={}
    for key,_,path in sources(s,p['decodeProject']):
        if key in wanted:paths[key]=path
        if len(paths)==len(wanted):break
    inputs=[]
    total=0
    prev=None
    for row in rows:
        s.check(isinstance(row,dict) and isinstance(row.get('file'),str),'请选择潜空间文件')
        path=paths.get(row['file'])
        s.check(path is not None,'找不到潜空间文件，请重新选择')
        info=inspect_file(path)
        frame=info['frames']
        s.check(frame!=1 or len(rows)==1,'单帧文件无法拼接')
        arg=str(path)
        if prev:
            s.check(info['size']==prev['size'] and info['audio']==prev['audio'],'各段分辨率及是否包含音频须一致')
            overlap=row.get('overlap','auto')
            if overlap=='auto':total=None
            else:
                s.check(type(overlap) is int and 5<=overlap<=prev['frames'] and overlap<frame and (overlap-5)%17==0,
                        '重叠帧数应为 5、22、39…，不能超过前段或占满后段')
                if total is not None:total-=overlap
            arg+=':overlap='+str(overlap)
        if total is not None:total+=frame
        inputs.append(arg)
        prev=info
    s.check(fmt=='safetensors' or (fmt=='png' and frame==1) or (fmt=='mp4' and frame>1),'单帧请选择 PNG，视频请选择 MP4')
    p.update(size=info['size'],frames=total or 0)
    flags=[]
    if fmt!='safetensors':
        e=pro.validate(p.get('engine',{}),True)
        for flag,key in [('--video-vae-decode',e.get('decoder') or p.get('video')),('--audio-vae',p.get('audio') if info['audio'] else None)]:
            if key:
                model=files.get(key,{})
                s.check(model.get('installed') and model.get('kind') in ('video','audio'),'缺少解码器 '+key)
                flags += [flag,model['path']]
        for k in ('device','ram-budget','spill-dir','crf','pix-fmt'):
            if e.get(k):flags+=['--'+k,e[k]]
        flags+=['--vram-budget',e.get('vram') or pro.budget(p['vram'])]
        if e.get('vae-video-dec'):flags+=['--quant','vae-video-dec='+e['vae-video-dec']]
        if fmt=='mp4':pro.video_encoding(s,flags,e)
    return decode_args(s.EXE,flags,inputs,dst)
