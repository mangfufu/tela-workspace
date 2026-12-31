"""Detect optional features from the installed Tela binary, independent of version strings."""
import re, subprocess

# Tela accepts some core flags (e.g. --video-vae and --spark) that aren't listed
# in help. Only negotiate optional switches that are advertised by the CLI.
OPTIONAL=frozenset('prompt-neg metadata video-codec video-preset preview preview-scale spectral cuda-graph swiglu-quant spark-reblock-reuse gpu-limit ram-budget crf pix-fmt ref-cache qkv-chunk preload-codecs refiner-residency spill-dir'.split())
QUANTS={'dit-quant':'dit','text-quant':'text','attn':'attn','attn-dense':'attn-dense',
        'attn-sparse':'attn-sparse','vae-video-enc':'vae-video-enc','vae-video-dec':'vae-video-dec'}
VERSION=re.compile(r'(?<![\w.])v?(\d+)\.(\d+)\.(\d+)(?![\w.\-+])')
DEFAULT_START_FREE='on'

def version_at_least(s,minimum):
    match=VERSION.search(getattr(s,'VERSION','') or '')
    return bool(match and tuple(map(int,match.groups()))>=minimum)

def parse_help(text):
    if not re.search(r'\btela(?:\.exe)?\s+render\b',text,re.I) or '--frames' not in text:
        return None
    flags=set(re.findall(r'--([a-z][a-z0-9-]*)',text))
    quant={k:v.split('|') for k,v in re.findall(
        r'(?:^|\s)(dit|text|attn(?:-dense|-sparse)?|vae-video-(?:enc|dec))=([a-z0-9:]+(?:\|[a-z0-9:]+)*)',text)}
    features=set()
    if ':sigma=' in text and ':blocks=' in text:features.add('lora-gates')
    if 'HF_HUB_CACHE' in text:features.add('hf-cache')
    if re.search(r'TaoMate|latent-upscaler[^\n]*denoise=',text,re.I):features.update(('taoSteps','taoDenoise'))
    if re.search(r'--spectral[^\n]*\bspeed\b',text,re.I):features.add('spectral-speed')
    if re.search(r'--step-cache[^\n]*liteca',text,re.I):features.add('liteca')
    if re.search(r'per.request[^\n]*lora|lora[^\n]*per.request',text,re.I):features.add('serve-lora')
    return dict(flags=flags,quant=quant,features=features,serve=bool(re.search(r'\btela(?:\.exe)?\s+serve\b',text,re.I)))

