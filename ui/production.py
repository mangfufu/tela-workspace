"""Structured Tela 0.5.22+ controls (including 0.5.24 features). No user-provided command strings."""
import host, h3_prompt
from pathlib import Path
import compat, upscale, catalog
import re, json, subprocess, copy, time, secrets, shutil
from datetime import datetime

# group => key, caption, editor / allowed values, hint
GROUPS={
 '性能与显存':[
 ('vram','显存预算','budget','留空沿用参数，默认自动'),
 ('ram-budget','内存预算','budget','auto / 32gb'),('gpu-limit','GPU 上限 %','gpu','auto / off / 10–100'),
 ('device','GPU 编号','0:31:1','0'),('cuda-graph','CUDA Graph','auto|on|off','auto'),
 ('strict-fastpath','严格性能检查','on|off','引擎默认'),
 ('swiglu-quant','SwiGLU 量化','on|off','引擎默认'),('spark-reblock-reuse','Spark 块复用','on|off','引擎默认'),
 ('step-cache','采样缓存','off|reuse|tea|taylor|reuse+tea|reuse+taylor|liteca','off'),('step-cache-thresh','缓存阈值','0:10:0.01','0.30'),
 ('ref-cache','参考缓存','off|auto|dna','off'),('dnaSteps','DNA 步数','1:100000:1','自动'),('qkv-chunk','QKV 分块','chunk','auto / off / 正整数'),
 ('preload-codecs','预载编解码器','on|off','引擎默认'),('refiner-residency','精修模型驻留','auto|host','auto')],
 '精度与预览':[
 ('dit-quant','主模型量化','int8|w4a8|w4a4|nvfp4|nvfp4a8|bf16','自动'),
 ('text-quant','文本编码器量化','int8|int4|w4a8|w4a16|nvfp4|nvfp4a8|bf16','自动'),
 ('decoder','解码 VAE','@video','沿用视频 VAE'),('vae-video-dec','解码精度','int8|fp16|int8:bf16|int4','引擎默认'),
 ('vae-video-enc','编码精度','int8|fp16','引擎默认'),('attn','注意力精度','fp4|fp8|int8','引擎默认'),
 ('attn-dense','稠密注意力','f16|fp4|fp8|int8','引擎默认'),('attn-sparse','稀疏注意力','fp4|fp8|int8','引擎默认'),
 ('preview-image','H3 图片实时预览','on|off','开启'),('preview','视频实时预览','off|linear|on|vae','自动'),('previewFps','预览帧率','1:1000:1','自动'),('previewPath','预览解码器','@pictureVae','自动'),('preview-scale','预览缩放','0.5:4:0.1','1')],
 '路径与输出':[
 ('sr-relay4','RelayVSR ×4','weight','未找到匹配模型'),('sr-relay4-vae','RelayVSR ×4 VAE','weight','未找到匹配模型'),
 ('sr-relay','RelayVSR ×2','weight','未找到匹配模型'),('sr-relay-vae','RelayVSR VAE','weight','未找到匹配模型'),
 ('sr-seed3','SeedVR2 3B','weight','未找到匹配模型'),('sr-seed7','SeedVR2 7B','weight','未找到匹配模型'),
 ('sr-seed-vae','SeedVR2 VAE','weight','未找到匹配模型'),
 ('models','模型根目录','folder','models/'),('cache','缓存目录','folder','引擎默认'),
 ('spill-dir','临时文件目录','folder','引擎默认'),('offline','离线模式','on|off','引擎默认'),
 ('name','文件命名','name','{project}-{label}-{seq}'),
 ('video-codec','视频编码器','auto|libx264|h264_nvenc','引擎默认'),
 ('video-preset','编码预设','p1|p2|p3|p4|p5|p6|p7|ultrafast|superfast|veryfast|faster|fast|medium|slow|slower|veryslow|placebo','引擎默认'),
 ('crf','视频 CRF','0:51:1','16'),('pix-fmt','像素格式','yuv420p|yuv444p','yuv420p'),
 ('metadata','文件元数据','sidecar|embed|none','独立 JSON')],
 '服务与诊断':[('resident','生成后','render|serve','保留模型'),('start-free','首次请求时加载','off|on',compat.DEFAULT_START_FREE),('idle-unload-seconds','空闲卸载（秒）','0:31536000:1','0'),('port','本机服务端口','1024:65535:1','8765')],
 '采样与引导':[
 ('negative','负面提示词','memo','CFG 大于 1 时生效'),('shift','自定义 Shift','shift','视频 / 音频，如 6/3'),
 ('knots','采样节点','csv','逗号分隔，步数 + 1 个值'),('guidance','引导策略','guidance','off / linear / apg / tcfg'),
 ('slg','跳层引导','slg','off 或层号与系数'),('spectral','Spectral 调度','spectral','on[:delta[:min_scale]] 或 fixed:0.65@0,1.0@2'),
 ('dial','方向向量','@dial','未使用'),('dialPower','向量强度','-10:10:0.05','1'),('dialHold','向量正交','on|off','off'),
 ('dials','更多向量','memo','文件名:强度:hold，每行一个'),
 ('area','目标像素 (MP)','positive','沿用宽高'),
 ('plato-key','Plato Key','@plato','自动'),('dwd-adapter','DWD Adapter','@adapter','无'),
 ('preset','引擎预设','@preset','未使用'),('hessians','采集 Hessian','on|off','off')],
 '参考与关键帧':[
 ('first','全能参考首帧','image','未指定'),('last','全能参考尾帧','image','未指定'),
 ('pins','锁定参考帧','pins','如 none,0,42'),('keyframe-until','约束结束比例','0:1:0.01','引擎默认'),
 ('ref-tokens','参考编码','full|codec|pcrg','full'),('refDrop','参考降采样','decimal','自动'),('refSigma','PCRG Sigma','decimal','自动'),('ref-mask','参考遮罩','image','无'),
 ('ref-vlm-drop','跳过视觉编码','on|off','引擎默认'),('refmod','引用 RefMod','@refmod','无'),
 ('retention','参考强度','0:1:0.01','1'),('copies','参考份数','1:10:1','1'),('modules','更多 RefMod','memo','文件名:强度:份数，每行一个')],
 '音轨与续写':[
 ('prefix-noise-aug','前缀噪声','0:0.5:0.01','0'),
 ('audioFile','指定音轨','sound','沿用主面板'),('audioStart','锁定起点 (秒)','0:86400:0.01','0'),
 ('audioEnd','锁定终点 (秒)','0:86400:0.01','留空使用整轨'),('at','续写起始帧','-2147483648:2147483647:1','0'),
 ('extendEnd','截取位置','auto|head|tail','auto'),('soft','软约束','on|off','off'),('anchor2','第二段来源','video','无'),('anchorEnd','第二段截取位置','auto|head|tail','auto'),('at2','第二段起点','-2147483648:2147483647:1','0'),('anchorFrames','第二段帧数','1:2147483629:1','自动'),('anchorSoft','第二段软约束','on|off','off'),('anchorSilent','第二段静音','on|off','off')],
 '长视频':[
 ('longFrames','总帧数','5:2147483629:1','沿用右栏'),('window-frames','分窗帧数','5:2147483629:1','如 141'),
 ('window-overlap','相邻重叠帧','0:2147483628:1','自动'),('window-rope','位置编码','local|global','引擎默认'),
 ('window-blend','分窗融合','auto|average|pin|warmup','auto'),
 ('warmSteps','预热步数','1:100000:1','自动'),('carry','分窗传递','decimal','自动')],
 '重绘与修复':[
 ('latentCanvas','潜空间画布','@latentFiles','未使用'),('canvas','原始画面','visual','图片或视频'),('mask','黑白遮罩','visual','白色区域重绘，黑色保留'),
 ('invert','反转遮罩','on|off','off'),('grow','扩张 (px)','0:2048:1','0'),('feather','羽化 (px)','0:2048:1','0'),
 ('denoise','重绘强度','0:1:0.01','1'),('diff-diffusion','差分扩散','auto|on|off','auto'),('facefix','FaceFix','on|off','off')],
 '结构与放大':[
 ('controlnet','ControlNet','@control','未使用'),('control','引导画面','visual','姿态 / 深度 / 边缘'),
 ('power','引导强度','0:10:0.05','1'),('start','开始比例','0:1:0.01','0'),('end','结束比例','0:1:0.01','1'),
 ('sameSizeRefine','原尺寸精修','off|on','关闭'),('latentSampler','二阶段采样器','word','自动'),('latent','潜空间放大','@latent','未使用'),('taoSteps','精修步数','1|2','2'),('taoDenoise','精修强度','0.01:1:0.01','0.5'),('splitSigma','分割 Sigma','decimal','自动'),('latentScale','放大倍率','positive','沿用目标分辨率'),('split','两段步数','split','6+2'),('target','目标分辨率','size','1920x1088')],
 '创作工具':[
 ('tool','任务类型','still|image|ideogram|relay|seed|remake|refmod|wav|quantize|request','常规视频'),
 ('checkpoint','专用底模','@extra','H3 Image / Ideogram / Viggle'),
 ('picture','图片超分源','image','选择图片'),('imageScale','SeedVR2 倍率','1:8:0.1','2'),
 ('concept','参考概念','word','自动'),('description','参考描述','memo','自动'),
 ('refRetention','特征保留','retention','自动'),('dtype','存储类型','f32|f16|bf16','自动'),
 ('quantFormat','量化格式','int4|nvfp4','int4'),('quantBase','量化底模','@extra','请选择模型'),
 ('quantAct','激活校准文件','calibration','本地文件路径'),('quantHess','Hessian 目录','folder','本地目录'),
 ('quantHadamard','Hadamard','none|16','引擎默认'),('quantAV','AV Lambda','decimal','引擎默认'),
 ('quantKeep','保留 INT8 层','blocks','如 0,1,31-37'),('quantMerge','合并所选 LoRA','on|off','off'),
 ('latentOutput','视频输出','mp4|safetensors','mp4'),
 ('rawRequest','原生任务','@requests','models/requests'),
 ('nativeFrom','原生参数来源','@latentFiles','models/latents'),
 ('from','导入参数来源','visual','有 Tela 元数据的图片或视频')]
}
GROUPS['图片参数']=[
 ('pictureVae','VAE','@pictureVae','自动'),('pictureText','文本编码','@pictureText','自动'),
 ('image-vae','H3 图片 VAE','@pictureVae','自动'),('pictureLoad','加载方式','fold|branch','fold'),('pictureLora','LoRA','@pictureLora','无'),('pictureStrength','强度','-2:2:0.05','1'),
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
             and '\0' not in slot['prompt'],'提示词格式无效')
        validate(dict(negative=slot['negative']))

