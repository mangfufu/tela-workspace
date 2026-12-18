"""Detect optional features from the installed Tela binary, independent of version strings."""
import re, subprocess

# Tela accepts some core flags (e.g. --video-vae and --spark) that aren't listed
# in help. Only negotiate optional switches that are advertised by the CLI.
OPTIONAL=frozenset('prompt-neg metadata video-codec video-preset preview preview-scale spectral cuda-graph swiglu-quant spark-reblock-reuse gpu-limit ram-budget crf pix-fmt ref-cache qkv-chunk preload-codecs refiner-residency spill-dir'.split())
QUANTS={'dit-quant':'dit','text-quant':'text','attn':'attn','attn-dense':'attn-dense',
        'attn-sparse':'attn-sparse','vae-video-enc':'vae-video-enc','vae-video-dec':'vae-video-dec'}
VERSION=re.compile(r'(?<![\w.])v?(\d+)\.(\d+)\.(\d+)(?![\w.\-+])')

def version_at_least(s,minimum):
    match=VERSION.search(getattr(s,'VERSION','') or '')
    return bool(match and tuple(map(int,match.groups()))>=minimum)

def parse_help(text):
    if not re.search(r'\btela(?:\.exe)?\s+render\b',text,re.I) or '--frames' not in text:
        return None
    flags=set(re.findall(r'--([a-z][a-z0-9-]*)',text))
    quant={k:v.split('|') for k,v in re.findall(
        r'(?:^|\s)(dit|text|attn(?:-dense|-sparse)?|vae-video-(?:enc|dec))=([a-z0-9:]+(?:\|[a-z0-9:]+)*)',text)}
    return dict(flags=flags,quant=quant,serve=bool(re.search(r'\btela(?:\.exe)?\s+serve\b',text,re.I)))

def probe(exe):
    try:
        result=subprocess.run([str(exe),'--help'],cwd=exe.parent.parent,stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,timeout=8,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        return parse_help(result.stdout.decode('utf8','replace'))
    except (OSError,subprocess.TimeoutExpired):
        return None

def supports(s,key):
    caps=getattr(s,'CAPS',None)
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
    if key=='serve-lora':return caps['serve'] and ('spectral' in caps['flags'] or version_at_least(s,(0,5,23)))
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

def resident_pro(s,pro):
    # The HTTP service omits :ref overlays from its startup options.
    if any(row.get('load') not in ('fold','branch') for row in pro.get('extraLoras',[])):
        return False
    if pro.get('tool') in IMAGE_TOOLS:
        if not version_at_least(s,(0,5,24)):return False
        allowed={'tool','checkpoint','extraLoras','spectral','shift','knots','guidance','slg','negative'}
        if pro['tool']=='ideogram':allowed.update(('snapback','pictureVae','pictureText','pictureLora','pictureLoras','pictureStrength','pictureQuant','canvas','mask','invert','grow','feather','denoise','diff-diffusion'))
        if any(int(pro.get(k) or 0)>256 for k in ('feather','grow')):return False
        return all(k in allowed or not v for k,v in pro.items())
    allowed={'spectral'}
    if version_at_least(s,(0,5,24)) and supports(s,'serve-lora'):
        allowed.add('extraLoras')
    if version_at_least(s,(0,5,23)):
        allowed.update(('first','last'))
    return set(pro)<=allowed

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
