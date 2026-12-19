"""Tela model catalog. ComfyUI and Hugging Face are read-only sources."""
from pathlib import Path
import hashlib, re, os, json
from functools import lru_cache,wraps
import threading, stat as filetype

ROOT = Path(__file__).resolve().parents[1]
ENGINE = Path(os.environ.get('TELA_HOME') or ROOT).expanduser().resolve()
MODELS = Path(os.environ.get('TELA_UI_MODELS') or os.environ.get('TELA_MODELS') or ROOT/'models').expanduser().resolve()

_batch=threading.local()

def indexed(fn):
    """Reuse a consistent directory inventory across all pickers in one request."""
    @wraps(fn)
    def wrapper(*args,**kwargs):
        if hasattr(_batch,'rows'):return fn(*args,**kwargs)
        _batch.rows={}
        _batch.stats={}
        try:return fn(*args,**kwargs)
        finally:del _batch.rows,_batch.stats
    return wrapper

def _once(key,read):
    rows=getattr(_batch,'rows',None)
    if rows is None:return tuple(read())
    if key not in rows:rows[key]=tuple(read())
    return rows[key]

@lru_cache(maxsize=4096)
def _listing(folder,mtime,ctime,device,inode):
    # Index only names. Recheck subdirectory stamps and file metadata even when
    # a parent directory did not change (e.g. an in-place weight replacement).
    with os.scandir(folder) as entries:
        return tuple(sorted(e.name for e in entries if e.name.lower().endswith('.safetensors') or e.is_dir(follow_symlinks=False)))

def _tree(root,recursive=True):
    todo=[root]
    while todo:
        folder=todo.pop()
        try:
            info=folder.stat() if folder==root else folder.lstat()
            if not filetype.S_ISDIR(info.st_mode):continue
            if folder!=root and getattr(info,'st_file_attributes',0)&filetype.FILE_ATTRIBUTE_REPARSE_POINT:continue
            names=_listing(folder,info.st_mtime_ns,info.st_ctime_ns,info.st_dev,info.st_ino)
        except OSError:continue
        for name in names:
            f=folder/name
            if not name.lower().endswith('.safetensors'):
                if recursive:todo.append(f)
                continue
            try:
                st=f.lstat()
                if filetype.S_ISDIR(st.st_mode):
                    if recursive:todo.append(f)
                    continue
                link=filetype.S_ISLNK(st.st_mode) or bool(getattr(st,'st_file_attributes',0)&filetype.FILE_ATTRIBUTE_REPARSE_POINT)
                if link:st=f.stat()
                if not filetype.S_ISREG(st.st_mode) or not st.st_size:continue
                if hasattr(_batch,'stats'):_batch.stats[f]=st
                yield f,st,link
            except OSError:continue

def _local_files(root):
    try:base=root.resolve(strict=True)
    except (OSError,RuntimeError):return
    for f,st,link in _tree(root):
        try:
            real=f.resolve(strict=True) if link else base/f.relative_to(root)
            if real.is_relative_to(base):yield f,st,real,link
        except (OSError,RuntimeError):continue

def local_files(root):
    return _once(('files',str(root)),lambda:sorted(_local_files(root),key=lambda row:row[0]))

def clear_index():
    _listing.cache_clear()
    header_info.cache_clear()

def model_roots(primary):
    return iter(_once(('roots',str(primary)),lambda:_model_roots(primary)))

def _model_roots(primary):
    yield primary
    other=os.environ.get('COMFYUI_MODELS','').strip().strip('"\'').strip()
    if other.lower() in ('off','none'):return
    roots=[Path.home()/'ComfyUI'/'models']
    if os.name=='nt':roots.append(Path.home()/'Documents'/'ComfyUI'/'models')
    if other:
        p=Path(other).expanduser()
        if not any((p/k).is_dir() for k in ROOTS.values()):
            p=next((v for v in (p/'models',p/'ComfyUI'/'models') if v.is_dir()),p)
        roots=[p]
    seen={primary.resolve()}
    for p in roots:
        if p.is_dir() and p.resolve() not in seen:
            seen.add(p.resolve())
            yield p.resolve()

