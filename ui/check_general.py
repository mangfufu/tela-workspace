"""Ordinary output and switching tests. No GPU, no live project or model writes."""
import tempfile,threading,time,io
from pathlib import Path
from unittest.mock import patch
from playwright.sync_api import sync_playwright
from PIL import Image
import server as s, catalog
from workspace import Desk

def check():
    with tempfile.TemporaryDirectory() as root,patch.object(Desk,'monitor',lambda self:None):
        base=Path(root)
        s.DATA=base/'local-ui'
        s.IN=s.DATA/'inputs'
        s.JOBS=s.DATA/'jobs'
        s.OUT=base/'projects'
        for path in (s.IN,s.JOBS,s.OUT):path.mkdir(parents=True)
        s.VERSION='0.5.24'
        s.GPU='Test GPU'
        for name in ('loras/a.safetensors','loras/b.safetensors','diffusion_models/ideogram_4.6_int8_convrot.safetensors',
                     'diffusion_models/h3_image.safetensors',
                     *(s.upscale.WEIGHTS[k] for k in ('sr-seed7','sr-seed-vae','sr-relay','sr-relay-vae'))):
            f=base/'models'/name
            f.parent.mkdir(exist_ok=True,parents=True)
            f.write_bytes(b'weight')
        s.MODELS=catalog.MODELS=base/'models'
        for k in ('sing','pikaref','fl','flowfl','ref4','flowref','v8','a32','awq'):
            f=s.MODELS/catalog.ROOTS[catalog.lib[k]['kind']]/catalog.lib[k]['name']
            f.parent.mkdir(exist_ok=True,parents=True)
            f.write_bytes(b'fixture')
        s.desk=d=Desk(s,start_general=True)
        assert d.db['current']=='general'
        params=dict(mode='text',pro={'tool':'ideogram','checkpoint':'ideogram_4.6_int8_convrot.safetensors'},seed=8)
        key='H3_20261218_010203_aaaf00'
        folder,plan=d.output_plan('general',params,key,{})
        assert folder==base/'output'/'Ideogram'/'2026-12-18'
        name=s.pro.output_name(plan,key,'',folder)
        assert name=='Ideogram4.6_20261218_001.png',name
        Image.new('RGB',(16,16)).save(folder/name)
        assert s.pro.output_name(plan,key,'',folder).endswith('_002.png')
        s.persist(dict(id=key,outputDir=str(folder),outputName=name,status='done',pid='general',start=1,end=2,params=params,label='Fixture'))
        video=dict(mode='ref',dit='sing',pro={})
        dest,plan=d.output_plan('general',video,key,{})
        assert dest==base/'output'/'MiniMax-H3'/'2026-12-18'
        assert s.pro.output_name(plan,key,'',dest)=='Singularity-V1.3_20261218_001.mp4'
        assert d.output_plan('general',{'mode':'relayvsr'},key,{})[0].parent.name=='RelayVSR'
        assert not (d.project_dir()/'project.tela').exists()
        d.project['draft']['prompt']='General draft'
        d.action('project',dict(pid='general',act='new',name='Demo'),'Test')
        pid=d.db['current']
        assert (d.project_dir()/'project.tela').is_file()
        assert d.project['draft']['prompt']==''
        d.action('project',dict(pid=pid,act='switch',target='general'),'Test')
        d.action('copy-result',dict(pid='general',target=pid,job=key),'Test')
        assert (d.assets_dir(pid)/name).is_file() and (folder/name).is_file()
        s.desk=d=Desk(s,start_general=True)
        assert d.db['current']=='general' and d.project['draft']['prompt']=='General draft'
        assert s.clip_path(key+'.png')==folder/name
        for x in ('a.png','b.png'):Image.new('RGB',(4,4)).save(d.assets_dir()/x)
        d.sync_project_folder(force=True)
        ids=[m['file'] for m in d.project['media'] if m['name'] in ('a.png','b.png')]
        assert len(ids)==2
        def organize(act,**payload):
            s.pro.ops(d,dict(act=act,pid='general',rev=d.project['rev'],**payload),'Test')
        organize('move',files=ids,target='input')
        assert all(d.resolve_asset(x).parent.name=='input' for x in ids)
        organize('folder',old='input',target='renamed')
        assert all(d.resolve_asset(x).parent.name=='renamed' for x in ids)
        organize('folder',old='renamed',target='')
        d.sync_project_folder(force=True)
        assert all(d.resolve_asset(x).parent==d.assets_dir() for x in ids)
        clip='a'*32+'.mp4'
        from segments import ff
        voice='b'*32+'.wav'
        ff('-f','lavfi','-i','color=s=96x64:d=2:r=24','-f','lavfi','-i','sine=duration=2',
           '-c:v','libx264','-threads',1,'-c:a','aac',s.IN/clip,'-map','1:a:0',s.IN/voice)
        d.uploaded('general','Test',dict(file=voice,type='audio',name='voice.wav'))
        d.uploaded('general','Test',dict(file=clip,type='video',name='clip.mp4'))
        srv=s.LocalServer(('127.0.0.1',0),s.Handler)
        s.URL='http://127.0.0.1:'+str(srv.server_port)
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        with sync_playwright() as pw:
            b=pw.chromium.launch(channel=None if s.host.LINUX else 'msedge',headless=True,args=['--disable-gpu'])
            p=b.new_page(locale='zh-CN',viewport={'width':1920,'height':1000})
            p.set_default_timeout(8000)
            errors=[]
            p.on('pageerror',lambda e:errors.append(str(e)))
            p.route('**/api/updates',lambda r:r.fulfill(json={}))
            p.goto(s.URL)
            p.wait_for_function("()=>live?.pid==='general'")
            import check_h3_prompt
            check_h3_prompt.browser(p,s)
            cfg_slider=p.locator('input[type=range][data-key=cfg]')
            cfg_value=p.locator('input[type=number][data-key=cfg]')
            assert cfg_slider.is_visible() and cfg_value.is_visible()
            initial=cfg_value.input_value()
            cfg_slider.fill('2.3')
            assert cfg_value.input_value()=='2.3' and p.evaluate('d.cfg')==2.3
            cfg_value.fill(initial)
            cfg_value.press('Tab')
            p.evaluate('()=>flush()')
            assert p.locator('#label').is_hidden()
            # The earlier Desk generated a picture. It belongs to history only.
            p.evaluate("()=>openTab('queue')")
            assert p.evaluate("id=>historyJobs().some(j=>j.id===id&&j.status==='done')",key)
            assert not p.locator('#queueList .qitem').count()
            assert p.locator('#queueList .emptymsg').is_visible()
            p.evaluate("()=>setDock(false)")
            assert p.locator('#binProject span').inner_text()=='项目'
            for width in (950,1280,1920,2560):
                p.set_viewport_size({'width':width,'height':900})
                assert p.locator('#monitorModes button:visible').count()==3
                assert p.locator('.monitor>.bar').evaluate('el=>el.scrollWidth<=el.clientWidth+1'),width
                assert p.evaluate("()=>{const bar=document.querySelector('.dock>.bar');return bar.scrollWidth<=bar.clientWidth+1 && bar.getBoundingClientRect().bottom<=innerHeight+1}")
            assert p.evaluate('''()=>{
              const bar=document.querySelector('.assetPanel>.bar'), side=bar.parentNode
              const label=bar.querySelector('strong'), count=side.querySelector('#removed .count')
              const old=count.textContent
              for(const width of [210,224,260,290,340,420]){
                side.parentNode.style.width=width+'px'
                for(const font of [12,15,18]){
                  document.documentElement.style.fontSize=font+'px'
                  count.textContent='123'
                  const bounds=side.getBoundingClientRect(),trash=count.parentElement.getBoundingClientRect()
                  if(Math.abs(bounds.right-trash.right)>12||Math.abs(bounds.bottom-trash.bottom)>8||side.querySelector('#grid').getBoundingClientRect().bottom>trash.top)return false
                  const r=document.createRange();r.selectNodeContents(label)
                  if(r.getClientRects().length!==1||bar.scrollWidth>bar.clientWidth+1)return false
                  const buttons=[...bar.querySelectorAll('button')].filter(b=>b.offsetWidth)
                  if(buttons.some(b=>b.scrollWidth>b.clientWidth+1))return false
                }
              }
              count.textContent=old;side.parentNode.style.removeProperty('width')
              document.documentElement.style.removeProperty('font-size')
              return true
            }''')
            assert p.evaluate("()=>!filteredHistory().some(j=>resultType(j)==='image') && !showing.endsWith('.png')")
            p.click('#tools [data-tab="history"]')
            p.click('#historyFilter')
            p.click('#filterApply')
            p.click('#settings')
            assert p.locator('#generalName').input_value()=='{model}_{date}_{seq}'
            p.click('[data-page="输出"]')
            assert p.locator('#nameTokens').is_hidden()
            p.focus('#generalFolders')
            assert p.locator('#nameTokens').is_visible()
            p.fill('#generalName','{model}_{seq}')
            assert p.locator('#nameTokens').is_visible()
            p.focus('#videoDirectory')
            assert p.locator('#nameTokens').is_hidden()
            p.click('#opApply')
            p.wait_for_function("()=>live.generalName==='{model}_{seq}'")
            p.click('#close')
            p.click('#binProject')
            p.click('[data-pid="'+pid+'"]')
            p.wait_for_function("()=>live.pid!=='general'")
            assert p.locator('#label').is_visible()
            p.click('#binProject')
            p.click('#exitProject')
            p.wait_for_function("()=>live.pid==='general'")
            assert p.input_value('#prompt')=='General draft'
            assert p.locator('#clearPicture').is_disabled()
            p.evaluate('f=>viewMedia(f)',ids[0])
            p.wait_for_selector('#media img')
            p.click('#clearPicture')
            p.wait_for_selector('#media #browse')
            assert p.locator('#clearPicture').is_disabled()
            assert p.locator('#genPanel #advanced > #previewParams:last-child #videoPreview').is_visible()
            assert p.locator('#previewNotice').is_hidden()
            p.select_option('#videoPreview','linear')
            p.wait_for_function("()=>live.engine.preview==='linear'")
            p.wait_for_selector('#previewNotice')
            p.select_option('#videoPreview','off')
            p.wait_for_function("()=>live.engine.preview==='off'")
            p.wait_for_selector('#previewNotice',state='hidden')
            p.click('#imagePage')
            p.wait_for_selector('.imagePage #media:empty')
            p.click('#tools [data-tab="history"]')
            assert p.locator('#reel.filmstrip .take img').is_visible()
            assert p.locator('#recordCount').inner_text()=='1'
            assert p.locator('#reel [data-show]').get_attribute('data-file')==key+'.png'
            assert p.locator('#reel [data-show]').get_attribute('draggable')=='true'
            p.click('#historyLayout')
            assert p.locator('#reel:not(.filmstrip) .takeTime').is_visible()
            p.click('#reel [data-show]')
            p.wait_for_selector('.imagePage #media img')
            assert p.locator('#reel .take.current').count()==1
            p.click('#reel [data-detail]')
            p.wait_for_selector('#retryJob')
            p.click('#close')
            p.click('#reel [data-show]',button='right')
            p.wait_for_selector('#sendSuper')
            p.click('#close')
            assert p.locator('#previewParams').is_hidden()
            assert not p.is_visible('#fullscreen') and not p.is_visible('#fit')
            img=p.locator('#media img')
            img.click()
            p.wait_for_selector('#mediaViewer[open]',timeout=2000)
            p.mouse.click(2,2)
            p.wait_for_selector('#mediaViewer',state='hidden')
            img.hover()
            p.mouse.wheel(0,-240)
            p.wait_for_selector('#stage.zoomed',timeout=2000)
            before=p.eval_on_selector('#stage','s=>s.style.getPropertyValue("--view-transform")')
            box=p.locator('#stage').bounding_box()
            x,y=box['x']+box['width']/2,box['y']+box['height']/2
            p.mouse.move(x,y);p.mouse.down();p.mouse.move(x+20,y+20);p.mouse.up()
            assert before!=p.eval_on_selector('#stage','s=>s.style.getPropertyValue("--view-transform")')
            p.mouse.dblclick(x,y)
            p.wait_for_timeout(330)
            assert not p.is_visible('#mediaViewer') and not p.locator('#stage.zoomed').count()
            assert p.evaluate('''()=>{
                const bar=document.querySelector('#imageActions')
                const centers=['saved','chars','clear','cmd','batchCount','openOutput','run'].map(id=>{
                    const r=bar.querySelector('#'+id).getBoundingClientRect()
                    return r.top+r.height/2
                })
                return Math.max(...centers)-Math.min(...centers)<2 && bar.scrollWidth<=bar.clientWidth
            }''')
            p.evaluate('(file)=>viewMedia(file)',clip)
            assert p.locator('#media img').count()==1
            p.click('#clearPicture')
            p.wait_for_selector('.imagePage #media:empty')
            opened=[]
            p.on('filechooser',lambda _:opened.append(True))
            p.click('#stage')
            assert not opened and not p.inner_text('#mediaName')
            p.evaluate('''()=>{const dt=new DataTransfer();dt.items.add(new File(['test'],'rejected.png',{type:'image/png'}));document.querySelector('#media').dispatchEvent(new DragEvent('drop',{bubbles:true,dataTransfer:dt}))}''')
            p.click('#videoPage')
            p.wait_for_function('()=>!isImagePage()')
            assert p.locator('#entry .minor #clear').is_visible()
            p.wait_for_selector('#media #browse')
            assert not p.locator('#reel .take img').count()
            p.click('#imagePage')
            p.wait_for_selector('.imagePage #media:empty')
            assert p.locator('#media video, #media audio').count()==0
            assert not any(m['name']=='rejected.png' for m in d.project['media'])
            p.click('#reel:not(.filmstrip) [data-show]')
            p.click('#historyLayout')
            p.wait_for_selector('#media img')
            p.select_option('#pictureLora','a.safetensors')
            p.select_option('#pictureLora1','b.safetensors')
            p.select_option('#pictureLoad1','branch')
            p.locator('#pictureStrength1').evaluate("e=>{e.value='.65';e.dispatchEvent(new Event('change'))}")
            p.evaluate('()=>flush()')
            draft=d.project['draft']
            args=s.build(dict(draft,prompt='test',engine={}),key,{},base)
            flags=[args[i+1] for i,v in enumerate(args) if v=='--lora']
            assert len(flags)==2 and flags[0].endswith('a.safetensors:1:fold') and flags[1].endswith('b.safetensors:0.65:branch'),flags
            request=s.runtime.picture_request({'params':draft},args,base/'example.png')
            assert [v for v in request['options'] if v.startswith('lora=')]==['lora='+v for v in flags]
            assert '--preview' not in args and 'preview' not in request
            assert p.locator('#picturePreviewToggle').is_hidden()
            p.click('#recipes')
            p.fill('#recipeName','pair')
            p.click('#addRecipe')
            p.click('#close')
            p.select_option('#pictureLora','')
            p.click('#recipes')
            p.click('#applyRecipe0')
            p.wait_for_selector('#pictureStrength1')
            assert p.input_value('#pictureStrength1')=='0.65'
            assert p.input_value('#pictureLora')=='a.safetensors'
            p.fill('#prompt','fixture')
            p.evaluate('()=>flush()')
            d.db['paused']=True
            p.click('#batchOptions')
            p.select_option('#opAxis','lora:1')
            p.fill('#opValues','0.3,0.9')
            p.click('#opQueue')
            p.wait_for_function('()=>live.queue.length===2')
            assert [q['params']['pro']['pictureLoras'][0]['strength'] for q in d.queue]==['0.3','0.9']
            assert all('promptSlots' not in q['params'] for q in d.queue)
            assert all(q['params']['pro']['pictureStrength']=='1' for q in d.queue)
            p.fill('#batchCount','3')
            p.click('#run')
            p.wait_for_function('()=>live.queue.length===5')
            assert len(set(q['outputName'] for q in d.queue))==5
            p.select_option('#pictureLora','')
            assert p.input_value('#pictureLora')=='b.safetensors'
            # Drive the same progress and preview endpoint used by a real job, without a GPU.
            with s.lock:
                job=d.queue.pop()
                job.update(start=time.time(),status='running',started=True)
                s.active=job
            p.wait_for_function("()=>live.running?.tool==='ideogram'")
            assert p.locator('#pictureProgress').is_visible()
            assert p.locator('#samplingStatus').is_hidden() and p.locator('#livePreview').is_hidden()
            with s.lock:s.active=None
            p.wait_for_function("()=>!live.running")
            assert p.locator('#negativeToggle').is_hidden()
            p.select_option('#pictureFamily','still')
            p.wait_for_selector('#picturePreviewToggle')
            p.click('#negativeToggle')
            negative=p.locator('#negativePrompt')
            assert negative.is_visible() and negative.is_disabled()
            def guidance(value):
                cfg_value.fill(str(value))
                cfg_value.press('Tab')
                p.evaluate('()=>flush()')
                assert p.evaluate('d.cfg')==value
            guidance(12.35)
            assert float(cfg_slider.get_attribute('max'))>=12.35
            cfg_slider.fill('3')
            p.evaluate('()=>flush()')
            assert cfg_value.input_value()=='3' and negative.is_enabled()
            negative.fill('模糊, watermark')
            p.click('[data-still=ref]')
            assert negative.input_value()==''
            negative.fill('reference negative')
            p.click('[data-still=text]')
            assert negative.input_value()=='模糊, watermark'
            p.evaluate('()=>flush()')
            def check_negative(active):
                params=dict(d.project['draft'],prompt='Test',engine={'resident':'serve'},seed=42)
                assert params['pro']['negative']=='模糊, watermark'
                args=s.build(params,key,s.scan(),base)
                assert ('--prompt-neg' in args)==active
                probe='negative-'+str(active)
                s.pro.supporting(s,params,probe)
                side=s.JOBS/(probe+'.neg.txt')
                assert side.exists()==active
                if active:assert side.read_text(encoding='utf8')==params['pro']['negative']
                if params['pro']['tool']=='ideogram':
                    assert not s.runtime.picture_request({'params':params},args,base/'out.png')['negative']
                else:
                    _,launch,body=s.runtime.serve_plan(s,{'params':params},args)
                    assert '--prompt-neg' not in launch
                    assert body.get('prompt-neg')==(params['pro']['negative'] if active else None)
            check_negative(True)
            p.click('#negativeToggle')
            assert negative.is_hidden()
            guidance(1)
            check_negative(False)
            p.click('#negativeToggle')
            assert negative.is_disabled() and negative.input_value()=='模糊, watermark'
            p.select_option('#pictureFamily','ideogram')
            guidance(3)
            assert p.locator('#negativeToggle').is_hidden()
            check_negative(False)
            p.select_option('#pictureFamily','image')
            guidance(3)
            check_negative(True)
            p.select_option('#pictureFamily','still')
            guidance(3)
            assert negative.input_value()=='模糊, watermark'
            check_negative(True)
            negative.fill('')
            guidance(1)
            assert 'negative' not in d.project['draft']['pro']
            p.click('#negativeToggle')
            assert p.is_checked('#picturePreview')
            assert p.locator('#genPanel #advanced > #previewParams:last-child #picturePreview').is_visible()
            assert p.locator('#previewNotice').is_visible()
            assert p.locator('#videoPreview').is_hidden()
            model=p.locator('[data-key=dit]')
            assert model.is_visible() and model.input_value()=='sing'
            assert 'Singularity' in model.locator('option:checked').inner_text()
            assert not model.locator('option:checked').is_disabled()
            assert p.locator('#nextLora option[value=pikaref]').count()
            model.select_option('fl')
            p.wait_for_selector('#nextLora option[value=flowfl]',state='attached')
            model.select_option('sing')
            p.wait_for_selector('#nextLora option[value=pikaref]',state='attached')
            p.evaluate('()=>flush()')
            previous={k:d.project['draft'][k] for k in ('steps','sampler','cfg','shift')}
            p.select_option('[data-key=lora]','pikaref')
            p.select_option('[data-key=loraMode]','fold')
            p.evaluate('()=>flush()')
            single=dict(d.project['draft'],prompt='Test',engine={'resident':'serve'})
            assert single['lora']=='pikaref' and all(single[k]==v for k,v in previous.items())
            args=s.build(single,key,s.scan(),base)
            assert args[args.index('--frames')+1]=='1' and args[-1].endswith('.png')
            assert args[args.index('--checkpoint')+1].endswith(catalog.lib['sing']['name'])
            assert args[args.index('--preview')+1]=='linear'
            assert args[args.index('--lora')+1].endswith(':1:fold')
            p.select_option('#nextLora','flowref')
            p.wait_for_selector('#loraStack [data-val=load]')
            assert p.input_value('#loraStack [data-val=load]')=='fold'
            model.select_option('ref4')
            p.evaluate('()=>flush()')
            for sel in ['[data-key=loraMode]','#loraStack [data-val=load]']:
                assert p.input_value(sel)=='branch'
                assert p.locator(sel+' option[value=fold]').evaluate('el=>el.disabled'),sel
            args=s.build(dict(d.project['draft'],prompt='Test',engine={}),key,s.scan(),base)
            assert len([v for v in args if v.endswith(':branch')])==2
            model.select_option('sing')
            p.uncheck('#picturePreview')
            p.wait_for_function("()=>live.engine['preview-image']==='off'")
            p.click('#settings')
            p.click('[data-page="预览"]')
            assert not p.locator('#op-preview-image, #op-preview').count()
            assert p.locator('#previewNotice').is_hidden()
            p.click('#close')
            p.check('#picturePreview')
            p.wait_for_function("()=>live.engine['preview-image']==='on'")
            p.wait_for_selector('#previewNotice')
            assert p.evaluate("()=>live.engine.preview==='off'")
            with s.lock:
                job['params']['pro']={'tool':'still'}
                job['argv']=['--preview','linear']
                s.active=job
                s.runtime.capture(io.BytesIO(b'\x1b_Gf=24,s=1,v=1;YWJj\x1b\\'),io.BytesIO(),job['id'])
            p.wait_for_function("()=>live.running?.tool==='still' && !document.querySelector('#sampleFrame').hidden && document.querySelector('#sampleFrame').naturalWidth===1")
            with s.lock:s.active=s.runtime.frame=None
            p.wait_for_selector('#sampleFrame',state='hidden')
            p.select_option('#pictureFamily','image')
            p.wait_for_selector('#picturePreviewToggle')
            p.select_option('#pictureFamily','ideogram')
            p.wait_for_selector('#picturePreviewToggle',state='hidden')
            assert not p.locator('#previewNotice').is_visible()
            p.click('#srOpen')
            p.select_option('#srModel','seedvr2-7b')
            p.locator('#srFields details:has(#srCfg) summary').click()
            sr_cfg=p.locator('#srCfgRange')
            assert sr_cfg.is_visible() and sr_cfg.get_attribute('min')=='1'
            sr_cfg.fill('1.7')
            p.evaluate('()=>flush()')
            assert p.evaluate('d.upscaleCfg')==1.7
            assert p.input_value('#srCfg')=='1.7'
            p.select_option('#srModel','relayvsr')
            assert sr_cfg.is_hidden()
            p.select_option('#srSelect',key+'.png')
            p.wait_for_function("()=>document.getElementById('srPicture').naturalWidth===16")
            assert p.locator('#srAudio').is_hidden()
            # Commit the source change before creating the synthetic comparison.
            p.evaluate('()=>flush()')
            p.evaluate("()=>{srOutput=srActive;pictureCompare(true)}")
            p.wait_for_function("()=>document.getElementById('srAfter').naturalWidth===16")
            rect=p.locator('#srImages').bounding_box()
            x,y=rect['x']+rect['width']*.35,rect['y']+rect['height']*.48
            p.mouse.move(x,y);p.mouse.wheel(0,-180)
            p.wait_for_selector('#srStage.zoomed',timeout=2000)
            saved=p.evaluate("()=>[compareZoom.x,$('#srSplit').value]")
            p.mouse.down();p.mouse.move(x+24,y+16);p.mouse.up()
            assert p.evaluate("([x,split])=>compareZoom.x!==x && $('#srSplit').value===split && getComputedStyle($('#srPicture')).transform===getComputedStyle($('#srAfter')).transform",saved)
            p.mouse.dblclick(x,y)
            assert p.evaluate("()=>compareZoom.scale===1 && !compareZoom.x && !compareZoom.y")
            p.evaluate("()=>{pictureCompare(false);srOutput=''}")
            p.click('#srClearPreview')
            assert p.locator('#srImages').is_hidden() and p.input_value('#srSelect')==key+'.png'
            p.click('#srOriginal')
            p.wait_for_selector('#srPicture')
            # Task owner comes from submitted parameters even when the active page changes.
            original=p.evaluate('()=>srActive')
            views={}
            def switch(page):
                p.click('#'+dict(image='imagePage',video='videoPage',upscale='srOpen')[page])
                p.wait_for_function('name=>monitorPage()===name',arg=page)
                return p.evaluate("()=>srPage.hidden?showing:srActive")
            for page in ('video','image','upscale'):
                views[page]=switch(page)
            assert views['upscale']==original
            for n,(owner,mode,tool) in enumerate([
                ('image','text','still'),('video','ref',''),('upscale','relayvsr','relay'),
                ('video','frames',''),('image','ref','ideogram'),('upscale','seedvr2-7b','')]):
                ident='H3_20261218_015000_%06d'%n
                preview=owner=='video' or tool=='still'
                with s.lock:
                    s.active=dict(job,id=ident,params=dict(mode=mode,pro=dict(tool=tool)),
                                  argv=['--preview','linear'] if preview else [])
                    if preview:s.runtime.capture(io.BytesIO(b'\x1b_Gf=24,s=1,v=1;YWJj\x1b\\'),io.BytesIO(),ident)
                p.wait_for_function('id=>live.running?.id===id',arg=ident)
                for page in ('video','image','upscale'):
                    assert switch(page)==views[page],(owner,page,views)
                    expected=dict(image='pictureProgress',video='videoProgress',upscale='srProgress')[owner]
                    bars=p.locator('.monitorProgress:not([hidden])').evaluate_all('els=>els.map(el=>el.id)')
                    assert bars==([expected] if owner==page else []),(owner,page,bars)
                    if owner==page:
                        assert p.is_visible('#'+expected)
                        p.wait_for_selector('#'+expected+' code b:not(:empty)',state='attached')
                    if preview and owner==page:p.wait_for_selector('#sampleFrame')
                    else:assert p.locator('#sampleFrame').is_hidden()
            with s.lock:s.active=s.runtime.frame=None
            p.wait_for_function('()=>!live.running')
            assert not p.locator('.monitorProgress:not([hidden])').count()
            p.click('#imagePage')
            p.click('#tools [data-tab="history"]')
            p.hover('#reel .take')
            p.click('#reel [data-dismiss]')
            assert not p.is_checked('#recycleVideos')
            p.click('#keepHistory')
            p.hover('#reel .take')
            p.click('#reel [data-dismiss]')
            p.click('#doClear')
            p.wait_for_selector('#reel .take',state='detached')
            assert (folder/name).is_file()
            # Two different workflows output PNG files. Completing either must not replace the other.
            switch('upscale')
            p.select_option('#srSelect',ids[0])
            p.wait_for_function('f=>srSource===f',arg=ids[0])
            def finish_image(suffix,params):
                ident='H3_20261218_023000_'+suffix
                Image.new('RGB',(8,8)).save(folder/(ident+'.png'))
                with s.lock:
                    s.persist(dict(id=ident,pid='general',status='done',start=time.time()-3,end=time.time(),
                                   params=params,label='Generated',outputDir=str(folder),outputName=ident+'.png'))
                p.evaluate('()=>sync(true)')
                return ident+'.png'
            upscale_params=p.evaluate("()=>({mode:d.upscaleModel,source:srSource,scale:superScale(),pro:{tool:'relay'}})")
            image=finish_image('abab01',dict(mode='text',pro={'tool':'still'}))
            assert p.evaluate('()=>srActive')==ids[0]
            assert switch('image')==image
            scaled=finish_image('abab02',upscale_params)
            assert p.evaluate('()=>showing')==image
            actual=switch('video')
            assert actual==views['video'],(actual,views,p.evaluate("()=>[newestResult,lastFinish,d.view,resultState,monitorKey,live.pid]"))
            assert switch('upscale')==scaled
            p.click('#srOriginal')
            assert switch('image')==image
            assert switch('upscale')==ids[0]
            p.reload()
            p.wait_for_function('()=>!!live&&!srPage.hidden&&!!srSource')
            assert p.evaluate('()=>!srActive&&!showing')
            assert switch('image')==''
            p.click('#tools [data-tab="history"]')
            p.locator('#reel [data-show]').first.click()
            p.wait_for_selector('#media img')
            p.evaluate('()=>flush()')
            p.reload()
            p.wait_for_selector('.imagePage #media:empty')
            assert p.evaluate('()=>!!d.view&&!showing')
            # Clear only checked statuses, scoped to the page, project and active filters.
            def history_job(n,status,params,owner='general',day='19'):
                # Enqueued on the 18th, but still running at midnight. Filter
                # on the same local completion date shown in the card.
                ident=f'H3_20261218_235955_{n:06d}'
                end=time.mktime((2026,12,int(day),0,0,5,0,0,-1))
                with s.lock:
                    s.persist(dict(id=ident,pid=owner,status=status,start=end-10,end=end,
                                   params=params,outputDir=str(folder),label=status))
                return ident
            lost=history_job(1,'done',params)
            failed=history_job(2,'error',params)
            other=history_job(3,'error',params,pid)
            queued=history_job(4,'queued',params)
            cancelled=history_job(5,'cancelled',video)
            interrupted=history_job(6,'interrupted',video)
            unfiltered=history_job(7,'cancelled',video,day='20')
            p.evaluate('()=>sync(true)')
            def group(status):
                return p.locator(f'#workspaceDialog[open] #historyGroups input[value="{status}"]')
            def cleared():
                return set(d.db['clearedHistory']['general'])
            p.click('#clearHistory')
            group('all').wait_for()
            assert p.is_disabled('#doClear') and group('cancelled').is_disabled()
            assert group('error').locator('..').locator('.count').inner_text()=='1'
            group('all').check()
            assert p.locator('#doClear').inner_text().endswith('(4)')
            p.check('#recycleVideos')
            group('done').uncheck()
            assert not p.is_checked('#recycleVideos') and not p.is_visible('#recycleVideos')
            assert group('all').evaluate('el=>el.indeterminate')
            # Restored between opening and confirming: do not clear it as missing.
            restored=folder/(lost+'.png')
            Image.new('RGB',(4,4)).save(restored)
            p.click('#doClear')
            p.wait_for_function("id=>historyJobs().some(j=>j.id===id&&j.status==='done')",arg=lost)
            assert cleared()=={key}
            restored.unlink()
            p.click('#clearHistory')
            group('missing').check()
            group('error').check()
            p.click('#doClear')
            p.wait_for_function('id=>!historyJobs().some(j=>j.id===id)',arg=lost)
            assert cleared()=={key,lost,failed}
            assert p.locator('#reel .take').count()==2
            assert all('耗时' in line for line in p.locator('#reel .takeTime').all_text_contents())
            p.click('#clearHistory')
            group('done').check()
            assert not p.is_checked('#recycleVideos')
            p.click('#doClear')
            p.wait_for_selector('#reel .take',state='detached')
            assert (folder/image).is_file() and (folder/scaled).is_file()
            assert queued not in cleared() and not d.db['clearedHistory'].get(pid)
            switch('video')
            p.click('#tools [data-tab="history"]')
            p.wait_for_selector('#reel .takeTime time')
            assert '12/19 00:00' in p.locator('#reel .takeTime time').all_text_contents()
            p.click('#historyFilter')
            p.select_option('#dateFilter','2026-12-19')
            p.click('#filterApply')
            p.click('#clearHistory')
            group('all').check()
            assert p.locator('#doClear').inner_text().endswith('(2)')
            p.click('#doClear')
            p.wait_for_function("()=>!filteredHistory().length")
            assert {cancelled,interrupted}<=cleared() and unfiltered not in cleared()
            assert not errors,errors
            b.close()
        srv.shutdown()
        srv.server_close()
        print('PASS general output, copy, restore, settings, dock, monitor isolation, progress, preview and completion')
if __name__=='__main__':check()