def probe(exe):
    try:
        result=subprocess.run([str(exe),'--help'],cwd=exe.parent.parent,stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,timeout=8,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        return parse_help(result.stdout.decode('utf8','replace'))
    except (OSError,subprocess.TimeoutExpired):
        return None

def supports(s,key):
    caps=getattr(s,'CAPS',None)
    if caps and key in caps.get('features',()):return True
    if key=='lora-gates':return version_at_least(s,(0,6,3))
    if key=='serve-image-preview':return version_at_least(s,(0,6,3)) and supports(s,'resident')
    if key in ('image-vae','plato-key','dwd-adapter','preset','capture-hessians'):
        return key in caps['flags'] if caps else version_at_least(s,(0,5,24))
    if key=='strict-fastpath':
        return key in caps['flags'] if caps else version_at_least(s,(0,5,25))
    if key=='hf-cache':
        return 'hf-cache' in caps.get('features',()) if caps else version_at_least(s,(0,5,25))
    if key in ('latentChain','prefix-noise-aug','latentOutput','extendEnd','anchorEnd'):return version_at_least(s,(0,6,0))
    if key in ('latentSampler','sameSizeRefine'):return version_at_least(s,(0,5,26))
    if key=='start-free':
        return supports(s,'resident') and (version_at_least(s,(0,5,26)) or bool(caps and key in caps['flags']))
    if key in ('serve-preview','idle-unload-seconds'):
        return version_at_least(s,(0,5,26)) and supports(s,'resident')
    if key=='preview-image':return supports(s,'preview')
    if key in ('taoSteps','taoDenoise','spectral-speed','liteca'):
        return version_at_least(s,(0,5,24))
    if caps is None:
        if key in ('video-codec','video-preset'):return version_at_least(s,(0,5,24))
        # On a failed probe avoid adding newer flags for unknown older builds.
        if key=='metadata':return version_at_least(s,(0,5,22))
        if key in ('spectral','serve-lora'):return version_at_least(s,(0,5,23))
        return True
    if key in ('step-cache','step-cache-thresh','spark'):
        # These switches are documented from 0.5.22 onward even when omitted from short help.
        return key in caps['flags'] or version_at_least(s,(0,5,22))
    if key in ('resident','port'):return caps['serve']
    if key=='serve-lora':return caps['serve'] and version_at_least(s,(0,5,23))
    if key=='preview-scale' and 'preview' not in caps['flags']:return False
    if key in OPTIONAL:return key in caps['flags']
    if key in QUANTS:return 'quant' in caps['flags'] and (not caps['quant'] or QUANTS[key] in caps['quant'])
    return True

IMAGE_TOOLS=('ideogram','image','still')

# One source for the picker, presets and command checks. The first family
# is the default for unclassified checkpoints, not a requirement.
H3_MODES={'ref':('ref',),'text':('fl','ref'),'frames':('fl','ref'),'dub':('ref',),'extend':('fl',)}

def h3_family(mode,tool,checkpoint):
    families=H3_MODES[mode]
    family=checkpoint.get('mode')
    return family if family in families else families[0]

def check_fold(dit):
    if dit.get('quant') in ('int4','w4a4','w4a8','nvfp4','nvfp4a8'):
        raise ValueError('INT4 和 NVFP4 底模不支持 Fold，请使用 Branch')

def resident_pro(s,pro):
    # Match the transport that actually exists. Empty draft fields have no effect.
    active={k for k,v in pro.items() if v not in (None,'',[],{},False)}
    if version_at_least(s,(0,5,24)):
        if any(int(pro.get(k) or 0)>256 for k in ('feather','grow')) or pro.get('hessians')=='on':return False
        if 'shots' in active and not supports(s,'serve-preview'):return False
        if active & {'plato-key','dwd-adapter','preset','rawRequest','nativeFrom','previewPath','latentCanvas'}:return False
        if pro.get('tool') in ('refmod','wav','seed','relay'):return False
        if pro.get('tool') in ('quantize','request') or (pro.get('tool')=='ideogram' and pro.get('area')):return False
        return not pro.get('extraLoras') or supports(s,'serve-lora')
    return not pro.get('tool') and active <= ({'spectral','first','last'} if version_at_least(s,(0,5,23)) else {'spectral'})

def options(s,key,choices):
    if not supports(s,key):return []
    caps=getattr(s,'CAPS',None)
    known=caps['quant'].get(QUANTS.get(key)) if caps else None
    return [v for v in choices if not known or v in known]

def settings_groups(s,groups):
    result={}
    for name,rows in groups.items():
        result[name]=[]
        for key,title,kind,hint in rows:
            if not supports(s,key):continue
            if key=='step-cache' and not supports(s,'liteca'):kind=kind.replace('|liteca','')
            if key=='spectral' and supports(s,'spectral-speed'):hint='on:0.65@0,1.0@2 / speed:0.65@0,1.0@2'
            if key in QUANTS:
                choices=options(s,key,kind.split('|'))
                if not choices:continue
                # The UI distinguishes an enum from a text field using "|".
                if len(choices)==1:choices.insert(0,'')
                kind='|'.join(choices)
            result[name].append((key,title,kind,hint))
    return result

def quant_arg(s,args,part,value):
    if not value:return
    key={'text':'text-quant','dit':'dit-quant'}.get(part,part)
    if options(s,key,[value]):args.extend(['--quant',part+'='+value])
