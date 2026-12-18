"""Structured Tela 0.5.22+ controls (including 0.5.24 features). No user-provided command strings."""
from pathlib import Path
import compat, upscale
import re, json, subprocess, copy, time, secrets, shutil
from datetime import datetime

# group => key, caption, editor / allowed values, hint
GROUPS={
 '性能与显存':[
 ('vram','显存预算','budget','留空沿用参数，默认自动'),
 ('ram-budget','内存预算','budget','auto / 32gb'),('gpu-limit','GPU 上限 %','10:100:1','100'),
 ('device','GPU 编号','0:31:1','0'),('cuda-graph','CUDA Graph','auto|on|off','auto'),
 ('swiglu-quant','SwiGLU 量化','on|off','引擎默认'),('spark-reblock-reuse','Spark 块复用','on|off','引擎默认'),
 ('step-cache','采样缓存','off|reuse|tea|taylor|liteca','off'),('step-cache-thresh','缓存阈值','0:10:0.01','0.30'),
 ('ref-cache','参考缓存','off|auto|dna','off'),('qkv-chunk','QKV 分块','chunk','auto / off / 正整数'),
 ('preload-codecs','预载编解码器','on|off','引擎默认'),('refiner-residency','精修模型驻留','auto|host','auto')],
 '精度与预览':[
 ('dit-quant','主模型量化','int8|w4a8|w4a4|nvfp4|nvfp4a8|bf16','自动'),
 ('text-quant','文本编码器量化','int8|int4|w4a8|w4a16|nvfp4|nvfp4a8|bf16','自动'),
 ('decoder','解码 VAE','@video','沿用视频 VAE'),('vae-video-dec','解码精度','int8|fp16|int8:bf16|int4','引擎默认'),
 ('vae-video-enc','编码精度','int8|fp16','引擎默认'),('attn','注意力精度','fp4|fp8|int8','引擎默认'),
 ('attn-dense','稠密注意力','f16|fp4|fp8|int8','引擎默认'),('attn-sparse','稀疏注意力','fp4|fp8|int8','引擎默认'),
 ('preview-image','H3 图片实时预览','on|off','开启'),('preview','视频实时预览','off|linear|on|vae','自动'),('preview-scale','预览缩放','0.5:4:0.1','1')],
 '路径与输出':[
 ('sr-relay','RelayVSR ×2','weight','未找到匹配模型'),('sr-relay-vae','RelayVSR VAE','weight','未找到匹配模型'),
 ('sr-seed3','SeedVR2 3B INT8','weight','未找到匹配模型'),('sr-seed7','SeedVR2 7B INT8','weight','未找到匹配模型'),
 ('sr-seed-vae','SeedVR2 VAE','weight','未找到匹配模型'),
 ('models','模型根目录','folder','models/'),('cache','缓存目录','folder','引擎默认'),
 ('spill-dir','临时文件目录','folder','引擎默认'),('offline','离线模式','on|off','引擎默认'),
 ('name','文件命名','name','{project}-{label}-{seq}'),
 ('video-codec','视频编码器','auto|libx264|h264_nvenc','引擎默认'),
 ('video-preset','编码预设','p1|p2|p3|p4|p5|p6|p7|ultrafast|superfast|veryfast|faster|fast|medium|slow|slower|veryslow|placebo','引擎默认'),
 ('crf','视频 CRF','0:51:1','16'),('pix-fmt','像素格式','yuv420p|yuv444p','yuv420p'),
 ('metadata','文件元数据','sidecar|embed|none','独立 JSON')],
 '服务与诊断':[('resident','生成后','render|serve','保留模型'),('port','本机服务端口','1024:65535:1','8765')],
 '采样与引导':[
 ('negative','负面提示词','memo','CFG 大于 1 时生效'),('shift','自定义 Shift','shift','视频 / 音频，如 6/3'),
 ('knots','采样节点','csv','逗号分隔，步数 + 1 个值'),('guidance','引导策略','guidance','off / linear / apg / tcfg'),
 ('slg','跳层引导','slg','off 或层号与系数'),('spectral','Spectral 调度','spectral','on[:delta[:min_scale]] 或 fixed:0.65@0,1.0@2'),
 ('dial','方向向量','@dial','未使用'),('dialPower','向量强度','-10:10:0.05','1')],
 '参考与关键帧':[
 ('first','全能参考首帧','image','未指定'),('last','全能参考尾帧','image','未指定'),
 ('pins','锁定参考帧','pins','如 none,0,42'),('keyframe-until','约束结束比例','0:1:0.01','引擎默认'),
 ('ref-tokens','参考编码','full|codec|pcrg','full'),('ref-mask','参考遮罩','image','无'),
 ('ref-vlm-drop','跳过视觉编码','on|off','引擎默认'),('refmod','引用 RefMod','@refmod','无'),
 ('retention','参考强度','0:1:0.01','1'),('copies','参考份数','1:10:1','1')],
 '音轨与续写':[
 ('audioFile','指定音轨','sound','沿用主面板'),('audioStart','锁定起点 (秒)','0:86400:0.01','0'),
 ('audioEnd','锁定终点 (秒)','0:86400:0.01','留空使用整轨'),('at','续写起始帧','-100000:100000:1','0'),
 ('soft','软约束','on|off','off'),('anchor2','第二段视频','video','无'),('at2','第二段起点','-100000:100000:1','0')],
 '长视频':[
 ('longFrames','总帧数','5:100000:1','沿用右栏'),('window-frames','分窗帧数','5:10000:1','如 141'),
 ('window-overlap','相邻重叠帧','0:9999:1','自动'),('window-rope','位置编码','local|global','引擎默认'),
 ('window-blend','分窗融合','auto|average|pin|warmup','auto')],
 '重绘与修复':[
 ('canvas','原始画面','visual','图片或视频'),('mask','黑白遮罩','visual','白色区域重绘，黑色保留'),
 ('invert','反转遮罩','on|off','off'),('grow','扩张 (px)','0:2048:1','0'),('feather','羽化 (px)','0:2048:1','0'),
 ('denoise','重绘强度','0:1:0.01','1'),('diff-diffusion','差分扩散','auto|on|off','auto'),('facefix','FaceFix','on|off','off')],
 '结构与放大':[
 ('controlnet','ControlNet','@control','未使用'),('control','引导画面','visual','姿态 / 深度 / 边缘'),
 ('power','引导强度','0:10:0.05','1'),('start','开始比例','0:1:0.01','0'),('end','结束比例','0:1:0.01','1'),
 ('latent','潜空间放大','@latent','未使用'),('taoSteps','精修步数','1|2','2'),('taoDenoise','精修强度','0.01:1:0.01','0.5'),('split','两段步数','split','6+2'),('target','目标分辨率','size','1920x1088')],
 '创作工具':[
 ('tool','任务类型','still|image|ideogram|relay|seed|remake|refmod|wav','常规视频'),
 ('checkpoint','专用底模','@extra','H3 Image / Ideogram / Viggle'),
 ('picture','图片超分源','image','选择图片'),('imageScale','SeedVR2 倍率','1:8:0.1','2'),
 ('from','导入参数来源','visual','有 Tela 元数据的图片或视频')]
}
GROUPS['图片参数']=[
 ('pictureVae','VAE','@pictureVae','自动'),('pictureText','文本编码','@pictureText','自动'),
 ('pictureLora','LoRA','@pictureLora','无'),('pictureStrength','强度','-2:2:0.05','1'),
 ('snapback','保留背景','on|off','on'),('pictureQuant','精度','int8|bf16','自动')]
