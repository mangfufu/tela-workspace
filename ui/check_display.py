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
    # Sampling preview requires an explicit one-shot render.
    assert s.desk.db['engine']['resident']=='serve'
    s.desk.db['engine']['resident']='render'
    draft=s.desk.project['draft']
    draft.update(prompt='Studio test',view=files[0],refs=[dict(file=files[0],type='video')],seed=0)
    with browser.new_page(locale='zh-CN',viewport={'width':1366,'height':768}) as page:
        page.set_default_timeout(6000)
        no_updates={'workspace':{'status':'current'},'engine':{'status':'current'}}
        update_result=no_updates
        page.route('**/api/updates',lambda route:route.fulfill(json=no_updates))
        page.route('**/api/updates?refresh=1',lambda route:route.fulfill(json=update_result))
        page.goto(s.URL)
        page.wait_for_selector('#media #browse')
        assert not page.evaluate('()=>showing')
        page.evaluate('file=>viewMedia(file)',files[0])
        page.wait_for_function("()=>moving()?.readyState>=2")
        assert page.locator('#import + #leftPanel').count()==1
        assert page.locator('#shotReset + #rightPanel').count()==1
        for close, expand, side in [('#leftPanel','#openLeftPanel','#librarySidebar'),('#rightPanel','#openRightPanel','#parameterSidebar')]:
            page.click(close)
            assert page.locator(side).is_hidden()
            handle=page.locator(expand)
            assert handle.is_visible()
            page.mouse.move(0 if close=='#leftPanel' else 1365,400)
            handle.focus()
            page.keyboard.press('Enter')
            assert page.locator(side).is_visible()
        def queue_height():return page.locator('.resultPanel').bounding_box()['height']
        grip=page.locator('#queueGrip')
        toggle=page.locator('#queueToggle')
        initial=queue_height()
        assert abs(page.locator('.assetPanel').bounding_box()['height']-initial)<1
        box=grip.bounding_box()
        x,y=box['x']+box['width']/2,box['y']+box['height']/2
        page.mouse.move(x,y)
        page.mouse.down()
        page.mouse.move(x,y-70,steps=8)
        page.mouse.up()
        assert abs(queue_height()-initial-70)<1
        toggle.click()
        assert page.locator('#queueList').is_hidden() and queue_height()==toggle.locator('..').bounding_box()['height']
        assert toggle.get_attribute('aria-expanded')=='false'
        page.reload()
        page.wait_for_selector('#media #browse')
        assert page.locator('#queueList').is_hidden()
        toggle.click()
        assert page.locator('#queueList').is_visible() and abs(queue_height()-initial-70)<1
        grip.press('ArrowDown')
        assert abs(queue_height()-initial-46)<1
        grip.dblclick()
        assert abs(queue_height()-initial)<1
        page.evaluate('file=>viewMedia(file)',files[0])
        page.wait_for_function("()=>moving()?.readyState>=2")
        assert page.locator('.assetView + .mediaActions .add').first.is_visible()
        sound=page.locator('#soundRow input')
        original=page.locator('#forcedRow input')
        assert sound.is_checked() and sound.is_enabled()
        assert abs(sound.bounding_box()['x']-original.bounding_box()['x'])<1
        original.check()
        assert sound.is_visible() and sound.is_disabled() and sound.is_checked()
        original.uncheck()
        assert sound.is_enabled() and sound.is_checked()
        for key in ['schedule','spark']:
            checkbox=page.locator('input[data-key="'+key+'"]')
            if checkbox.is_visible():
                assert abs(sound.bounding_box()['x']-checkbox.bounding_box()['x'])<1
        page.wait_for_function('()=>!live.project.draft.forceAudio && !writing && !Object.keys(pending).length')
        assert page.locator('#playerVolume').is_visible()
        slider=page.locator('#playerVolume').bounding_box()
        mute_button=page.locator('#mute').bounding_box()
        assert mute_button['x']+mute_button['width']<=slider['x']
        assert slider['x']+slider['width']<=page.locator('.controls').bounding_box()['x']
        page.locator('#playerVolume').press('Home')
        page.wait_for_function('()=>moving().volume===0')
        page.click('#mute')
        assert page.evaluate('moving().volume===1&&!moving().muted')
        page.locator('#playerVolume').fill('37')
        page.wait_for_function('()=>moving().volume===.37&&srPlayer.volume===.37')
        page.click('#mute')
        assert page.evaluate('moving().muted')
        page.click('#mute')
        assert page.evaluate('!moving().muted&&moving().volume===.37')
        page.click('#settings')
        page.click('[data-page="预览"]')
        assert page.input_value('#previewVolume')=='37'
        page.click('[data-page="关于"]')
        assert page.locator('.repoRow a:visible').evaluate_all('links=>links.map(a=>a.href)')==[
            'https://github.com/mangfufu/tela-workspace','https://github.com/sfumato-ai/tela']
        assert page.is_hidden('#opApply') and page.is_hidden('#opClear')
        assert page.is_visible('#checkUpdates') and not page.locator('[data-page="更新"]').count()
        update_result={
            'workspace':{'installed':'v0.3.0','latest':'v0.3.0','status':'current','url':'https://github.com/mangfufu/tela-workspace/releases/tag/v0.3.0'},
            'engine':{'installed':'0.5.22','latest':'v0.5.23','status':'update','url':'https://github.com/sfumato-ai/tela/releases/tag/v0.5.23'},
        }
        page.click('#checkUpdates')
        page.wait_for_selector('#updateResults a')
        assert page.locator('#updateResults .updateItem').count()==2
        assert page.locator('#updateResults .updateItem').first.inner_text().count('v0.3.0')==2
        assert page.locator('#updateResults a').first.get_attribute('href').endswith('/releases/tag/v0.3.0')
        assert '新版引擎的功能可能尚未适配' in page.inner_text('#updateResults')
        update_result['engine'].update(status='unavailable',latest='',reason='timeout')
        page.click('#checkUpdates')
        page.locator('#updateResults').get_by_text('GitHub 查询超时').wait_for()
        assert not page.locator('#updateResults p').count()
        update_result=no_updates
        page.click('#close')
        page.click('#editor')
        assert page.locator('#editor').get_attribute('aria-expanded')=='true'
        page.click('#editor')
        with patch.object(s,'open_folder') as opener:
            with page.expect_response('**/api/folder'):
                page.click('#openOutput')
            opener.assert_called_once_with('outputs',None)
        page.click('#fit')
        assert page.get_attribute('#fit','aria-pressed')=='true'
        page.click('#play')
        page.wait_for_function('()=>!moving().paused && moving().currentTime>0')
        def gesture():
            area=page.locator('#stage').bounding_box()
            x,y=area['x']+area['width']/2+15,area['y']+area['height']/2
            page.mouse.move(x,y)
            page.mouse.wheel(0,-240)
            page.wait_for_function('()=>!document.querySelector("#zoomReset").hidden')
            matrix='()=>new DOMMatrix(getComputedStyle(moving()).transform).toFloat64Array().join(",")'
            def values():return list(map(float,page.evaluate(matrix).split(',')))
            before=values()
            assert before[0]>1 and abs(before[12]-15*(1-before[0]))<2
            page.mouse.down()
            page.mouse.move(x+45,y-18,steps=5)
            page.mouse.up()
            after=values()
            assert abs(after[12]-before[12]-45)<2 and abs(after[13]-before[13]+18)<2
            page.mouse.wheel(0,120)
            page.wait_for_function('s=>new DOMMatrix(getComputedStyle(moving()).transform).a<s',arg=after[0])
            page.mouse.dblclick(x,y)
            assert page.locator('#zoomReset').is_hidden() and page.evaluate('!moving().paused')
        gesture()
        page.click('#fullscreen')
        page.wait_for_function("()=>document.fullscreenElement?.matches('.monitor')")
        assert page.locator('#play').is_visible() and page.locator('#seek').is_visible()
        page.locator('#fit').wait_for(state='visible')
        gesture()
        page.click('#play')
        page.click('#fit')
        page.click('#fullscreen')
        page.wait_for_function("()=>!document.fullscreenElement")
        page.click('#catalog')
        page.click('#local')
        assert page.locator('#models a').count()==0
        assert 'Demo-H3-Ref2VA' in page.inner_text('#models')
        page.click('#all')
        page.fill('#query','nvfp4')
        assert 'minimax-h3-ref2va-nvfp4' in page.inner_text('#models')
        assert 'Demo-H3-Ref2VA' not in page.inner_text('#models')
        assert page.locator('#models a[href*="MiniMax-H3-NVFP4"]').count()>=3
        page.click('#close')
        assert page.locator('[data-key=dit] option[value=refnv]').count()==1
        assert page.locator('[data-key=dit] option[value=flnv]').count()==1
        assert page.locator('[data-key=dit] option[value=userdemo]').count()==1
        assert page.locator('#livePreview').is_hidden()
        assert not page.locator('#latestResult').count()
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
            assert abs(page.locator('#run').bounding_box()['width']-page.locator('#openOutput').bounding_box()['width'])<=1
            assert page.locator('#run span').inner_text()==label
            assert page.locator('#run').get_attribute('title')==label
            assert page.locator('#run kbd').text_content()=='Ctrl ↵'
        check_run('生成')
        page.click('#run')
        page.wait_for_function('()=>d.seed===4294967295 && live.queue.length===1')
        check_run('生成')
        # The same queued job opens in each page's monitor, never in a parameter dialog.
        submitted=s.desk.queue[0]['params']['prompt']
        with browser.new_page(locale='zh-CN',viewport={'width':1366,'height':768}) as review:
            review.set_default_timeout(7000)
            review.route('**/api/updates',lambda route:route.fulfill(json=no_updates))
            review.goto(s.URL)
            review.wait_for_selector('#queueList [data-task]')
            for button,monitor in [('imagePage','.monitor'),('srOpen','.srMonitor'),('videoPage','.monitor')]:
                review.click('#'+button)
                review.wait_for_selector('#'+button+'[aria-pressed=true]')
                assert review.locator('.resultPanel').bounding_box()['x']<5
                assert review.locator('.resultPanel #pause').is_visible()
                review.click('#queueToggle')
                assert review.locator('#queueList').is_hidden()
                review.click('#queueToggle')
                review.click('#queueList [data-task]')
                assert review.locator(monitor+' #taskPreview').is_visible()
                assert review.locator('#taskPreview .taskPrompts p').first.inner_text()==submitted,button
                assert not review.locator('dialog[open]').count()
                review.click('#exitTask')
                assert review.locator('#taskPreview').is_hidden()
                review.click('#queueList [data-inspect]')
                review.wait_for_selector('#workspaceDialog[open]')
                review.click('#close')
        # Switching the shared draft to image mode temporarily removes the video references bin.
        page.wait_for_selector('#videoPage[aria-pressed=true]')
        page.click('#tree [data-bin="/refs"]')
        page.click('#queueList [data-task]')
        assert page.locator('#taskPreview').is_visible() and not page.locator('dialog[open]').count()
        assert page.locator('#taskPreview .taskPrompts p').first.inner_text()==submitted
        assert page.locator('#taskPreview [data-file]').first.get_attribute('data-file')==files[0]
        assert not page.locator('#reel .take').count()
        with s.lock:
            job=s.desk.queue.pop()
            assert job['params']['seed']==0
            job.update(start=time.time()-81,status='running',started=True)
            s.active=job
            s.persist(job)
            s.desk.record('Demo','Render',job=job['id'])
            runtime.capture(io.BytesIO(b'\x1b_Gf=24,s=1,v=1;YWJj\x1b\\'),io.BytesIO(),job['id'])
        page.wait_for_function('()=>live.running?.preview===1 && live.running.previewEnabled')
        # An active summary consumes the existing push stream, not a full log per tick.
        requests=[]
        page.on('request',lambda req:requests.append(req.url) if '/api/log/' in req.url else None)
        task_log=s.JOBS/(job['id']+'.log')
        task_log.write_bytes(b'serve pid=321 reuse=1\nserve ready_ms=210\nserve 0%\nserve 42%\n')
        page.click('#tools [data-tab="log"]')
        page.wait_for_function("()=>document.querySelector('#feed .logRunning')?.innerText.includes('42%')")
        assert 'serve 0%' not in page.inner_text('#feed') and '复用服务' in page.inner_text('#feed')
        assert not requests
        page.wait_for_selector('#sampleFrame')
        assert page.locator('#taskPreview').is_visible()
        page.click('#exitTask')
        assert page.locator('#taskPreview').is_hidden()
        assert page.locator('#monitorModes button:visible').count()==3
        assert page.is_disabled('#videoCompare') and page.is_disabled('#sgWatch')
        assert page.is_disabled('#freeMemory')
        page.locator('.assetView').first.click()
        page.wait_for_selector('#mediaViewer video[controls]')
        assert page.locator('#sampleFrame').is_visible()
        page.mouse.click(5,5)
        page.wait_for_selector('#mediaViewer',state='hidden')
        assert page.locator('#sampleFrame').is_visible()
        assert not s.desk.db['engine'].get('preview')
        check_run('加入队列')
        assert page.locator('#sampleFrame').evaluate('img=>img.naturalWidth')==1
        # While the status endpoint cannot take the lock, real Kitty packets
        # must still reach the monitor through the independent binary stream.
        with s.lock:
            page.evaluate('''()=>{window.previewLoads=0;document.querySelector('#sampleFrame').addEventListener('load',()=>window.previewLoads++)}''')
            burst=b''.join(b'\x1b_Gf=24,s=1,v=1;'+rgb+b'\x1b\\' for rgb in (b'YWJj',b'/wAA',b'AP8A',b'AAD/'))
            runtime.capture(io.BytesIO(burst),io.BytesIO(),job['id'])
            page.wait_for_function('()=>previewIndex===4 && window.previewLoads===3',timeout=3000)
        title=page.title()
        page.evaluate('''()=>{
            window.chimes=0
            const start=AudioBufferSourceNode.prototype.start
            AudioBufferSourceNode.prototype.start=function(...args){window.chimes++;return start.apply(this,args)}
        }''')
        page.evaluate('''()=>{
            Object.defineProperty(document,'hasFocus',{configurable:true,value:()=>false})
        }''')
        with s.lock:
            job['outputName']='Studio sample_'+job['id']+'.mp4'
            shutil.copyfile(s.IN/files[1],s.job_dir(job)/s.pro.label_file(job))
            job.update(end=job['start']+81,status='done')
            job['minAvailableMiB']=4096
            with task_log.open('ab') as log:
                log.write(b'dit_load resident=29/50\ndit_stream resident=18/50\ncache prompt=miss\n')
                log.write(b'[tela:perf] event=weight_spill reason=tight_host_ram\n')
                log.write(b'[tela:perf] load=0.42s enc=11.92s dit=62.12s vae=3.93s total=78.4s peak_vram=13.31GiB\n')
            runtime.frame=s.active=None
            s.persist(job)
            s.desk.finished(job)
        page.wait_for_function("()=>showing===newestResult && !!newestResult && moving()?.readyState>=2")
        page.wait_for_selector('#feed .logTimes')
        summary=page.inner_text('#feed')
        assert len(requests)==1 and all(x in summary for x in ('采样 62.12 s','耗时 01:21','13.31 GiB','4.0 GiB','溢写','18/50','底模加载 1 次'))
        assert 'serve 42%' not in summary
        assert '编码后重载底模 59.03 s' in page.evaluate("""()=>diagnostics.summary(
            {id:'fixture',status:'done'},null,'serve pid=321 reuse=1\\ncodecs dit_load_after_encode kind=reload ms=59028.3')""")
        page.click('#logMode')
        page.wait_for_function("()=>document.querySelector('#feed pre')?.innerText.includes('serve 42%')")
        page.click('#logMode')
        page.wait_for_selector('#feed .logTimes')
        assert len(requests)==1
        assert page.locator('[aria-controls="performance"]').count()==1
        quick=page.locator('.dock footer #performanceQuick')
        quick.click()
        assert quick.get_attribute('aria-expanded')=='true' and page.is_visible('#performance')
        assert page.locator('#performance .sensor').count()==4
        quick.click()
        assert quick.get_attribute('aria-expanded')=='false' and page.is_hidden('#performance')
        page.set_viewport_size(dict(width=760,height=768))
        assert quick.is_visible()
        quick.click()
        assert page.is_visible('#performance')
        page.click('#docksize')
        assert quick.get_attribute('aria-expanded')=='false'
        page.set_viewport_size(dict(width=1366,height=768))
        page.wait_for_function('()=>window.chimes===1')
        assert page.title()=='（1）'+title
        page.evaluate('()=>sync(true)')
        assert page.evaluate('window.chimes')==1
        assert page.title()=='（1）'+title
        page.evaluate('''()=>{
            const done={status:'done',end:live.clock}
            const jobs=[{...done,id:'image'},{...done,id:'upscale'},
                {...done,id:'old',end:1},{...done,id:'cancelled',status:'cancelled'},
                {...done,id:'failed',status:'error'},{...done,id:'deleted',cleared:true}]
            notifyFinished(jobs,live.clock)
            notifyFinished(jobs,live.clock)
        }''')
        assert page.title()=='（3）'+title
        page.wait_for_function('()=>window.chimes===2')
        page.evaluate('''()=>{
            delete document.hasFocus
            window.dispatchEvent(new Event('focus'))
        }''')
        assert page.title()==title
        page.evaluate('''async()=>{
            const group={id:'sequence',status:'rendering'}
            const clip={status:'done',id:'clip',segment:{group:group.id},end:live.clock+1}
            notifyFinished([clip],live.clock,group)
            notifyFinished([{status:'done',id:'merged',assembly:group.id,end:live.clock+2}],live.clock,{...group,status:'merging'})
            await navigator.locks.request('tw-completion-tone',()=>{})
        }''')
        assert page.evaluate('window.chimes')==2
        page.evaluate("()=>notifyFinished([],live.clock,{id:'sequence',status:'done'})")
        page.wait_for_function('()=>window.chimes===3')
        check_run('生成')
        page.evaluate("()=>openTab('queue')")
        done=page.locator('.completedJobs .qitem').filter(has=page.locator('[data-inspect="'+job['id']+'"]'))
        assert done.count()==1 and '已完成' in done.inner_text() and '01:21' in done.inner_text()
        assert not done.locator('[data-cancel],[data-up],[data-down]').count()
        assert page.evaluate('''()=>{
            const feed=document.createElement('div')
            const active={id:'busy',pid:live.pid,start:live.clock-1,cancelling:true}
            drawQueue(feed,live,[active,{id:'queued',pid:live.pid}])
            const rows=feed.querySelectorAll('.activeJobs .qitem')
            return !rows[0].querySelector('[data-cancel]') && !!rows[0].querySelector('button:disabled')
                && !!rows[1].querySelector('[data-cancel="queued"]:enabled')
        }''')
        assert page.inner_text('#qcount')=='0'
        assert duration.input_value()=='5.5'
        assert page.evaluate('''()=> {
            const feed=document.createElement('div'),prev=jobs
            try {
                jobs=[{pid:live.pid,id:'failed-image',params:d,status:'error',start:live.clock-1,end:live.clock,error:'Test error'}]
                const test=diagnostics.summary({...jobs[0],error:'needs RAM (available=3.41 GiB, reserve=3.98 GiB)'},null,'serve 44%')
                if(!test.includes('3.41 GiB')||!test.includes('3.98 GiB')||test.includes('serve 44%')||test.includes('阶段耗时'))return false
                drawQueue(feed,live,[])
                return !!feed.querySelector('[data-failure="failed-image"]') && feed.textContent.includes('Test error')
            } finally { jobs=prev }
        }''')
        assert page.locator('#download').get_attribute('title')=='另存为'
        page.evaluate("""()=>{window.showSaveFilePicker=async ({suggestedName})=>{
            window.testName=suggestedName;window.testBytes=0
            return {createWritable:async()=>new WritableStream({write(b){window.testBytes+=b.length}})}
        }}""")
        page.click('#download')
        page.wait_for_function('n=>window.testBytes===n',arg=(s.IN/files[1]).stat().st_size)
        assert page.evaluate('window.testName')==job['outputName']
        page.evaluate('()=>{window.showSaveFilePicker=undefined}')
        with page.expect_download() as download:
            page.click('#download')
        assert download.value.suggested_filename==job['outputName']
        assert download.value.path().read_bytes()==(s.IN/files[1]).read_bytes()
        assert draft['view']==files[0] and page.locator('.takeTime').text_content().endswith('01:21')
        page.reload()
        page.wait_for_function('()=>!!live && !showing && !!newestResult')
        assert not page.locator('#media video,#media img').count()
        page.evaluate("()=>openTab('queue')")
        assert done.count()==1 and '已完成' in done.inner_text()
        page.locator('.assetView').first.click()
        page.wait_for_function("()=>showing!==newestResult && moving()?.readyState>=2")
        assert page.evaluate('moving().volume===.37')
        assert page.locator('#mediaViewer').is_hidden()
        page.click('#tools [data-tab="history"]')
        assert page.locator('#tools .on').evaluate("el=>getComputedStyle(el,'::after').content")=='none'
        assert page.locator('#reel.filmstrip .takeTime').is_visible()
        assert page.inner_text('#reel .takeTime time')==time.strftime('%m/%d %H:%M',time.localtime(job['end']))
        assert '完成时间' in page.get_attribute('#reel .takeTime','title')
        page.locator('#reel.filmstrip .takeView').first.hover()
        page.wait_for_selector('#reel .takePicture video')
        page.click('#historyLayout')
        assert page.locator('#reel:not(.filmstrip) .takeTime').is_visible()
        page.locator('.takeView[data-show]').first.click()
        page.wait_for_function("()=>showing===newestResult && moving()?.readyState>=2")
        assert page.locator('#mediaViewer').is_hidden()
        assert page.locator('#download').get_attribute('download')==job['outputName']
        page.click('#binProject')
        assert page.locator('#projectList').bounding_box()['y']<page.locator('#new').bounding_box()['y']
        page.click('[data-delete-project="local"]')
        page.click('#confirmProjectDelete')
        page.click('#projectTrash')
        page.click('[data-purge-project="local"]')
        assert not page.locator('#recycleFolder').is_checked()
        assert page.locator('#recycleFolder').is_enabled()
        base=s.desk.project_dir('local')
        assert (base/'project.tela').is_file()
        page.click('#cancelProjectDelete')
        page.click('[data-purge-project="local"]')
        current=s.desk.db['current']
        old=s.desk.db['projects']['local']
        request=dict(pid=current,target='local',act='purge',expectedName=old['name'],deletedAt=old['deletedAt'],confirm=True)
        for invalid in ({'confirm':False},{'deletedAt':0},{'target':current},{'expectedName':'other'}):
            try:s.desk.action('project',{**request,**invalid},'Test')
            except ValueError:pass
            else:raise AssertionError('Unsafe project removal')
        page.click('#confirmProjectDelete')
        page.wait_for_selector('#new')
        assert 'local' not in s.desk.db['projects'] and not s.desk.history(True)
        assert (s.job_dir(job)/s.pro.label_file(job)).is_file() and (s.IN/files[0]).is_file()
        page.reload()
        page.wait_for_function('()=>!!live && !live.deletedProjects.local && !live.projects.local')
        moved=base.rename(base.with_name('Moved'))
        with patch.object(s,'pick_output',return_value={'path':str(moved)}):
            page.click('#binProject')
            page.click('#openProject')
            page.wait_for_function('path=>live.projectDir===path',arg=str(moved))
        assert s.desk.project['draft']['prompt']==draft['prompt']
        assert s.clip_path(s.pro.target(job['params'],job['id'])).is_file()

