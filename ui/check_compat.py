"""Model selection and command compatibility without real weights, GPU jobs or live settings."""
import json,tempfile
from pathlib import Path
from unittest.mock import patch
import catalog,compat,server as s
from workspace import blank

def test_preview():
    import io,runtime
    def draw(value):
        cell=f'\x1b[38;2;{value};0;0m\x1b[48;2;0;255;0m▀'.encode()
        return b'\x1b[2A'+cell+b' step 2/6  20.5 s / ~91 s\r\n'+cell+b'\r\n'
    class Partial(io.BytesIO):
        def read1(self,n):return self.read(min(n,11))
    log=io.BytesIO()
    runtime.capture(Partial(b''.join(draw(i) for i in [11,22,33,11,22,33,44])),log,'sample')
    assert [x[1] for x in runtime.recent_frames]==[1,2,3,4] and runtime.frame[1]==4
    assert b'\x1b[38' not in log.getvalue()
    assert s.pro.progress(log.getvalue().decode().replace('\x1b[2A',''),0)=='采样 2/6  约 70 秒'
    assert s.pro.progress('  step 6/6\n  decode  running',0)=='解码'
    runtime.frame=None
    runtime.recent_frames.clear()

def test():
    test_preview()
    legacy=compat.parse_help('usage: tela render --prompt --frames --quant --preview <on|off|linear>\n dit=int8|w4a8 text=int8|nvfp4')
    modern=compat.parse_help('usage: tela render --prompt --frames --quant --preview --metadata --gpu-limit --cuda-graph\n dit=nvfp4|nvfp4a8|int8|bf16|w4a4|w4a8 text=int8|nvfp4|nvfp4a8\ntela serve')
    assert compat.parse_help('error') is None and legacy and modern
    with tempfile.TemporaryDirectory() as root,patch.object(catalog,'MODELS',Path(root)),patch.object(s,'MODELS',Path(root)),patch.object(s,'CAPS',modern):
        def weight(name,header=None):
            path=Path(root)/name
            path.parent.mkdir(parents=True,exist_ok=True)
            blob=json.dumps(header or {}).encode()
            path.write_bytes(len(blob).to_bytes(8,'little')+blob)
            return path
        for k in ('awq','a32','v8','refnv'):
            f=catalog.lib[k]
            weight(catalog.ROOTS[f['kind']]+'/'+f['name'])
        draft=blank('Demo')['draft']
        assert draft['dit']=='refnv' and draft['lora']==''
        weight('diffusion_models/fl/minimax-h3-fl2va-nvfp4.safetensors')
        weight('diffusion_models/minimax-h3-image-nvfp4.safetensors')
        weight('diffusion_models/Ref2VA/studio-v1-int8.safetensors')
        weight('diffusion_models/FL2VA/studio-v1-int8.safetensors')
        weight('diffusion_models/custom.safetensors',{'__metadata__':{'architecture':'minimax_h3_ref2va','quantization':'int4'}})
        weight('diffusion_models/renamed.safetensors',{key+'.weight':{'shape':[5376,width]} for key,width in
                [('video_patch_proj',96),('audio_patch_proj',32),('condition_proj',5120)]})
        weight('diffusion_models/other.safetensors')
        weight('diffusion_models/RelayVSR/relayvsr_x2.safetensors')
        weight('diffusion_models/invalid.safetensors').write_bytes(b'\xff'*20)
        weight('diffusion_models/minimax-h3-fl2va-lora.safetensors')
        weight('loras/series_h3_ref2v_lora.safetensors')
        weight('text_encoders/new_qwen3vl_minimax_h3_int8.safetensors')
        files=s.scan()
        assert all(files[k]['installed'] for k in ['refnv','flnv','imagenv'])
        custom=[f for f in files.values() if not f.get('url')]
        assert len(custom)==6,custom
        assert sorted(f['mode'] for f in custom if f['kind']=='dit')==['','fl','ref','ref']
        assert {f['id'] for f in custom}=={k for k in s.scan() if k.startswith('user')}
        assert next(f for f in custom if f['name']=='custom.safetensors')['quant']=='w4a8'
        draft.update(prompt='Studio',pro={'shots':[dict(frames=120,prompt='Studio')]})
        def build(**engine):return s.build(dict(draft,engine=engine),'sample',files)
        a=build()
        assert a[a.index('--checkpoint')+1].endswith('minimax-h3-ref2va-nvfp4.safetensors')
        assert '--metadata' in a and a[a.index('--preview')+1]=='linear'
        assert build(preview='off')[build(preview='off').index('--preview')+1]=='off'
        overrides={'metadata':'embed','gpu-limit':'80','dit-quant':'nvfp4a8','text-quant':'nvfp4a8'}
        a=build(**overrides)
        assert 'dit=nvfp4a8' in a and 'text=nvfp4a8' in a and 'embed' in a and '--gpu-limit' in a
        with patch.object(s,'CAPS',legacy):
            a=build(**overrides)
            assert '--metadata' not in a and '--gpu-limit' not in a and 'dit=nvfp4a8' not in a
            assert 'text=nvfp4' in a and '--shots' in a and '--checkpoint' in a
            fields={row[0]:row[2] for rows in s.pro.settings(s)['groups'].values() for row in rows}
            assert 'metadata' not in fields and fields['dit-quant']=='int8|w4a8'
        draft.update(mode='text',dit='flnv',pro={},text=next(f['id'] for f in custom if f['kind']=='text'))
        assert 'text=int8' in build()
        a=build(resident='serve')
        assert a[a.index('--preview')+1]=='linear'
        draft.update(mode='ref',dit='flnv')
        try:build()
        except ValueError as e:assert '主模型' in str(e)
        else:raise AssertionError('FL model was accepted as Ref2VA')
    print('PASS: local discovery, NVFP4, custom weights, legacy CLI and preview modes')

if __name__=='__main__':test()