GLOBAL=list(GROUPS)[:4]
FIELDS={k:(g,t,a) for g,rows in GROUPS.items() for k,t,a,h in rows}
TYPES={'visual':('image','video'),'sound':('audio','video'),'video':('video',),'image':('image',)}
SPECTRAL_SAMPLERS=('lcm','euler','piflow','res_multistep','dpmpp_2m')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def validate_spectral(raw,steps=None):
    spec=raw.strip()
    head,sep,rest=spec.partition(':')
    mode=head.lower()
    if mode=='off':
        need(not sep,'Spectral 调度格式无效')
        return 'off'
    if mode in ('on','speed') and '@' not in rest:
        if sep:
            parts=rest.split(':')
            need(1<=len(parts)<=2 and all(re.fullmatch(r'\d+(?:\.\d+)?',p.strip()) for p in parts),'Spectral 参数格式无效')
            delta=float(parts[0])
            need(0<delta<1,'Spectral delta 需在 0 和 1 之间')
            if len(parts)==2:
                scale=float(parts[1])
                need(scale==0 or 0<scale<=1,'Spectral min_scale 需为 0 或 (0, 1]')
        return spec
    if mode in ('fixed','on','speed'):
        need(sep and rest.strip(),'Spectral 调度格式无效')
        items=[]
        for piece in rest.split(','):
            part=piece.strip()
            need('@' in part,'Spectral 调度需包含 @步数')
            size_text,step_text=part.split('@',1)
            size_text,step_text=size_text.strip(),step_text.strip()
            need(re.fullmatch(r'\d+',step_text),'Spectral 调度步数无效')
            step=int(step_text)
            match=re.fullmatch(r'(\d+)[xX](\d+)',size_text)
            if match:
                h,w=int(match[1]),int(match[2])
                need(0<h<=512 and 0<w<=512 and h%2==0 and w%2==0,'Spectral 潜空间尺寸需为不超过 512 的正偶数')
                items.append((step,'hw',h,w))
            else:
                need(re.fullmatch(r'\d+(?:\.\d+)?',size_text),'Spectral 调度比例无效')
                scale=float(size_text)
                need(0<scale<=1,'Spectral 调度比例需在 (0, 1] 内')
                items.append((step,'scale',scale,0))
        items.sort(key=lambda it:it[0])
        need(items and items[0][0]==0,'Spectral 调度必须从步数 0 开始')
        for prev,cur in zip(items,items[1:]):
            need(cur[0]!=prev[0],'Spectral 调度存在重复步数')
            if prev[1]==cur[1]:
                need(cur[2]>=prev[2] and cur[3]>=prev[3],'Spectral 调度尺寸不能递减')
        if steps is not None:
            need(all(it[0]<steps for it in items),'Spectral 调度步数需小于总步数')
        return spec
    raise ValueError('Spectral 调度格式无效')
def media(s,f,kind):
    for k in TYPES[kind]:
        if isinstance(f,str) and Path(f).suffix in s.kinds[k]:return s.media(f,k)
    raise ValueError('参考文件类型不匹配')
def prompt_mode(draft):
    if draft['pro'].get('tool') in compat.IMAGE_TOOLS:
        return 'image:'+('mask' if 'canvas' in draft['pro'] else 'ref' if draft['mode']=='ref' else 'text')
    return 'video:'+draft['mode']

def validate_prompt_slots(slots):
    allowed={'image:text','image:ref','image:mask','video:ref','video:text','video:frames','video:dub','video:extend'}
    need(type(slots)==dict and set(slots)<=allowed,'提示词分栏无效')
    for slot in slots.values():
        need(type(slot)==dict and set(slot)=={'prompt','negative'} and type(slot['prompt'])==str
             and len(slot['prompt'])<=32000,'提示词格式无效')
        validate(dict(negative=slot['negative']))

def switch_prompt(draft,patch):
    before,after=prompt_mode(draft),prompt_mode({**draft,**patch})
    if before==after:return patch
    slots=dict(draft.get('promptSlots',{}))
    slots[before]=dict(prompt=draft['prompt'],negative=draft['pro'].get('negative',''))
    saved=slots.pop(after,{})
    spec=dict(patch.get('pro',draft['pro']))
    if 'negative' not in patch.get('pro',{}) or spec.get('negative')==draft['pro'].get('negative'):
        spec.pop('negative',None)
        if saved.get('negative'):spec['negative']=saved['negative']
    return dict(patch,promptSlots=slots,pro=spec,prompt=patch.get('prompt',saved.get('prompt','')))

