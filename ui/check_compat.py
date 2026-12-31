"""Model selection and command compatibility without real weights, GPU jobs or live settings."""
import io,json,tempfile
from pathlib import Path
from unittest.mock import patch
import catalog,compat,server as s
from workspace import blank

def test_serve_port():
    import host,runtime,socket,errno
    if not host.LINUX:return
    with socket.socket() as server:
        server.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        server.bind(('127.0.0.1',0))
        address=server.getsockname()
        server.listen()
        try:runtime.check_serve_port(address[1])
        except OSError as exc:assert exc.errno==errno.EADDRINUSE
        else:raise AssertionError('Live listener accepted')
        with socket.create_connection(address,timeout=3) as client:
            conn,_=server.accept()
            conn.close()
            assert client.recv(1)==b''
    runtime.check_serve_port(address[1])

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
    # Verify mid-line carriage-return HUD redraws collapse cleanly.
    hud=io.BytesIO()
    runtime.capture(Partial(b'loading 1/50\rloading 2/50\rloading 50/50\ndone 6/6\n'),hud,'hud')
    assert hud.getvalue()==b'loading 50/50\ndone 6/6\n',hud.getvalue()
    runtime.frame=None
    runtime.recent_frames.clear()

def test_upscale_paths():
    import upscale as sr
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        def put(rel,data=b'weight'):
            f=root/rel
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(data)
            return f
        old=put('SEEDVR2/ema_vae_fp16.safetensors')
        model=put('diffusion_models/nested/SeedVR2-3B-INT8.safetensors')
        assert 'sr-seed-vae' not in sr.discover(root)
        put('diffusion_models/ema_vae_fp16.safetensors')
        assert 'sr-seed-vae' not in sr.discover(root)
        put(sr.WEIGHTS['sr-seed-vae'],b'')
        new=put('vae/more/ema_vae_fp16.safetensors')
        assert sr.pair(root,'seedvr2-3b',{})==(model,new)
        standard=put('vae/ema_vae_fp16.safetensors')
        assert sr.pair(root,'seedvr2-3b',{})==(model,standard)
        alt=put('other/custom.safetensors')
        assert sr.pair(root,'seedvr2-3b',{'sr-seed-vae':'other/custom.safetensors'})==(model,alt)
        relay=put('upscale_models/sub/'+Path(sr.WEIGHTS['sr-relay']).name)
        vae=put('vae/'+Path(sr.WEIGHTS['sr-relay-vae']).name)
        assert sr.pair(root,'relayvsr',{})==(relay,vae)
        put('diffusion_models/seedvr2_7b_fp8.safetensors')
        assert 'sr-seed7' not in sr.discover(root)
        with tempfile.TemporaryDirectory() as fallback,patch.dict('os.environ',COMFYUI_MODELS=fallback):
            ff=Path(fallback)/'diffusion_models'/'sub'/'relayvsr_x4_lightx2v_bf16.safetensors'
            ff.parent.mkdir(parents=True)
            ff.write_bytes(b'model')
            four=put(sr.WEIGHTS['sr-relay4-vae'])
            assert sr.pair(root,sr.RELAY4,{})==(ff,four)
            assert sr.params(sr.RELAY4,{})['scale']==4 and sr.family(sr.RELAY4)==sr.RELAY
            assert sr.model_arg(root,ff)==ff.as_posix()
            assert sr.model_arg(root,four)==sr.WEIGHTS['sr-relay4-vae']
        for name in ['../outside.safetensors','x:vae=y.safetensors','bad.exe']:
            try:sr.checked_path(root,name)
            except ValueError:continue
            raise AssertionError(name)

def test_workers():
    from unittest.mock import Mock
    import runtime
    a,b=Mock(),Mock()
    a.poll.return_value=b.poll.return_value=None
    with patch.object(runtime,'worker',a),patch.object(runtime,'signature',('video',)),patch.object(runtime,'_parked',{}),patch.object(runtime,'_slot','h3'):
        runtime.select_slot('ideogram')
        assert runtime.loaded() and runtime.worker is None
        runtime.worker=b
        runtime.signature=('picture',)
        runtime.select_slot('h3')
        assert runtime.worker is a and runtime.signature==('video',)
        job={}
        runtime.cancel(job,a)
        assert job['cancel'] and not a.terminate.called and not b.terminate.called
        runtime.cancel(job,a)
        runtime.cancel({},b)
        assert runtime.loaded() and not a.terminate.called and not b.terminate.called
        single=Mock()
        single.poll.return_value=None
        job={}
        runtime.cancel(job,single)
        runtime.cancel(job,single)
        single.terminate.assert_called_once()
        runtime.release()
        assert a.terminate.called and b.terminate.called and not runtime.loaded()

def test_0526():
    import runtime
    from types import SimpleNamespace
    from PIL import Image
    env=SimpleNamespace(VERSION='0.5.26',MODELS=Path.cwd())
    opts={'resident':'serve','preview':'linear','idle-unload-seconds':'30'}
    j=dict(params=dict(engine=opts,prompt='sample',mode='text',pro={}))
    args=['tela','render','--preview','linear:fps=6','-o','out.mp4']
    assert runtime.use_service(j,env,True)
    _,launch,body=runtime.serve_plan(env,j,args)
    assert '--start-free' in launch and launch[launch.index('--idle-unload-seconds')+1]=='30'
    assert body['preview']=='linear:fps=6'
    opts['start-free']='off'
    assert runtime.serve_plan(env,j,args)[1]==[v for v in launch if v!='--start-free']
    opts['start-free']='on'
    assert runtime.serve_plan(env,j,args)[1]==launch
    assert runtime.serve_plan(env,j,[*args[:3],'off',*args[-2:]])[1]==launch
    j['params']['pro']['shots']=[dict(prompt='test',frames=22)]
    _,_,body=runtime.serve_plan(env,j,args[:-2]+['--shots','@film.json']+args[-2:])
    assert 'prompt' not in body and body['shots'][0]['frames']==22
    assert not runtime.shot_paths_supported(env,['--shots','@film.json','--checkpoint',str(Path.cwd()/'sub'/'a.bin')])
    j['params']['pro']={'tool':'still'}
    assert not runtime.use_service(j,env,True)
    j['params']['pro']={}
    env.VERSION='0.5.25'
    assert not runtime.use_service(j,env,True) and not compat.supports(env,'idle-unload-seconds')
    assert '--start-free' not in runtime.serve_plan(env,j,args)[1]
    env.CAPS=compat.parse_help('tela render --frames\ntela serve --start-free')
    assert '--start-free' in runtime.serve_plan(env,j,args)[1]
    png=io.BytesIO()
    Image.new('RGB',(16,16),'blue').save(png,'PNG')
    runtime.publish_png('demo',1,png.getvalue())
    assert Image.open(io.BytesIO(runtime.frame[2])).format=='JPEG'
    runtime.clear_preview()