def switch_prompt(draft,patch):
    before,after=prompt_mode(draft),prompt_mode({**draft,**patch})
    if before==after:return patch
    slots=dict(draft.get('promptSlots',{}))
    slots[before]=dict(prompt=draft['prompt'],negative=draft['pro'].get('negative',''))
    saved=slots.pop(after,{})
    spec=dict(patch.get('pro',draft['pro']))
    if not ('prompt' in patch and 'pro' in patch) and ('negative' not in patch.get('pro',{}) or spec.get('negative')==draft['pro'].get('negative')):
        spec.pop('negative',None)
        if saved.get('negative'):spec['negative']=saved['negative']
    return dict(patch,promptSlots=slots,pro=spec,prompt=patch.get('prompt',saved.get('prompt','')))

def budget(value):
    need(type(value)==str and re.fullmatch(r'auto|[1-9]\d*(?:\.\d+)?(?:gb|mb)',value.lower()),'显存预算格式无效')
    return value.lower()

RENDER_OVERRIDES=frozenset('crf video-codec video-preset pix-fmt dit-quant text-quant vae-video-enc vae-video-dec attn attn-dense attn-sparse decoder'.split())

def render_engine(p,settings):
    overrides=p.get('pro',{}).get('renderOptions',{})
    need(type(overrides)==dict and set(overrides)<=RENDER_OVERRIDES,'原生参数无效')
    return {**settings,**validate(overrides,True)}

