"""Resident Ideogram bridge for the public Tela ABI 5. Isolate CUDA from the UI."""
import ctypes as c
import json
import sys
from pathlib import Path
from PIL import Image

P,I,U,F,D,S=c.c_void_p,c.c_int,c.c_uint64,c.c_float,c.c_double,c.c_char_p
def layout(spec):
    return [(key,typ) for typ,names in spec for key in names.split()]

class Picture(c.Structure):
    _fields_=layout([(P,'rgb'),(I,'width height'),(D,'megapixels'),(U,'window_mask')])

class Inputs(c.Structure):
    _fields_=layout([(P,'guide'),(I,'guide_frames guide_width guide_height'),(F,'guide_fps'),
        (P,'sheet'),(I,'sheet_width sheet_height'),(S,'prompt'),(P,'audio'),
        (I,'samples rate channels width height frames'),(U,'seed'),(S,'request'),
        (c.POINTER(Picture),'sheets'),(I,'sheet_count'),(S,'prompt_neg'),(F,'cfg_scale'),
        (P,'guides'),(I,'guide_count'),(P,'audio_refs'),(I,'audio_ref_count')])

class Outputs(c.Structure):
    _fields_=layout([(P,'frames'),(I,'count width height'),(P,'audio'),(I,'samples rate'),
        (P,'latent'),(c.c_size_t,'length'),(I,'hit'),(D,'encode pack sample decode restore'),
        (P,'step_ms'),(I,'steps'),(c.c_size_t,'peak')])

class Event(c.Structure):
    # Only the common progress prefix is populated by Ideogram.
    _fields_=layout([(I,'stage step steps')])

def emit(msg):
    print('TW_IMAGE '+msg,flush=True)

@c.CFUNCTYPE(None,P,c.POINTER(Event))
def progress(_,ptr):
    e=ptr.contents
    if e.stage==0:emit('encode start')
    elif e.stage==2:emit(f'step 0/{e.steps}')
    elif e.stage==4:
        emit(f'step {e.step+1}/{e.steps}')
    elif e.stage==5:emit('decode start')
    elif e.stage==7:emit('export png')

def load(path):
    dll=c.CDLL(str(path.resolve()))
    def bind(name,result,*args):
        f=getattr(dll,'tela_'+name)
        f.argtypes=args
        f.restype=result
        return f
    if bind('abi_version',I)()!=5:raise RuntimeError('Unsupported ABI')
    for name,cls in [('inputs',Inputs),('outputs',Outputs),('picture',Picture)]:
        if bind(name+'_bytes',c.c_size_t)()!=c.sizeof(cls):raise RuntimeError('Layout mismatch')
    bind('open',P,c.POINTER(S),I)
    bind('set',I,P,c.POINTER(S),I)
    bind('render',I,P,c.POINTER(Inputs),c.POINTER(Outputs))
    bind('close',None,P)
    bind('error',S,P)
    bind('set_progress',None,P,type(progress),P)
    return dll

def run(dll):
    engine=None
    previous=None
    def error():
        raise RuntimeError((dll.tela_error(engine) or b'Tela failed').decode('utf8','replace'))
    emit('ready')
    try:
        for line in sys.stdin:
            job=json.loads(line)
            opts=list(job['options'])
            if opts!=previous:
                values=[v.encode('utf8') for v in opts]
                if engine:values.insert(0,b'reset=on')
                pairs=(S*len(values))(*values)
                if engine:
                    if dll.tela_set(engine,pairs,len(values)):error()
                else:
                    engine=dll.tela_open(pairs,len(values))
                    if not engine:error()
                previous=opts
            dll.tela_set_progress(engine,progress,None)
            refs=job['refs']
            sheets=(Picture*len(refs))()
            buffers=[]
            for idx,path in enumerate(refs):
                with Image.open(path) as img:
                    buf=img.convert('RGB').tobytes()
                    buffers.append(buf)
                    sheets[idx]=Picture(c.cast(S(buf),P),img.width,img.height,0,0)
            inp=Inputs(width=job['width'],height=job['height'],frames=1,seed=job['seed'],
                prompt=job['prompt'].encode('utf8'),prompt_neg=job['negative'].encode('utf8') or None,
                cfg_scale=job['cfg'],sheets=sheets if refs else None,sheet_count=len(refs))
            out=Outputs()
            if dll.tela_render(engine,c.byref(inp),c.byref(out)):error()
            if not out.frames or out.count!=1 or not 0<out.width*out.height<=100000000:
                raise ValueError('Invalid image output')
            image=Image.frombytes('RGB',(out.width,out.height),c.string_at(out.frames,out.width*out.height*3))
            with open(job['dst'],'xb') as output:image.save(output,'PNG')
            emit('done')
    finally:
        if engine:dll.tela_close(engine)

if __name__=='__main__':
    try:
        lib=load(Path(sys.argv[1]))
    except (OSError,AttributeError,RuntimeError):
        emit('unsupported')
    else:
        try:run(lib)
        except Exception as ex:
            emit('error '+str(ex).replace('\n',' '))
            sys.exit(1)