def test_0525():
    import os,runtime,upscale
    from unittest.mock import Mock
    cli='usage: tela render --frames --cuda-graph'
    current=compat.parse_help(cli+' --strict-fastpath [on|off] HF_HUB_CACHE')
    job={'params':{'engine':{'strict-fastpath':'on'}}}
    with patch.dict(os.environ,{'TELA_STRICT_FASTPATH':'0'}):
        for caps,enabled in ((None,False),(compat.parse_help(cli),False),(current,True)):
            with patch.object(s,'CAPS',caps):
                groups=compat.settings_groups(s,s.pro.GROUPS)
                assert any(f[0]=='strict-fastpath' for group in groups.values() for f in group)==enabled
                assert runtime.env_for(s,job)['TELA_STRICT_FASTPATH']==str(int(enabled))
                assert compat.supports(s,'hf-cache')==enabled
                assert runtime.env_for(s,{'params':{}})['TELA_STRICT_FASTPATH']=='0'
    with patch('http.client.HTTPConnection') as http,patch.object(runtime,'_slot','ideogram'),patch.object(runtime,'_parked',{}):
        assert runtime.performance() is None and not http.called
        proc=Mock(tela_port=1234,auth='test')
        proc.poll.return_value=None
        runtime._parked['h3']=(proc,None)
        res=http.return_value.getresponse.return_value
        res.status=200
        res.read.return_value=b'{"perf":{"count":4},"other":"ignore"}'
        assert runtime.performance()=={'count':4}
        http.return_value.request.assert_called_with('GET','/health',headers={'Authorization':'Bearer test'})
        http.return_value.getresponse.side_effect=TimeoutError()
        assert runtime.performance() is None
    with tempfile.TemporaryDirectory() as tmp,patch.object(catalog,'HF_ENABLED',True),patch.dict(os.environ,{'HF_HUB_CACHE':tmp,'COMFYUI_MODELS':'off'}):
        hub=Path(tmp).resolve()
        primary=hub/'primary'
        repo=hub/'models--org--example'
        snap=repo/'snapshots'/'abc'
        def put(path,data=b'x'):
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(data)
            return path
        put(repo/'refs'/'main',b'abc\n')
        put(repo/'snapshots'/'other'/'loras'/'old.safetensors')
        put(snap/'model.safetensors')
        put(snap/'vae'/'config.json')
        put(snap/'vae'/'ignore.safetensors')
        pika=put(snap/catalog.lib['pikaturbo']['name'])
        custom=put(snap/'diffusion_models'/'custom.safetensors')
        relay=put(snap/'upscale_models'/Path(upscale.WEIGHTS['sr-relay']).name)
        put(hub/'models--org--diffusers'/'snapshots'/'main'/'model_index.json')
        put(hub/'models--org--diffusers'/'snapshots'/'main'/'loras'/'skip.safetensors')
        with patch.object(catalog,'MODELS',primary),patch.object(s,'MODELS',primary):
            assert {v[3] for v in catalog.assets(primary,catalog.ROOTS.values())}=={custom,pika}
            assert catalog.scan()['pikaturbo']['path']==str(pika)
            assert s.pro.inventory(s)['extra']=={custom.name:str(custom)}
            assert upscale.checked_path(primary,upscale.discover(primary)['sr-relay'])==relay
            preferred=put(primary/'loras'/pika.name)
            assert catalog.scan()['pikaturbo']['path']==str(preferred)
            with patch.dict(os.environ,{'HF_HUB_CACHE':'off'}):assert not list(catalog.hf_snapshots())

def test_model_index():
    import os
    with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,COMFYUI_MODELS='off'),patch.object(catalog,'HF_ENABLED',False):
        root=Path(tmp)
        folder=root/'diffusion_models'/'nested'
        folder.mkdir(parents=True)
        path=folder/'model.safetensors'
        def write(tag):
            header=json.dumps({'__metadata__':{'architecture':tag}}).encode()
            path.write_bytes(len(header).to_bytes(8,'little')+header)
        def names():
            return {row[3].name for row in catalog.assets(root,['diffusion_models'])}
        write('ideogram-xxxxxxx')
        catalog.clear_index()
        assert names()=={path.name} and catalog.family(path)=='ideogram'
        first=catalog._listing.cache_info().misses
        parsed=catalog.header_info.cache_info().misses
        assert names()=={path.name} and catalog.family(path)=='ideogram'
        assert catalog._listing.cache_info().misses==first
        assert catalog.header_info.cache_info().misses==parsed
        write('minimax-h3-image')
        newer=path.stat().st_mtime_ns+1000000000
        os.utime(path,ns=(newer,newer))
        assert names()=={path.name} and catalog.family(path)=='image'
        assert catalog.header_info.cache_info().misses==parsed+1
        nested=folder/'sub'
        nested.mkdir()
        other=nested/'other.safetensors'
        other.write_bytes(b'x')
        assert names()=={path.name,other.name}
        other=other.rename(nested/'renamed.safetensors')
        assert names()=={path.name,other.name}
        other.unlink()
        assert names()=={path.name}
        with patch.object(catalog,'MODELS',root),patch.object(s,'MODELS',root):
            catalog.clear_index()
            s.state()
            assert catalog._listing.cache_info().misses==3
            assert catalog.header_info.cache_info().misses==1