def check_lora_gate(gate):
    need(type(gate)==dict and set(gate)<={'sigma','blocks'},'LoRA 生效范围无效')
    sigma=gate.get('sigma','')
    blocks=gate.get('blocks','')
    need(all(type(v)==str and len(v)<=1024 for v in (sigma,blocks)),'LoRA 生效范围无效')
    limits=(0.,1.)
    if sigma:
        value=r'(?:0(?:\.[0-9]+)?|1(?:\.0+)?)'
        need(re.fullmatch(value+r'\.\.'+value,sigma),'Sigma 范围应为 0 到 1 之间的两个值')
        limits=tuple(map(float,sigma.split('..')))
        need(limits[0]<=limits[1],'Sigma 下限不能高于上限')
    layers=set()
    if blocks:
        for token in blocks.split(','):
            need(re.fullmatch(r'[0-9]{1,3}(?:\.\.[0-9]{1,3})?',token),'层号格式无效，请使用 0,5..12')
            pair=token.split('..')
            lo,hi=int(pair[0]),int(pair[-1])
            need(lo<=hi<256,'层号范围应在 0 到 255 之间，起点不能高于终点')
            layers.update(range(lo,hi+1))
    return limits,layers

def lora_suffix(s,mode,gate):
    check_lora_gate(gate)
    if not any(gate.values()):return ''
    need(compat.supports(s,'lora-gates'),'LoRA 生效范围需要 Tela 0.6.3 或更高版本')
    need(mode in ('fold','branch'),'Ref 不支持 LoRA 生效范围')
    need(mode=='branch' or not gate.get('sigma'),'Sigma 范围需要 Branch 加载方式')
    return ''.join(':'+k+'='+gate[k] for k in ('sigma','blocks') if gate.get(k))

def check_lora_stack(rows):
    # The same weights may be bound to disjoint sigma intervals or block sets.
    seen={}
    for row in rows:
        (lo,hi),layers=check_lora_gate(row.get('gate',{}))
        others=seen.setdefault(row['id'],[])
        for a,b,other in others:
            need(hi<a or b<lo or (layers and other and layers.isdisjoint(other)),
                 '请勿重复选择 LoRA，同一 LoRA 的生效范围不能重叠')
        others.append((lo,hi,layers))

def validate(o,glob=False):
    need(type(o)==dict and len(json.dumps({k:v for k,v in o.items() if k not in ('negative','shots')},ensure_ascii=False))<95000,'设置过长')
    for k,v in o.items():
        if not glob and k=='mentions':
            h3_prompt.validate(v)
            continue
        if not glob and k=='renderOptions':
            need(type(v)==dict and set(v)<=RENDER_OVERRIDES,'原生参数无效')
            validate(v,True)
            continue
        if not glob and k=='extendSources':
            need(type(v)==list,'续写列表无效')
            for row in v:
                need(type(row)==dict and set(row)<={'file','frames','at','soft','silent','end'} and row.get('end','auto') in ('auto','head','tail') and
                     isinstance(row.get('file'),str) and isinstance(row.get('soft',False),bool) and
                     isinstance(row.get('silent',False),bool),'续写来源无效')
                need(type(row.get('at',0))==int and abs(row.get('at',0))<=2147483647 and
                     (row.get('frames') is None or type(row['frames'])==int and 0<row['frames']<=2147483647),'续写起点或帧数无效')
            continue
        if not glob and k in ('loraGate','pictureGate'):
            check_lora_gate(v)
            continue
        if not glob and k=='pictureLoras':
            need(type(v)==list,'图片 LoRA 列表无效')
            for r in v:
                need(type(r)==dict and {'id','strength'}<=set(r)<={'id','strength','load','gate'} and r.get('load','fold') in ('fold','branch') and isinstance(r['id'],str) and r['id'] and isinstance(r['strength'],str) and r['strength'],'图片 LoRA 格式无效')
                validate(dict(pictureLora=r['id'],pictureStrength=r['strength']))
                check_lora_gate(r.get('gate',{}))
            continue
        if not glob and k in ('extraLoras','refs','shots'):
            need(type(v)==list and all(type(r)==dict for r in v),'列表格式错误')
            if k=='extraLoras':
                for row in v:
                    need(isinstance(row.get('id'),str) and row['id'] and row.get('load') in ('branch','fold','ref'),'LoRA 格式无效')
                    strength=row.get('strength')
                    need(type(strength) in (int,float) and abs(strength)<=3.4028234e38,'LoRA 强度无效')
                    check_lora_gate(row.get('gate',{}))
            continue
        need(k in FIELDS and (FIELDS[k][0] in GLOBAL)==glob,'未知设置 '+k)
        _,title,a=FIELDS[k]
        need(type(v)==str and '\0' not in v and (k=='negative' or len(v)<=(6000 if a=='memo' else 512)),title+' 格式无效')
        if not v:continue
        if '|' in a:need(v in a.split('|'),title+' 无效')
        elif a in ('positive','decimal'):
            need(re.fullmatch(r'[0-9]+(?:\.[0-9]+)?',v) and 0<=float(v)<float('inf') and (a=='decimal' or float(v)>0),title+' 格式无效')
        elif a=='gpu':need(re.fullmatch(r'auto|off|(?:[1-9][0-9]|100)%?',v),title+' 格式无效')
        elif a=='word':need(re.fullmatch(r'[A-Za-z0-9_-]+',v),title+' 格式无效')
        elif a=='retention':need(re.fullmatch(r'(?:0(?:\.\d+)?|1(?:\.0+)?|[a-zA-Z][\w-]*)',v),title+' 格式无效')
        elif k=='pictureStrength':need(re.fullmatch(r'-?\d+(?:\.\d+)?(?:[Ee][+-]?\d+)?',v) and abs(float(v))<=3.4028234e38,'LoRA 强度无效')
        elif ':' in a:
            lo,hi,step=a.split(':')
            need(re.fullmatch(r'-?\d+(\.\d+)?',v) and float(lo)<=float(v)<=float(hi) and (step!='1' or v.lstrip('-').isdigit()),title+' 超出范围')
        elif a=='calibration':need(Path(v).is_absolute() and Path(v).is_file(),'请选择本地校准文件')
        elif a=='blocks':need(re.fullmatch(r'\d+(?:(?:-|\.\.)\d+)?(?:,\d+(?:(?:-|\.\.)\d+)?)*',v),'请检查 INT8 层编号')
        elif a=='weight':need(Path(v).suffix.lower()=='.safetensors' and not any(ord(c)<32 for c in v),title+' 格式无效')
        elif a=='folder':need(Path(v).is_absolute() and (host.LINUX or re.fullmatch('[A-Za-z]:',Path(v).drive)) and Path(v).is_dir(),'请选择本机现有目录')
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
    path=Path(name)
    try:
        kind,_,_=catalog.identify(path)
        if kind:return kind=='taomate'
    except OSError:pass
    return path.name.lower()=='upsampler.safetensors' or 'taomate' in path.name.lower()