# Enabled after probing the local engine. Do not add snapshots to model_roots:
# those directories also feed the temporary ComfyUI tree for resident workers.
HF_ENABLED=False

def hf_hub():
    for key,sub in [('HF_HUB_CACHE',''),('HF_HOME','hub'),('XDG_CACHE_HOME','huggingface/hub')]:
        value=os.environ.get(key,'').strip().strip('"\'').strip()
        if not value:continue
        if key!='XDG_CACHE_HOME' and value.lower() in ('off','none'):return None
        return Path(value).expanduser()/sub
    return Path.home()/'.cache/huggingface/hub'

def hf_snapshots():
    if not HF_ENABLED:return
    try:
        hub=hf_hub()
        if not hub or not hub.is_dir():return
        hub=hub.resolve()
        repos=sorted(hub.glob('models--*'))
    except (OSError,RuntimeError):return
    for repo in repos:
        try:
            if repo.resolve()!=repo:continue
            snaps=repo/'snapshots'
            if not snaps.is_dir() or snaps.resolve()!=snaps:continue
            snap=snaps/'main'
            ref=repo/'refs'/'main'
            if not snap.is_dir() and ref.is_file() and ref.resolve().is_relative_to(repo):
                with ref.open('rb') as f:rev=f.readline(256).decode('ascii').strip()
                if re.fullmatch(r'[A-Za-z0-9_-]+',rev):snap=snaps/rev
            if not snap.is_dir():
                snap=max((v for v in snaps.iterdir() if v.is_dir()),default=None,
                         key=lambda v:(v.stat().st_mtime_ns,v.name))
            if not snap or snap.resolve()!=snap or (snap/'model_index.json').is_file():continue
            yield repo,snap
        except (OSError,RuntimeError,UnicodeError):continue

def hf_assets(folders):
    # Flat Hub snapshots are not arbitrary checkpoints. Only use known weights
    # or files whose tensor headers identify a supported family.
    wanted=set(folders)
    names={v['name'].casefold():ROOTS[v['kind']] for v in lib.values()}
    for repo,snap in _once('snapshots',hf_snapshots):
        source='HuggingFace/'+repo.name[8:].replace('--','/')+'/'
        def entries():
            for folder in sorted(wanted):
                root=snap/folder
                def snapshot_files():
                    if not root.is_dir() or root.resolve()!=root:return
                    if folder in ('vae','controlnet') and (root/'config.json').is_file():return
                    yield from sorted(_tree(root),key=lambda row:row[0])
                for f,st,link in _once(('snapshot',str(root)),snapshot_files):yield folder,f,st,link
            for f,st,link in _once(('flat',str(snap)),lambda:_tree(snap,False)):yield '',f,st,link
        try:
            for folder,f,stat,link in entries():
                try:
                    if link:
                        real=f.resolve(strict=True)
                        if not real.is_relative_to(snap) and not real.is_relative_to(repo/'blobs'):continue
                    if not folder:
                        folder=names.get(f.name.casefold())
                        if not folder:
                            kind=identify(f)[0]
                            folder=ROOTS.get(kind)
                            if kind.startswith('sr-'):folder='vae' if kind.endswith('-vae') else 'diffusion_models'
                            if kind=='taomate':folder='latent_upscale_models'
                        if folder not in wanted:continue
                        rel=f.name
                    else:rel=f.relative_to(snap/folder).as_posix()
                    yield source,folder,rel,f,stat
                except (OSError,RuntimeError):continue
        except (OSError,RuntimeError):continue

def source_prefix(index):
    return index if isinstance(index,str) else 'ComfyUI/' if index else ''

def assets(primary,folders,hf_rows=None):
    seen=set()
    installed=set()
    for index,base in enumerate(model_roots(primary)):
        for folder in dict.fromkeys(folders):
            root=base/folder
            for f,stat,real,_ in local_files(root):
                if real in seen:continue
                seen.add(real)
                installed.add((folder,f.name.casefold()))
                yield index,folder,f.relative_to(root).as_posix(),f,stat
    for entry in hf_assets(folders) if hf_rows is None else hf_rows:
        _,folder,_,f,_=entry
        if folder in folders and (folder,f.name.casefold()) not in installed:yield entry
