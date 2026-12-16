"""Curated for Tela 0.5.22. Keep paths in the ComfyUI library read-only."""
from pathlib import Path
import hashlib, re, os

ROOT = Path(__file__).resolve().parents[1]
ENGINE = Path(os.environ.get('TELA_HOME') or ROOT).expanduser().resolve()
MODELS = Path(os.environ.get('TELA_UI_MODELS') or ROOT/'models').expanduser().resolve()
ROOTS = dict(dit='diffusion_models',text='text_encoders',video='vae',audio='vae',lora='loras')
COMFY='Comfy-Org/MiniMax-H3'
INT4='sfumato-ai/MiniMax-H3-INT4'
FLOW='sfumato-ai/AnyFlow2-H3-safetensors'
lib={}
def add(key,kind,title,code,gb,rel,repo=COMFY,mode='',steps=0):
    name=rel.split('/')[-1]+'.safetensors'
    lib[key]=dict(id=key,kind=kind,title=title,code=code,gb=gb,name=name,mode=mode,steps=steps,
                  url=f'https://huggingface.co/{repo}/blob/main/{rel}.safetensors',repo=repo)
add('sing2','dit','Singularity','V2 INT8',20.97,'Minimax-h3_Singularity_ref2va_v2_pruned_int8','WarmBloodAban/Minimax-h3_Singularity','ref')
add('pikaturbo','lora','Pika Flex Turbo','4 步 Ref2VA',3.91,'pika_h3_flex_turbo_4step_ref2va','Pika-Labs/Pika-H3-Flex-Turbo-LoRA','ref',4)
add('sing','dit','Singularity','v1.3 INT8',20.97,'Minimax-h3_Singularity_ref2va_Pruned_v1.3_int8','EllipsesMark/Minimax-h3_Singularity','ref')
for m in ('fl','ref'):
    tag=m+'2va'
    add(m,'dit','MiniMax H3 '+tag.upper(),'INT8',20.97,'diffusion_models/minimax_h3_'+tag+'_pruned_int8_convrot',mode=m)
    add(m+'4','dit','MiniMax H3 '+tag.upper(),'INT4',11.78,'dit/minimax-h3-'+tag+'-int4',INT4,m)
    add('pika'+m,'lora','Pika H3 Flex','v1 '+tag.upper(),1.96,'loras/pika_h3_flex_'+tag+'_v1_bf16',COMFY,m,6)
    base='ref2va' if m=='ref' else 't2va'
    add('flow'+m,'lora','AnyFlow 2.0',base.upper(),2.78,'anyflow2_h3_'+base+'_33b_4step_bf16',FLOW,m,4)
add('l8','lora','LightX2V Turbo','v1.0 FL2VA',1.96,'loras/minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16',COMFY,'fl',8)
add('l4','lora','LightX2V Turbo','v1.0 768p',1.96,'loras/minimax_h3_fl2v_turbo_4step_v1.0_768p_comfyui_bf16',COMFY,'fl',4)
add('lr','lora','LightX2V Turbo','v0.1 Ref2VA',1.96,'loras/minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16',COMFY,'ref',4)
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
def scan():
    data={k:{**v,'installed':False} for k,v in lib.items()}
    names={v['name'].lower():k for k,v in lib.items()}
    for folder in dict.fromkeys(ROOTS.values()):
        root=MODELS/folder
        for f in sorted(root.rglob('*.safetensors')):
            rel=f.relative_to(root).as_posix()
            if (f.name.lower() not in names and not re.search(r'h3|singularity',rel,re.I)) or not f.resolve().is_relative_to(root.resolve()):
                continue
            try:
                size=f.stat().st_size
            except OSError:
                continue
            if not size: continue
            key=names.get(f.name.lower())
            if key and ROOTS[lib[key]['kind']]!=folder: continue
            if not key or data[key]['installed']:
                if folder!='loras': continue
                key='user'+hashlib.sha256(rel.encode()).hexdigest()[:16]
                mode='ref' if 'ref2v' in f.name.lower() else 'fl' if 'fl2v' in f.name.lower() else ''
                match=re.search(r'(\d+)step',f.name,re.I)
                legacy=f.name.lower()=='minimax_h3_fl2v_lightx2v_turbo_4step_v0.1_comfy.safetensors'
                data[key]=dict(id=key,name=f.name,kind='lora',title='LightX2V Turbo' if legacy else f.stem.replace('_',' '),
                    code='v0.1 FL2VA' if legacy else '本机',steps=int(match[1]) if match else 0,mode=mode)
            data[key].update(installed=True,path=str(f),gb=round(size/1e9,2))
    return data
def reference_plan(files):
    preset=ENGINE/'presets'/'default.txt'
    if files['sing2']['installed'] and files['pikaturbo']['installed'] and preset.exists():
        text=preset.read_text(encoding='utf-8-sig')
        if all(files[k]['name'] in text for k in ('sing2','pikaturbo')):
            return 'v2turbo'
    return 'pika'