def validate(o,glob=False):
    need(type(o)==dict and len(json.dumps(o,ensure_ascii=False))<95000,'设置过长')
    for k,v in o.items():
        if not glob and k=='pictureLoras':
            need(type(v)==list and len(v)<=63,'图片 LoRA 列表无效')
            for r in v:
                need(type(r)==dict and set(r)=={'id','strength'} and isinstance(r['id'],str) and r['id'] and isinstance(r['strength'],str) and r['strength'],'图片 LoRA 格式无效')
                validate(dict(pictureLora=r['id'],pictureStrength=r['strength']))
            continue
        if not glob and k in ('extraLoras','refs','shots'):
            need(type(v)==list and len(v)<=64 and all(type(r)==dict for r in v),'列表格式错误')
            if k=='extraLoras':
                for row in v:
                    need(isinstance(row.get('id'),str) and row['id'] and row.get('load') in ('branch','fold','ref'),'LoRA 格式无效')
                    strength=row.get('strength')
                    need(type(strength) in (int,float) and -2<=strength<=2,'LoRA 强度无效')
                need(len({row['id'] for row in v})==len(v),'请勿重复选择 LoRA')
            continue
        need(k in FIELDS and (FIELDS[k][0] in GLOBAL)==glob,'未知设置 '+k)
        _,title,a=FIELDS[k]
        need(type(v)==str and '\0' not in v and len(v)<=(6000 if a=='memo' else 512),title+' 格式无效')
        if not v:continue
        if '|' in a:need(v in a.split('|'),title+' 无效')
        elif ':' in a:
            lo,hi,step=a.split(':')
            need(re.fullmatch(r'-?\d+(\.\d+)?',v) and float(lo)<=float(v)<=float(hi) and (step!='1' or v.lstrip('-').isdigit()),title+' 超出范围')
        elif a=='weight':need(Path(v).suffix.lower()=='.safetensors' and not any(ord(c)<32 for c in v),title+' 格式无效')
        elif a=='folder':need(Path(v).is_absolute() and re.fullmatch('[A-Za-z]:',Path(v).drive) and Path(v).is_dir(),'请选择本机现有目录')
        elif a in TYPES or a.startswith('@'):need(not v.startswith('-') and not v.startswith('@'),title+' 无效')
        elif a=='spectral':validate_spectral(v)
        elif a!='memo':
            rex=dict(budget=r'auto|[1-9]\d*(?:\.\d+)?(?:gb|mb)',chunk=r'auto|off|[1-9]\d*',shift=r'\d+(?:\.\d+)?/\d+(?:\.\d+)?',
              csv=r'[\d.]+(?:,[\d.]+)+',pins=r'(?:none|\d+)(?:,(?:none|\d+))*',guidance=r'[a-z][a-z0-9_.=,:+-]*',slg=r'[a-z0-9][a-z0-9_.,:=+-]*',
              split=r'[1-9]\d*\+[1-9]\d*',size=r'[1-9]\d*x[1-9]\d*',name=r'[^\\/:*?"<>|\x00-\x1f]{1,100}')
            need(re.fullmatch(rex[a],v),title+' 格式无效')
    return {k:v for k,v in o.items() if v}
def video_encoding(s,args,e):
    codec=e.get('video-codec')
    if codec in ('auto','libx264','h264_nvenc') and compat.supports(s,'video-codec'):
        args.extend(['--video-codec',codec])
        preset=e.get('video-preset')
        if preset and compat.supports(s,'video-preset') and codec!='auto' and (bool(re.fullmatch('p[1-7]',preset))==(codec=='h264_nvenc')):
            args.extend(['--video-preset',preset])

def taomate(name):
    return name.lower()=='upsampler.safetensors' or 'taomate' in name.lower()

def inventory(s):
    found={k:{} for k in ('control','dial','latent','extra','refmod','pictureVae','pictureText','pictureLora')}
    for k,folder,pattern in [('control','model_patches','h3.*control'),('dial','dials','.'),('dial','loras/dials','.'),
        ('latent','latent_upscale_models','latent.*upscal'),('latent','diffusion_models','latent.*upscal'),('latent','upscale_models','latent.*upscal'),
        ('pictureVae','vae','flux.?2'),('pictureText','text_encoders','qwen.*3.*vl.*8b'),
        ('pictureLora','loras','.'),
        ('extra','diffusion_models','viggle|ideogram|h3[-_ ]?image'),('refmod','refmods','.')]:
        root=s.MODELS/folder
        for f in root.rglob('*.safetensors'):
            if f.is_file() and f.resolve().is_relative_to(root.resolve()) and (re.search(pattern,f.name,re.I) or (k=='latent' and taomate(f.name) and compat.supports(s,'taoSteps'))):
                if k.startswith('picture'):
                    found[k][f.relative_to(root).as_posix()]=str(f)
                else:found[k][f.name]=str(f)
    if s.desk:
        for job in s.desk.history(True):
            if job.get('status')=='done' and extension(job['params'])=='.safetensors':
                found['refmod'][job['id']+'.safetensors']=str(s.job_dir(job)/label_file(job))
    return found
def settings(s):
    return dict(imageNegativeSupported=compat.supports(s,'prompt-neg'),ideogramMask=compat.version_at_least(s,(0,5,24)),groups=compat.settings_groups(s,GROUPS),globalGroups=GLOBAL,weights=inventory(s),root=str(s.MODELS),
                previewSupported=compat.supports(s,'preview'),imagePreviewSupported=compat.supports(s,'preview'),sparkSupported=compat.supports(s,'spark'),
                spectralSupported=compat.supports(s,'spectral'),spectralSpeed=compat.supports(s,'spectral-speed'),serveLoraSupported=compat.supports(s,'serve-lora'),
                residentSupported=compat.supports(s,'resident'),detected=bool(getattr(s,'CAPS',None)))
def extension(p):
    return {'still':'.png','image':'.png','ideogram':'.png','seed':'.png','relay':'.png','refmod':'.safetensors','wav':'.wav'}.get(p.get('pro',{}).get('tool'),'.mp4')
def target(p,key):
    return key+extension(p)
def label_file(j):
    return j.get('outputName') or target(j.get('params',{}),j['id'])
def clean_name(name):
    return re.sub(r'\s*[\u00b7\u2022\u2219\u22c5\u2027\u30fb]\s*',' ',name).strip()