ROOTS = dict(dit='diffusion_models',extra='diffusion_models',text='text_encoders',video='vae',audio='vae',lora='loras')
COMFY='Comfy-Org/MiniMax-H3'
INT4='sfumato-ai/MiniMax-H3-INT4'
NVFP4='sfumato-ai/MiniMax-H3-NVFP4'
FLOW='sfumato-ai/AnyFlow2-H3-safetensors'
lib={}
def add(key,kind,title,code,gb,rel,repo=COMFY,mode='',steps=0):
    name=rel.split('/')[-1]+'.safetensors'
    lib[key]=dict(id=key,kind=kind,title=title,code=code,gb=gb,name=name,mode=mode,steps=steps,
                  url=f'https://huggingface.co/{repo}/blob/main/{rel}.safetensors',
                  download=f'https://huggingface.co/{repo}/resolve/main/{rel}.safetensors?download=true',repo=repo)
add('sing2','dit','Singularity','V2 INT8',20.97,'Minimax-h3_Singularity_ref2va_v2_pruned_int8','WarmBloodAban/Minimax-h3_Singularity','ref')
add('pikaturbo','lora','Pika Flex Turbo','4 步 Ref2VA',3.91,'pika_h3_flex_turbo_4step_ref2va','Pika-Labs/Pika-H3-Flex-Turbo-LoRA','ref',4)
add('sing','dit','Singularity','v1.3 INT8',20.97,'Minimax-h3_Singularity_ref2va_Pruned_v1.3_int8','EllipsesMark/Minimax-h3_Singularity','ref')
for m in ('fl','ref'):
    tag=m+'2va'
    add(m,'dit','MiniMax H3 '+tag.upper(),'INT8',20.97,'diffusion_models/minimax_h3_'+tag+'_pruned_int8_convrot',mode=m)
    add(m+'4','dit','MiniMax H3 '+tag.upper(),'INT4',11.78,'dit/minimax-h3-'+tag+'-int4',INT4,m)
    add(m+'nv','dit','MiniMax H3 '+tag.upper(),'NVFP4',12.83,'dit/minimax-h3-'+tag+'-nvfp4',NVFP4,m)
    add('pika'+m,'lora','Pika H3 Flex','v1 '+tag.upper(),1.96,'loras/pika_h3_flex_'+tag+'_v1_bf16',COMFY,m,6)
    base='ref2va' if m=='ref' else 't2va'
    add('flow'+m,'lora','AnyFlow 2.0',base.upper(),2.78,'anyflow2_h3_'+base+'_33b_4step_bf16',FLOW,m,4)
add('l8','lora','LightX2V Turbo','v1.0 FL2VA',1.96,'loras/minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16',COMFY,'fl',8)
add('l4','lora','LightX2V Turbo','v1.0 768p',1.96,'loras/minimax_h3_fl2v_turbo_4step_v1.0_768p_comfyui_bf16',COMFY,'fl',4)
add('lr','lora','LightX2V Turbo','v0.1 Ref2VA',1.96,'loras/minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16',COMFY,'ref',4)
add('imagenv','extra','MiniMax H3 Image','NVFP4',12.83,'dit/minimax-h3-image-nvfp4',NVFP4)
add('awq','text','Qwen3-VL 32B','NVFP4 AWQ',15.69,'text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq')
add('te4','text','Qwen3-VL 32B','INT4 W4A8',14.73,'text_encoders/qwen3vl_32b_minimax_h3_int4',INT4)
add('te8','text','Qwen3-VL 32B','INT8',27.14,'text_encoders/qwen3vl_32b_minimax_h3_int8_convrot')
add('v8','video','H3 Video VAE','INT8',2.81,'vae/minimax_h3_video_vae_int8_convrot')
add('v16','video','H3 Video VAE','FP16',5.21,'vae/minimax_h3_video_vae_fp16')
add('a32','audio','H3 Audio VAE','FP32',0.61,'vae/minimax_h3_audio_vae_fp32')
# The UI prefers Pika for a new draft when its files are installed.
plans=[
 ('v2turbo','Singularity V2 × Pika Turbo','多参考','Ref2VA','sing2','pikaturbo',4,'euler',1,0),
 ('pika','Singularity v1.3 × Pika','多参考','原版方案','sing','pikaref',6,'lcm',1,0),
 ('lightref','Singularity × LightX2V','多参考','Singularity 推荐','sing','lr',4,'euler',1,3),
 ('flow','AnyFlow 2.0','文生视频','Tela 预设','fl','flowfl',4,'euler',1,1),
 ('flowref','AnyFlow 2.0','多参考','Tela 预设','sing','flowref',4,'euler',1,2),
 ('light','LightX2V Turbo','文生视频 首尾帧','本机搭配','fl','l8',8,'euler',1,3),
 ('light4','LightX2V Turbo','文生视频 首尾帧','本机搭配','fl','l4',4,'euler',1,4),
 ('base','MiniMax H3','文生视频 首尾帧','基础模型','fl','',32,'euler',4.5,5),
 ('baseref','MiniMax H3','多参考','基础模型','ref','',32,'euler',4.5,6)]
