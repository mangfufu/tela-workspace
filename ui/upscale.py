"""Shared draft settings and validated CLI switches for the installed upscalers."""
import math, re, os, catalog
from pathlib import Path

SEED='seedvr2'
SEED_WEIGHTS={
    'seedvr2-3b':'seedvr2_3b_int8_convrot.safetensors',
    'seedvr2-7b':'seedvr2_7b_sharp_int8_convrot.safetensors',
}
def family(mode):
    return SEED if mode in SEED_WEIGHTS else RELAY if mode==RELAY4 else mode

RELAY='relayvsr'
RELAY4='relayvsr-x4'
WEIGHTS={
    'sr-relay4':'diffusion_models/RelayVSR/relayvsr_x4_lightx2v_int8_convrot.safetensors',
    'sr-relay4-vae':'vae/RelayVSR/relayvsr_flash_vae_x4_fp32.safetensors',
    'sr-relay':'diffusion_models/RelayVSR/relayvsr_x2_lightx2v_int8_convrot.safetensors',
    'sr-relay-vae':'vae/RelayVSR/relayvsr_flash_vae_x2_fp32.safetensors',
    'sr-seed3':'diffusion_models/SeedVR2/'+SEED_WEIGHTS['seedvr2-3b'],
    'sr-seed7':'diffusion_models/SeedVR2/'+SEED_WEIGHTS['seedvr2-7b'],
    'sr-seed-vae':'vae/ema_vae_fp16.safetensors',
}
PAIRS={RELAY4:('sr-relay4','sr-relay4-vae'),RELAY:('sr-relay','sr-relay-vae'),'seedvr2-3b':('sr-seed3','sr-seed-vae'),
       'seedvr2-7b':('sr-seed7','sr-seed-vae')}

def checked_path(root,value):
    path=Path(value)
    if path.is_absolute():
        for base in catalog.model_roots(root):
            if path.is_relative_to(base):
                return checked_path(base,path.relative_to(base).as_posix())
        for _,_,_,f,_ in catalog.hf_assets(('diffusion_models','upscale_models','vae')):
            if path==f:return f
    if (path.drive or path.root or '..' in path.parts or re.search(r'[:\x00-\x1f]',value)
            or path.suffix.lower()!='.safetensors'):
        raise ValueError('请选择模型根目录内的 safetensors 文件')
    f=root/path
    if not f.resolve().is_relative_to(root.resolve()):
        raise ValueError('请选择模型根目录内的 safetensors 文件')
    return f

def usable(f):
    try:return f.is_file() and f.stat().st_size>0
    except OSError:return False

def discover(root):
    found={}
    for base in catalog.model_roots(root):
        for key,name in _discover(base).items():
            found.setdefault(key,name if base==root else (base/name).as_posix())
    names={Path(v).name:k for k,v in WEIGHTS.items()}
    for _,category,_,f,_ in catalog.hf_assets(('diffusion_models','upscale_models','vae')):
        key=_weight_key(f,category,names)
        if key:found.setdefault(key,f.as_posix())
    return found

def model_arg(root,file):
    return (file.relative_to(root) if file.is_relative_to(root) else file).as_posix()

def _discover(root):
    best={}
    names={Path(v).name:k for k,v in WEIGHTS.items()}
    # Only search the model categories Tela uses. Do not scan other plugins' caches.
    for category in ('diffusion_models','upscale_models','vae'):
        for key,rank in _candidates(root,category,names):
            if key not in best or rank<best[key]:best[key]=rank
    return {k:v[-1] for k,v in best.items()}