def check_startup_updates(browser):
    with browser.new_page(locale='en-US',viewport={'width':1366,'height':768}) as page:
        upstream={
            'workspace':dict(status='update',installed='v0.6.4',release='v0.6.4.1',latest='v0.6.4.1',
                             url='https://github.com/mangfufu/tela-workspace/releases/tag/v0.6.4.1',
                             download='https://github.com/mangfufu/tela-workspace/releases/download/v0.6.4.1/Tela-Workspace-v0.6.4.1-Windows-x64.zip'),
            'engine':dict(status='update',release='v0.5.23',latest='v0.5.23',url='https://github.com/sfumato-ai/tela/releases/tag/v0.5.23'),
        }
        page.route('**/api/updates',lambda route:route.fulfill(json=upstream))
        page.goto(s.URL)
        notice=page.locator('#startupUpdate')
        notice.get_by_text('Tela Workspace v0.6.4.1').wait_for()
        assert not notice.locator('p').count()
        assert page.locator('[data-update=now]').get_attribute('href')==upstream['workspace']['download']
        page.click('[data-update=skip]')
        notice.get_by_text('Tela Engine v0.5.23').wait_for()
        assert 'may still need WebUI support' in notice.inner_text()
        assert page.locator('[data-update=now]').get_attribute('href').endswith('/v0.5.23')
        page.click('[data-update=later]')
        notice.wait_for(state='hidden')
        page.reload()
        notice.get_by_text('Tela Engine v0.5.23').wait_for()
        assert 'v0.6.4.1' not in notice.inner_text()
        page.click('[data-update=skip]')
        notice.wait_for(state='hidden')
        # A modified source tree does not establish that GitHub is newer.
        upstream['workspace'].update(status='different',release='22222222',latest='22222222')
        upstream['engine'].update(release='v0.5.24',latest='v0.5.24',
                                  url='https://github.com/sfumato-ai/tela/releases/tag/v0.5.24')
        page.reload()
        notice.get_by_text('Tela Engine v0.5.24').wait_for()
        page.context.route('https://github.com/**',lambda route:route.fulfill(body='Demo GitHub page'))
        with page.expect_popup() as popup:
            page.click('[data-update=now]')
        popup.value.wait_for_load_state()
        assert popup.value.url.endswith('/v0.5.24')
        popup.value.close()
        notice.wait_for(state='hidden')