PLANS=[dict(id=i,title=t,desc=d,tag=g,dit=b,lora=l,steps=s,sampler=a,cfg=c,art=r) for i,t,d,g,b,l,s,a,c,r in plans]
def precision(name):
    text=name.lower()
    for token,quant in [('nvfp4a8','nvfp4a8'),('nvfp4','nvfp4'),('w4a16','w4a16'),('w4a4','w4a4'),
                        ('w4a8','w4a8'),('int4','w4a8'),('int8','int8'),('bf16','bf16'),('fp16','fp16'),('fp32','fp32')]:
        if token in text:return quant
    return ''

@lru_cache(maxsize=8192)
def header_info(path,mtime,size,device=None,inode=None,ctime=None):
    # Bound the read and retain only the classification. Never load tensor data.
    try:
        with path.open('rb') as f:
            n=int.from_bytes(f.read(8),'little')
            if not 2<=n<=min(size-8,4*1024*1024):return '','',''
            tensors=json.loads(f.read(n))
        if not isinstance(tensors,dict):return '','',''
        meta=tensors.pop('__metadata__',{})
        tags=' '.join(str(v) for k,v in meta.items() if k.lower() in
             ('architecture','modelspec.architecture','base_model','model_type','model_name','ss_base_model_version','quantization','model_variant','mode'))[:4096]
        if all(any(k.endswith('spatial_residual.'+part+'.weight') for k in tensors) for part in ('depthwise','pointwise')):
            return 'taomate',tags,''
        if 'minimax_h3_video_vae' in meta:return 'video','',''
        if 'minimax_h3_audio_vae' in meta:return 'audio','',''
        def has(key,shape):
            return any(k.endswith(key) and isinstance(v,dict) and v.get('shape')==shape for k,v in tensors.items())
        def shape(key):
            return next((v.get('shape') or [] for k,v in tensors.items() if k.endswith(key) and isinstance(v,dict)),[])
        if has('embed_image_indicator.weight',[2,4608]) and has('input_proj.weight',[4608,128]):
            return 'extra','ideogram',precision(tags) or ('int8' if any(v.get('dtype')=='I8' for v in tensors.values()) else '')
        channels=shape('lq_proj_in.conv1.weight')
        if len(channels)>1 and channels[1] in (192,768) and shape('lq_proj_in.conv2.weight'):
            return 'sr-relay4' if channels[1]==768 else 'sr-relay','',''
        if shape('condition_rgb_projection.weight') and shape('lr_encoder.layers.0.weight'):
            factor=json.loads(meta.get('config','{}')).get('upscale_factor')
            if factor in (2,4):return 'sr-relay4-vae' if factor==4 else 'sr-relay-vae','',''
        dims=shape('blocks.0.attn.proj_qkv.vid.weight')
        if len(dims)==2 and shape('blocks.0.attn.proj_qkv.txt.weight'):
            return 'sr-seed7' if dims[1]==3072 else 'sr-seed3','',''
        if has('decoder.conv_in.weight',[512,16,3,3,3]) and has('decoder.conv_out.weight',[3,128,3,3,3]) and shape('decoder.mid_block.attentions.0.to_q.weight'):
            return 'sr-seed-vae','',''
        # Mirror the H3 checkpoint probe, including the Diffusers layout.
        block=any(k.endswith(('blocks.0.attn.qkv_proj.weight','blocks.0.attn.qkv_proj.q_weight',
                              'transformer_blocks.0.attn.to_qkv.weight')) for k in tensors)
        audio=any(k.endswith(('audio_patch_proj.weight','audio_proj_in.weight')) for k in tensors)
        if block and not audio:return 'extra','h3-image',precision(tags)
        if re.search(r'ideogram',tags,re.I):return 'extra','ideogram',precision(tags)
        # H3 video has an audio stream. Image-only H3 weights do not.
        is_h3=has('audio_patch_proj.weight',[5376,32]) and has('video_patch_proj.weight',[5376,96]) and has('condition_proj.weight',[5376,5120])
        if not is_h3 and not block and not re.search(r'minimax[-_ ]?h3',tags,re.I):return '','',''
        if re.search(r'h3[-_ ]?image|viggle|remake',tags,re.I):return 'extra',tags,precision(tags)
        if any('lora_' in k.lower() for k in tensors):return 'lora',tags,''
        quant=precision(tags)
        if not quant:
            for k,v in tensors.items():
                if k.endswith('blocks.0.mlp.fc1.weight') and isinstance(v,dict):
                    quant={'I8':'int8','BF16':'bf16'}.get(v.get('dtype'),'')
                    break
        return 'dit',tags,quant
    except (OSError,ValueError,TypeError,AttributeError,RecursionError):return '','',''