def _weight_key(path,category,names):
    n=path.name.lower()
    detected,_,_=catalog.identify(path)
    if detected and not detected.startswith('sr-'):return None
    key=detected or names.get(n)
    stem=re.sub('[^a-z0-9]','',n[:-12])
    if not key:
        if re.fullmatch(r'seedvr2[37]b(sharp)?(?:int8|bf16)(convrot)?',stem):key='sr-seed'+stem[7]
        elif re.fullmatch(r'(seedvr2)?emavaefp16',stem):key='sr-seed-vae'
        elif re.fullmatch(r'relayvsrx[24](lightx2v)?(int8|bf16|fp16)?(convrot)?',stem):key='sr-relay4' if 'x4' in stem else 'sr-relay'
        elif stem=='relayvsrflashvaex4fp32':key='sr-relay4-vae'
        elif stem=='relayvsrflashvaex2fp32':key='sr-relay-vae'
        else:return None
    if key.endswith('-vae') != (category=='vae'):return None
    return key

def _candidates(root,category,names):
    for folder,dirs,files in os.walk(root/category):
        dirs[:]=[d for d in dirs if not d.startswith('.') and not (Path(folder)/d).is_symlink()
                 and not getattr(os.path,'isjunction',lambda p:False)(Path(folder)/d)]
        for name in files:
            n=name.lower()
            if not n.endswith('.safetensors'):continue
            path=Path(folder)/name
            if path.is_symlink():continue
            key=_weight_key(path,category,names)
            if not key:continue
            stem=re.sub('[^a-z0-9]','',n[:-12])
            rel=(Path(folder)/name).relative_to(root)
            try:f=checked_path(root,rel.as_posix())
            except (ValueError,OSError,RuntimeError):continue
            if not usable(f):continue
            preferred=Path(WEIGHTS[key])
            rank=('bf16' in stem,rel.parts[0].lower()!=preferred.parts[0],n!=preferred.name,
                  rel.as_posix().lower()!=preferred.as_posix().lower(),len(rel.parts),rel.as_posix().lower(),rel.as_posix())
            yield key,rank

def pair(root,mode,options,found=None):
    if found is None:found=discover(root)
    return tuple(checked_path(root,options.get(k) or found.get(k) or WEIGHTS[k]) for k in PAIRS[mode])

def field(key,title,default,group,model='',**opts):
    return dict(key=key,field='upscale'+key[0].upper()+key[1:],title=title,default=default,group=group,model=model,**opts)

FIELDS=[
    field('quant','超分精度','int8','模型',SEED,values={'int8':'INT8','bf16':'BF16'}),
    field('scale','倍率',2,'模型',SEED,min=1,max=8,step=.1,slider=True,unit='×'),
    field('detail','细节强度',1,'模型',RELAY,min=0,max=1,step=.01,slider=True),
    field('interval','关键帧间隔',15,'模型',RELAY,min=1,step=1,unit='帧'),
    field('color','色彩校正','lab','模型',SEED,values={'lab':'LAB','wavelet':'Wavelet','adain':'AdaIN','off':'关闭'}),
    field('noise','初始噪声',1,'模型',SEED,min=0,max=2,step=.01,slider=True),
    field('seed','种子',-1,'模型',min=-1,max=4294967295,step=1,hint='-1 随机，输入非负整数固定种子'),
    field('budget','显存预算','auto','性能',memory=True),
    field('batch','每批帧数',17,'性能',SEED,min=1,step=4,automatic=True,hint='自动或 1、5、9、13、17…'),
    field('overlap','时间重叠',2,'性能',SEED,min=0,step=1,hint='单位为潜空间帧，需小于每批的潜空间帧数'),
    field('tile','VAE 分块',0,'性能',SEED,min=64,step=16,automatic=True,unit='px',hint='自动或至少 64 像素，16 的倍数'),
    field('tileOverlap','分块重叠',64,'性能',SEED,min=0,step=8,unit='px',hint='8 的倍数，需小于分块尺寸'),
    field('ram','内存预算','auto','高级',memory=True),
    field('graph','CUDA Graph','auto','高级',values={'auto':'自动','on':'开启','off':'关闭'}),
    field('steps','采样步数',1,'高级',SEED,min=1,step=1,hint='单步模型，增加步数会增加耗时'),
    field('cfg','CFG',1,'高级',SEED,min=1,step=.1,hint='高于 1 时启用额外的引导计算'),
    field('crf','编码 CRF',15,'输出',min=0,max=51,step=1,slider=True,hint='数值越低，压缩损失越小'),
    field('pixFmt','像素格式','yuv420p','输出',values={'yuv420p':'YUV 4:2:0','yuv444p':'YUV 4:4:4'}),
    field('audio','音轨','copy','输出',values={'copy':'保留原声','mute':'静音'}),
]
DEFAULTS={f['field']:f['default'] for f in FIELDS}
LABELS={f['field']:f['title'] for f in FIELDS}