@catalog.indexed
def inventory(s):
    categories={'control':['model_patches'],'dial':['dials','loras/dials'],
        'latent':['latent_upscale_models','diffusion_models','upscale_models'],
        'pictureVae':['vae'],'pictureText':['text_encoders'],'pictureLora':['loras'],
        'extra':['diffusion_models'],'refmod':['refmods'],'plato':['plato_keys'],'adapter':['loras','diffusion_models'],'requests':['requests'],'latentFiles':['latents']}
    found={k:{} for k in categories}
    snapshots=list(catalog.hf_assets(set().union(*categories.values())))
    for group,folders in categories.items():
        from collections import Counter
        rows=list(catalog.assets(s.MODELS,folders,snapshots))
        def short(rel):return rel if group.startswith('picture') else Path(rel).name
        counts=Counter(short(rel).casefold() for _,_,rel,_,_ in rows)
        for index,folder,rel,f,_ in rows:
            key=short(rel)
            if counts[key.casefold()]>1 or key in found[group]:
                key=catalog.source_prefix(index)+folder+'/'+rel
                while key in found[group]:key='./'+key
            found[group][key]=str(f)
    found['preset']={}
    for folder in (Path(s.ENGINE)/'presets',s.MODELS/'presets'):
        for preset in sorted(folder.glob('*.txt')):
            if preset.is_file() and preset.resolve().is_relative_to(folder.resolve()):
                found['preset'].setdefault(preset.name,str(preset))
    if s.desk:
        with s.lock:
            for pid,key in s.desk.documents.refmods:
                project=s.desk.db['projects'].get(pid)
                if not project or project.get('deletedAt'):continue
                job=s.desk.job(pid,key)
                if job and job['status']=='done':
                    found['refmod'][key+'.safetensors']=str(s.job_dir(job)/label_file(job))
    return found
def pull_recipes(s):
    if not compat.version_at_least(s,(0,5,26)):return {}
    try:
        data=json.loads((s.ENGINE/'presets/recipes.json').read_text('utf8'))['recipes']
        return {name:dict(description=row.get('description',''),license=row.get('license',{}))
                for name,row in data.items() if re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]*',name)}
    except (AttributeError,OSError,ValueError,KeyError,TypeError):return {}

def settings(s):
    weights=inventory(s)
    return dict(latentChain=compat.supports(s,'latentChain'),pullRecipes=pull_recipes(s),checkpointFamilies={k:catalog.family(v) for k,v in weights['extra'].items()},windowDisablesCaches=compat.version_at_least(s,(0,5,24)),taoModels=[key for key,path in weights['latent'].items() if taomate(path)],imageNegativeSupported=compat.supports(s,'prompt-neg'),ideogramMask=compat.version_at_least(s,(0,5,24)),groups=compat.settings_groups(s,GROUPS),globalGroups=GLOBAL,weights=weights,root=str(s.MODELS),
                loraGates=compat.supports(s,'lora-gates'),serveImagePreview=compat.supports(s,'serve-image-preview'),
                servePreview=compat.supports(s,'serve-preview'),previewSupported=compat.supports(s,'preview'),imagePreviewSupported=compat.supports(s,'preview'),sparkSupported=compat.supports(s,'spark'),
                spectralSupported=compat.supports(s,'spectral'),spectralSpeed=compat.supports(s,'spectral-speed'),serveLoraSupported=compat.supports(s,'serve-lora'),
                manualLoad=compat.supports(s,'start-free'),residentSupported=compat.supports(s,'resident'),detected=bool(getattr(s,'CAPS',None)),queueNext=True)
def latent_output(p):
    x=p.get('pro',{})
    return p.get('mode') in ('text','ref','frames','extend','dub') and not x.get('tool') and x.get('latentOutput')=='safetensors'

def extension(p):
    if latent_output(p):return '.safetensors'
    if p.get('mode')=='decode':
        return {'mp4':'.mp4','png':'.png','safetensors':'.safetensors'}[p['decodeFormat']]
    return {'still':'.png','image':'.png','ideogram':'.png','seed':'.png','relay':'.png','refmod':'.safetensors','quantize':'.safetensors','request':'.safetensors','wav':'.wav'}.get(p.get('pro',{}).get('tool'),'.mp4')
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
    if float(p.get('cfg',1))<=1 or not text.strip() or not compat.supports(s,'prompt-neg'):return ''
    if x.get('tool')=='ideogram':return ''
    return text