@patch.dict('os.environ',COMFYUI_MODELS='off',HF_HUB_CACHE='off')
def test_missing_output():
    import sys
    with tempfile.TemporaryDirectory() as tmp, patch.object(s,'JOBS',Path(tmp)), patch.object(s,'ENGINE',Path(tmp)), patch.object(s,'desk',None), patch.object(s.runtime,'use_service',return_value=False), patch.object(s.runtime,'env_for',return_value=None):
        for rc,reason in [(0,'没有生成有效文件'),(2,'error: bad reference')]:
            key=f'H3_abc_{rc}'
            job=dict(id=key,status='running',params={'mode':'ref','pro':{'tool':'still'}},outputName=key+'.png',outputDir=tmp)
            s.run(job,[sys.executable,'-c',f'print("error: bad reference" if {rc} else "done");exit({rc})',str(Path(tmp)/job['outputName'])])
            assert job['status']=='error' and reason in job['error'],job
            assert any(row['id']==key and row['error']==job['error'] for row in s.history())

def test_061():
    import segments,latent_chain
    from types import SimpleNamespace
    for v,enabled in [('0.5.26',False),('0.6.0',True),('0.6.1',True)]:
        env=SimpleNamespace(VERSION=v)
        for flag in ('prefix-noise-aug','latentChain'):
            assert compat.supports(env,flag)==enabled
    for hz,n in [(24,90),(30,113),(23.976,90)]:
        opts=dict(carry='latent',timelineFps=str(hz),overlap=round(1.625*hz),prefixNoise=.05)
        g=segments.plan('',n*4,[n]*4,opts,[])
        assert g['options']['join']=='latent' and not g['options']['seamMatch']
        pos=0
        for start,count,overlap in latent_chain.layout(g['parts'],hz,opts['overlap']):
            assert start==pos-overlap and count%17==5
            assert not pos or overlap%17==5
            pos=start+count
        assert n*4*24/hz<=pos<n*4*24/hz+17
    with tempfile.TemporaryDirectory() as tmp,patch.object(s,'JOBS',Path(tmp)),patch.object(s,'desk',None),patch.object(s,'failed_reference_engine',None),patch.object(s,'VERSION','sfumato tela 0.6.1 (abi v5)'):
        prev=Path(tmp).resolve()/'first.mp4'
        latent_chain.sidecar(prev).write_bytes(b'latent')
        dst=prev.with_name('next.mp4')
        args=latent_chain.render_args(['tela','render','--frames','56','-o',str(dst)],dst,prev,22,.05,False)
        assert args[args.index('--extend')+1].endswith('.safetensors:22:no-audio')
        assert args[-4:]==['--decode','off','-o',str(dst.with_suffix('.safetensors'))]
        cmd=latent_chain.decode_args('tela',args,[args[-1]],dst)
        assert cmd[1]=='decode' and '--frames' not in cmd and '--extend' not in cmd
        with patch.object(s,'DATA',Path(tmp)):
            assert s.local_reference_error() is None
            (Path(tmp)/'engine-retry.json').write_text(json.dumps(dict(version='0.6.1',referenceError='sample conflict')))
            assert s.local_reference_error()=='sample conflict'
        for i,(message,retry) in enumerate([('memory guard',False),('sample conflict',True),('cached',True),('image only',False)]):
            key=f'H3_061_{i}'
            refs=[dict(type='image')] if message=='image only' else [dict(type='image'),dict(type='video')]
            job=dict(id=key,status='running',params={'mode':'ref','refs':refs},outputName=key+'.mp4',outputDir=tmp)
            dest=Path(tmp)/job['outputName']
            def render(*args):
                dest.write_bytes(b'video')
                return 0
            with patch.object(s,'DATA',Path(tmp)),patch.object(s.runtime,'serve',side_effect=ValueError(message)) as serve,patch.object(s.runtime,'use_service',return_value=True),patch.object(s.compat,'supports',return_value=True),patch.object(s.runtime,'release') as release,patch.object(s,'run_cli',side_effect=render) as fallback:
                s.run(job,['tela','render','--ref','picture',*(['--ref','clip.mp4'] if len(refs)>1 else []),'-o',str(dest)])
                assert serve.called==(message!='cached')
                assert (job['status']=='done')==retry and fallback.call_count==release.call_count==int(retry),job