def budget_arg(v):
    if v=='auto':return v
    m=re.fullmatch(r'([0-9]{1,7}(?:\.[0-9]{1,6})?)([mg])i?b',v) if type(v)==str else None
    if not m:raise ValueError('预算需为 auto、GB 或 MB 数值')
    mb=round(float(m[1])*(1024 if m[2]=='g' else 1))
    if not 1<=mb<=1024*1024:raise ValueError('预算超出 Tela 可用范围')
    return str(mb//1024)+'gb' if mb%1024==0 else str(mb)+'mb'

def validate(f,v):
    if f.get('memory'):return budget_arg(v)
    if 'values' in f:
        if type(v)!=str or v not in f['values']:raise ValueError('请检查'+f['title'])
    else:
        if f['step']>=1:
            valid=type(v)==int and v<=f.get('max',2147483647)
        else:
            valid=type(v) in (int,float) and abs(v)<=f.get('max',1e6) and math.isfinite(v)
        if valid and f.get('automatic') and v==0:return v
        if not valid or v<f['min'] or not math.isclose((v-f['min'])/f['step'],round((v-f['min'])/f['step']),rel_tol=0,abs_tol=1e-6):
            raise ValueError('请检查'+f['title']+'的范围和步进')
    return v

def validate_patch(patch):
    for f in FIELDS:
        if f['field'] in patch:validate(f,patch[f['field']])

def params(mode,values,draft=False):
    p={f['key']:validate(f,values.get(f['field' if draft else 'key'],f['default']))
       for f in FIELDS if not f['model'] or f['model']==family(mode)}
    if mode in SEED_WEIGHTS:
        if p['tile'] and p['tileOverlap']>=p['tile']:raise ValueError('分块重叠需小于 VAE 分块尺寸')
        if p['batch'] and p['overlap']>=(p['batch']-1)//4+1:raise ValueError('时间重叠过大，请降低重叠或增加每批帧数')
    else:p['scale']=4 if mode==RELAY4 else 2
    return p

def switches(mode,values):
    p=params(mode,values)
    image=values.get('pro',{}).get('tool') in ('seed','relay')
    if image:p.update(batch=1,overlap=0,interval=1)
    if mode in SEED_WEIGHTS:
        mods=(':quant={quant}:color-fix={color}:batch={batch}:overlap={overlap}'
              ':tile={tile}:tile-overlap={tileOverlap}:noise={noise:g}').format(**p)
    else:mods=':detail={detail:g}:interval={interval}'.format(**p)
    args=['--vram-budget',p['budget'],'--crf',str(p['crf']),'--pix-fmt',p['pixFmt'],'--cuda-graph',p['graph']]
    if image:args=['--vram-budget',p['budget'],'--cuda-graph',p['graph']]
    if p['ram']!='auto':args+=['--ram-budget',p['ram']]
    if p['seed']!=-1:mods+=':seed='+str(p['seed'])
    if mode in SEED_WEIGHTS:
        if p['steps']!=1:args+=['--steps',str(p['steps'])]
        if p['cfg']!=1:args+=['--cfg',str(p['cfg'])]
    return mods,args