def test():
 with tempfile.TemporaryDirectory() as root,patch.object(Desk,'monitor',lambda self:None):
    s.DATA=Path(root);s.IN=s.DATA/'inputs';s.JOBS=s.DATA/'jobs';s.OUT=s.DATA/'output'
    for path in (s.IN,s.JOBS,s.OUT):path.mkdir()
    s.VERSION='0.5.25';s.GPU='Test'
    s.desk=Desk(s)
    assert s.pro.clean_name('Test \u00b7 clip')=='Test clip'
    assert s.pro.output_name({'label':'a\u00b7b'},'test','A\u2022B')=='A B-a b-001.mp4'
    assert s.pro.output_name({'engine':{'name':'{project}_{label}'},'label':'a\u00b7b'},'test','A\u2022B')=='A B_a b.mp4'
    files=['a'*32+'.mp4','b'*32+'.mp4']
    for f,color in zip(files,['red','blue']):
        subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','color='+color+':size=180x320:rate=24:duration=5','-c:v','libx264','-pix_fmt','yuv420p',str(s.IN/f)],check=True)
        s.desk.uploaded('local','Demo',dict(file=f,type='video',name='原片\u00b7'+color+'.mp4',folder='Test'))
    srv=s.LocalServer(('127.0.0.1',0),s.Handler);s.URL='http://127.0.0.1:'+str(srv.server_port)
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel=None if s.host.LINUX else 'msedge',headless=True,args=['--disable-gpu'])
        for lang in ['en-US','zh-CN']:
            p=b.new_page(locale=lang,viewport={'width':1366,'height':768})
            p.route('**/api/updates',lambda route:route.fulfill(json={}))
            errors=[]
            p.on('pageerror',lambda e:(errors.append(str(e)),print('ERROR',e)))
            p.set_default_timeout(4500)
            p.goto(s.URL);p.wait_for_function('()=>!!live')
            assert p.locator('#run span').inner_text()==('Generate' if lang.startswith('en') else '生成')
            def inspect():
                found=p.evaluate(r"""()=>{let nodes=[...document.querySelectorAll('body *:not(script,style,pre)')]
                return [...new Set(nodes.flatMap(el=>[el.title,el.placeholder,el.getAttribute('aria-label'),...[...el.childNodes].filter(n=>n.nodeType===3).map(n=>n.nodeValue)]).filter(s=>s&&(/[\u00b7\u2022]/.test(s)||(englishUI&&/[一-龥]/.test(s)&&!s.includes('.mp4')))))]}""")
                assert set(found)<=set(['本地项目']),found[:20]
            assert p.locator('#studioManage').count()==0
            assert p.locator('#freeMemory + footer #online').count()==1
            assert not p.locator('#follow').count()
            assert p.locator('#focus svg').count()==1
            p.evaluate("()=>showFailure({error:'needs RAM (available=3.41 GiB, reserve=3.98 GiB)'})")
            msg=p.inner_text('#toast')
            assert ('Not enough system RAM' if lang.startswith('en') else '系统内存不足') in msg and 'GiB' not in msg,msg
            p.evaluate("""()=>showFailure({error:JSON.stringify({error:{message:'CUDA out of memory'}})})""")
            assert ('Not enough VRAM' if lang.startswith('en') else '显存不足') in p.inner_text('#toast')
            assert p.locator('#freeMemory').is_enabled()
            p.click('#freeMemory')
            p.wait_for_function("()=>!releasingMemory && live.events[0]?.what==='释放显存'")
            assert p.is_enabled('#freeMemory')
            tone=p.locator('header #toneToggle')
            assert tone.get_attribute('aria-pressed')=='true'
            assert tone.get_attribute('title')==('Mute completion sound' if lang.startswith('en') else '关闭生成完成提示音')
            tone.click()
            assert tone.get_attribute('aria-pressed')=='false'
            assert not p.evaluate('completionTone.enabled()')
            p.click('#settings');inspect()
            assert p.locator('.studioNav button').count()==10
            p.click('[data-page="服务"]')
            en=lang.startswith('en')
            assert p.inner_text('#online')==('No model loaded' if en else '模型未装载')
            assert p.inner_text('#opFree')==('Unload model' if en else '卸载模型')
            assert p.is_disabled('#opFree')
            assert '常驻' not in p.inner_text('#opBody')
            if p.locator('#op-resident').count():
                assert p.locator('label[for=op-resident]').inner_text()==('After generation' if en else '生成后')
                assert p.locator('#op-resident option[value=serve]').inner_text()==('Keep model loaded' if en else '保留模型')
                assert p.locator('#op-resident option[value=render]').inner_text()==('Unload model' if en else '卸载模型')
            assert p.evaluate('''()=>{const button=document.querySelector('#opFree')
                syncModelState({resident:true})
                const ok=!button.disabled && document.querySelector('#modelState').textContent===uiText('模型已装载')
                syncModelState({resident:true,running:{}})
                const blocked=button.disabled
                syncModelState(live)
                return ok && blocked
            }''')
            assert set(p.locator('[data-weight]').evaluate_all('nodes=>nodes.map(n=>n.dataset.weight)'))==set(s.upscale.WEIGHTS)
            p.locator('.studioNav button').nth(4).click()
            p.fill('#op-sr-seed-vae','vae/custom.safetensors')
            p.click('[data-auto-weight="sr-seed-vae"]')
            assert p.input_value('#op-sr-seed-vae')==''
            p.locator('.studioNav button').first.click()
            assert 'nvfp4a8' in p.locator('#op-dit-quant option').evaluate_all('nodes=>nodes.map(n=>n.value)')
            assert p.locator('#op-text-quant').input_value()==''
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
                assert p.locator('#workspaceDialog').is_visible()
            p.click('[data-page="界面"]')
            assert not p.is_checked('#completionTone')
            assert p.is_checked('#agentFollow')
            p.uncheck('#agentFollow')
            assert p.inner_text('#tryTone').strip()==('Test sound' if lang.startswith('en') else '试听')
            p.click('#tryTone')
            p.check('#completionTone')
            apply_settings()
            assert p.evaluate("!following && localStorage.twFollow==='0'")
            assert tone.get_attribute('aria-pressed')=='true'
            p.uncheck('#completionTone')
            apply_settings()
            assert tone.get_attribute('aria-pressed')=='false'
            assert not p.evaluate('completionTone.enabled()')
            p.evaluate("()=>completionTone.notify(live.clock)")
            assert p.evaluate('localStorage.twLastTone===undefined')
            p.click('#opClear')
            assert p.is_checked('#completionTone')
            assert p.is_checked('#agentFollow')
            apply_settings()
            assert p.evaluate("following && localStorage.twFollow==='1'")
            assert p.evaluate('completionTone.enabled()')
            assert tone.get_attribute('aria-pressed')=='true'
            p.click('[data-page="性能"]')
            scroll=p.locator('#opBody').evaluate('el=>{el.scrollTop=el.scrollHeight;return el.scrollTop}')
            apply_settings()
            assert p.locator('#opBody').evaluate('el=>el.scrollTop')==scroll
            assert 'cuda-graph' not in s.desk.db.get('engine',{})
            strict=p.locator('#op-strict-fastpath')
            assert strict.is_visible() and strict.input_value()==''
            assert p.locator('#strictWarning').is_hidden()
            strict.select_option('on')
            assert p.locator('#strictWarning').is_visible()
            graph.select_option('off')
            p.click('[data-page="输出"]')
            p.select_option('#op-video-codec','h264_nvenc')
            p.select_option('#op-video-preset','p4')
            p.fill('#op-crf','15')
            apply_settings()
            assert p.locator('#op-crf').is_visible()
            assert s.desk.db['engine']['strict-fastpath']=='on'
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
            def run_colors():
                return p.locator('#run').evaluate("e=>[getComputedStyle(e).backgroundColor,getComputedStyle(e).color]")
            p.mouse.move(0,0)
            video_colors=run_colors()
            original=p.input_value('#prompt')
            p.click('#imagePage')
            p.wait_for_selector('#pictureModels')
            assert run_colors()==video_colors
            def tab_positions():
                return [p.locator(sel).bounding_box() for sel in ['#backParams','#imageLibrary']]
            positions=tab_positions()
            p.click('#imageLibrary')
            assert p.locator('#librarySidebar').is_visible() and tab_positions()==positions
            p.click('#backParams')
            assert p.locator('#genPanel').is_visible() and tab_positions()==positions
            divider=p.locator('#imageWidth')
            x=divider.bounding_box()['x']
            for sel in ['.compose','#parameterSidebar']:
                rect=p.locator(sel).bounding_box()
                assert abs(rect['x']+rect['width']-x)<1
            assert p.locator('.monitor').bounding_box()['x']>x
            divider.press('ArrowRight')
            assert divider.bounding_box()['x']>x
            divider.press('Home')
            assert not p.is_visible('#fit') and not p.is_visible('#fullscreen')
            assert p.eval_on_selector('#dockGrip',"el=>getComputedStyle(el,'::before').backgroundColor")=='rgba(0, 0, 0, 0)'
            assert not p.locator('#duration').is_visible()
            assert not p.locator('#shotTab').is_visible()
            assert p.locator('#monitorModes').is_hidden()
            p.select_option('#pictureFamily','ideogram')
            p.click('[data-still=mask]')
            p.wait_for_selector('#pictureMask')
            if lang=='zh-CN':
                p.evaluate("""async()=>{
                  await flush()
                  const c=document.createElement('canvas')
                  c.width=480;c.height=320
                  const blob=await new Promise(r=>c.toBlob(r))
                  const a=await api('/upload/png',{},new File([blob],'fixture.png'))
                  await sync(true)
                  pictureField('canvas',a.file)
                }""")
                p.click('#paintMask')
                p.wait_for_selector('#maskEditor[open]')
                assert p.locator('#maskApply').bounding_box()['y']>p.locator('#maskUndo').bounding_box()['y']
                board=p.locator('#maskBoard canvas')
                board.click(position={'x':100,'y':100})
                p.click('#maskErase')
                board.click(position={'x':100,'y':100})
                p.click('#maskUndo')
                p.click('#maskApply')
                p.wait_for_function("()=>!!document.querySelector('#pictureMatte').value")
                p.wait_for_function("()=>!document.querySelector('#maskEditor').open")
                assert p.evaluate("""async()=>{
                  const pic=new Image()
                  pic.src=url({file:d.pro.mask})
                  await pic.decode()
                  const c=document.createElement('canvas'),ctx=c.getContext('2d')
                  ctx.drawImage(pic,0,0)
                  return pic.width===480&&pic.height===320&&ctx.getImageData(100,100,1,1).data[0]===255&&ctx.getImageData(1,1,1,1).data[0]===0
                }""")
                p.click('#tools [data-tab="history"]')
                assert p.locator('#reel').is_visible() and p.locator('#historyTools').is_visible()
                p.click('#docksize')
                assert p.locator('#reel').is_hidden() and p.locator('#historyTools').is_hidden()
            inspect()
            p.click('[data-still=text]')
            p.fill('#prompt','Light test')
            p.click('[data-still=ref]')
            p.fill('#prompt','Reference edit')
            p.click('[data-still=mask]')
            p.fill('#prompt','Mask edit')
            p.click('[data-still=ref]')
            assert p.input_value('#prompt')=='Reference edit'
            p.fill('#prompt','')
            p.click('[data-still=text]')
            assert p.input_value('#prompt')=='Light test'
            p.evaluate('()=>flush()')
            p.reload()
            p.wait_for_selector('#pictureModels')
            assert p.input_value('#prompt')=='Light test'
            p.click('[data-still=mask]')
            assert p.input_value('#prompt')=='Mask edit'
            p.click('[data-still=ref]')
            assert p.input_value('#prompt')==''
            p.click('[data-still=text]')
            p.click('#videoPage')
            p.wait_for_selector('#duration')
            assert p.input_value('#prompt')==original
            p.click('#imagePage')
            p.wait_for_selector('#pictureModels')
            assert p.input_value('#prompt')=='Light test'
            p.click('#srOpen')
            p.wait_for_selector('#srPage')
            assert p.locator('#pageSwitch [aria-pressed=true]').count()==1
            p.click('#imagePage')
            assert p.input_value('#prompt')=='Light test'
            p.click('#videoPage')
            p.wait_for_selector('#duration')
            assert p.is_hidden('#imageActions') and p.is_hidden('#imageWidth') and p.is_hidden('#imageHeight')
            for route in [('#batchOptions',),('#recipes',),('#import','[data-import-act=manage]'),('#binProject','#projectFiles')]:
                for selector in route:p.click(selector)
                p.wait_for_selector('.actionPanel')
                inspect()
                p.click('#close')
            assert p.evaluate("""()=>['width','height'].every(k=>['Range','Value'].every(s=>document.getElementById(k+s).step==='32'))
                && snapSize('1280 × 720')==='1280x736' && snapSize('1280x768')==='1280x768'
                && cfg.sizes.every(x=>snapSize(x)===x)""")
            p.fill('#heightValue','720')
            p.locator('#heightValue').press('Enter')
            p.wait_for_function("()=>d.size.endsWith('x736')")
            p.locator('#heightRange').press('ArrowRight')
            p.wait_for_function("()=>d.size.endsWith('x768')")
            p.select_option('#sizePreset','1024x576')
            p.wait_for_function("()=>live.project.draft.size==='1024x576' && !writing && !Object.keys(pending).length")
            run_y=p.locator('#run').bounding_box()['y']
            p.click('#rightPanel')
            p.click('#openRightPanel')
            assert p.locator('.inspectorBar [role=tab]').evaluate_all('els=>els.map(el=>el.id)')==['genTab','shotTab','referenceTab','toolsTab']
            assert p.is_checked('#videoMode [value=single]') and p.is_visible('#duration')
            assert p.is_hidden('#windowPanel') and p.is_hidden('#segmentsPanel')
            p.click('#shotTab')
            assert p.is_hidden('#videoMode') and not p.locator('#shotPanel #shot-window-frames').count()
            assert p.locator('#shotPanel').is_visible() and p.locator('#genPanel').is_hidden()
            assert p.locator('#run').bounding_box()['y']==run_y
            p.click('#genTab')
            p.select_option('[data-key=spectral]','speed')
            p.check('#videoMode [value=window]')
            assert p.is_enabled('#shot-window-frames') and int(p.input_value('#shot-window-frames'))>0
            assert p.get_attribute('#genTab','aria-selected')=='true' and p.is_visible('#genPanel #windowPanel')
            assert p.is_visible('#genPanel [data-key=dit]') and p.is_hidden('#duration')
            assert p.inner_text('label[for=shot-window-blend]')==('Blending' if en else '融合方式')
            assert p.is_disabled('[data-key=spectral]') and p.evaluate("()=>+$('#shot-longFrames').value===toSeconds(d.frames)")
            p.fill('#shot-longFrames','45.5')
            p.fill('#shot-window-frames','141')
            p.locator('#shot-window-frames').press('Tab')
            p.wait_for_function("()=>live.project.draft.pro.longFrames==='1092' && live.project.draft.pro['window-frames']==='141'")
            inspect()
            p.check('#videoMode [value=single]')
            p.wait_for_function("()=>live.project.draft.pro.spectral==='speed' && !live.project.draft.pro.longFrames && !live.project.draft.pro['window-frames']")
            assert p.is_visible('#duration') and p.is_hidden('#windowPanel')
            p.check('#videoMode [value=window]')
            assert p.input_value('#shot-longFrames')=='45.5' and p.input_value('#shot-window-frames')=='141'
            p.click('#shotTab')
            assert p.is_disabled('#shot-spectral') and p.is_hidden('#videoMode')
            p.click('#opAdd')
            p.fill('[data-val=prompt]','The train pulls away')
            p.fill('[data-val=frames]','2.5')
            p.locator('[data-val=frames]').press('Tab')
            p.wait_for_function("()=>live.project.draft.pro.shots?.[0].frames===60")
            p.click('#referenceTab')
            assert p.locator('#referencePanel [data-section="逐项参考"]').is_visible()
            p.click('#toolsTab')
            p.fill('#shot-target','1920x1080')
            p.locator('#shot-target').press('Tab')
            assert p.input_value('#shot-target')=='1920x1088'
            p.wait_for_function("()=>live.project.draft.pro.target==='1920x1088'")
            p.once('dialog',lambda dialog:dialog.accept())
            p.click('#shotReset')
            p.wait_for_function("()=>!d.pro.target && !!d.pro.shots")
            p.click('#shotTab')
            assert p.input_value('[data-val=frames]')=='2.5'
            assert p.input_value('[data-val=prompt]')=='The train pulls away'
            for tab in ['shot','reference','tools']:
                p.click('#'+tab+'Tab')
                assert p.locator('#'+tab+'Panel').evaluate('el=>el.scrollWidth<=el.clientWidth')
                assert not p.locator('dialog[open],.inspector details,.inspector [data-editor]').count()
                inspect()
            p.click('#shotTab')
            p.once('dialog',lambda dialog:dialog.accept())
            p.click('#shotReset')
            p.wait_for_function("()=>!live.project.draft.pro.shots && !!live.project.draft.pro['window-frames']")
            p.click('#genTab')
            assert p.input_value('#shot-longFrames')=='45.5' and p.input_value('#shot-window-frames')=='141'
            p.check('#videoMode [value=single]')
            p.select_option('[data-key=spectral]','off')
            p.wait_for_function('()=>!Object.keys(live.project.draft.pro).length')
            p.click('#genTab')
            p.select_option('[data-key=spectral]','speed')
            p.wait_for_function("()=>live.project.draft.pro?.spectral==='speed'")
            p.select_option('[data-key=spectral]','off')
            p.wait_for_function('()=>!live.project.draft.pro?.spectral&&!live.project.draft.spectral')
            p.evaluate('f=>preview(f)',files[0])
            p.click('#videoCompare')
            p.wait_for_function('()=>wipeVideo.readyState>=2 && srPlayer.readyState>=2')
            assert p.input_value('#pairOriginal')==files[0] and p.input_value('#pairOutput')==files[1]
            p.evaluate('()=>{window.showSaveFilePicker=undefined}')
            for layout,dimensions in [('horizontal',(360,320)),('vertical',(180,640))]:
                p.select_option('#pairLayout',layout)
                assert p.locator('#wipeArea').is_hidden()
                left=p.locator('#srPlayer').bounding_box()
                right=p.locator('#wipeVideo').bounding_box()
                axis='x' if layout=='horizontal' else 'y'
                assert abs(right[axis]-left[axis]-left['width' if axis=='x' else 'height'])<2
                with p.expect_download(timeout=15000) as download:
                    p.click('#pairExport')
                import segments
                assert segments.probe(download.value.path())==(120,False,dimensions)
            p.select_option('#pairLayout','wipe')
            assert p.locator('#pairExport').is_enabled()
            with p.expect_download(timeout=15000) as wipe_download:
                p.click('#pairExport')
            assert segments.probe(wipe_download.value.path())==(120,False,(180,320))
            p.click('#videoCompare')
            p.evaluate('f=>openSuper(f)',files[0])
            p.wait_for_function('()=>srPlayer.readyState>=2')
            p.evaluate("()=>document.getElementById('srCompare').click()")
            p.select_option('#wipeSelect',files[1])
            p.wait_for_function('()=>wipeVideo.readyState>=2')
            inspect()
            assert p.locator('#wipeVolume').is_visible()
            p.select_option('#pairLayout','vertical')
            with p.expect_download(timeout=15000) as download:
                p.click('#pairExport')
            assert segments.probe(download.value.path())==(120,False,(180,640))
            p.select_option('#pairLayout','wipe')
            p.locator('#wipeVolume').fill('42')
            assert p.evaluate("srPlayer.volume===.42&&wipeVideo.muted")
            p.click('#wipeMute')
            assert p.evaluate('srPlayer.muted')
            p.click('#wipeMute')
            assert p.evaluate('!srPlayer.muted&&srPlayer.volume===.42')
            area=p.locator('#wipeArea').bounding_box()
            assert abs(area['width']/area['height']-9/16)<.01,area
            p.mouse.move(area['x']+.5*area['width'],area['y']+50);p.mouse.down()
            p.mouse.move(area['x']+.75*area['width'],area['y']+50);p.mouse.up()
            assert abs(p.evaluate('wipePos')-75)<1
            p.keyboard.press('ArrowLeft')
            assert abs(p.evaluate('wipePos')-73)<1
            x,y=area['x']+area['width']*.35,area['y']+area['height']*.4
            p.mouse.move(x,y);p.mouse.wheel(0,-250)
            p.wait_for_function('()=>compareZoom.scale>1')
            p.mouse.down();p.mouse.move(x+25,y+10);p.mouse.up()
            assert abs(p.evaluate('wipePos')-73)<1
            sizes=p.evaluate('()=>[srPlayer,wipeVideo].map(el=>{const r=el.getBoundingClientRect();return [r.x,r.y,r.width,r.height]})')
            assert sizes[0]==sizes[1] and sizes[0][2]>area['width'],sizes
            p.mouse.dblclick(x,y)
            assert p.evaluate('compareZoom.scale===1&&compareZoom.x===0&&compareZoom.y===0')
            p.click('#wipePlay');p.wait_for_function('()=>wipeVideo.currentTime>.3 && srPlayer.currentTime>.3')
            p.click('#wipePlay')
            p.locator('#wipeSeek').evaluate("el=>{el.value=5000;el.dispatchEvent(new Event('input'))}")
            p.wait_for_function("()=>!srPlayer.seeking&&!wipeVideo.seeking&&Math.abs(srPlayer.currentTime-2.5)<.05&&Math.abs(wipeVideo.currentTime-2.5)<.05")
            p.click('#srOriginal')
            assert p.locator('#wipe').is_hidden() and p.evaluate('srPlayer.controls && wipeVideo.paused')
            assert p.evaluate("['15872mb','15872MiB','15.5gb','15.5GiB','auto'].map(srMemoryLabel)") == ['15.5 GB']*4+['自动']
            assert p.evaluate("srMemory('512MB')") == .5
            # Use a valid output ID for the simulated upscale and serve the blue test video.
            p.route('**/clip/H3_aaaa_0000.mp4',lambda route:route.fulfill(path=s.IN/files[1],content_type='video/mp4'))
            p.evaluate('''files=>{
                const id='H3_aaaa_0000', file=id+'.mp4'
                mediaIndex.set(file,{file,type:'video',name:'Upscaled.mp4'})
                jobs.unshift({id,pid:live.pid,status:'done',params:{mode:d.upscaleModel,scale:superScale(),source:files[0]}})
                updateSuperPage()
            }''',files)
            p.click('#srResult');p.wait_for_function('()=>srPlayer.readyState>=2')
            p.click('#srCompare')
            p.wait_for_function('()=>!wipePanel.hidden && wipeVideo.readyState>=2 && srActive===srSource && wipeFile===srOutput')
            assert p.locator('#srOpen').is_visible()
            assert p.locator('#pageSwitch [aria-pressed=true]').count()==1
            p.click('#srOpen')
            assert p.locator('#srPage').is_visible()
            p.click('#videoPage')
            assert p.locator('#srPage').is_hidden()
            assert p.locator('#srOpen').inner_text()==('Upscale' if lang=='en-US' else '超分高清')
            assert p.evaluate("wipeVideo.paused && !wipeVideo.hasAttribute('src')")
            assert not errors,errors
            p.close()
        fileset=s.scan()
        for f in fileset.values():
            if not f['installed']:f.update(installed=True,path=f['name'])
        fileset['userdemo']=dict(id='userdemo',installed=True,kind='dit',mode='ref',code='NVFP4',title='Demo-H3-Ref2VA',
                                  name='Demo-H3-Ref2VA-nvfp4.safetensors',gb=12.83)
        with patch.object(s,'scan',lambda:fileset):
            check_startup_updates(b)
            check_monitor(b,files)
        b.close()
    srv.shutdown();srv.server_close()
    print('PASS: locales, settings, split view, keyboard, seek and playback')
if __name__=='__main__':test()