def test():
    test_061()
    test_missing_output()
    test_serve_port()
    test_model_index()
    test_0526()
    test_0525()
    test_workers()
    test_upscale_paths()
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
        with patch.object(s,'VERSION','0.5.24'):
            import runtime
            ck=weight('diffusion_models/ideogram_4.6_int8_convrot.safetensors')
            p=dict(mode='text',refs=[],prompt='Still',engine={'resident':'serve','metadata':'embed'},steps=12,seed=4,
                   size='1536x864',cfg=1,sampler='euler',pro=dict(tool='ideogram',checkpoint=ck.name))
            assert runtime.use_service({'params':p},s)
            args=s.build(p,'test',{})
            _,launch,body=runtime.serve_plan(s,{'params':p},args)
            assert str(ck) in launch and body['output_format']=='png' and 'frames' not in body
            q=dict(p,mode='ref',seed=5,refs=[],pro=dict(p['pro'],canvas='x',mask='y',invert='on',feather='8'))
            with patch.object(s.pro,'media',side_effect=lambda server,file,typ:file+'.png'):
                _,edit_launch,edit=runtime.serve_plan(s,{'params':q},s.build(q,'edit',{}))
            assert launch==edit_launch and edit['canvas']=='x.png' and edit['mask']=='y.png'
            assert edit['mask_invert'] and edit['mask_feather']==8 and edit['seed']==5
            assert not runtime.use_service({'params':dict(p,engine={'resident':'render'})},s)
            ck.unlink()
        for k in ('awq','a32','v8','refnv'):
            f=catalog.lib[k]
            weight(catalog.ROOTS[f['kind']]+'/'+f['name'])
        draft=blank('Demo')['draft']
        assert draft['dit']=='refnv' and draft['lora']=='' and draft['loraMode']=='branch'
        # INT8 checkpoints default to Fold so quant_norm and swiglu_quant stay enabled.
        assert catalog.default_lora_mode({'quant':'int8','name':'sing.safetensors'})=='fold'
        assert catalog.default_lora_mode({'quant':'nvfp4','name':'refnv.safetensors'})=='branch'
        # GPU-architecture-aware text-encoder default: prefer INT4 W4A8 over NVFP4 AWQ on non-Blackwell GPUs.
        assert catalog.is_blackwell('RTX 4060 Ti',8.9) is False
        assert catalog.is_blackwell('RTX 5090',12.0) is True
        assert catalog.is_blackwell('RTX 4090') is False
        assert catalog.is_blackwell('RTX PRO 6000 Blackwell') is True
        assert catalog.is_blackwell('本机 GPU') is None
        weight(catalog.ROOTS['text']+'/'+catalog.lib['te4']['name'])
        te_files=s.scan()
        assert catalog.installed_defaults(te_files,blackwell=False)['text']=='te4'
        assert catalog.installed_defaults(te_files,blackwell=True)['text']=='awq'
        assert blank('Ada',blackwell=False)['draft']['text']=='te4'
        assert blank('Blackwell',blackwell=True)['draft']['text']=='awq'
        weight('diffusion_models/fl/minimax-h3-fl2va-nvfp4.safetensors')
        weight('diffusion_models/minimax-h3-image-nvfp4.safetensors')
        weight('diffusion_models/Ref2VA/studio-v1-int8.safetensors')
        weight('diffusion_models/FL2VA/studio-v1-int8.safetensors')
        weight('diffusion_models/custom.safetensors',{'__metadata__':{'architecture':'minimax_h3_ref2va','quantization':'int4'}})
        weight('diffusion_models/renamed.safetensors',{key+'.weight':{'shape':[5376,width]} for key,width in
                [('video_patch_proj',96),('audio_patch_proj',32),('condition_proj',5120)]})
        renamed=weight('diffusion_models/misc/one.safetensors',{
            'embed_image_indicator.weight':{'shape':[2,4608]},'input_proj.weight':{'shape':[4608,128]}})
        assert catalog.family(renamed)=='ideogram'
        assert catalog.family(weight('diffusion_models/misc/two.safetensors',{
            'model.diffusion_model.blocks.0.attn.qkv_proj.q_weight':{'shape':[1]}}))=='image'
        assert catalog.family(weight('diffusion_models/misc/three.safetensors',{
            'transformer.transformer_blocks.0.attn.to_qkv.weight':{'shape':[1]},
            'transformer.audio_proj_in.weight':{'shape':[1]}}))=='h3'
        weight('diffusion_models/other.safetensors')
        weight('diffusion_models/RelayVSR/relayvsr_x2.safetensors')
        weight('diffusion_models/invalid.safetensors').write_bytes(b'\xff'*20)
        weight('diffusion_models/minimax-h3-fl2va-lora.safetensors')
        weight('loras/series_h3_ref2v_lora.safetensors')
        weight('text_encoders/new_qwen3vl_minimax_h3_int8.safetensors')
        files=s.scan()
        assert all(files[k]['installed'] for k in ['refnv','flnv','imagenv'])
        custom=[f for f in files.values() if not f.get('url')]
        assert {'other.safetensors','renamed.safetensors','series_h3_ref2v_lora.safetensors'}<={f['name'] for f in custom}
        assert {'','fl','ref'}=={f['mode'] for f in custom if f['kind']=='dit'}
        assert {f['id'] for f in custom}=={k for k in s.scan() if k.startswith('user')}
        assert next(f for f in custom if f['name']=='custom.safetensors')['quant']=='w4a8'
        import production as prod
        prod.validate({'anchorFrames':'100001','window-frames':'10001','window-overlap':'10000','longFrames':'120000'})
        quant=dict(tool='quantize',quantBase='other.safetensors',quantHadamard='16',
                   quantAct=str(renamed),quantHess=str(renamed.parent),quantAV='0.4',quantKeep='0,1,3-5',quantMerge='on')
        quantLora=next(k for k,f in files.items() if f['installed'] and f['kind']=='lora')
        args=s.build(dict(draft,pro=quant,lora=quantLora,strength=0.8),'testquant',files)
        for flag in ['act-scales','hessians','hadamard','av-lambda','keep-int8-blocks','lora']:
            assert '--'+flag in args,flag
        draft.update(prompt='Studio',pro={'shots':[dict(frames=120,prompt='Studio')]})
        def build(**engine):return s.build(dict(draft,engine=engine),'sample',files)
        a=build()
        rows=[dict(file='image.png',type='image',slotId=str(i)) for i in range(14)]
        refs=[dict(file='image.png',slotId=str(i),size=f'{i+1}mp') for i in range(len(rows))]
        with patch.object(s,'media',side_effect=lambda file,kind:file):
            cmd=s.build(dict(draft,mode='ref',frames=800,refs=rows,pro=dict(refs=refs)),'bounds',files)
            assert [cmd[i+1] for i,arg in enumerate(cmd) if arg=='--ref']==[f'image.png:{i+1}mp' for i in range(len(rows))]
            assert cmd[cmd.index('--frames')+1]=='800'
            ext=[dict(file='clip.mp4',at=12*i,frames=5,soft=bool(i%2),silent=True) for i in range(4)]
            cmd=s.build(dict(draft,mode='extend',source='clip.mp4',pro=dict(extendSources=ext)),'extend',files)
            assert cmd.count('--extend')==5 and 'clip.mp4:5:at=36:soft:no-audio' in cmd
            cmd=s.build(dict(draft,mode='text',pro=dict(shots=[dict(frames=5,prompt='scene')]*70)),'shots',files)
            assert '--shots' in cmd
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
        assert a[a.index('--preview')+1]=='off'
        # A dedicated image checkpoint must not depend on an installed video checkpoint.
        only_image={k:v for k,v in files.items() if v['kind']!='dit'}
        p=dict(draft,dit='',lora='',pro={'tool':'image','checkpoint':files['imagenv']['name']})
        a=s.build(p,'image',only_image)
        assert a.count('--checkpoint')==1 and a[a.index('--checkpoint')+1]==files['imagenv']['path']
        draft.update(pro={'tool':'still'})
        with patch.object(s,'media',side_effect=lambda file,kind:file):
            cmd=s.build(dict(draft,mode='ref',refs=rows[:1]),'refstill',files)
            assert cmd[cmd.index('--frames')+1]=='1' and cmd[cmd.index('--ref')+1]=='image.png'
        for image_setting,expected in [('on','linear'),('off','off')]:
            a=build(resident='serve',**{'preview-image':image_setting})
            assert a[a.index('--preview')+1]==expected and a[a.index('--frames')+1]=='1'
        draft.update(pro={})
        a_explicit=build(resident='serve',preview='linear')
        assert a_explicit[a_explicit.index('--preview')+1]=='linear'
        # Tela 0.5.23: --spectral, step-cache/spark version-at-least check, latent_upscale_models, and serve per-request LoRA.
        v0523=compat.parse_help(
            'usage: tela render --prompt --frames --quant --preview --metadata --gpu-limit --cuda-graph --spectral --spark\n'
            ' dit=nvfp4|nvfp4a8|int8|bf16|w4a4|w4a8 text=int8|nvfp4|nvfp4a8\ntela serve')
        weight('latent_upscale_models/minimax_h3_latent_upscaler_v1.safetensors')
        weight('loras/top_h3_ref2v_lora.safetensors')
        weight('loras/nested/sub_h3_ref2v_lora.safetensors')
        files23=s.scan()
        top_lora=next(k for k,f in files23.items() if f.get('name')=='top_h3_ref2v_lora.safetensors')
        sub_lora=next(k for k,f in files23.items() if f.get('name')=='sub_h3_ref2v_lora.safetensors')
        with patch.object(s,'CAPS',v0523),patch.object(s,'VERSION','sfumato tela 0.5.23'):
            assert compat.supports(s,'spectral') and compat.supports(s,'serve-lora')
            assert compat.supports(s,'step-cache') and compat.supports(s,'step-cache-thresh') and compat.supports(s,'spark')
            assert 'minimax_h3_latent_upscaler_v1.safetensors' in s.pro.inventory(s)['latent']
            spec_draft=dict(draft,mode='text',dit='flnv',lora='',steps=6,sampler='euler',spectral=True,pro={})
            cmd=s.build(spec_draft,'sample',files23)
            assert cmd[cmd.index('--spectral')+1]=='on'
            cmd_fixed=s.build(dict(spec_draft,pro={'spectral':'fixed:0.65@0,1.0@2'}),'sample',files23)
            assert cmd_fixed[cmd_fixed.index('--spectral')+1]=='fixed:0.65@0,1.0@2'
            cmd_hw=s.build(dict(spec_draft,pro={'spectral':'fixed:30x52@0,46x80@2'}),'sample',files23)
            assert cmd_hw[cmd_hw.index('--spectral')+1]=='fixed:30x52@0,46x80@2'
            cmd_off=s.build(dict(spec_draft,pro={'spectral':'off'}),'sample',files23)
            assert '--spectral' not in cmd_off
            for bad_patch in (
                dict(sampler='res_2s'),
                dict(pro={'window-frames':'141'}),
                dict(pro={'guidance':'apg'}),
                dict(pro={'slg':'7..9'}),
                dict(pro={'spectral':'fixed:0.65@1,1.0@2'}),
                dict(pro={'spectral':'fixed:0.8@0,0.6@2'}),
                dict(pro={'spectral':'fixed:0.65@0,1.0@6'}),
                dict(pro={'spectral':'on:1.5'}),
            ):
                try:s.build(dict(spec_draft,**bad_patch),'sample',files23)
                except ValueError:pass
                else:raise AssertionError(f'accepted invalid spectral config: {bad_patch}')
            import runtime
            ref_id='a'*32+'.png'
            (Path(root)/ref_id).write_bytes(b'\x89PNG')
            with patch.object(s,'IN',Path(root)):
                job_a=dict(params=dict(draft,mode='ref',dit='refnv',refs=[dict(file=ref_id,type='image')],lora=top_lora,strength=1,loraMode='branch',steps=4,sampler='euler',cfg=1,spectral=True,pro={},engine={'resident':'serve','preview':'off'}))
                job_b=dict(params=dict(draft,mode='ref',dit='refnv',refs=[dict(file=ref_id,type='image')],lora='',steps=32,sampler='euler',cfg=4.5,spectral=False,pro={'spectral':'fixed:0.65@0,1.0@2'},engine={'resident':'serve','preview':'off'}))
                assert runtime.use_service(job_a) and runtime.use_service(job_b)
                # Serve stays enabled with sidecar metadata (and embed when ffmpeg is available).
                job_sidecar=dict(params=dict(job_a['params'],engine={'resident':'serve','metadata':'sidecar'}))
                assert runtime.use_service(job_sidecar)
                dst_meta=Path(root)/'serve_out.mp4'
                dst_meta.write_bytes(b'mp4')
                runtime._write_serve_metadata(s,job_sidecar,s.build(job_sidecar['params'],'m',files23),dst_meta,io.BytesIO())
                meta_obj=json.loads(dst_meta.with_suffix('.json').read_text(encoding='utf8'))
                assert meta_obj['tela_version']=='sfumato tela 0.5.23' and meta_obj['prompt']=='Studio'
                assert 'lora=top_h3_ref2v_lora.safetensors:1:branch' in meta_obj['options']
                portable=['tela','render','--checkpoint',r'C:\private\model.safetensors',
                          '--lora','none','--lora',r'C:\private\one.safetensors:0.8:fold',
                          '--lora','/private/two.safetensors:1:branch','-o',str(dst_meta)]
                runtime._write_serve_metadata(s,job_sidecar,portable,dst_meta,io.BytesIO())
                assert json.loads(dst_meta.with_suffix('.json').read_text(encoding='utf8'))['options']==[
                    'checkpoint=model.safetensors','lora=none','lora=one.safetensors:0.8:fold',
                    'lora=two.safetensors:1:branch']
                _,launch_a,body_a=runtime.serve_plan(s,job_a,s.build(job_a['params'],'a',files23))
                anchored=dict(params=dict(job_a['params'],pro={'first':ref_id}))
                assert runtime.use_service(anchored,s)
                _,launch_c,body_c=runtime.serve_plan(s,anchored,s.build(anchored['params'],'c',files23))
                assert launch_a==launch_c and body_c['first-frame'].startswith('data:image/png;base64,')
                _,launch_b,body_b=runtime.serve_plan(s,job_b,s.build(job_b['params'],'b',files23))
                assert launch_a==launch_b and '--lora' in launch_a and launch_a[launch_a.index('--lora')+1]=='none'
                assert body_a['spectral']=='on' and 'lora=none' in body_a['options'] and any(o.startswith('lora=top_h3_ref2v_lora.safetensors:1:branch') for o in body_a['options'])
                assert body_b['spectral']=='fixed:0.65@0,1.0@2' and body_b['steps']==32 and 'lora=none' in body_b['options']
                # Subfolder LoRAs fall back to startup --lora because HTTP bare_model_id forbids path separators.
                job_sub=dict(params=dict(job_a['params'],lora=sub_lora))
                _,launch_sub,body_sub=runtime.serve_plan(s,job_sub,s.build(job_sub['params'],'c',files23))
                assert any('sub_h3_ref2v_lora.safetensors' in a for a in launch_sub) and body_sub['spectral']=='on'
        # H3 single-frame and video requests should share a service with
        # identical model settings, including a nested second Fold adapter.
        with patch.object(s,'CAPS',v0523),patch.object(s,'VERSION','0.5.24'),patch.object(s,'IN',Path(root)):
            weight('diffusion_models/'+catalog.lib['sing']['name'])
            duplicate=weight('loras/其他/sub_h3_ref2v_lora.safetensors')
            shared_files=s.scan()
            alt=next(k for k,v in shared_files.items() if v.get('path')==str(duplicate))
            assert shared_files[alt]['title']!=shared_files[sub_lora]['title']
            with patch.object(s,'DATA',Path(root)):
                models=runtime.RequestModels(s)
            def h3_plan(still,adapter=None,strength=1,load='fold'):
                x={'tool':'still'} if still else {}
                if adapter:x['extraLoras']=[{'id':adapter,'strength':strength,'load':load}]
                params=dict(job_a['params'],mode='text' if still else 'ref',refs=[] if still else job_a['params']['refs'],
                            dit='sing',lora=top_lora if adapter else '',loraMode='fold',pro=x,
                            sampler='euler' if still else 'lcm',steps=25 if still else 6,cfg=3 if still else 1,
                            spark=not still,shift='12/3' if still else '6/3',spectral=False,
                            engine={'resident':'serve','preview':'off','preview-image':'off'})
                job={'params':params}
                assert runtime.use_service(job,s)
                argv=s.build(params,'shared',shared_files)
                assert argv[argv.index('--preview')+1]=='off'
                return runtime.serve_plan(s,job,argv,models)[1:]
            empty,image=h3_plan(True)
            video_launch,video=h3_plan(False)
            assert empty==video_launch and 'frames' not in image and video['frames']>1
            assert image['output_format']=='png' and 'output_format' not in video
            both,image=h3_plan(True,sub_lora)
            again,video=h3_plan(False,sub_lora)
            assert both==again==empty==h3_plan(False,sub_lora,0.5)[0]
            def launch_loras(cmd):
                return [v for k,v in zip(cmd,cmd[1:]) if k=='--lora']
            assert launch_loras(empty)==['none']
            assert launch_loras(both)==['none']
            def stack(request):
                return [v[5:] for v in request['options'] if v.startswith('lora=')]
            assert stack(image)==stack(video)
            assert stack(image)[:2]==['none',shared_files[top_lora]['name']+':1:fold']
            assert stack(image)[2].endswith(':1:fold')
            for adapter in (sub_lora,alt,sub_lora):
                cmd,req=h3_plan(False,adapter,0.75,'branch')
                assert cmd==empty and stack(req)[:2]==stack(image)[:2]
                name,scale,load=stack(req)[2].split(':')
                assert scale=='0.75' and load=='branch'
                assert (models.root/'loras'/name).samefile(shared_files[adapter]['path'])
            other=weight('loras/嵌套/a.safetensors')
            with patch('os.link',side_effect=OSError),patch.object(Path,'symlink_to',side_effect=OSError):
                name=models.asset('loras',other)
                assert (models.root/'loras'/name).read_bytes()==other.read_bytes()
                assert name==models.asset('loras',other)
            # A nested adapter must also work on its own regardless of basename.
            for tool in ('', 'still'):
                params=dict(job_a['params'],mode='text',refs=[],pro={'tool':tool} if tool else {},
                            lora=sub_lora,loraMode='branch',strength=0.75)
                _,cmd,body=runtime.serve_plan(s,dict(params=params),s.build(params,'solo',shared_files),models)
                assert launch_loras(cmd)==['none']
                assert stack(body)==['none',stack(image)[-1].split(':')[0]+':0.75:branch']
            # Exercise the actual dispatch and reuse decision, without starting a GPU worker.
            from unittest.mock import Mock
            Response=io.BytesIO
            posts=[]
            def reply(req,timeout):
                if '/v1/models/' in req.full_url:
                    return Response(json.dumps({'id':req.full_url.rsplit('/',1)[1]}).encode())
                if req.method=='POST':
                    if json.loads(req.data)['prompt']=='reject-first':
                        assert not runtime.loaded()
                        raise ValueError('invalid first request')
                    posts.append(json.loads(req.data))
                    with (Path(root)/'resident.log').open('ab') as metrics:
                        metrics.write(b'prompt=private\ncache prompt=hit file=private\n')
                        metrics.write(f'[tela:perf] dit={len(posts)}.01s peak_vram=12.34GiB file=private\n'.encode())
                    return Response(b'{"id":"abc"}')
                if req.full_url.endswith('/health'):
                    return Response(json.dumps({'status':'ok','vram_loaded':bool(posts)}).encode())
                if req.full_url.endswith('/content'):return Response(b'video')
                return Response(b'{"status":"completed"}')
            proc=Mock(pid=42)
            proc.poll.return_value=None
            log=io.BytesIO()
            with (patch.object(s,'DATA',Path(root)),patch.object(s,'process',None),patch.object(s,'VERSION','0.6.1'),
                  patch.object(runtime,'worker',None),patch.object(runtime,'signature',None),
                  patch('socket.socket'),patch('subprocess.Popen',return_value=proc) as launch,
                  patch('urllib.request.build_opener',return_value=Mock(open=reply))):
                try:
                    for i,adapter in enumerate([sub_lora,alt,None]):
                        x={'extraLoras':[{'id':adapter,'strength':.75,'load':'branch'}]} if adapter else {}
                        params=dict(job_a['params'],dit='sing',lora=top_lora,loraMode='fold',pro=x,
                                    steps=120,cfg=21,strength=2.25,vram='15500mb',spectral=False,
                                    engine={'resident':'serve','preview':'off','metadata':'none','port':'8765'})
                        if i==1:params['engine']['start-free']='off'
                        argv=s.build(params,'shared',shared_files)
                        assert argv[argv.index('--vram-budget')+1]=='15500mb'
                        if i==0:
                            first=dict(id='bad',params=params,enginePrompt='reject-first')
                            with patch.object(runtime,'health',return_value={'vram_loaded':False}) as health:
                                try:runtime.serve(s,first,argv,Path(root)/'bad.mp4',log)
                                except ValueError as e:assert str(e)=='invalid first request'
                                else:raise AssertionError('expected rejection')
                                health.assert_called_once_with(proc)
                                assert not runtime.loaded() and runtime.worker is proc
                        begin=log.tell()
                        assert runtime.serve(s,dict(id=str(i),params=params),argv,Path(root)/f'result{i}.mp4',log)==0
                        latest=log.getvalue()[begin:]
                        assert latest.count(b'peak_vram=')==1 and f'dit={i+1}.01s'.encode() in latest
                        assert b'private' not in latest and b'cache prompt=hit' in latest and b'serve ready_ms=' in latest
                        assert runtime.loaded()
                        assert '--start-free' in launch.call_args.args[0] and launch_loras(launch.call_args.args[0])==['none']
                        assert stack(posts[-1])[1].endswith(':2.25:fold')
                        if adapter:
                            alias=stack(posts[-1])[-1].split(':')[0]
                            folder=Path(launch.call_args.kwargs['env']['COMFYUI_MODELS'])
                            assert (folder/'loras'/alias).samefile(shared_files[adapter]['path'])
                    assert len(stack(posts[-1]))==2 and len(posts)==3
                    assert launch.call_count==1 and log.getvalue().count(b'reuse=1')==3
                    with patch.object(s,'VERSION','0.5.26'):
                        other=Path(root)/'alternate.safetensors'
                        other.write_bytes(b'fixture')
                        changed=list(argv)
                        changed[changed.index('--checkpoint')+1]=str(other)
                        for idx,cmd in enumerate([changed,changed,argv]):
                            assert runtime.serve(s,dict(id='switch',params=params),cmd,Path(root)/f'switch{idx}.mp4',log)==0
                        assert posts[-3]['model']==posts[-2]['model'] and 'model' not in posts[-1]
                        assert (folder/'diffusion_models'/posts[-2]['model']).samefile(other)
                        assert launch.call_count==1
                        original=runtime.signature
                        mismatch=(original[0]+['--quant','bf16'],*original[1:])
                        assert not runtime.switch_checkpoint(original,mismatch,proc.request_models,None)
                        alt_launch=list(original[0])
                        alt_launch[alt_launch.index('--checkpoint')+1]=str(other)
                        assert not runtime.switch_checkpoint(original,(alt_launch,*original[1:]),proc.request_models,lambda url:{'id':'wrong'})
                    # Cancel through the same bridge as the queue, then reuse
                    # the very same process for a successful render.
                    from urllib.error import HTTPError
                    for scenario in ('queued','in_progress','downloading'):
                        job=dict(id=scenario,params=params)
                        calls=[]
                        def cancel_twice():
                            runtime.cancel(job,s.process)
                            runtime.cancel(job,s.process)
                        def cancelling(req,timeout):
                            action=req.method
                            if req.full_url.endswith('/health'):return reply(req,timeout)
                            if req.full_url.endswith('/content'):
                                assert scenario=='downloading'
                                cancel_twice()
                                return Response(b'video')
                            calls.append(action)
                            if action=='POST':
                                if scenario!='downloading':cancel_twice()
                                return Response(b'{"id":"test"}')
                            if action=='DELETE' and scenario=='in_progress' and len(calls)==2:
                                raise HTTPError(req.full_url,409,'busy',{},Response(b'in_progress'))
                            if action=='GET' and scenario=='in_progress' and calls.count('GET')==1:
                                return Response(b'{"status":"in_progress","progress":42}')
                            return Response(b'{"status":"completed"}')
                        target=Path(root)/(scenario+'.mp4')
                        with patch('urllib.request.build_opener',return_value=Mock(open=cancelling)),patch('time.sleep'):
                            assert runtime.serve(s,job,argv,target,log)==1
                        assert not target.exists()
                        assert calls=={'queued':['POST','DELETE'],
                                       'in_progress':['POST','DELETE','GET','GET','DELETE'],
                                       'downloading':['POST','GET','DELETE']}[scenario]
                    assert runtime.serve(s,dict(id='next',params=params),argv,Path(root)/'next.mp4',log)==0
                    assert launch.call_count==1 and not proc.terminate.called
                    # Explicit preload must open the complete LoRA stack without a dummy job.
                    runtime.stop()
                    proc.request_models.temp.cleanup()
                    count=len(posts)
                    runtime.preload(s,dict(params=params),argv)
                    eager=launch.call_args.args[0]
                    assert '--start-free' not in eager and len(posts)==count and runtime.loaded()
                    assert launch_loras(eager)==stack(posts[-1])
                    changed=dict(params,prompt='new text')
                    assert runtime.serve(s,dict(id='warm',params=changed),argv,Path(root)/'warm.mp4',log)==0
                    assert launch.call_count==2 and posts[-1]['prompt']=='new text'
                    assert stack(posts[-1])==launch_loras(eager)
                finally:
                    runtime.stop()
                    if isinstance(proc.request_models,runtime.RequestModels):proc.request_models.temp.cleanup()
            models.temp.cleanup()
            assert not models.root.exists() and duplicate.is_file()
            startup=Path(root)/'worker.log'
            startup.write_text("serve listening\ntela: lora 'adapter' not found (searched: private path)\n",encoding='utf8')
            assert runtime.startup_error(startup).splitlines()[-1]=="lora 'adapter' not found"
            assert 'resident.log' in runtime.startup_error(Path(root)/'absent.log')
            assert stack(video)[0]=='none'
            assert (image['cfg'],image['steps'],image['sampler'])==(3,25,'euler')
            assert (video['cfg'],video['steps'],video['sampler'])==(1,6,'lcm')
            assert 'shift=6/3' in video['options'] and 'shift=12/3' in image['options']
            assert compat.resident_pro(s,{'extraLoras':[{'load':'ref'}]})
        weight('latent_upscale_models/TaoMate-RefVSR/upsampler.safetensors')
        renamed=weight('latent_upscale_models/other-name.safetensors',{'spatial_residual.depthwise.weight':{},'spatial_residual.pointwise.weight':{}})
        assert s.pro.taomate(renamed)
        duplicates=s.pro.inventory(s)['extra']
        assert 'studio-v1-int8.safetensors' not in duplicates and len([k for k in duplicates if k.endswith('/studio-v1-int8.safetensors')])==2
        v24=compat.parse_help('usage: tela render --frames --spectral --step-cache --video-codec --video-preset --latent-upscaler --spark')
        engine24={'step-cache':'liteca','video-codec':'h264_nvenc','video-preset':'p4'}
        with patch.object(s,'CAPS',v24),patch.object(s,'VERSION','sfumato tela 0.5.24'):
            cmd=s.build(dict(spec_draft,steps=25,engine=engine24,pro={'spectral':'speed'}),'sample',files23)
            for key,value in {**engine24,'spectral':'speed'}.items():
                assert cmd[cmd.index('--'+key)+1]==value
            cmd=s.build(dict(spec_draft,pro={'spectral':'fixed:0.65@0,1.0@2'}),'sample',files23)
            assert cmd[cmd.index('--spectral')+1]=='on:0.65@0,1.0@2'
            cmd=s.build(dict(spec_draft,spectral=False,pro={'latent':'upsampler.safetensors','taoSteps':'1'}),'sample',files23)
            assert cmd[cmd.index('--latent-upscaler')+1].endswith(':denoise=0.5:steps=1:x2')
        with patch.object(s,'CAPS',v0523),patch.object(s,'VERSION','sfumato tela 0.5.23'):
            cmd=s.build(dict(spec_draft,engine=engine24,pro={'spectral':'speed:0.65@0,1.0@2'}),'sample',files23)
            assert cmd[cmd.index('--spectral')+1]=='fixed:0.65@0,1.0@2'
            assert 'liteca' not in cmd and '--video-codec' not in cmd and '--video-preset' not in cmd
        # Tela 0.5.22 backward compatibility: --spectral hidden and skipped, serve keeps startup --lora.
        with patch.object(s,'CAPS',modern),patch.object(s,'VERSION','sfumato tela 0.5.22'),patch.object(s,'IN',Path(root)):
            assert not compat.supports(s,'spectral') and not compat.supports(s,'serve-lora')
            assert compat.supports(s,'step-cache') and compat.supports(s,'spark')
            fields22={row[0]:row[2] for rows in s.pro.settings(s)['groups'].values() for row in rows}
            assert 'spectral' not in fields22 and 'step-cache' in fields22
            cmd22=s.build(dict(draft,mode='text',dit='flnv',lora='',steps=6,sampler='res_2s',spectral=True,pro={'spectral':'on'}),'sample',files23)
            assert '--spectral' not in cmd22
            import runtime
            job_22=dict(params=dict(draft,mode='ref',dit='refnv',refs=[dict(file=ref_id,type='image')],lora=top_lora,strength=1,loraMode='branch',steps=4,sampler='euler',cfg=1,spectral=False,pro={},engine={'resident':'serve','preview':'off'}))
            _,launch_22,body_22=runtime.serve_plan(s,job_22,s.build(job_22['params'],'d',files23))
            assert any('top_h3_ref2v_lora.safetensors' in a for a in launch_22) and 'options' not in body_22
        # Default output naming: {project}-{label}-{seq} with sequential numbering across disk and queued jobs.
        out_tmp=Path(root)/'out_naming'
        out_tmp.mkdir()
        n1=s.pro.output_name({'label':'日落'},'H3_20261217_150000_aaaaaa','湖畔',out_tmp)
        assert n1=='湖畔-日落-001.mp4',n1
        n2=s.pro.output_name({'label':'日落'},'H3_20261217_150001_bbbbbb','湖畔',out_tmp,{n1})
        assert n2=='湖畔-日落-002.mp4',n2
        (out_tmp/n2).write_bytes(b'x')
        n3=s.pro.output_name({'label':'日落'},'H3_20261217_150002_cccccc','湖畔',out_tmp)
        assert n3=='湖畔-日落-003.mp4',n3
        assert s.pro.output_name({'label':''},'H3_20261217_150003_dddddd','湖畔',out_tmp)=='湖畔-镜头-001.mp4'
        assert s.pro.output_name({'engine':{'name':'{project}_{label}'},'label':'日落'},'H3_1','湖畔',out_tmp,{'湖畔_日落.mp4'})=='湖畔_日落-002.mp4'
        assert s.pro.valid_output_filename(n1,'.mp4') and not s.pro.valid_output_filename('../evil.mp4','.mp4')
        draft.update(mode='ref',dit='flnv',pro={'shots':[dict(frames=120,prompt='Studio')]})
        assert files['flnv']['path'] in build()
    print('PASS: local discovery, NVFP4, custom weights, Tela 0.6.1, 0.5.26, 0.5.25, 0.5.24, 0.5.23, legacy CLI and preview modes')

if __name__=='__main__':test()