def identify(path,stat=None):
    try:
        path=Path(path)
        stat=stat or getattr(_batch,'stats',{}).get(path) or path.stat()
        return header_info(path,stat.st_mtime_ns,stat.st_size,stat.st_dev,stat.st_ino,stat.st_ctime_ns)
    except OSError:return '','',''

def family(path):
    kind,tags,_=identify(path)
    if kind=='dit':return 'h3'
    if kind=='taomate' or kind.startswith('sr-'):return kind
    for clue in (tags,Path(path).stem):
        if re.search('ideogram',clue,re.I):return 'ideogram'
        if re.search('h3[-_ ]?image',clue,re.I):return 'image'
        if re.search('viggle|remake',clue,re.I):return 'remake'
    return ''

def local_model(f,folder,rel,stat):
    label=f.stem
    kind,tags,q='','',''
    if folder=='loras':
        kind='lora'
        _,tags,q=identify(f,stat)
    elif folder=='text_encoders':kind='text'
    else:
        kind,tags,q=identify(f,stat)
        if folder=='diffusion_models':
            if kind not in ('dit','extra'):
                kind='extra' if re.search(r'viggle|ideogram|h3[-_ ]?image',label,re.I) else 'dit'
        elif folder=='vae' and kind not in ('video','audio'):
            kind='audio' if 'audio' in label.lower() else 'video'
    mode=''
    if kind in ('','dit','lora'):
        for source in (tags,label,rel):
            if re.search(r'ref2va?',source,re.I):mode='ref';break
            if re.search(r'(?:fl|t)2va?',source,re.I):mode='fl';break
    quant=q or precision(label)
    code=quant.upper() or '本地'
    if kind=='dit':code={'ref':'Ref2VA','fl':'FL2VA','':'H3'}[mode]+' '+code
    match=re.search(r'(\d+)step',label,re.I)
    if label.lower()=='minimax_h3_fl2v_lightx2v_turbo_4step_v0.1_comfy':
        label,code='LightX2V Turbo','v0.1 FL2VA'
    suggested=bool(tags or re.search(r'h3|singularity|ref2va|fl2va',rel,re.I))
    return dict(suggested=suggested,kind=kind,title=label,code=code,mode=mode,quant=quant,steps=int(match[1]) if match else 0)