def decorate(s,p,key,files,args,dst):
    x=validate(p.get('pro',{}))
    e={k:v for k,v in validate(render_engine(p,p.get('engine',{})),True).items() if compat.supports(s,k)}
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
        need(f and (f['kind']==kind or kind=='video' and f['kind']=='audio') and f['installed'],'找不到模型 '+str(k))
        return f['path']
    weights=inventory(s) if any(FIELDS.get(k,('','',''))[2].startswith('@') or k in ('dials','modules','pictureLoras') for k in x) or e.get('previewPath') else {}
    def weight(k):
        w=weights.get(FIELDS[k][2][1:],{}).get(x.get(k))
        if not w and x.get(k):
            matches=[path for path in weights.get(FIELDS[k][2][1:],{}).values() if Path(path).name.casefold()==Path(x[k]).name.casefold()]
            need(len(matches)<2,'有多个同名模型，请按路径重新选择'+FIELDS[k][1])
        need(w,'请先安装并选择'+FIELDS[k][1])
        return w
    def m(k):
        if k=='anchor2':
            from latent_chain import extension_source
            return extension_source(s,x[k])
        return media(s,x[k],FIELDS[k][2])
    def finish():
        need(sum(len(a)+3 for a in args)<32000,'命令过长，请减少参考文件或缩短路径')
        return args+['-o',str(dst)]
    if tool=='quantize':
        args=[str(s.EXE),'quantize','--in',weight('quantBase'),'--format',x.get('quantFormat','int4'),'--models',str(s.MODELS),'--device',e.get('device','0')]
        for k,flag in [('quantAct','act-scales'),('quantHess','hessians'),('quantHadamard','hadamard'),
                       ('quantAV','av-lambda'),('quantKeep','keep-int8-blocks')]:
            if x.get(k):put(flag,x[k])
        if x.get('quantMerge')=='on':
            adapters=list(x.get('extraLoras',[]))
            if p.get('lora'):adapters.insert(0,dict(id=p['lora'],strength=p.get('strength',1)))
            need(not x.get('loraGate') and not any(r.get('gate') for r in adapters),'量化合并不支持 LoRA 生效范围')
            need(adapters and len({r['id'] for r in adapters})==len(adapters),'请检查要合并的 LoRA')
            for row in adapters:
                s.number(row['strength'],-3.4028234e38,3.4028234e38,'LoRA 强度')
                args+=['--lora',model(row['id'],'lora')+':'+str(row['strength'])+':fold']
        return finish()
    if tool=='request':
        args=[str(s.EXE),'render','--request',weight('rawRequest')]
        return finish()
    if tool=='refmod':
        need(p['refs'],'请先添加参考素材')
        args=[str(s.EXE),'refmod','--models',str(s.MODELS),'--name',p.get('label') or key,'--device',e.get('device','0')]
        settings={r.get('slotId') or r['file']:r.get('size','') for r in x.get('refs',[])}
        for r in p['refs']:
            size=settings.get(r.get('slotId') or r['file'],'')
            need(re.fullmatch(r'|match|max|\d+x\d+|\d+(?:\.\d+)?mp',size),'参考尺寸无效')
            args+=['--ref',s.media(r['file'],r['type'])+(':'+size if size else '')]
        for k in ('concept','description','dtype','refRetention'):
            if x.get(k):put('retention' if k=='refRetention' else k,x[k])
        if x.get('mask'):put('mask',m('mask'))
        return finish()
    if tool in ('relay','seed'):
        need(x.get('picture'),'请指定图片超分源')
        modelpath,decoder=s.upscale_files('relayvsr' if tool=='relay' else 'seedvr2-7b',e)
        need(upscale.usable(modelpath) and upscale.usable(decoder),'缺少超分模型或 VAE')
        scale='2' if tool=='relay' else x.get('imageScale','2')
        args=[str(s.EXE),'render','-i',m('picture'),'--upscaler',upscale.model_arg(s.MODELS,modelpath)+':x'+scale+':vae='+upscale.model_arg(s.MODELS,decoder),'--offline','--vram-budget',e.get('vram',p['vram'])]
        return finish()
    if tool in ('image','ideogram','remake'):
        w=weight('checkpoint')
        if tool=='ideogram':
            args=[str(s.EXE),'render','--checkpoint',w,'--size',p['size'],'--seed',str(p['seed']),'--steps',str(p['steps']),'--sampler',p['sampler'],'--cfg',str(p['cfg'])]
            if x.get('pictureVae'):put('vae',weight('pictureVae'))
            if x.get('pictureText'):put('text-encoder',weight('pictureText'))
            if x.get('pictureQuant'):put('quant','dit='+x['pictureQuant'])
            if x.get('snapback'):put('snapback',x['snapback'])
            if mode=='ref':
                for r in p['refs']:args+=['--ref',media(s,r['file'],'image')]
            if p.get('vram','auto')!='auto':
                args+=['--vram-budget',budget(p['vram'])]
        else:
            put('checkpoint',w)
            need(not p.get('lora'),'请关闭视频 LoRA，再使用专用底模')
        if tool in ('ideogram','image') and (x.get('pictureLora') or x.get('pictureLoras')):
            rows=([dict(id=x['pictureLora'],strength=x.get('pictureStrength') or '1',gate=x.get('pictureGate',{}))] if x.get('pictureLora') else [])+x.get('pictureLoras',[])
            check_lora_stack(rows)
            if '--lora' in args and args[args.index('--lora')+1]=='none':
                i=args.index('--lora');del args[i:i+2]
            for row in rows:
                path=weights['pictureLora'].get(row['id'])
                need(path,'找不到图片 LoRA '+row['id'])
                load=row.get('load',x.get('pictureLoad') or 'fold')
                args.extend(['--lora',path+':'+row['strength']+':'+load+lora_suffix(s,load,row.get('gate',{}))])
        if tool=='remake':
            need(sum(r['type']=='video' for r in p['refs'])==1 and (x.get('refmod') or x.get('modules') or any(r['type']=='image' for r in p['refs'])),'Remake 需要一段视频和人物图片')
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
    if x.get('area') and '--size' in args:put('size',x['area']+'mp')
    if x.get('preset'):args[2:2]=['--preset',weight('preset')]
    if x.get('nativeFrom'):args[2:2]=['--from',weight('nativeFrom')]
    for k in ('plato-key','dwd-adapter'):
        if x.get(k):put(k,weight(k))
    if x.get('hessians')=='on':
        need(re.fullmatch(r'[a-zA-Z0-9_-]+',key),'任务编号无效')
        put('capture-hessians',s.DATA/'hessians'/key)
    if tool in ('image','still') and x.get('image-vae'):
        put('image-vae','off' if x['image-vae']=='off' else weight('image-vae'))
    if e.get('vram'):put('vram-budget',e['vram'])
    stream_ideogram=(tool=='ideogram' and compat.supports(s,'serve-image-preview') and
                     e.get('resident')=='serve' and compat.resident_pro(s,x) and not e.get('previewPath'))
    if compat.supports(s,'preview') and (tool in ('still','image') or stream_ideogram):
        put('preview','linear' if e.get('preview-image','on')=='on' else 'off')
    elif compat.supports(s,'preview') and tool not in ('wav','ideogram'):
        serve_eligible=e.get('resident')=='serve' and compat.supports(s,'resident') and (mode in ('ref','text') or compat.version_at_least(s,(0,5,24))) and compat.resident_pro(s,x)
        preview=e.get('preview','off' if serve_eligible else 'linear')
        put('preview',preview)
        if preview!='off' and 'preview-scale' in e and compat.supports(s,'preview-scale'):put('preview-scale',e['preview-scale'])
    if '--preview' in args and args[args.index('--preview')+1]!='off':
        preview=weights['pictureVae'][e['previewPath']] if e.get('previewPath') else args[args.index('--preview')+1]
        if e.get('previewFps'):preview+=':fps='+e['previewFps']
        put('preview',preview)
    if e.get('ref-cache')=='dna' and e.get('dnaSteps'):e['ref-cache']='dna:'+e['dnaSteps']
    if x.get('window-frames') and compat.version_at_least(s,(0,5,24)):
        for cache in ('step-cache','ref-cache'):e[cache]='off'
        e.pop('step-cache-thresh',None)
    for k in ('ram-budget','gpu-limit','device','cuda-graph','swiglu-quant','spark-reblock-reuse','step-cache','step-cache-thresh','ref-cache','qkv-chunk','preload-codecs','refiner-residency','spill-dir','crf','pix-fmt'):
        if k in e:put(k,e[k])
    if extension(p)=='.mp4':
        video_encoding(s,args,e)
    if e.get('offline')=='on':args.append('--offline')
    if e.get('decoder') and tool!='ideogram':put('video-vae-decode',model(e['decoder'],'video'))
    if tool!='ideogram':
        te=files.get(p.get('text'),{}) if '--text-encoder' in args else {}
        text_default=te.get('quant') or {'awq':'nvfp4','te4':'w4a8','te8':'int8'}.get(p['text'],'')
        if text_default not in FIELDS['text-quant'][2].split('|'):text_default=''
        text=e.get('text-quant')
        compat.quant_arg(s,args,'text',text if text and compat.options(s,'text-quant',[text]) else text_default)
        if e.get('dit-quant'):compat.quant_arg(s,args,'dit',e['dit-quant'])
    for k in ('vae-video-enc','vae-video-dec','attn','attn-dense','attn-sparse'):
        if k in e:compat.quant_arg(s,args,k,e[k])
    if negative_prompt(s,p) and float(p['cfg'])>1:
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
        need(not x.get('latent') or x.get('sameSizeRefine')=='on','Spectral 不能与潜空间放大同时开启')
        need(not (x.get('keyframe-until') and float(x['keyframe-until'])>0),'Spectral 不能与约束结束比例同时开启')
        need(not (x.get('denoise') and float(x['denoise'])<1),'Spectral 需要完整去噪')
        mode_name,sep,tail=spectral.lower().partition(':')
        if compat.supports(s,'spectral-speed'):
            if mode_name=='fixed':spectral='on:'+tail
        elif mode_name=='speed' or '@' in tail:
            spectral=('fixed' if '@' in tail else 'on')+sep+tail
        put('spectral',spectral)
    noise=x.get('prefix-noise-aug')
    blend=x.get('window-blend','')
    prefix=mode=='extend' or x.get('extendSources') or (x.get('window-frames') and blend in ('pin','warmup'))
    if prefix and noise and float(noise)>0:
        need(compat.supports(s,'prefix-noise-aug'),'前缀噪声需要 Tela 0.6.0+')
        need(mode!='dub' and not any(x.get(k) for k in ('canvas','latentCanvas','mask')) and x.get('facefix')!='on',
             '前缀噪声不能与配音、画布、蒙版或面部修复同时使用')
        put('prefix-noise-aug',noise)
    if blend=='warmup' and (x.get('warmSteps') or x.get('carry')):blend+=':'+x.get('warmSteps','1')
    if x.get('carry') and x.get('window-blend') in ('warmup','pin'):blend+=':'+x['carry']
    if blend:put('window-blend',blend)
    token=x.get('ref-tokens')
    if token in ('codec','pcrg') and x.get('refDrop'):
        put('ref-tokens',token+':'+x['refDrop']+(':'+x['refSigma'] if token=='pcrg' and x.get('refSigma') else ''))
    if x.get('dial'):put('dial',weight('dial')+':'+x.get('dialPower','1')+(':hold' if x.get('dialHold')=='on' else ''))
    for group,flag in [('dials','dial'),('modules','refmod')]:
        for line in x.get(group,'').splitlines():
            if not line.strip():continue
            name,sep,spec=line.strip().partition(':')
            file=weights[flag].get(name)
            need(file and (not sep or re.fullmatch(r'-?\d+(?:\.\d+)?(?::hold)?' if flag=='dial' else r'\d+(?:\.\d+)?(?::\d+)?',spec)),'请检查文件名和强度 '+name)
            args+=['--'+flag,file+sep+spec]
    same=x.get('sameSizeRefine')=='on'
    if same or x.get('latentSampler'):
        need(compat.version_at_least(s,(0,5,26)),'二阶段采样设置需要 Tela 0.5.26+')
    if same:
        spec='none:denoise='+x.get('taoDenoise','0.5')
        if x.get('taoSteps'):spec+=':steps='+x['taoSteps']
        if x.get('latentSampler'):spec+=':sampler='+x['latentSampler']
        put('latent-upscaler',spec)
    elif x.get('latent'):
        if taomate(weight('latent')):
            need(compat.supports(s,'taoSteps'),'TaoMate-RefVSR requires Tela 0.5.24+')
            spec=':denoise='+x.get('taoDenoise','0.5')+':steps='+x.get('taoSteps','2')
            spec+=(':size='+x['target']) if x.get('target') else ':x2'
        else:
            spec=':'+x.get('split','6+2')+':size='+x.get('target','1920x1088')
        if x.get('latentScale'):spec=spec.split(':size=')[0].removesuffix(':x2')+':x'+x['latentScale']
        if x.get('splitSigma') and not taomate(weight('latent')):spec+=':split='+x['splitSigma']
        if x.get('latentSampler'):spec+=':sampler='+x['latentSampler']
        put('latent-upscaler',weight('latent')+spec)
    if x.get('longFrames'):
        need(x.get('window-frames') and mode!='dub','长视频需要设置分窗帧数')
        put('frames',x['longFrames'])
    if x.get('window-overlap'):need(int(x['window-overlap'])<int(x.get('window-frames',0)),'重叠帧数需小于分窗帧数')
    if x.get('controlnet'):
        need(e.get('step-cache','off')==e.get('ref-cache','off')=='off','结构控制需要关闭采样缓存和参考缓存')
    if x.get('extraLoras'):
        primary=[dict(id=p['lora'],gate=x.get('loraGate',{}))] if p.get('lora') else []
        check_lora_stack(primary+x['extraLoras'])
        if '--lora' in args and args[args.index('--lora')+1]=='none':
            i=args.index('--lora');del args[i:i+2]
        for r in x['extraLoras']:
            path=model(r['id'],'lora')
            if r['load']=='fold':compat.check_fold(files.get(p.get('dit'),{}))
            args+=['--lora',path+':'+s.number(r['strength'],-3.4028234e38,3.4028234e38,'LoRA 强度')+':'+s.option(r['load'],['fold','branch','ref'],'加载方式')+lora_suffix(s,r['load'],r.get('gate',{}))]
    if mode=='ref':
        if x.get('refmod'):args+=['--refmod',weight('refmod')+':'+x.get('retention','1')+':'+x.get('copies','1')]
        if x.get('first') or x.get('last') or x.get('pins'):
            need(int(args[args.index('--frames')+1])>=5,'首尾帧至少需要 5 帧')
        for k,flag in [('first','first-frame'),('last','last-frame'),('ref-mask','ref-mask')]:
            if x.get(k):put(flag,m(k))
        refs={r.get('slotId') or r['file']:r for r in x.get('refs',[])}
        for i,raw in zip([i+1 for i,a in enumerate(args) if a=='--ref'],p['refs']):
            r=refs.get(raw.get('slotId') or raw['file'],{})
            size=r.get('size','');window=r.get('window','')
            need(re.fullmatch(r'|match|max|\d+x\d+|\d+(?:\.\d+)?mp',size) and re.fullmatch(r'|\d+(?:[-,]\d+)?',window),'参考尺寸或分窗无效')
            need(not size or raw['type']=='image' or (raw['type']=='video' and size not in ('match','max')),'参考尺寸不适用')
            args[i]+= (':'+size if size else '')+(':w'+window if window else '')+(':prompt' if r.get('prompt') else '')
    else:need(not any(x.get(k) for k in ('refmod','pins','ref-mask')),'请切换到全能参考或清除额外的关键帧设置')
    if x.get('audioFile') or x.get('audioEnd') or x.get('audioStart') or mode=='ref' and p.get('forceAudio'):
        file=x.get('audioFile')
        need(mode!='dub' and (file or mode=='ref' and p.get('forceAudio')),'请指定音轨或选中沿用原声')
        track='forced'
        refs=p['refs'] if mode=='ref' else []
        audio=[r['file'] for r in refs if r['type']=='audio']
        guides=[r['file'] for r in refs if r['type']=='video']
        prompt_only={r.get('file') for r in x.get('refs',[]) if r.get('prompt')}
        if not file and not audio and len(guides)==1 and guides[0] in prompt_only:file=guides[0]
        if file:
            # Reuse a guide's own soundtrack (or a supplied audio ref) exactly
            # once. A second copy would change reference indices and conditioning.
            need(not audio or audio==[file],'指定音轨与音频参考冲突，请只保留一条音轨')
            if not audio and (guides!=[file] or file in prompt_only):track=media(s,file,'sound')
        if x.get('audioEnd') or x.get('audioStart'):
            start=x.get('audioStart') or '0'
            need(float(x.get('audioEnd') or 0)>float(start),'锁定终点必须晚于起点')
            track+=':'+start+'s-'+x['audioEnd']+'s'
        put('audio',track)
    if mode=='extend':
        args[args.index('--extend')+1]+=':at='+x.get('at','0') if x.get('at') else ''
        if x.get('soft')=='on':args[args.index('--extend')+1]+=':soft'
        if x.get('extendEnd') in ('head','tail'):args[args.index('--extend')+1]+=':'+x['extendEnd']
        if x.get('anchor2'):args+=['--extend',m('anchor2')+(':'+x['anchorFrames'] if x.get('anchorFrames') else '')+':at='+x.get('at2','0')+(':'+x['anchorEnd'] if x.get('anchorEnd') in ('head','tail') else '')+(':soft' if x.get('anchorSoft')=='on' else '')+(':no-audio' if x.get('anchorSilent')=='on' else '')]
    if mode in ('extend','ref'):
        for row in x.get('extendSources',[]):
            from latent_chain import extension_source
            need(row['file'],'请选择续写来源')
            suffix=(':'+str(row['frames']) if row.get('frames') else '')+':at='+str(row.get('at',0))
            if row.get('end') in ('head','tail'):suffix+=':'+row['end']
            args+=['--extend',extension_source(s,row['file'])+suffix+(':soft' if row.get('soft') else '')+(':no-audio' if row.get('silent') else '')]
    if tool=='ideogram' and any(x.get(k) for k in ('canvas','mask','denoise','diff-diffusion')):
        need(compat.version_at_least(s,(0,5,24)),'Ideogram inpainting requires Tela 0.5.24+')
        for k in ('canvas','mask'):
            if x.get(k):media(s,x[k],'image')
    if x.get('canvas'):put('canvas',m('canvas'))
    if x.get('latentCanvas'):
        need(not x.get('canvas'),'请选择一种画布')
        put('canvas',weight('latentCanvas'))
    if x.get('mask') or float(x.get('denoise',1))<1:need(x.get('canvas') or x.get('latentCanvas'),'请指定重绘原始画面')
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
            s.number(shot['frames'],5,2147483629,'镜头帧数',True)
            if 'seed' in shot:s.number(shot['seed'],-1,4294967295,'镜头种子',True)
            if 'cfg' in shot:s.number(shot['cfg'],0,3.4028234e38,'镜头 CFG')
        put('shots','@'+str(s.JOBS/(key+'.shots.json')))
    if compat.supports(s,'metadata'):put('metadata',e.get('metadata','sidecar'))
    if latent_output(p):
        need(compat.supports(s,'latentChain'),'潜空间输出需要 Tela 0.6.0+')
        put('decode','off')
    if not x.get('shots'):put('prompt','@'+str(s.JOBS/(key+'.txt')))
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
def load_args(s,draft):
    """Build only the service configuration, without requiring media or a prompt."""
    import runtime
    x=draft.get('pro',{})
    message='当前模式不支持手动加载'
    need(compat.supports(s,'start-free') and not latent_output(draft)
         and x.get('tool') in (None,'','still','image','ideogram')
         and (x.get('tool')!='ideogram' or compat.supports(s,'serve-image-preview'))
         and runtime.use_service({'params':draft},s),message)
    # These fields affect model resolution and the service launch signature.
    keys=('tool','checkpoint','pictureVae','pictureText','pictureQuant','pictureLora',
          'pictureLoras','pictureStrength','pictureGate','image-vae','extraLoras',
          'loraGate','window-frames','shift','knots','renderOptions')
    draft.update(mode='text',prompt='preload',refs=[],forceAudio=False,sound=False,
                 pro={k:x[k] for k in keys if k in x})
    args=s.build(draft,'preload',s.scan())
    preview='--preview' in args and args[args.index('--preview')+1]!='off'
    need(runtime.use_service({'params':draft},s,preview),message)
    return args

