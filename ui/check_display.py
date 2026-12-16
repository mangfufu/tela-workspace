"""Exercise language, settings and video wipe in a disposable local project."""
import tempfile,threading,subprocess,time,shutil,io
import runtime
from pathlib import Path
from unittest.mock import patch
from playwright.sync_api import sync_playwright
import server as s
from workspace import Desk

def check_monitor(browser,files):
    # A paused test queue and a synthetic preview exercise the actual HTTP and UI paths.
    s.desk.db['paused']=True
    draft=s.desk.project['draft']
    draft.update(prompt='Studio test',view=files[0],refs=[dict(file=files[0],type='video')],seed=0)
    with browser.new_page(locale='zh-CN',viewport={'width':1366,'height':768}) as page:
        page.set_default_timeout(6000)
        page.goto(s.URL)
        page.wait_for_function("()=>moving()?.readyState>=2")
        assert page.locator('.assetPanel').bounding_box()['height']==page.locator('.resultPanel').bounding_box()['height']
        assert page.locator('.assetView + .mediaActions .add').first.is_visible()
        page.click('#editor')
        assert page.locator('#editor').get_attribute('aria-expanded')=='true'
        page.click('#editor')
        page.click('#fullscreen')
        page.wait_for_function("()=>document.fullscreenElement?.matches('.monitor')")
        assert page.locator('#play').is_visible() and page.locator('#seek').is_visible()
        page.click('#fullscreen')
        page.wait_for_function("()=>!document.fullscreenElement")
        page.click('#livePreview')
        page.wait_for_function("()=>live.engine.preview==='linear'")
        duration=page.locator('#duration input')
        assert page.evaluate("()=>Array.from({length:651},(_,i)=>i+1).every(n=>toFrames(toSeconds(n))===n)")
        assert float(duration.input_value())==round(draft['frames']/24,2)
        assert page.inner_text('#frameRate')=='24 fps'
        duration.fill('15')
        assert page.inner_text('#frameCount')=='360 帧'
        duration.press('Tab')
        page.wait_for_function('()=>live.project.draft.frames===360')
        duration.fill('5.5')
        assert page.inner_text('#frameCount')=='132 帧'
        page.select_option('#seedMode','dec')
        page.click('#cmd')
        page.wait_for_selector('dialog pre')
        assert '--frames 132' in page.locator('dialog pre').inner_text()
        assert '--preview linear' in page.locator('dialog pre').inner_text() and draft['seed']==0
        page.click('#close')
        def check_run(label):
            assert page.locator('#run span').inner_text()==label
            assert page.locator('#run').get_attribute('title')==label
            assert page.locator('#run kbd').text_content()=='Ctrl ↵'
        check_run('生成')
        page.click('#run')
        page.wait_for_function('()=>d.seed===4294967295 && live.queue.length===1')
        check_run('生成')
        with s.lock:
            job=s.desk.queue.pop()
            assert job['params']['seed']==0
            job.update(start=time.time()-81,status='running',started=True)
            s.active=job
            s.persist(job)
            s.desk.record('Demo','Render',job=job['id'])
            runtime.capture(io.BytesIO(b'\x1b_Gf=24,s=1,v=1;YWJj\x1b\\'),io.BytesIO(),job['id'])
        page.wait_for_selector('#sampleFrame')
        check_run('加入队列')
        assert page.locator('#sampleFrame').evaluate('img=>img.naturalWidth')==1
        with s.lock:
            shutil.copyfile(s.IN/files[1],s.OUT/s.pro.label_file(job))
            job.update(end=job['start']+81,status='done')
            runtime.frame=s.active=None
            s.persist(job)
            s.desk.finished(job)
        page.wait_for_function("()=>showing===newestResult && !!newestResult && moving()?.readyState>=2")
        check_run('生成')
        assert duration.input_value()=='5.5'
        assert draft['view']==files[0] and page.locator('.takeTime').inner_text().endswith('01:21')
        page.reload()
        page.wait_for_function('()=>!!live && !!showing && showing===newestResult')
        page.click('.assetView')
        page.wait_for_function('()=>showing!==newestResult')
        page.click('#latestResult')
        page.wait_for_function('()=>showing===newestResult && !writing && !Object.keys(pending).length')