@indexed
def scan():
    data={k:{**v,'installed':False,'quant':precision(v['name'])} for k,v in lib.items()}
    names={v['name'].lower():k for k,v in lib.items()}
    from collections import Counter
    entries=list(assets(MODELS,ROOTS.values()))
    counts=Counter((folder,f.name.casefold()) for _,folder,_,f,_ in entries)
    for index,folder,rel,f,stat in entries:
        key=names.get(f.name.lower())
        # Ambiguous catalog aliases cannot identify a particular file in old drafts.
        if counts[folder,f.name.casefold()]>1:key=None
        if not key or ROOTS[lib[key]['kind']]!=folder or data[key]['installed']:
            info=local_model(f,folder,rel,stat)
            identity=rel if folder=='loras' else folder+'/'+rel
            if index:identity=(index if isinstance(index,str) else 'comfy/')+folder+'/'+rel
            key='user'+hashlib.sha256(identity.encode()).hexdigest()[:16]
            data[key]=dict(id=key,name=f.name,**info)
        if folder=='diffusion_models':
            detected,_,q=identify(f)
            data[key]['family']=family(f)
            if detected in ('extra','dit'):data[key]['kind']=detected
            if q:data[key]['quant']=q
        data[key].update(installed=True,path=str(f),relative=source_prefix(index)+folder+'/'+rel,gb=round(stat.st_size/1e9,2))
    # Distinguish duplicate filenames in the model picker as well as the library.
    seen={}
    for item in data.values():
        if item['installed']:seen.setdefault(item['name'].lower(),[]).append(item)
    for group in seen.values():
        if len(group)>1:
            for item in group:item['title']=str(Path(item['relative']).with_suffix('')).replace('\\','/')
    return data

def is_blackwell(gpu='',cc=None):
    if cc is not None:
        try:return float(cc)>=10.0
        except (TypeError,ValueError):pass
    if not gpu or gpu=='本机 GPU':return None
    return bool(re.search(r'\b(?:RTX\s*(?:50\d\d|PRO\s*\d+\s*Blackwell)|B[12]00|GB\d+)\b|Blackwell',gpu,re.I))

def default_lora_mode(dit):
    if not dit:return 'branch'
    return 'fold' if dit.get('quant') in ('int8','bf16') or 'int8' in dit.get('name','').lower() else 'branch'

def installed_defaults(files,blackwell=None):
    selection=dict(text='',audio='',video='')
    all_files=files
    files={k:f for k,f in files.items() if f.get('suggested',True)}
    for kind in ('dit','text','video','audio'):
        for key,f in files.items():
            if f['installed'] and f['kind']==kind and (kind!='dit' or f['mode']=='ref'):
                selection[kind]=key
                break
    # Prefer INT4 W4A8 over NVFP4 AWQ on non-Blackwell GPUs to avoid BF16 fallback dequant.
    if blackwell is False:
        te=next((k for k,f in files.items() if f['installed'] and f['kind']=='text' and f.get('quant')=='w4a8'),None)
        if te:selection['text']=te
    if files['sing']['installed']:selection['dit']='sing'
    if 'dit' not in selection:
        fl=next((k for k,f in files.items() if f['installed'] and f['kind']=='dit' and f['mode']=='fl'),None)
        if fl:selection.update(dit=fl,mode='text')
        else:
            generic=next((k for k,f in files.items() if f['installed'] and f['kind']=='dit' and not f['mode']),None)
            if not generic:
                unknown=[k for k,f in all_files.items() if f['installed'] and f['kind']=='dit'
                         and not re.search(r'seedvr|relayvsr|upscaler',f['name'],re.I)]
                if len(unknown)==1:generic=unknown[0]
            if generic:selection['dit']=generic
    if 'dit' in selection:
        selection['loraMode']=default_lora_mode(all_files.get(selection['dit']))
    if 'dit' in selection and ('mode' in selection or not files['pikaref']['installed']):
        selection.update(lora='',steps=32,cfg=4.5,sampler='euler',shift='12/3',schedule=False)
    return selection

def reference_plan(files):
    preset=ENGINE/'presets'/'default.txt'
    if files['sing2']['installed'] and files['pikaturbo']['installed'] and preset.exists():
        text=preset.read_text(encoding='utf-8-sig')
        if all(files[k]['name'] in text for k in ('sing2','pikaturbo')):
            return 'v2turbo'
    return 'pika'