def ops(desk,p,who):
    s=desk.s
    if p.get('act')=='load':return desk.load_model(p,who)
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
                    families={n:catalog.family(path) for n,path in names.items()}
                    candidates=[n for n in names if families[n]=='ideogram']
                    name=next((n for n in candidates if (catalog.identify(names[n])[2] or catalog.precision(n))=='int8'),next(iter(candidates),None))
                    image=next((n for n in names if families[n]=='image'),None)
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
            own=desk.output_job(pid,name)
            need(own or any(m['file']==name for m in pr['media']),'请选本项目素材')
            if own and own.get('params',{}).get('mode') in ('text','ref','frames','dub','extend') and not own.get('assembly'):
                saved={k:v for k,v in own['params'].items() if k in pr['draft'] and k not in
                       ('view','label','promptSlots','upscaleSource','upscaleModel') and not k.startswith('upscale')}
                if 'engine' in own['params']:
                    saved.setdefault('pro',{}); saved['pro']=dict(saved['pro'])
                    opts={k:v for k,v in own['params']['engine'].items() if k in RENDER_OVERRIDES and v}
                    if opts:saved['pro']['renderOptions']=opts
                return dict(tela_version='workspace',prompt=saved.get('prompt',''),workspace=saved)
            path=Path(media(s,name,'visual'))
            side=path.with_suffix('.json')
            if name.startswith('H3_') and side.is_file() and not side.is_symlink() and side.stat().st_size<=4*1024*1024:
                obj=json.loads(side.read_text('utf-8-sig'))
            elif path.suffix=='.png':
                from PIL import Image
                with Image.open(path) as img:obj=json.loads(img.info.get('tela','{}'))
            else:
                out=subprocess.run(['ffprobe','-v','error','-protocol_whitelist','file','-show_entries','format_tags=comment','-of','json',str(path)],capture_output=True,timeout=10,creationflags=host.NO_WINDOW)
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
            need(not getattr(desk,'loading_model',False),'正在装载模型')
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
                    opts[key]=upscale.model_arg(base,file)
                    need(upscale.usable(upscale.checked_path(base,opts[key])),FIELDS[key][1]+' 文件不存在或为空')
            if changed_root:
                need(not s.active and not desk.queue and not getattr(desk,'decoding_chain',None),'请在队列空闲时切换模型目录')
                root(s,opts)
            # An explicit opt-out applies immediately when idle. An active
            # render will release its worker before dispatching the next job.
            desk.db['engine']=opts
            if opts.get('resident')=='render' and not s.active and not getattr(desk,'decoding_chain',None):
                import runtime
                runtime.release()
            desk.record(who,'引擎设置','已应用')
        elif a=='order':
            q=desk.queue
            i=next((i for i,j in enumerate(q) if j['id']==p.get('id') and j['pid']==pid),None)
            need(i is not None,'请选择当前项目等待中的任务')
            if 'position' in p:
                need(p['position']=='next' and 'delta' not in p,'队列位置无效')
                k=0
            else:
                delta=p.get('delta')
                need(type(delta) is int and delta in (-1,1),'队列位置无效')
                k=i+delta
            need(0<=k<len(q),'已到队列边界')
            if i==k:return desk.snapshot()
            q.insert(k,q.pop(i))
            for idx,j in enumerate(q):
                if 'mergeSlot' not in j and j.get('position')!=idx:
                    j['position']=idx;s.persist(j)
            desk.record(who,'队列顺序',str(k+1))
        elif a in ('batch','retry'):
            checkrev()
            if a=='retry':
                entry=desk.job(pid,p['id'])
                need(entry and entry['status'] in ('error','interrupted','cancelled','done')
                     and entry['id'] not in desk.db.get('clearedHistory',{}).get(pid,()),'任务不可重试')
                original=entry['params'];variants=[{}]
                if original.get('mode')=='decode':original=dict(original,decodeProject=pid)
            else:
                original=pr['draft'];variants=p['variants']
            need(isinstance(variants,list) and bool(variants),'请添加批量任务')
            tasks=[]
            for variant in variants:
                need(isinstance(variant,dict) and set(variant)<={'steps','seed','strength','cfg','sampler','lora','dit','prompt','label','loraAdjustment'},'批量参数无效')
                v=copy.deepcopy(original);v.update(variant)
                adj=v.pop('loraAdjustment',None)
                if adj is not None:
                    need(isinstance(adj,dict) and type(adj.get('index')) is int and adj['index']>=0,'LoRA 编号无效')
                    idx=adj['index'];strength=adj.get('strength')
                    need(type(strength) in (int,float) and abs(strength)<=3.4028234e38,'LoRA 强度超出范围')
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
                h3_prompt.compose(v,s.media)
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
            need(not getattr(desk,'loading_model',False),'正在装载模型')
            need(not s.active and not getattr(desk,'decoding_chain',None),'有任务运行中')
            import runtime
            runtime.release()
            catalog.clear_index()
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
    from project_files import draft_outputs,restore_drafts,output_path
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
                kind=next(k for k,exts in s.kinds.items() if Path(f).suffix in exts)
                project['media'].append(dict(file=f,name=f,referenceOnly=True,type=kind))
                project.setdefault('hidden',[]).append(f)
            out=folder/('project_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+secrets.token_hex(3)+'.zip')
            with zipfile.ZipFile(out,'x') as z:
                z.writestr('project.json',json.dumps(project,ensure_ascii=False))
                for m in project['media']:
                    key=m['file']
                    path=output_path(s,key) if key.startswith('H3_') and m['type']=='latent' else s.media(key,m['type'])
                    z.write(path,'media/'+key)
            desk.record(who,'导出项目',out.name)
            return str(out)
        need(re.fullmatch(r'project_[\w-]+\.zip',import_name),'项目文件名无效')
        f=folder/import_name
        need(f.resolve()==f and f.is_file(),'找不到项目')
        with zipfile.ZipFile(f) as z:
            need(z.getinfo('project.json').file_size<5_000_000 and sum(o.file_size for o in z.infolist())<shutil.disk_usage(s.IN).free-2**30,'空间不足或项目过大')
            obj=json.loads(z.read('project.json'))
            from workspace import gpu_blackwell
            pr=blank(str(obj['name'])+' 导入',gpu_blackwell(s))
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