DEFAULT_NAME_TEMPLATE='{project}-{label}-{seq}'
RESERVED_WIN={'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))}
def valid_output_filename(filename,ext):
    return (isinstance(filename,str) and 0<len(filename)<=180 and filename.lower().endswith(ext)
            and Path(filename).name==filename and filename not in ('.','..')
            and ':' not in filename and not re.search(r'[\\/\x00-\x1f]',filename))
def _clean_part(text,fallback,limit=48):
    s=re.sub(r'[\\/:*?"<>|\x00-\x1f]+','_',clean_name(str(text or ''))).strip(' .-')
    if not s or s in ('.','..'):s=fallback
    if s.upper().split('.')[0] in RESERVED_WIN:s='_'+s
    return s[:limit].rstrip(' .-') or fallback
def output_name(p,key,project,destination=None,reserved=()):
    ext=extension(p)
    template=(p.get('engine',{}).get('name') or '').strip() or DEFAULT_NAME_TEMPLATE
    fields=dict(
        project=_clean_part(project,'项目',40),
        label=_clean_part(p.get('label'),'镜头',48),
        seed=str(p.get('seed','')),
        date=key[3:18] if len(key)>=18 else key,
        id=key,
    )
    existing={str(n).lower() for n in reserved if n}
    if destination:
        try:
            if Path(destination).is_dir():
                existing.update(f.name.lower() for f in Path(destination).iterdir())
        except OSError:pass
    def render_stem(tpl):
        for k,v in fields.items():tpl=tpl.replace('{'+k+'}',v)
        stem=re.sub(r'[\\/:*?"<>|\x00-\x1f]+','_',clean_name(tpl)).strip(' .')[:120].rstrip(' .')
        if not stem or stem in ('.','..'):stem=key
        if stem.upper().split('.')[0] in RESERVED_WIN:stem='_'+stem
        return stem
    if '{seq}' in template:
        marker='__SEQ__'
        stem_tpl=render_stem(template.replace('{seq}',marker))
        if marker not in stem_tpl:stem_tpl=stem_tpl[:105]+'-'+marker
        pat=re.compile('^'+re.escape(stem_tpl).replace(re.escape(marker),r'(\d+)')+re.escape(ext)+'$',re.I)
        highest=0
        for name in existing:
            m=pat.match(name)
            if m:highest=max(highest,int(m.group(1)))
        seq=highest+1
        while True:
            cand=stem_tpl.replace(marker,f'{seq:03d}')+ext
            if cand.lower() not in existing:return cand
            seq+=1
    stem=render_stem(template)
    cand=stem+ext
    if cand.lower() not in existing:return cand
    seq=2
    while True:
        cand=f'{stem}-{seq:03d}{ext}'
        if cand.lower() not in existing:return cand
        seq+=1


def negative_prompt(s,p):
    x=p.get('pro',{})
    text=x.get('negative','')
    if x.get('tool') in compat.IMAGE_TOOLS:
        if x['tool']=='ideogram' or not text.strip() or float(p['cfg'])<=1 or not compat.supports(s,'prompt-neg'):
            return ''
    return text

def decorate(s,p,key,files,args,dst):
    x=validate(p.get('pro',{}))
    e={k:v for k,v in validate(p.get('engine',{}),True).items() if compat.supports(s,k)}
    if e.get('step-cache')=='liteca':
        if not compat.supports(s,'liteca'):e['step-cache']='off'
        e.pop('step-cache-thresh',None)
    tool=x.get('tool','');mode=p['mode']
    def put(flag,v):
        flag='--'+flag
        if flag in args:args[args.index(flag)+1]=str(v)
        else:args.extend([flag,str(v)])
    def model(k,kind):
        f=files.get(k)
        need(f and f['kind']==kind and f['installed'],'找不到模型 '+str(k))
        return f['path']
    weights=inventory(s) if any(k in x for k in ('checkpoint','latent','controlnet','refmod','dial')) else {}
    def weight(k):
        w=weights.get(FIELDS[k][2][1:],{}).get(x.get(k))
        need(w,'请先安装并选择'+FIELDS[k][1])
        return w
    def m(k):return media(s,x[k],FIELDS[k][2])
    def finish():
        need(sum(len(a)+3 for a in args)<32000,'命令过长，请减少参考文件或缩短路径')
        return args+['-o',str(dst)]
    if tool=='refmod':
        need(p['refs'],'请先添加参考素材')
        args=[str(s.EXE),'refmod','--models',str(s.MODELS),'--name',p.get('label') or key,'--device',e.get('device','0')]
        for r in p['refs']:args+=['--ref',s.media(r['file'],r['type'])]
        if x.get('mask'):put('mask',m('mask'))
        return finish()
    if tool in ('relay','seed'):
        need(x.get('picture'),'请指定图片超分源')
        modelpath,decoder=s.upscale_files('relayvsr' if tool=='relay' else 'seedvr2-7b',e)
        need(upscale.usable(modelpath) and upscale.usable(decoder),'缺少超分模型或 VAE')
        scale='2' if tool=='relay' else x.get('imageScale','2')
        args=[str(s.EXE),'render','-i',m('picture'),'--upscaler',modelpath.relative_to(s.MODELS).as_posix()+':x'+scale+':vae='+decoder.relative_to(s.MODELS).as_posix(),'--offline','--vram-budget',e.get('vram',p['vram'])]
        return finish()
    if tool in ('image','ideogram','remake'):
        w=weight('checkpoint')
        need(re.search(dict(image='h3[-_ ]?image',ideogram='ideogram',remake='viggle')[tool],Path(w).name,re.I),'专用底模与任务不匹配')
        if tool=='ideogram':
            args=[str(s.EXE),'render','--checkpoint',w,'--size',p['size'],'--seed',str(p['seed']),'--steps',str(p['steps']),'--sampler',p['sampler'],'--cfg',str(p['cfg'])]
            if x.get('pictureVae'):put('vae',weight('pictureVae'))
            if x.get('pictureText'):put('text-encoder',weight('pictureText'))
            if x.get('pictureQuant'):put('quant','dit='+x['pictureQuant'])
            if x.get('snapback'):put('snapback',x['snapback'])
            if mode=='ref':
                for r in p['refs']:args+=['--ref',media(s,r['file'],'image')]
            if p.get('vram','auto')!='auto':
                args+=['--vram-budget',s.option(p['vram'],['6gb','8gb','10gb','12gb','13gb','14gb','16gb'],'显存')]
        else:
            put('checkpoint',w)
            need(not p.get('lora'),'请关闭视频 LoRA，再使用专用底模')
        if tool in ('ideogram','image') and (x.get('pictureLora') or x.get('pictureLoras')):
            rows=([dict(id=x['pictureLora'],strength=x.get('pictureStrength') or '1')] if x.get('pictureLora') else [])+x.get('pictureLoras',[])
            need(len({r['id'] for r in rows})==len(rows),'请勿重复选择 LoRA')
            if '--lora' in args and args[args.index('--lora')+1]=='none':
                i=args.index('--lora');del args[i:i+2]
            for row in rows:
                path=weights['pictureLora'].get(row['id'])
                need(path,'找不到图片 LoRA '+row['id'])
                args.extend(['--lora',path+':'+row['strength']+':fold'])
        if tool=='remake':
            need(sum(r['type']=='video' for r in p['refs'])==1 and (x.get('refmod') or any(r['type']=='image' for r in p['refs'])),'Remake 需要一段视频和人物图片')
            put('remake','on')
    if tool=='wav':need(mode=='dub','音频导出请先选择视频配音模式')
    if tool in ('still','image','ideogram'):
        need(mode in ('ref','text') and all(r['type']=='image' for r in p['refs']),'图片任务仅支持图片参考')
        put('frames','1')
        if tool!='ideogram':put('audio','none')
        need(not any(x.get(k) for k in ('pins','first','last','longFrames','shots','audioFile')),'单帧模式不能指定时间轴')
    need(not x.get('from'),'请先读取来源参数或清空来源')
    if x.get('shift') and '--knots' in args and not x.get('knots'):
        i=args.index('--knots');del args[i:i+2]
    if e.get('vram'):put('vram-budget',e['vram'])
    if compat.supports(s,'preview') and tool in ('still','image'):
        put('preview','linear' if e.get('preview-image','on')=='on' else 'off')
    elif compat.supports(s,'preview') and tool not in ('wav','ideogram'):
        serve_eligible=e.get('resident')=='serve' and compat.supports(s,'resident') and mode in ('ref','text') and compat.resident_pro(s,x)
        preview=e.get('preview','off' if serve_eligible else 'linear')
        put('preview',preview)
        if preview!='off' and 'preview-scale' in e and compat.supports(s,'preview-scale'):put('preview-scale',e['preview-scale'])
    for k in ('ram-budget','gpu-limit','device','cuda-graph','swiglu-quant','spark-reblock-reuse','step-cache','step-cache-thresh','ref-cache','qkv-chunk','preload-codecs','refiner-residency','spill-dir','crf','pix-fmt'):
        if k in e:put(k,e[k])
    if extension(p)=='.mp4':
        video_encoding(s,args,e)
    if e.get('offline')=='on':args.append('--offline')
    if e.get('decoder') and tool!='ideogram':put('video-vae-decode',model(e['decoder'],'video'))
    if tool!='ideogram' and e.get('vae-video-dec')=='fp16' and compat.options(s,'vae-video-dec',['fp16']):
        decoder=files.get(e.get('decoder',p['video']),{})
        need(decoder.get('id')=='v16' or decoder.get('quant')=='fp16','FP16 解码需要选择 FP16 视频 VAE')
    if tool!='ideogram':
        te=files[p['text']]
        text_default=te.get('quant') or {'awq':'nvfp4','te4':'w4a8','te8':'int8'}.get(p['text'],'')
        if text_default not in FIELDS['text-quant'][2].split('|'):text_default=''
        text=e.get('text-quant')
        compat.quant_arg(s,args,'text',text if text and compat.options(s,'text-quant',[text]) else text_default)
        if e.get('dit-quant'):compat.quant_arg(s,args,'dit',e['dit-quant'])
    for k in ('vae-video-enc','vae-video-dec','attn','attn-dense','attn-sparse'):
        if k in e:compat.quant_arg(s,args,k,e[k])
    if negative_prompt(s,p):
        need(float(p['cfg'])>1,'负面提示词需要 CFG 大于 1')
        put('prompt-neg','@'+str(s.JOBS/(key+'.neg.txt')))
    if x.get('knots'):
        vals=list(map(float,x['knots'].split(',')))
        need(len(vals)==int(p['steps'])+1 and all(1>=a>b>=0 for a,b in zip(vals,vals[1:])),'节点需递减且数量为步数 + 1')
    for k in ('shift','knots','guidance','slg','pins','keyframe-until','ref-tokens','ref-vlm-drop','window-frames','window-overlap','window-rope','window-blend','denoise','diff-diffusion'):
        if k in x:put(k,x[k])
    spectral=x.get('spectral') or ('on' if p.get('spectral') else '')
    # Keep the saved schedule when switching back to a compatible mode.
    if mode in ('dub','extend') or tool in ('remake','wav'):spectral=''
    if spectral and spectral.lower()!='off' and compat.supports(s,'spectral'):
        validate_spectral(spectral,int(p['steps']))
        need(p['sampler'] in SPECTRAL_SAMPLERS,'Spectral 仅支持 lcm、euler、piflow、res_multistep、dpmpp_2m 采样器')
        need(tool!='ideogram','Spectral 不支持当前创作工具')
        need(not x.get('window-frames'),'Spectral 不能与分窗同时开启')
        need(not (x.get('guidance') and x['guidance'] not in ('off','linear')),'Spectral 不能与自定义引导策略同时开启')
        need(not (x.get('slg') and x['slg']!='off'),'Spectral 不能与跳层引导同时开启')
        need(x.get('diff-diffusion')!='on','Spectral 不能与差分扩散同时开启')
        need(not any(x.get(k) for k in ('canvas','mask')) and x.get('facefix')!='on','Spectral 不能与重绘或面部修复同时开启')
        need(not x.get('controlnet'),'Spectral 不能与 ControlNet 同时开启')
        need(not x.get('latent'),'Spectral 不能与潜空间放大同时开启')
        need(not (x.get('keyframe-until') and float(x['keyframe-until'])>0),'Spectral 不能与约束结束比例同时开启')
        need(not (x.get('denoise') and float(x['denoise'])<1),'Spectral 需要完整去噪')
        mode_name,sep,tail=spectral.lower().partition(':')
        if compat.supports(s,'spectral-speed'):
            if mode_name=='fixed':spectral='on:'+tail
        elif mode_name=='speed' or '@' in tail:
            spectral=('fixed' if '@' in tail else 'on')+sep+tail
        put('spectral',spectral)
    if x.get('dial'):put('dial',weight('dial')+':'+x.get('dialPower','1'))
    if x.get('latent'):
        if taomate(x['latent']):
            need(compat.supports(s,'taoSteps'),'TaoMate-RefVSR requires Tela 0.5.24+')
            spec=':denoise='+x.get('taoDenoise','0.5')+':steps='+x.get('taoSteps','2')
            spec+=(':size='+x['target']) if x.get('target') else ':x2'
        else:
            spec=':'+x.get('split','6+2')+':size='+x.get('target','1920x1088')
        put('latent-upscaler',weight('latent')+spec)
    if x.get('longFrames'):
        need(x.get('window-frames') and mode!='dub','长视频需要设置分窗帧数')
        put('frames',x['longFrames'])
    if x.get('window-overlap'):need(int(x['window-overlap'])<int(x.get('window-frames',0)),'重叠帧数需小于分窗帧数')
    if x.get('window-frames') or x.get('controlnet'):
        need(e.get('step-cache','off')==e.get('ref-cache','off')=='off','分窗或结构控制需要关闭采样缓存和参考缓存')
    if x.get('extraLoras'):
        need(all(r['id']!=p.get('lora') for r in x['extraLoras']),'请勿重复选择 LoRA')
        if '--lora' in args and args[args.index('--lora')+1]=='none':
            i=args.index('--lora');del args[i:i+2]
        for r in x['extraLoras']:
            path=model(r['id'],'lora')
            need(r['id']!='flowfl' or mode=='text','AnyFlow T2VA 仅用于文生视频')
            need(not files[r['id']].get('mode') or files[r['id']]['mode']==compat.h3_family(mode,tool,files.get(p.get('dit'),{})),'LoRA 与底模不匹配')
            if r['load']=='fold':
                dit={'name':Path(w).name} if tool=='ideogram' else files[p['dit']]
                need(dit.get('quant')=='int8' or 'int8' in dit['name'].lower(),'Fold 仅对 INT8 主模型开放')
            args+=['--lora',path+':'+s.number(r['strength'],-2,2,'LoRA 强度')+':'+s.option(r['load'],['fold','branch','ref'],'加载方式')]
    if mode=='ref':
        if x.get('refmod'):put('refmod',weight('refmod')+':'+x.get('retention','1')+':'+x.get('copies','1'))
        if x.get('first') or x.get('last') or x.get('pins'):
            need(int(args[args.index('--frames')+1])>=5,'首尾帧至少需要 5 帧')
        for k,flag in [('first','first-frame'),('last','last-frame'),('ref-mask','ref-mask')]:
            if x.get(k):put(flag,m(k))
        refs={r['file']:r for r in x.get('refs',[])}
        for i,raw in zip([i+1 for i,a in enumerate(args) if a=='--ref'],p['refs']):
            r=refs.get(raw['file'],{})
            size=r.get('size','');window=r.get('window','')
            need(re.fullmatch(r'|match|max|\d+x\d+|\d+(?:\.\d+)?mp',size) and re.fullmatch(r'|\d+(?:[-,]\d+)?',window),'参考尺寸或分窗无效')
            need(not size or raw['type']=='image' or (raw['type']=='video' and size not in ('match','max')),'参考尺寸不适用')
            args[i]+= (':'+size if size else '')+(':w'+window if window else '')+(':prompt' if r.get('prompt') else '')
    else:need(not any(x.get(k) for k in ('refmod','pins','ref-mask')),'请切换到全能参考或清除额外的关键帧设置')
    if x.get('audioFile') or 'audioEnd' in x or 'audioStart' in x:
        need(mode!='dub' and ('audioFile' in x or p.get('forceAudio')),'请指定音轨或选中沿用原声')
        track=m('audioFile') if x.get('audioFile') else 'forced'
        if 'audioEnd' in x or 'audioStart' in x:
            need(float(x.get('audioEnd',0))>float(x.get('audioStart',0)),'锁定终点必须晚于起点')
            track+=':'+x.get('audioStart','0')+'s-'+x['audioEnd']+'s'
        put('audio',track)
    if mode=='extend':
        args[args.index('--extend')+1]+=':at='+x.get('at','0') if x.get('at') else ''
        if x.get('soft')=='on':args[args.index('--extend')+1]+=':soft'
        if x.get('anchor2'):args+=['--extend',m('anchor2')+':at='+x.get('at2','0')]
    if tool=='ideogram' and any(x.get(k) for k in ('canvas','mask','denoise','diff-diffusion')):
        need(compat.version_at_least(s,(0,5,24)),'Ideogram inpainting requires Tela 0.5.24+')
        for k in ('canvas','mask'):
            if x.get(k):media(s,x[k],'image')
    if x.get('canvas'):put('canvas',m('canvas'))
    if x.get('mask') or x.get('denoise'):need(x.get('canvas'),'请指定重绘原始画面')
    if x.get('mask'):
        mask=m('mask')
        need(Path(mask).suffix in ('.png','.mp4'),'遮罩需要 PNG 或 MP4')
        put('mask',mask+(':invert' if x.get('invert')=='on' else '')+''.join(':'+k+'='+x[k] for k in ('grow','feather') if x.get(k)))
    if x.get('facefix')=='on':
        need(x.get('mask') and not any(x.get(k) for k in ('first','last','pins')) and mode!='frames' and tool!='remake','面部修复需要画布与遮罩，不能同时锁定关键帧')
        args.append('--facefix')
    if x.get('controlnet') or x.get('control'):
        need(x.get('control') and not x.get('window-frames') and not x.get('canvas') and float(x.get('start',0))<float(x.get('end',1)),'请检查引导画面、起止比例及分窗冲突')
        put('controlnet',weight('controlnet')+':'+x.get('power','1')+':'+x.get('start','0')+':'+x.get('end','1'))
        put('control',m('control'))
    if x.get('shots'):
        for shot in x['shots']:
            need(set(shot)<=set(('prompt','frames','seed','cfg','prompt_neg')) and isinstance(shot.get('prompt'),str) and shot['prompt'].strip() and not shot['prompt'].startswith('@'),'请检查镜头描述')
            s.number(shot['frames'],5,100000,'镜头帧数',True)
            if 'seed' in shot:s.number(shot['seed'],-1,4294967295,'镜头种子',True)
            if 'cfg' in shot:s.number(shot['cfg'],0,20,'镜头 CFG')
        put('shots','@'+str(s.JOBS/(key+'.shots.json')))
    if compat.supports(s,'metadata'):put('metadata',e.get('metadata','sidecar'))
    put('prompt','@'+str(s.JOBS/(key+'.txt')))
    return finish()
def supporting(s,p,key):
    x=p.get('pro',{})
    negative=negative_prompt(s,p)
    if negative:(s.JOBS/(key+'.neg.txt')).write_text(negative,encoding='utf8')
    if x.get('shots'):(s.JOBS/(key+'.shots.json')).write_text(json.dumps(x['shots'],ensure_ascii=False),encoding='utf8')


def root(s,options):
    import catalog
    s.MODELS=catalog.MODELS=Path(options.get('models') or ORIGINAL)
def initialize(s,desk):
    global ORIGINAL
    ORIGINAL=getattr(catalog_module(),'DEFAULT_MODELS',s.MODELS)
    catalog_module().DEFAULT_MODELS=ORIGINAL
    root(s,desk.db.get('engine',{}))
def catalog_module():
    import catalog
    return catalog
def ops(desk,p,who):
    s=desk.s
    with s.lock:
        desk.ensure(p,who)
        a=p['act'];pr=desk.project;pid=desk.db['current']
        def checkrev():need(p.get('rev')==pr['rev'],'项目已变化，请刷新')
        if a=='page':
            from workspace import blank,gpu_blackwell
            checkrev()
            page=p.get('page')
            need(page in ('image','video'),'未知页面')
            d=pr['draft']
            current='image' if d.get('pro',{}).get('tool') in compat.IMAGE_TOOLS else 'video'
            if page==current:return desk.snapshot()
            # Only the active draft is sent to the engine. Keep upscale controls shared.
            other=pr.get('inactiveDraft',{})
            if other.get('page')==page:
                next_draft=copy.deepcopy(other['draft'])
            else:
                next_draft=blank(pr['name'],gpu_blackwell(s))['draft']
                if page=='image':
                    names=inventory(s)['extra']
                    name=next((n for n in names if 'ideogram' in n.lower() and 'int8' in n.lower()),None)
                    name=name or next((n for n in names if 'ideogram' in n.lower()),None)
                    image=next((n for n in names if re.search('h3[-_ ]?image',n,re.I)),None)
                    tool='ideogram' if name else 'image' if image else 'still'
                    spec={'tool':tool}
                    if name or image:spec['checkpoint']=name or image
                    next_draft.update(mode='text',pro=spec,lora='',steps=12,cfg=1,sampler='euler',
                                      size='1536x864',sound=False,schedule=False,spark=False)
            pr['inactiveDraft']=dict(page=current,draft={k:v for k,v in d.items() if not k.startswith('upscale')})
            d.update({k:v for k,v in next_draft.items() if not k.startswith('upscale')})
            pr['rev']+=1
            desk.changes.pop(pid,None)
            desk.record(who,'切换页面','图片' if page=='image' else '视频',rev=pr['rev'])
            return desk.snapshot()
        if a in ('undo','redo'):
            checkrev()
            undos,redos=desk.changes.setdefault(pid,([],[]))
            src,dest=(undos,redos) if a=='undo' else (redos,undos)
            need(src,'没有可以'+('撤销' if a=='undo' else '重做')+'的修改')
            before,after=src[-1]
            expected,change=(after,before) if a=='undo' else (before,after)
            need(all(pr['draft'].get(k)==v for k,v in expected.items()),'草稿已更新，无法覆盖其他修改')
            desk.replaying=True
            try:
                ans=desk.action('edit',dict(pid=pid,rev=pr['rev'],changes=copy.deepcopy(change)),who)
                dest.append(src.pop())
                return ans
            finally:desk.replaying=False
        if a=='inspect':
            name=p['file']
            need(any(m['file']==name for m in pr['media']) or any(j.get('pid','local')==pid and target(j.get('params',{}),j['id'])==name for j in desk.history(True)),'请选本项目素材')
            path=Path(media(s,name,'visual'))
            side=path.with_suffix('.json')
            if name.startswith('H3_') and side.is_file() and not side.is_symlink() and side.stat().st_size<2000000:
                obj=json.loads(side.read_text('utf8'))
            elif path.suffix=='.png':
                from PIL import Image
                with Image.open(path) as img:obj=json.loads(img.info.get('tela','{}'))
            else:
                out=subprocess.run(['ffprobe','-v','error','-protocol_whitelist','file','-show_entries','format_tags=comment','-of','json',str(path)],capture_output=True,timeout=10,creationflags=subprocess.CREATE_NO_WINDOW)
                obj=json.loads(json.loads(out.stdout).get('format',{}).get('tags',{}).get('comment','{}'))
            need(isinstance(obj,dict) and 'tela_version' in obj,'文件里没有 Tela 元数据，可改用配套 JSON')
            return obj
        if a in ('export','duplicate','archive'):need(desk.db['current']!='general','请先打开项目')
        if a=='packages':
            folder=s.output_dir()/'Tela Projects'
            return dict(names=[f.name for f in sorted(folder.glob('project_*.zip'),reverse=True)])
        if a in ('export','import'):
            checkrev()
            return dict(path=archive(desk,who,None if a=='export' else p['name']))
        if a=='engine':
            opts=validate(p['options'],True)
            need(p.get('base',{})==desk.db.get('engine',{}),'设置已变化，请重新打开')
            if compat.supports(s,'resident'):opts.setdefault('resident','serve')
            previous=desk.db.get('engine',{})
            changed_root=opts.get('models')!=previous.get('models')
            base=Path(opts.get('models') or ORIGINAL)
            if changed_root:need(base.parent!=base,'请选择模型文件夹')
            for key in upscale.WEIGHTS:
                if opts.get(key) and (changed_root or opts[key]!=previous.get(key)):
                    file=Path(opts[key])
                    if file.is_absolute():
                        need(file.is_relative_to(base),'请选择模型根目录内的 safetensors 文件')
                        file=file.relative_to(base)
                    opts[key]=file.as_posix()
                    need(upscale.usable(upscale.checked_path(base,opts[key])),FIELDS[key][1]+' 文件不存在或为空')
            if changed_root:
                need(not s.active and not desk.queue,'请在队列空闲时切换模型目录')
                root(s,opts)
            if not s.active and any(opts.get(k)!=previous.get(k) for k in set(opts)|set(previous) if k not in ('preview-image','preview')):
                import runtime
                runtime.stop()
            desk.db['engine']=opts
            desk.record(who,'引擎设置','已应用')
        elif a=='order':
            q=desk.queue
            j=next((j for j in q if j['id']==p['id'] and j['pid']==pid),None)
            need(j and p.get('delta') in (-1,1),'请选择当前项目等待中的任务')
            i=q.index(j);k=i+p['delta']
            need(0<=k<len(q),'已到队列边界')
            q[i],q[k]=q[k],q[i]
            for idx,j in enumerate(q):j['position']=idx;s.persist(j)
            desk.record(who,'队列顺序',str(k+1))
        elif a in ('batch','retry'):
            checkrev()
            if a=='retry':
                entry=next((j for j in desk.history() if j['id']==p['id'] and j.get('pid','local')==pid and j['status'] in ('error','interrupted','cancelled','done')),None)
                need(entry,'任务不可重试')
                original=entry['params'];variants=[{}]
            else:
                original=pr['draft'];variants=p['variants']
            need(isinstance(variants,list) and 1<=len(variants)<=min(50-len(desk.queue),32),'批次或队列超出限制')
            tasks=[]
            for variant in variants:
                need(isinstance(variant,dict) and set(variant)<={'steps','seed','strength','cfg','sampler','lora','dit','prompt','label','loraAdjustment'},'批量参数无效')
                v=copy.deepcopy(original);v.update(variant)
                adj=v.pop('loraAdjustment',None)
                if adj is not None:
                    need(isinstance(adj,dict) and type(adj.get('index')) is int and adj['index']>=0,'LoRA 编号无效')
                    idx=adj['index'];strength=adj.get('strength')
                    need(type(strength) in (int,float) and -2<=strength<=2,'LoRA 强度超出范围')
                    x=v.get('pro',{})
                    picture=x.get('tool') in ('ideogram','image')
                    if idx==0:
                        need(x.get('pictureLora') if picture else v.get('lora'),'请先选择 LoRA')
                        if picture:x['pictureStrength']=str(strength)
                        else:v['strength']=strength
                    else:
                        rows=x.get('pictureLoras' if picture else 'extraLoras',[])
                        need(idx<=len(rows),'LoRA 编号无效')
                        rows[idx-1]['strength']=str(strength) if picture else strength
                if v.get('mode') not in s.UPSCALERS:v['engine']=copy.deepcopy(desk.db.get('engine',{}))
                need(type(v.get('label',''))==str and not (v['mode'] in s.UPSCALERS and a=='batch'),'请检查镜头名和批量模式')
                tasks.append(v)
            files=s.scan()
            for v in tasks:
                if v.get('mode') not in s.UPSCALERS and not v.get('prompt','').strip() and v.get('pro',{}).get('shots'):v['prompt']=v['pro']['shots'][0]['prompt']
                s.build(v,'probe',files,s.output_dir())
            step=p.get('seedStep',0) if a=='batch' else 0
            for v in tasks:desk.submit({'pid':pid,'seedStep':step},who,prepared=v)
        elif a in ('duplicate','archive'):
            checkrev()
            if a=='archive':
                pr['archived']=not pr.get('archived')
                desk.record(who,'项目归档' if pr['archived'] else '取消归档',pr['name'])
            else:
                from project_files import duplicate
                uid=secrets.token_hex(6);cl=duplicate(desk)
                desk.db['projects'][uid]=cl;desk.db['current']=uid
                desk.record(who,'复制项目',cl['name'])
        elif a in ('folder','move','hide'):
            loc=pr.setdefault('locations',{});folders=pr.setdefault('folders',[])
            target=p.get('target','')
            if target:desk.validate_folder(target)
            if a=='folder':
                old=p.get('old')
                need(old and old in folders and not target.startswith(old+'/'),'请选择已有文件夹')
                need(target not in folders or old==target,'文件夹已存在')
                def rename(f):
                    if f==old or f.startswith(old+'/'):
                        if not target:return ''
                        f=target+f[len(old):];desk.validate_folder(f)
                    return f
                newfolders=list(dict.fromkeys(filter(None,map(rename,folders))))
                current={m['file']:loc.get(m['file'],m.get('folder','')) for m in pr['media']}
                if old!=target:
                    desk.move_assets({f:rename(v) for f,v in current.items() if v==old or v.startswith(old+'/')},old,target)
                pr['folders']=newfolders
            else:
                ids=p['files']
                need(ids and set(ids)<={m['file'] for m in pr['media']},'素材列表已变化')
                if a=='hide':
                    pr['hidden']=list(dict.fromkeys(ids+pr.get('hidden',[])))
                    if pr['draft']['view'] in ids:
                        pr['draft']['view']=''
                        pr['rev']+=1
                else:
                    desk.move_assets({f:target for f in ids},target=target)
                    if target and target not in folders:folders.append(target)
            desk.record(who,'整理素材',target or '未归档')
        elif a=='release':
            need(not s.active,'有任务运行中')
            import catalog,runtime
            runtime.release()
            catalog.header_info.cache_clear()
            desk.record(who,'释放显存')
            return dict(desk.snapshot(),memoryCleared=True)
        else:raise ValueError('未知操作')
        return desk.snapshot()
def progress(log,start):
    # The terminal reports time spent in the engine, excluding model loading.
    lines=re.findall(r'(?im)^[ \t]*(step|decode|loading|encode|export)[ \t]+([^\r\n]*)',log)
    if lines:
        stage,detail=lines[-1]
        if stage.lower()=='encode':return '编码提示词'
        if stage.lower()=='export':return '导出'
        if stage.lower()=='decode':return '解码'
        if stage.lower()=='step':
            match=re.match(r'(\d+)\s*/\s*(\d+)',detail)
            if match:
                progress_label=f'采样 {match[1]}/{match[2]}'
                eta=re.search(r'(\d+(?:\.\d+)?) s\s*/\s*~(\d+(?:\.\d+)?) s',detail)
                if eta:
                    remaining=round(float(eta[2])-float(eta[1]))
                    if remaining>0:return f'{progress_label}  约 {remaining} 秒'
                return progress_label
    found=re.findall(r'(?i)(?:step|sample|denoise)[^\n\r\d]{0,18}(\d+)\s*/\s*(\d+)',log)
    if not found:return ''
    n,total=map(int,found[-1])
    if not 0<n<=total:return ''
    return f'采样 {n}/{total}  约 {round((time.time()-start)*(total-n)/n)} 秒'


def archive(desk,who,import_name=None):
    """Portable zip with project manifest and media. Do not extract archive paths."""
    import zipfile
    from project_files import draft_outputs,restore_drafts
    from workspace import blank
    s=desk.s
    with s.lock:
        folder=s.output_dir()/'Tela Projects'
        folder.mkdir(exist_ok=True)
        need(folder.resolve()==folder,'项目目录无效')
        if import_name is None:
            project=copy.deepcopy(desk.project)
            linked={m['file'] for m in project['media']}
            extras=draft_outputs(project)-linked
            for f in extras:
                project['media'].append(dict(file=f,name=f,referenceOnly=True,type={'.mp4':'video','.png':'image','.wav':'audio'}[Path(f).suffix]))
                project.setdefault('hidden',[]).append(f)
            out=folder/('project_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+secrets.token_hex(3)+'.zip')
            with zipfile.ZipFile(out,'x') as z:
                z.writestr('project.json',json.dumps(project,ensure_ascii=False))
                for m in project['media']:z.write(s.media(m['file'],m['type']),'media/'+m['file'])
            desk.record(who,'导出项目',out.name)
            return str(out)
        need(re.fullmatch(r'project_[\w-]+\.zip',import_name),'项目文件名无效')
        f=folder/import_name
        need(f.resolve()==f and f.is_file(),'找不到项目')
        with zipfile.ZipFile(f) as z:
            need(z.getinfo('project.json').file_size<5_000_000 and sum(o.file_size for o in z.infolist())<shutil.disk_usage(s.IN).free-2**30,'空间不足或项目过大')
            obj=json.loads(z.read('project.json'))
            from workspace import gpu_blackwell
            pr=blank(str(obj['name'])[:58]+' 导入',gpu_blackwell(s))
            remap={}
            for m in obj['media']:
                fn=m['file'];ext=Path(fn).suffix
                need(m['type'] in s.kinds and ext in s.kinds[m['type']] and re.fullmatch(r'[\w_]+\.[a-z0-9]+',fn) and isinstance(m.get('name'),str),'不支持的素材')
                z.getinfo('media/'+fn)
                remap[fn]=secrets.token_hex(16)+ext
            for folder in obj.get('folders',[]):desk.validate_folder(folder)
            def convert(v):
                if type(v)==str:return remap.get(v,v)
                if type(v)==list:return [convert(i) for i in v]
                if type(v)==dict:return {remap.get(k,k):convert(i) for k,i in v.items()}
                return v
            for k in ('media','hidden','folders','locations'):
                if k in obj:pr[k]=convert(obj[k])
            restore_drafts(s,pr,convert({k:obj[k] for k in ('draft','inactiveDraft') if k in obj}))
            for m in pr.get('media',[]):m.pop('diskPath',None)
            for fn,target in remap.items():
                with z.open('media/'+fn) as src,(s.IN/target).open('xb') as dst:shutil.copyfileobj(src,dst)
            uid=secrets.token_hex(6);desk.db['projects'][uid]=pr;desk.db['current']=uid
            desk.ensure_project_dirs(uid,migrate=True)
            desk.record(who,'导入项目',pr['name'])
            return pr['name']