def test():
 with tempfile.TemporaryDirectory() as root,patch.object(Desk,'monitor',lambda self:None):
    s.DATA=Path(root);s.IN=s.DATA/'inputs';s.JOBS=s.DATA/'jobs';s.OUT=s.DATA/'output'
    for path in (s.IN,s.JOBS,s.OUT):path.mkdir()
    s.VERSION='0.5.22';s.GPU='Test'
    s.desk=Desk(s)
    assert s.pro.clean_name('Test \u00b7 clip')=='Test clip'
    assert s.pro.output_name({'engine':{'name':'{project}_{label}'},'label':'a\u00b7b'},'test','A\u2022B')=='A B_a b_test.mp4'
    files=['a'*32+'.mp4','b'*32+'.mp4']
    for f,color in zip(files,['red','blue']):
        subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','color='+color+':size=180x320:rate=24:duration=5','-c:v','libx264','-pix_fmt','yuv420p',str(s.IN/f)],check=True)
        s.desk.uploaded('local','Demo',dict(file=f,type='video',name='原片\u00b7'+color+'.mp4',folder='Test'))
    srv=s.LocalServer(('127.0.0.1',0),s.Handler);s.URL='http://127.0.0.1:'+str(srv.server_port)
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel='msedge',headless=True,args=['--disable-gpu'])
        for lang in ['en-US','zh-CN']:
            p=b.new_page(locale=lang,viewport={'width':1366,'height':768})
            errors=[]
            p.on('pageerror',lambda e:(errors.append(str(e)),print('ERROR',e)))
            p.set_default_timeout(4500)
            p.goto(s.URL);p.wait_for_function('()=>!!live')
            assert p.locator('#run span').inner_text()==('Generate' if lang.startswith('en') else '生成')
            def inspect():
                found=p.evaluate(r"""()=>{let nodes=[...document.querySelectorAll('body *:not(script,style,pre)')]
                return [...new Set(nodes.flatMap(el=>[el.title,el.placeholder,el.getAttribute('aria-label'),...[...el.childNodes].filter(n=>n.nodeType===3).map(n=>n.nodeValue)]).filter(s=>s&&(/[\u00b7\u2022]/.test(s)||(englishUI&&/[一-龥]/.test(s)&&!s.includes('.mp4')))))]}""")
                assert set(found)<=set(['本地项目']),found[:20]
            assert p.locator('#studioManage').get_attribute('title')==('Workspace tools' if lang.startswith('en') else '工作台工具')
            p.click('#settings');inspect()
            assert p.locator('.studioNav button').count()==8
            graph=p.locator('#op-cuda-graph')
            assert graph.locator('option').all_text_contents()==(['Auto','On','Off'] if lang.startswith('en') else ['自动','开启','关闭'])
            assert graph.input_value()=='auto'
            graph.select_option('off')
            p.click('#opClear')
            assert graph.input_value()=='auto'
            assert p.evaluate('''()=>[...document.querySelectorAll('#opBody select[data-pro]')].every(el=>{
                const names=[...el.options].map(o=>o.textContent.toLowerCase())
                return new Set(names).size===names.length
            })''')
            def apply_settings():
                p.click('#opApply')
                p.wait_for_function("()=>!document.querySelector('#opApply').disabled && !!document.querySelector('#applied').textContent")
                assert p.locator('dialog').is_visible()
            scroll=p.locator('#opBody').evaluate('el=>{el.scrollTop=el.scrollHeight;return el.scrollTop}')
            apply_settings()
            assert p.locator('#opBody').evaluate('el=>el.scrollTop')==scroll
            assert 'cuda-graph' not in s.desk.db.get('engine',{})
            graph.select_option('off')
            p.click('[data-page="输出"]')
            p.fill('#op-crf','15')
            apply_settings()
            assert p.locator('#op-crf').is_visible()
            assert s.desk.db['engine']['cuda-graph']=='off' and s.desk.db['engine']['crf']=='15'
            p.fill('#op-crf','16')
            apply_settings()
            assert s.desk.db['engine']['crf']=='16'
            p.fill('#op-crf','17')
            p.click('#opCancel')
            p.wait_for_selector('dialog',state='hidden')
            p.click('#settings')
            p.click('[data-page="输出"]')
            assert p.input_value('#op-crf')=='16'
            p.click('#opClear')
            p.click('[data-page="性能"]')
            p.click('#opClear')
            apply_settings()
            assert 'crf' not in s.desk.db['engine'] and 'cuda-graph' not in s.desk.db['engine']
            p.click('#close')
            p.click('#studioManage')
            assert p.locator('.studioNav button').count()==4
            for btn in p.locator('.studioNav button').all():btn.click();inspect()
            p.click('#close')
            p.click('#studioTools')
            for btn in p.locator('.studioNav button').all():btn.click();inspect()
            p.click('[data-page="长视频"]')
            p.fill('#op-longFrames','45.5')
            p.click('[data-page="故事板"]')
            p.click('#opAdd')
            p.fill('[data-val=frames]','2.5')
            p.click('[data-page="长视频"]')
            assert p.input_value('#op-longFrames')=='45.5'
            p.click('[data-page="故事板"]')
            assert p.input_value('[data-val=frames]')=='2.5'
            inspect()
            p.click('#close')
            p.evaluate('f=>openSuper(f)',files[0])
            p.wait_for_function('()=>srPlayer.readyState>=2')
            p.evaluate("()=>document.getElementById('srCompare').click()")
            p.select_option('#wipeSelect',files[1])
            p.wait_for_function('()=>wipeVideo.readyState>=2')
            inspect()
            area=p.locator('#wipeArea').bounding_box()
            assert abs(area['width']/area['height']-9/16)<.01,area
            p.mouse.move(area['x']+.5*area['width'],area['y']+50);p.mouse.down()
            p.mouse.move(area['x']+.75*area['width'],area['y']+50);p.mouse.up()
            assert abs(p.evaluate('wipePos')-75)<1
            p.keyboard.press('ArrowLeft')
            assert abs(p.evaluate('wipePos')-73)<1
            p.click('#wipePlay');p.wait_for_function('()=>wipeVideo.currentTime>.3 && srPlayer.currentTime>.3')
            p.click('#wipePlay')
            p.locator('#wipeSeek').evaluate("el=>{el.value=5000;el.dispatchEvent(new Event('input'))}")
            p.wait_for_function("()=>!srPlayer.seeking&&!wipeVideo.seeking&&Math.abs(srPlayer.currentTime-2.5)<.05&&Math.abs(wipeVideo.currentTime-2.5)<.05")
            p.click('#srOriginal')
            assert p.locator('#wipe').is_hidden() and p.evaluate('srPlayer.controls && wipeVideo.paused')
            p.evaluate('''files=>{
                jobs.unshift({id:files[1].slice(0,-4),pid:live.pid,status:'done',params:{mode:d.upscaleModel,scale:superScale(),source:files[0]}})
                updateSuperPage()
            }''',files)
            p.click('#srResult');p.wait_for_function('()=>srPlayer.readyState>=2')
            p.click('#srCompare')
            p.wait_for_function('()=>!wipePanel.hidden && wipeVideo.readyState>=2 && srActive===srSource && wipeFile===srOutput')
            p.click('#srBack')
            assert p.evaluate("wipeVideo.paused && !wipeVideo.hasAttribute('src')")
            assert not errors,errors
            p.close()
        fileset=s.scan()
        for f in fileset.values():
            if not f['installed']:f.update(installed=True,path=f['name'])
        with patch.object(s,'scan',lambda:fileset):
            check_monitor(b,files)
        b.close()
    srv.shutdown();srv.server_close()
    print('PASS: locales, settings, split view, keyboard, seek and playback')
if __name__=='__main__':test()
