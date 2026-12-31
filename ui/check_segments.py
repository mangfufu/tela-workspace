"""Disposable workspace. Real FFmpeg, shared queue, synthetic renderer."""
import tempfile, shutil, time, threading
from pathlib import Path
from unittest.mock import patch
import server as s
from workspace import Desk
import segments as seg


def simulate(j,args):
    path=Path(args[-1])
    if '--ref' in args and str(args[args.index('--ref')+1]).endswith('.mp4'):
        shutil.copyfile(args[args.index('--ref')+1],path)
    else:
        seg.ff('-f','lavfi','-i','testsrc2=size=320x180:rate=24','-frames:v',j['params']['frames'],'-c:v','libx264',path)
    with s.lock:
        j.update(status='done',end=time.time())
        s.active=None
        s.persist(j)
        s.desk.finished(j)


def check_export(desk):
    import json
    import compare_export as compare
    first,second='c'*32+'.avi','d'*32+'.mkv'
    for file in (first,second):
        seg.ff('-f','lavfi','-i','testsrc2=duration=0.1:size=160x96:rate=144','-c:v','libx264',s.IN/file)
        desk.uploaded('local','Test',dict(file=file,type='video',name=file))
    def verify(path):
        assert compare.video_info(path)[:3]==(320,96,'144/1')
        assert seg.run('ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=codec_name,pix_fmt','-of','csv=p=0',path).strip()==b'hevc,yuv444p'
    compare.export(desk,dict(pid='local',original=first,output=second,layout='horizontal',
                  encoding=dict(codec='libx265',preset='ultrafast',pixel='yuv444p',crf=23)),verify)

    # A fractional output rate plus an audio track previously padded a 15 s MP4
    # well past the end of its 449 frames, depending on encoder throughput.
    original, result = 'e'*32+'.mp4', 'f'*32+'.mp4'
    seg.ff('-f','lavfi','-i','testsrc2=duration=17:size=160x96:rate=30',
           '-f','lavfi','-i','sine=sample_rate=44100:duration=32','-c:v','libx264','-c:a','aac',s.IN/original)
    seg.ff('-f','lavfi','-i','testsrc2=duration=15:size=160x96:rate=449/15','-c:v','libx264',s.IN/result)
    for file in (original,result):
        desk.uploaded('local','Test',dict(file=file,type='video',name=file))
    def timing(path,seconds=15,frames=449):
        info=json.loads(seg.run('ffprobe','-v','error','-show_entries',
            'stream=codec_type,duration,nb_frames:format=duration','-of','json',path))
        streams={v['codec_type']:v for v in info['streams']}
        assert int(streams['video']['nb_frames'])==frames,info
        for track in (streams['video'],streams['audio'],info['format']):
            assert abs(float(track['duration'])-seconds)<.002,info
    for layout in ('horizontal','vertical','wipe'):
        compare.export(desk,dict(pid='local',original=original,output=result,layout=layout,start=1),timing)
    # Only the source video is offset. Keep the short result audio and pad it.
    silent,short='8'*32+'.mp4','9'*32+'.mp4'
    seg.ff('-i',s.IN/original,'-c:v','copy','-an',s.IN/silent)
    desk.uploaded('local','Test',dict(file=silent,type='video',name=silent))
    seg.ff('-f','lavfi','-i','testsrc2=duration=4:size=160x96:rate=24',
           '-f','lavfi','-i','sine=duration=0.25','-c:v','libx264','-c:a','aac',s.IN/short)
    desk.uploaded('local','Test',dict(file=short,type='video',name=short))
    def fallback(path):
        timing(path,2,48)
        samples=seg.run('ffmpeg','-v','error','-i',path,'-t','0.2','-f','s16le','-')
        assert any(samples)
    compare.export(desk,dict(pid='local',original=silent,output=short,layout='vertical',start=15),fallback)


def check_continuation():
    """Mock the GPU calls only. Keep real scheduling, MP4 previews and the final trim."""
    import subprocess
    run=subprocess.run
    def cli(job,args,log,preview=False):
        if args[1]=='decode':
            assert Path(args[2]).is_file()
            seg.ff('-f','lavfi','-i','color=gray:size=96x64:rate=24','-frames:v',job['params']['frames'],'-threads','1',args[-1])
        else:
            if job['segment'].get('overlap'):
                assert args[args.index('--extend')+1].endswith('.safetensors:22:no-audio')
                assert args[args.index('--prefix-noise-aug')+1]=='0.05'
            else:assert '--extend' not in args
            Path(args[-1]).write_bytes(b'latent')
        return 0
    def decode(args,*pos,**kw):
        if args[1]=='decode':
            assert args[3].endswith('.safetensors:overlap=22')
            seg.ff('-f','lavfi','-i','color=gray:size=96x64:rate=24','-frames:v',90,'-threads','1',args[-1])
            return subprocess.CompletedProcess(args,0,stdout=b'')
        return run(args,*pos,**kw)
    with tempfile.TemporaryDirectory() as root,patch.object(Desk,'monitor',lambda self:None):
        s.DATA=Path(root)
        s.IN=s.DATA/'inputs'
        s.JOBS=s.DATA/'jobs'
        s.OUT=s.DATA/'output'
        for folder in (s.IN,s.JOBS,s.OUT):folder.mkdir()
        s.VERSION='0.6.1'
        s.GPU='Demo'
        desk=s.desk=Desk(s)
        desk.project['draft'].update(prompt='Test',refs=[],forceAudio=False,sound=False)
        files=s.scan()
        for f in files.values():
            if not f['installed']:f.update(installed=True,path=f['name'])
        with patch.object(s,'run_cli',cli),patch.object(s.runtime,'release'),patch.object(s,'scan',lambda:files),patch.object(subprocess,'run',decode):
            seg.edit(desk,dict(pid='local',rev=desk.project['rev'],act='start',textOnly=True,lengths=[39,38],
                      options=dict(carry='latent',overlap=22,auto=True,prefixNoise=.05)),'Test')
            for _ in range(200):
                if not desk.segment_owner:break
                time.sleep(.05)
            g=desk.project['segments']
            assert g['status']=='done',g.get('error') or g['status']
            assert seg.probe(s.clip_path(g['result']+'.mp4'))[0]==77
            print('PASS latent chain, preview files, continuous merge and trim')
            def wait_for(test):
                for _ in range(300):
                    with s.lock:
                        if test():return
                    time.sleep(.01)
                raise AssertionError((g['status'],g.get('error'),desk.queue))
            def action(act):
                seg.edit(desk,dict(pid='local',rev=desk.project['rev'],act=act,group=g['id']),'Test')
            def pause(value):
                desk.action('pause',dict(value=value),'Test')
            pause(True)
            action('merge')
            wait_for(lambda:g.get('task'))
            assert desk.snapshot()['queue'][0]['mergeSlot']
            action('cancel')
            wait_for(lambda:not desk.segment_owner)
            assert not desk.queue and g['status']=='cancelled' and g['result']
            events=[]
            def ordinary(j,args):
                with s.lock:
                    assert not desk.decoding_chain
                    events.append(j['label'])
                    j.update(status='done',end=time.time())
                    s.active=None
                    desk.finished(j)
            def add(label):
                with s.lock:
                    desk.queue.append(dict(id='H3_00000000_000000_'+label,pid='local',label=label,who='Test',argv=[],params={}))
                    desk.dispatch()
            def broken(*args):
                assert desk.snapshot()['running']['mergeSlot'] and not s.active
                events.append('merge')
                add('cc')
                raise ValueError('mock decode failure')
            with patch.object(s,'run',ordinary),patch.object(seg,'merge_latents',broken):
                add('aa')
                action('merge')
                wait_for(lambda:g.get('task'))
                add('bb')
                assert [j['label'] for j in desk.snapshot()['queue']]==['aa','分段合成','bb']
                pause(False)
                wait_for(lambda:not desk.segment_owner and not s.active and not desk.queue)
                assert events==['aa','merge','bb','cc'],events
                assert g['status']=='error' and g['error']=='mock decode failure' and not desk.decoding_chain
            print('PASS queued merge, pause, cancellation, FIFO and failure recovery')
            seg.edit(desk,dict(pid='local',rev=desk.project['rev'],act='start',group=g['id'],textOnly=True,
                     lengths=[39,38,39,38],cutBefore=[2],options=dict(carry='latent',overlap=22,auto=True,prefixNoise=.05)),'Test')
            for _ in range(400):
                if not desk.segment_owner:break
                time.sleep(.05)
            g=desk.project['segments']
            assert g['status']=='done',g.get('error') or g['status']
            assert [bool(seg.current(r)['parent']) for r in g['parts']]==[False,True,False,True]
            assert seg.probe(s.clip_path(g['result']+'.mp4'))[0]==154
            seg.validate_document(desk.project)
            print('PASS two independent latent takes, cut, restore and exact trim')


def check():
    with tempfile.TemporaryDirectory() as root,patch.object(Desk,'monitor',lambda self:None):
        s.DATA=Path(root)
        s.IN=s.DATA/'inputs'
        s.JOBS=s.DATA/'jobs'
        s.OUT=s.DATA/'output'
        for path in (s.IN,s.JOBS,s.OUT):path.mkdir()
        s.VERSION='0.5.23'
        s.GPU='Demo'
        desk=s.desk=Desk(s)
        many=seg.plan('x',800*70,[800]*70,dict(overlap=96),[])
        assert len(many['parts'])==70 and many['parts'][1]['start']==704
        file='a'*32+'.mp4'
        seg.ff('-f','lavfi','-i','testsrc2=duration=20:size=320x180:rate=30','-f','lavfi','-i',
               'sine=frequency=440:duration=20','-c:v','libx264','-c:a','aac',s.IN/file)
        desk.uploaded('local','Test',dict(file=file,type='video',name='Reference.mp4'))
        desk.project['draft'].update(prompt='Test',refs=[],forceAudio=True,view=file)
        files=s.scan()
        for f in files.values():
            if not f['installed']:f.update(installed=True,path=f['name'])
        def send(op,**args):
            p=dict(act=op,rev=desk.project['rev'],pid='local',group=desk.project.get('segments',{}).get('id'),**args)
            seg.edit(desk,p,'Test')
            for _ in range(400):
                if not desk.segment_owner:break
                time.sleep(.1)
            g=desk.project['segments']
            assert g['status']=='done',g.get('error') or g['status']
            return g
        with patch.object(s,'run',simulate),patch.object(s,'scan',lambda:files):
            import sys
            if '--browser' in sys.argv:
                still='b'*32+'.png'
                seg.ff('-i',s.IN/file,'-frames:v','1',s.IN/still)
                desk.uploaded('local','Test',dict(file=still,type='image',name='Still.png'))
                return browser(desk)
            g=send('start',source=file,lengths=[96,192,72,120],options=dict(auto=True))
            film=desk.documents.jobs['local'][g['result']]
            assert film['workSeconds']==film['end']-film['start']
            assert desk.project['draft']['refs']==[]
            assert seg.edit(desk,dict(pid='local',rev=desk.project['rev'],act='probe',source=g['result']+'.mp4'),'Test')['frames']==480
            assert [r['start'] for r in g['parts']]==[0,84,276,348]
            assert seg.probe(s.clip_path(g['result']+'.mp4'))[:2]==(480,True)
            assert all('--first-frame' in j['argv'] for j in s.history() if j.get('segment',{}).get('index'))
            other=g['result']+'.mp4'
            desk.project['draft']['refs']=[dict(type='video',file=other)]
            send('retry',index=1)
            retry=next(j for j in s.history() if j['id']==seg.current(g['parts'][1])['id'])
            assert retry['argv'].count('--ref')==2
            assert desk.project['draft']['refs']==[dict(type='video',file=other)]
            desk.project['draft']['refs']=[]
            assert len(g['parts'][1]['versions'])==2
            send('select',index=1,version=0)
            for mode in ('direct','fade'):
                send('merge',join=mode,options={'fps':'source','preset':'veryfast','crf':20})
                jobs=desk.documents.jobs['local']
                film=jobs[g['result']]
                selected=[jobs[seg.current(r)['id']] for r in g['parts']]
                expected=film['end']-film['start']+sum(j['end']-j['start'] for j in selected)
                assert abs(film['workSeconds']-expected)<1e-6
                import compare_export
                assert compare_export.video_info(s.clip_path(g['result']+'.mp4'))[2]=='30/1'
                assert seg.probe(s.clip_path(g['result']+'.mp4'))[:2]==(480,True)
            seg.validate_document(desk.project)
            restored,history,_=desk.documents.read(desk.project_dir())
            assert restored['segments']['result']==g['result']
            assert sum(bool(j.get('segment')) for j in history)==5
            assert all(s.job_dir(j).joinpath(s.pro.label_file(j)).is_file() for j in history)
            assert len(list(s.IN.glob('*')))==1
            assert [p['at'] for p in seg.plan(file,480,[96,192,72,120],{'overlap':0},[])['parts']]==[0,96,288,360]
            paths=[seg.path_for(desk,'local',seg.current(r)['id']) for r in g['parts']]
            for sound in ('generated','none'):
                output=s.DATA/(sound+'.mp4')
                seg.assemble(paths,g['parts'],None,sound,'fade',output)
                assert seg.probe(output)[:2]==(480,sound=='generated')
            assert not seg.flow_color.windows([0,24,48],[{},dict(scene=True)],[0,0],{},24)
            assert not seg.flow_color.windows([0,24,48],[{},{}],[0,3],{},24)
            assert not seg.flow_color.windows([0,24,48],[{},{}],[0,0],{1:(None,{})},24)
            if seg.flow_color.available():
                for sound in ('generated','source','none'):
                    output=s.DATA/('flow-'+sound+'.mp4')
                    seg.assemble(paths,g['parts'],s.IN/file,sound,'direct',output,dict(flowColor=True,fps='30'))
                    assert seg.probe(output,30)[:2]==(600,sound!='none')
            transitions=s.DATA/'cuts.mp4'
            seg.ff('-f','lavfi','-i','color=black:s=160x96:d=1:r=24','-f','lavfi','-i',
                   'color=white:s=160x96:d=1:r=24','-filter_complex','[0:v][1:v]concat=n=2:v=1:a=0',transitions)
            assert seg.scene(transitions,24) and not seg.scene(transitions,18)
            desk.db['paused']=True
            req=dict(rev=desk.project['rev'],pid='local',group=g['id'])
            desk.project['draft']['refs']=[dict(type='video',file=file)]
            seg.edit(desk,dict(req,act='start',source=other,lengths=[240,240]),'Test')
            assert desk.project['segments']['source']==other and desk.project['draft']['refs'][0]['file']==file
            with desk.task_changed:
                desk.task_changed.wait_for(lambda:desk.queue or not desk.segment_owner,timeout=30)
            # One original and only the current temporary reference, even while paused.
            assert len(desk.queue)==1 and len(list(s.IN.glob('*.mp4')))==2,(
                len(desk.queue),len(list(s.IN.glob('*.mp4'))),desk.project['segments']['status'],desk.project['segments'].get('error'))
            req['group']=desk.project['segments']['id']
            seg.edit(desk,dict(req,act='cancel'),'Test')
            seg.edit(desk,dict(req,act='cancel'),'Test')
            for _ in range(100):
                if not desk.segment_owner:break
                time.sleep(.05)
            assert not desk.queue and desk.project['segments']['status']=='cancelled'
            assert list(s.IN.glob('*.mp4'))==[s.IN/file]
            desk.db['paused']=False
            seg.edit(desk,dict(req,act='open',id=g['id']),'Test')
            assert desk.project['segments']['result']==g['result']
            assert len(list(s.IN.glob('*')))==1
            native=send('start',source=file,lengths=[180,120,300],options=dict(
                auto=True,timelineFps='30',fps='source',overlap=128,scenes=False,join='fade'))
            assert [part['start'] for part in native['parts']]==[0,52,181]
            assert seg.probe(s.clip_path(native['result']+'.mp4'),30)[:2]==(600,True)
            send('repair',index=1,gap=12)
            b=native['parts'][1]['bridge']
            assert not b['enabled'] and b['count']==39
            assert next(j for j in s.history() if j['id']==b['id'])['argv'].count('--extend')==2
            send('merge',bridges=[b['id']])
            assert seg.probe(s.clip_path(native['result']+'.mp4'),30)[:2]==(600,True)
            seg.validate_document(desk.project)
            send('restore',index=1)
            assert not native['parts'][1].get('bridge')
            still='b'*32+'.png'
            seg.ff('-i',s.IN/file,'-frames:v','1',s.IN/still)
            desk.uploaded('local','Test',dict(file=still,type='image',name='Still.png'))
            desk.project['draft'].update(refs=[dict(type='image',file=still)],sound=False)
            images=send('start',imageOnly=True,lengths=[96,96],options=dict(carry='multi',overlap=39,auto=True,match=70))
            assert seg.probe(s.clip_path(images['result']+'.mp4'))[:2]==(192,False)
            job=next(j for j in s.history() if j['id']==seg.current(images['parts'][1])['id'])
            assert '--extend' in job['argv'] and '--first-frame' not in job['argv']
            seg.validate_document(desk.project)
            send('repair',index=1,gap=29)
            send('retry',index=0)
            assert 'bridge' not in images['parts'][1]
            text_group=send('start',textOnly=True,lengths=[96,96],prompts=['A','B'],options=dict(carry='multi',overlap=39))
            assert text_group['textOnly'] and desk.project['draft']['refs'][0]['file']==still
            for i,row in enumerate(text_group['parts']):
                argv=next(j['argv'] for j in s.history() if j['id']==seg.current(row)['id'])
                assert '--ref' not in argv and ('--extend' in argv)==bool(i)
            send('retry',index=0)
            seg.validate_document(desk.project)
            mixed=send('start',textOnly=True,clipImages=[[],[still],[]],lengths=[48]*3,options=dict(carry='multi',overlap=22))
            for i,row in enumerate(mixed['parts']):
                job=next(j for j in s.history() if j['id']==seg.current(row)['id'])
                assert ('--ref' in job['argv'])==(i==1)
                assert ('--extend' in job['argv'])==(i>0)
            send('retry',index=1,images=[])
            assert seg.current(mixed['parts'][1])['images']==[]
            assert mixed['parts'][1]['versions'][0]['images']==[still]
            seg.validate_document(desk.project)
            # Synthetic cast, same stable background. Never correct a missing overlap.
            pair=[s.DATA/(c+'.mp4') for c in ('808080','8c8583')]
            for path in pair:
                seg.ff('-f','lavfi','-i','color=c=0x'+path.stem+':size=160x96:d=3:r=24',path)
            target=s.DATA/'matched.mp4'
            assert not seg.correction(*pair,24,0,24,100)
            seg.assemble(pair,seg.plan(file,72,[36,36],{},[])['parts'],None,'none','direct',target,dict(match=100))
            before=seg.samples(pair[0],0,1)[0]
            assert seg.diff(before,seg.samples(target,50,1)[0])<seg.diff(before,seg.samples(pair[1],0,1)[0])
            # The insert is generated separately. Match it even with zero overlap.
            spec=seg.bridge_spec(*seg.plan(file,72,[36,36],{},[])['parts'],24,12)
            for strength in (0,100):
                merged=s.DATA/f'bridge-{strength}.mp4'
                rows=seg.plan(file,72,[36,36],dict(overlap=0),[])['parts']
                seg.assemble([pair[0]]*2,rows,None,'none','direct',merged,dict(match=strength),{1:(pair[1],spec)})
                assert seg.probe(merged)[0]==72
                frames=seg.samples(merged,29,14)
                jump=max(seg.diff(frames[i-1],frames[i]) for i in (1,13))
                assert jump<3 if strength else jump>4
            # A neutral clip in the overlap does not reveal the tint in new frames.
            third=s.DATA/'third.mp4'
            seg.ff('-i',pair[1],'-f','lavfi','-i','color=c=0x90919e:size=160x96:d=2:r=24',
                   '-filter_complex','[0:v]trim=end_frame=12[x];[x][1:v]concat=n=2:v=1:a=0',third)
            parts=seg.plan(file,144,[36]*4,{},[])['parts']
            parts[3].update(scene=True,start=108)
            chain=s.DATA/'chain.mp4'
            seg.assemble([*pair,third,pair[1]],parts,None,'none','direct',chain,dict(match=100))
            assert seg.diff(before,seg.samples(chain,90,1)[0])<3
            assert seg.diff(before,seg.samples(chain,126,1)[0])>4
            # Check the residual step independently from whole-clip matching.
            jumps=[]
            for strength in (0,100):
                fixed=s.DATA/f'seam-{strength}.mp4'
                rows=seg.plan(file,72,[36,36],dict(overlap=0),[])['parts']
                seg.assemble(pair,rows,None,'none','direct',fixed,dict(seamMatch=strength))
                frames=seg.samples(fixed,0,72)
                assert len(frames)==72 and seg.diff(frames[0],before)<2
                jumps.append(seg.diff(frames[35],frames[36]))
            assert jumps[1]<jumps[0]*.5,jumps
            check_export(desk)
            print('PASS serial, carry, smart, retry, versions, direct, fade, source audio')


def browser(desk):
    from playwright.sync_api import sync_playwright
    srv=s.LocalServer(('127.0.0.1',0),s.Handler)
    s.URL='http://127.0.0.1:'+str(srv.server_port)
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel=None if s.host.LINUX else 'msedge',headless=True,args=['--disable-gpu'])
        errors=[]
        for lang in ('en-US','zh-CN'):
            page=b.new_page(locale=lang,viewport={'width':1440,'height':900})
            page.on('pageerror',lambda err:errors.append(str(err)))
            page.route('**/api/updates',lambda r:r.fulfill(json={'workspace':{'status':'current'},'engine':{'status':'current'}}))
            page.goto(s.URL)
            page.set_default_timeout(9000)
            page.wait_for_function("()=>!!window.segmentsUI&&!!live",timeout=20000)
            controls=page.locator('#monitorModes button')
            def check_template_position(selector):
                assert page.locator('.compose [data-template]').count()==1
                button=page.locator('.compose>.bar [data-template]').bounding_box()
                expand=page.locator('#editor').bounding_box()
                assert page.locator('#editor').get_attribute('aria-controls')==selector[1:]
                assert button and expand
                assert 0<=expand['x']-button['x']-button['width']<=8,(button,expand)
                assert abs(button['y']+button['height']/2-expand['y']-expand['height']/2)<1,(button,expand)
            def toolbar():
                buttons=controls.evaluate_all("""els=>els.map(b=>{
                    const r=b.getBoundingClientRect()
                    return [b.id,r.left,r.top,r.width,r.height]
                })""")
                assert [b[0] for b in buttons]==['segmentsToggle','sgWatch','videoCompare']
                assert all(b[3]>0 and b[4]>0 for b in buttons),buttons
                return buttons
            positions=toolbar()
            check_template_position('#prompt')
            if not desk.project.get('segments'):
                page.click('#segmentsToggle')
                assert page.locator('#sgFree').get_attribute('aria-pressed')=='true'
                assert page.locator('#sgTotal').is_visible()
                page.click('#segmentsToggle')
            assert controls.all_inner_texts()==(['Edit clips','Preview result','Compare videos'] if lang=='en-US' else ['分段编辑','成片预览','视频对比'])
            assert page.locator('#sgWatch').is_disabled()
            assert page.locator('#videoCompare').is_disabled()
            page.evaluate('file=>viewMedia(file)',desk.project['draft']['view'])
            page.click('#segmentsToggle')
            page.wait_for_selector('#sgNext')
            assert page.inner_text('#sgWatch')==('Preview source' if lang=='en-US' else '原片预览')
            page.select_option('#sgJump','1')
            page.fill('#sgPrompt','Preview draft')
            page.click('#sgWatch')
            assert page.locator('#stage').is_visible() and page.is_checked('#videoMode input[value=segments]')
            assert page.locator('#sgStart').is_visible() and page.locator('#sgStrip').is_hidden()
            page.keyboard.press('Escape')
            assert page.input_value('#sgJump')=='1' and page.input_value('#sgPrompt')=='Preview draft'
            page.fill('#sgPrompt','')
            page.select_option('#sgJump','0')
            assert page.locator('#run').is_hidden() and page.locator('#sgStart').is_visible()
            assert page.locator('#sgStage').inner_text()==('Editing clips' if lang=='en-US' else '编辑分段')
            check_template_position('#sgPrompt')
            assert page.locator('#sgReturn').get_attribute('aria-pressed')=='true'
            assert page.locator('#sgClear').is_disabled()
            page.click('#editor')
            assert page.evaluate("document.activeElement.id")=='sgPrompt'
            page.click('#editor')
            page.click('.compose>.bar [data-template]')
            thumb=page.locator('.h3Video video').first
            page.wait_for_function("()=>document.querySelector('.h3Video video')?.readyState>=1")
            before=page.input_value('.h3Shot>textarea')
            thumb.evaluate('v=>{v.muted=true;v.volume=.35;v.currentTime=2}')
            assert thumb.evaluate('v=>!v.controls && v.paused')
            height=thumb.bounding_box()['height']
            assert height<=100
            page.locator('.h3Video .h3Zoom').first.click()
            large=page.locator('#mediaViewer[open] video[controls]')
            large.wait_for()
            page.wait_for_function("()=>document.querySelector('#mediaViewer video')?.currentTime>2")
            assert large.bounding_box()['height']>height
            assert large.evaluate("v=>v.volume===.35 && v.muted && !v.paused")
            large.evaluate('v=>{v.pause();v.currentTime=3.25;v.volume=.6}')
            page.keyboard.press('Escape')
            thumb.wait_for()
            assert thumb.evaluate('v=>v.paused && Math.abs(v.currentTime-3.25)<.05 && v.volume===.6')
            page.locator('.h3Video .h3Zoom').first.click()
            large.wait_for()
            page.mouse.click(4,4)
            thumb.wait_for()
            assert thumb.evaluate('v=>v.paused && !v.controls')
            assert page.input_value('.h3Shot>textarea')==before
            page.click('#close')
            assert page.locator('#sgEncoding summary').is_visible()
            assert page.locator('#sgCrf').is_hidden()
            page.click('#sgEncoding summary')
            page.wait_for_selector('#sgCrf:visible')
            page.select_option('#sgCarry','off')
            assert page.locator('#sgCrf').is_visible()
            for mode in ('off','single','multi'):
                page.select_option('#sgCarry',mode)
                assert page.input_value('#sgCarry')==mode
                assert not page.locator('#segmentsPanel small, #segmentsPanel [role=status]').count()
            overlap=page.input_value('#sgOverlap')
            page.fill('#sgOverlap','0.01')
            page.press('#sgOverlap','Tab')
            page.wait_for_selector('#segmentsPanel [role=status]')
            page.fill('#sgOverlap',overlap)
            page.press('#sgOverlap','Tab')
            assert not page.locator('#segmentsPanel [role=status]').count()
            page.click('#sgEncoding summary')
            assert page.inner_text('#segmentsToggle')==('Exit clips' if lang=='en-US' else '退出分段')
            assert not page.locator('#windowSettings').count()
            assert page.inner_text('#sgSourceTitle')==('Clip source' if lang=='en-US' else '分段来源')
            assert page.locator('#sgSources button').all_inner_texts()==(['Freeform','From video'] if lang=='en-US' else ['自由分段','视频分段'])
            assert page.eval_on_selector('#sgSources','''el=>{
                const original=el.style.width
                el.style.width='220px'
                const ok=el.scrollWidth<=el.clientWidth && [...el.children].every(b=>b.scrollWidth<=b.clientWidth && b.offsetTop===el.firstElementChild.offsetTop)
                el.style.width=original
                return ok
            }''')
            assert toolbar()==positions
            assert page.locator('#videoCompare').is_disabled()
            assert page.is_visible('#genPanel #segmentsPanel') and page.is_hidden('#duration')
            assert page.is_visible('#genPanel [data-key=dit]')
            page.click('#shotTab')
            assert page.is_hidden('#videoMode') and page.is_hidden('#segmentsPanel')
            assert page.locator('#segmentsView').is_visible()
            page.click('#genTab')
            assert page.is_checked('#videoMode [value=segments]') and page.is_hidden('#windowPanel')
            assert page.locator('#videoMode span').all_inner_texts()==(['Single video','Windowed','Segments'] if lang=='en-US' else ['单视频','分窗融合','分段拼接'])
            page.click('#segmentsToggle')
            assert page.locator('#stage').is_visible() and toolbar()==positions
            assert page.is_checked('#videoMode [value=single]') and page.is_visible('#duration')
            page.check('#videoMode [value=window]')
            page.fill('#shot-window-frames','85')
            page.check('#videoMode [value=segments]')
            page.wait_for_selector('#sgStrip article')
            assert page.evaluate("()=>!d.pro['window-frames'] && segmentsUI.active()")
            assert page.get_attribute('#genTab','aria-selected')=='true' and page.is_visible('#genPanel #sgSources')
            assert page.is_hidden('#windowPanel') and page.is_hidden('#duration')
            assert page.locator('#sgStrip article').count()==3
            page.click('#sgNative')
            assert page.input_value('#sgTimeline')=='30' and float(page.input_value('#sgLength'))==5
            page.fill('#sgTimeline','24')
            page.press('#sgTimeline','Tab')
            page.wait_for_function("()=>document.querySelector('#sgTimeline').value==='24'")
            grip=page.locator('#sgRuler i').first.bounding_box()
            x,y=grip['x']+grip['width']/2,grip['y']+grip['height']/2
            page.mouse.move(x,y)
            page.mouse.down()
            page.mouse.move(x+40,y,steps=3)
            page.mouse.up()
            page.wait_for_function("()=>Number(document.querySelector('#sgLength').value)>5")
            page.click('#sgDivide')
            page.click('#sgNext')
            assert page.locator('#sgStrip article').first.get_attribute('data-index')=='1'
            page.click('#sgPrev')
            for i,n in enumerate((4,8,3)):
                page.click(f'article[data-index="{i}"] header')
                page.fill('#sgLength',str(n))
                page.locator('#sgLength').press('Tab')
            assert page.evaluate("()=>[...document.querySelectorAll('#sgRuler button')].map(el=>el.title)")==['0 s','4 s','12 s']
            assert page.evaluate('''()=>[...document.querySelectorAll('#sgStrip article')].every((a,i)=>{
                const b=document.querySelectorAll('#sgRuler button')[i].getBoundingClientRect(),rect=a.getBoundingClientRect()
                return Math.abs(b.left-rect.left)<1&&Math.abs(b.right-rect.right)<1&&!a.querySelector('video').controls
            })''')
            page.click('#sgNext')
            assert page.evaluate("()=>[...document.querySelectorAll('.sgControls .sgSeek')].map(n=>[+n.min,+n.max])")==[[96,287],[288,359],[360,479]]
            page.wait_for_function("()=>[...document.querySelectorAll('#sgStrip video')].every(v=>v.readyState>=2)")
            assert page.locator('#sgLocate').is_visible() and page.locator('#sgLocate').is_disabled()
            volume=page.locator('.sgVolume')
            assert volume.count()==3
            before=volume.nth(1).input_value()
            volume.first.fill('32')
            assert page.evaluate("document.querySelector('#sgStrip video').volume")==.32
            assert volume.nth(1).input_value()==before
            page.fill('#search','Still')
            page.locator('#grid .tile[data-file$=".png"] .assetView').first.click()
            page.wait_for_function("()=>!segmentsUI.active()&&showing.endsWith('.png')")
            page.click('#segmentsToggle')
            assert volume.first.input_value()=='32'
            assert page.evaluate("()=>[...document.querySelectorAll('.sgSeek')].map(n=>+n.min)")==[96,288,360]
            page.wait_for_function("()=>[...document.querySelectorAll('#sgStrip video')].every(v=>v.readyState>=2)")
            page.locator('.sgControls .sgSeek').last.fill('475')
            page.wait_for_function("()=>document.querySelector('#sgStrip article:last-of-type video').currentTime>=19.75")
            page.locator('.sgControls button').nth(6).click()
            page.wait_for_function("()=>document.querySelector('#sgStrip article:last-of-type video').paused")
            assert page.evaluate("()=>document.querySelector('#sgStrip article:last-of-type video').currentTime")<=20
            page.click('#sgPrev')
            if lang=='en-US':
                page.click('#sgMain')
                assert page.locator('#refs .sgSource').is_visible()
                page.click('#sgAddRef')
                page.wait_for_function("()=>d.refs.length===1&&d.refs[0].file===segmentsUI.source()")
                assert page.locator('#sgAddRef').is_disabled()
                page.click('#refs div.ref[data-source] button')
                page.evaluate("flush()")
                page.click('#segmentsToggle')
                page.fill('#search','Reference')
                page.locator('#grid .tile[data-file$=".mp4"] .assetView').first.click()
                page.evaluate('flush()')
                page.close()
                continue
            page.click('#sgStart')
            page.wait_for_selector('#sgMerge:enabled',timeout=30000)
            assert page.inner_text('#sgStage')=='待合成'
            assert page.inner_text('#sgSourceTitle')=='新建分段'
            assert page.locator('#sgWatch').is_disabled()
            page.wait_for_function('''()=>live.project.segments.parts.every(r=>document.querySelector('.take[data-id="'+r.versions[0].id+'"] [data-sequence]'))''')
            assert page.evaluate('''()=>{
                const g=live.project.segments, old={status:g.status,index:g.index}
                Object.assign(g,{status:'rendering',index:3})
                segmentsUI.sync()
                document.querySelector('#sgPrev').click()
                document.querySelector('#sgLocate').click()
                const picked=document.querySelector('#sgStrip article.picked.rendering')?.dataset.index
                Object.assign(g,old)
                segmentsUI.sync()
                return picked
            }''')=='3'
            page.locator('[data-join]').last.click()
            page.select_option('#sgGap','29')
            page.click('#sgRepair')
            page.wait_for_selector('#sgBridge',timeout=30000)
            assert not page.is_checked('#sgUse')
            page.check('#sgUse')
            assert page.input_value('#sgSeamMatch')=='100'
            page.fill('#sgSeamMatch','65')
            page.select_option('#sgMergeAudio','none')
            if seg.flow_color.available():page.check('[data-opt="flowColor"]')
            page.click('#sgMerge')
            page.wait_for_selector('#sgWatch:enabled',timeout=30000)
            page.wait_for_function("()=>segmentsUI.active()&&segmentsUI.previewing()&&moving()?.readyState>=2&&showing===live.project.segments.result+'.mp4'")
            assert toolbar()==positions
            assert not page.locator('#workspaceDialog').is_visible()
            page.click('#videoCompare')
            assert toolbar()==positions
            assert page.locator('#sgWatch').get_attribute('aria-pressed')=='false'
            assert desk.project['segments']['options']['flowColor']==seg.flow_color.available()
            assert desk.project['segments']['mergeAudio']=='none'
            assert desk.project['segments']['options']['seamMatch']==65
            assert page.input_value('#pairOriginal')==desk.project['segments']['source']
            assert page.input_value('#pairOutput')==desk.project['segments']['result']+'.mp4'
            page.click('#sgWatch')
            assert page.locator('#videoPair').is_hidden() and toolbar()==positions
            assert page.locator('#sgWatch').get_attribute('aria-pressed')=='true'
            page.click('#sgWatch')
            assert page.inner_text('#sgStage')=='已合成'
            assert page.locator('#sgStrip article').count()==3
            assert page.get_attribute('#sgPrompt','placeholder')=='留空时沿用主提示词'
            assert not page.locator('#segmentsPanel small, #sgHint').count()
            assert page.evaluate("()=>segmentsUI.source()===live.project.segments.source")
            assert page.locator('#sgPrompt').input_value()=='Test',page.evaluate("()=>[document.querySelector('#sgPrompt').value,live.project.segments.parts.map(x=>x.versions[x.selected]?.prompt)]")
            page.click('#sgWatch')
            assert page.locator('#stage').is_visible()
            assert page.is_checked('#videoMode input[value=segments]')
            page.click('#sgWatch')
            page.click('#segmentsToggle')
            result=desk.project['segments']['result']
            page.click('#tools [data-tab="history"]')
            page.click('#historyLayout')
            page.locator(f'.take[data-id="{result}"] [data-show]').first.click()
            page.click('#segmentsToggle')
            page.wait_for_function("id=>document.querySelector('#sgStrip video')?.src.includes('/clip/'+id+'.mp4')",arg=result)
            assert page.evaluate("d.refs.length")==0
            page.reload()
            page.wait_for_function("()=>!!live")
            page.click('#segmentsToggle')
            page.wait_for_selector('#sgWatch:enabled')
            row=desk.project['segments']['parts'][1]
            key=row['versions'][0]['id']
            page.locator(f'.take[data-id="{key}"] [data-show]').first.click()
            page.click('#videoCompare')
            page.wait_for_function('()=>srPlayer.readyState>=2&&wipeVideo.readyState>=2')
            assert abs(page.evaluate('srPlayer.currentTime')-row['start']/24)<.05
            page.click('#videoCompare')
            clip=desk.project['segments']['parts'][0]['versions'][0]['id']
            page.locator(f'.take[data-id="{clip}"] [data-sequence]').click()
            page.wait_for_selector('#sgStrip article.picked[data-index="0"]')
            # Ordinary renders after a merge must not inherit the saved sequence.
            old=desk.project['segments']['result']
            job=next(j for j in s.history() if j['id']==old)
            for k in ('assembly','segment','outputDir'):job.pop(k,None)
            key='H3_99999999_000000_abcdef'
            file=key+'.mp4'
            job.update(id=key,outputName=file,label='New video',start=time.time(),end=time.time()+1,
                       params=dict(desk.project['draft'],refs=[],mode='text',source=''))
            shutil.copyfile(s.clip_path(old+'.mp4'),s.OUT/file)
            s.persist(job)
            page.evaluate('async()=>{await flush();await sync(true)}')
            page.wait_for_function('file=>!segmentsUI.active()&&showing===file',arg=file)
            page.locator(f'.take[data-id="{clip}"] [data-sequence]').click()
            page.wait_for_selector('#sgStrip article')
            page.locator(f'.take[data-id="{key}"] [data-show]').first.click()
            page.click('#sgWatch')
            assert page.evaluate('showing')==file
            page.click('#videoCompare')
            page.select_option('#compareWith',old+'.mp4')
            assert page.input_value('#pairOutput')==file
            page.click('#sgWatch')
            page.click('#segmentsToggle')
            page.wait_for_function('file=>segmentsUI.source()===file',arg=file)
            page.click('#sgWatch')
            assert page.evaluate('showing')==file
            page.reload()
            page.wait_for_function("()=>!!live && !showing")
            page.click('#sgWatch')
            assert page.evaluate('showing')==file
            assert desk.project['segments']['result']==old
            page.evaluate("()=>set({mode:'ref',refs:[{type:'image',file:'"+'b'*32+".png'}]},true)")
            page.evaluate('flush()')
            page.click('#segmentsToggle')
            page.click('#sgFree')
            page.fill('#sgTotal','10')
            page.press('#sgTotal','Tab')
            page.click('#sgDivide')
            assert page.locator('#sgStrip article').count()==2
            def resize(field,seconds):
                page.fill(field,str(seconds))
                page.press(field,'Tab')
            resize('#sgLength',3)
            page.select_option('#sgJump','1')
            page.fill('#sgPrompt','Tail')
            resize('#sgTotal',13)
            assert page.input_value('#sgLength')=='10' and page.input_value('#sgPrompt')=='Tail'
            page.once('dialog',lambda dialog:dialog.dismiss())
            resize('#sgTotal',3)
            assert page.input_value('#sgTotal')=='13' and page.input_value('#sgPrompt')=='Tail'
            page.once('dialog',lambda dialog:dialog.accept())
            resize('#sgTotal',3)
            assert page.locator('#sgJump option').count()==1 and page.input_value('#sgLength')=='3'
            resize('#sgTotal',10)
            page.click('#sgDivide')
            assert page.input_value('#sgCarry')=='multi'
            assert not page.locator('#sgHardCut').count()
            page.click('#sgStrip article[data-index="1"] header')
            page.check('#sgHardCut')
            assert ('Hard cut' if lang=='en-US' else '切镜') in page.locator('#sgStrip article[data-index="1"] header').inner_text()
            page.click('#sgStrip article[data-index="0"] header')
            page.click('#sgStrip article[data-index="1"] header')
            assert page.is_checked('#sgHardCut')
            page.uncheck('#sgHardCut')
            page.click('#sgStrip article[data-index="0"] header')
            assert not page.locator('#sgAddRef').is_visible()
            first=page.locator('article[data-index="0"] .sgPlaceholder')
            second=page.locator('article[data-index="1"] .sgPlaceholder')
            assert first.locator('img').count()==1 and first.locator('.sgCopy span').inner_text()=='Test'
            assert first.locator('.sgCopy b').inner_text()==('Main prompt' if lang=='en-US' else '主提示词')
            page.fill('#sgPrompt','@')
            page.locator('#h3Picker [role=option]').first.wait_for()
            page.press('#sgPrompt','Enter')
            assert page.input_value('#sgPrompt').startswith('@「')
            assert page.input_value('#prompt')=='Test'
            tag=page.input_value('#sgPrompt')
            page.fill('#sgPrompt','')
            page.click('#sgPictures .h3At')
            assert page.input_value('#sgPrompt')==tag and page.input_value('#prompt')=='Test'
            check_template_position('#sgPrompt')
            page.locator('.compose>.bar [data-template]').click()
            assert page.input_value('#h3Duration')=='5'
            page.click('.h3Picture .h3PresetToggle')
            page.locator('.h3Defaults button').first.click()
            assert ('same person' if lang=='en-US' else '同一人物') in page.input_value('.h3Picture textarea')
            page.fill('#h3Duration','8')
            page.wait_for_selector('#h3Apply:enabled')
            assert '<Picture 1>' in page.input_value('#h3Output')
            page.click('#h3Apply')
            assert page.input_value('#sgLength')=='8' and page.input_value('#sgTotal')=='13'
            check_template_position('#sgPrompt')
            assert page.locator('#sgStrip article').count()==2
            page.click('#sgEditor [data-revert]')
            assert page.input_value('#sgLength')=='5' and page.input_value('#sgTotal')=='10'
            page.fill('#sgPrompt','A close-up')
            assert page.inner_text('#sgChars').startswith('10 ')
            tab_x=page.locator('#sgMain').bounding_box()['x']
            assert first.locator('.sgCopy b').inner_text()==('Clip prompt' if lang=='en-US' else '本段提示词')
            page.click('#sgMain')
            check_template_position('#prompt')
            page.fill('#prompt','Main edit')
            assert first.locator('.sgCopy span').inner_text()=='A close-up'
            assert second.locator('.sgCopy span').inner_text()=='Main edit'
            page.fill('#prompt','Test')
            page.click('#sgReturn')
            check_template_position('#sgPrompt')
            assert page.locator('#sgMain').bounding_box()['x']==tab_x
            assert page.input_value('#sgPrompt')=='A close-up'
            page.once('dialog',lambda dialog:dialog.dismiss())
            page.click('#sgClear')
            assert page.input_value('#sgPrompt')=='A close-up'
            page.once('dialog',lambda dialog:dialog.accept())
            page.click('#sgClear')
            assert page.input_value('#sgPrompt')=='' and page.input_value('#prompt')=='Test'
            assert page.locator('#sgClear').is_disabled() and first.locator('.sgCopy span').inner_text()=='Test'
            page.fill('#sgPrompt','   ')
            assert first.locator('.sgCopy span').inner_text()=='Test'
            page.fill('#sgPrompt','')
            page.evaluate("()=>set({refs:[...d.refs,...d.refs]},true)")
            assert first.locator('img').count()==2 and page.locator('#sgPictures img').count()==2
            assert first.evaluate('''el=>[...el.querySelectorAll('img')].every(img=>{
                const r=img.getBoundingClientRect()
                return r.width>0 && r.height>0 && r.bottom<=el.querySelector('.sgCopy').getBoundingClientRect().top+1
            })''')
            page.evaluate("()=>set({refs:d.refs.slice(0,1)},true)")
            for use_image in (True,False):
                if not use_image:page.evaluate("()=>set({refs:[]},true)")
                page.select_option('#sgJump','0')
                page.fill('#sgTotal','20')
                page.press('#sgTotal','Tab')
                if use_image:page.click('#sgDivide')
                assert page.locator('#sgStrip article').count()==3
                assert page.locator('#sgJump option').count()==4
                page.click('#sgNext')
                assert page.locator('#sgStrip article').first.get_attribute('data-index')=='1'
                page.click('#sgPrev')
                page.select_option('#sgJump','3')
                page.wait_for_selector('#sgStrip article.picked[data-index="3"]')
                assert page.locator('#sgPrompt').bounding_box()['y']>=page.locator('#sgStrip').bounding_box()['y']+page.locator('#sgStrip').bounding_box()['height']
                page.fill('#sgPrompt','four')
                assert not page.locator('#sgHint, #segmentsPanel small').count()
                assert not page.locator('#sgPrompt:placeholder-shown').count()
                page.select_option('#sgJump','0')
                page.select_option('#sgJump','3')
                assert page.input_value('#sgPrompt')=='four'
            assert page.locator('#sgStrip img').count()==0
            page.click('#sgAppend')
            assert page.input_value('#sgJump')=='4'
            page.fill('#sgPrompt','five')
            page.fill('#sgLength','3')
            page.press('#sgLength','Tab')
            assert float(page.input_value('#sgTotal'))==23
            page.select_option('#sgJump','0')
            page.click('article[data-index="1"] .sgPlaceholder')
            page.fill('#sgPrompt','second clip')
            with page.expect_file_chooser() as picker:
                page.click('#sgAddImage')
            picker.value.set_files(str(s.IN/('b'*32+'.png')))
            page.wait_for_selector('#sgPictures img')
            assert page.locator('#sgPictures img').count()==1
            assert second.locator('img').count()==1 and second.locator('.sgCopy span').inner_text()=='second clip'
            page.click('article[data-index="0"] .sgPlaceholder')
            assert page.locator('#sgPictures img').count()==0 and not page.input_value('#sgPrompt')
            page.click('article[data-index="1"] .sgPlaceholder')
            assert page.locator('#sgPictures img').count()==1 and page.input_value('#sgPrompt')=='second clip'
            page.click('#sgPictures [data-remove]')
            page.once('dialog',lambda dialog:dialog.accept())
            page.fill('#sgTotal','20')
            page.press('#sgTotal','Tab')
            page.select_option('#sgJump','3')
            page.click('#segmentsToggle')
            page.click('#segmentsToggle')
            assert page.input_value('#sgPrompt')=='four' and page.input_value('#sgJump')=='3'
            if lang=='zh-CN':
                page.evaluate("()=>set({refs:[{type:'image',file:'"+'b'*32+".png'}]},true)")
                assert page.locator('#sgStrip .sgRefs').count()==2
                page.click('#sgStart')
                page.wait_for_function("()=>live.project.segments?.source==='' && !live.project.segments.textOnly && live.project.segments.status==='done'",timeout=30000)
                page.select_option('#sgJump','0')
                page.click('#sgNext')
                page.wait_for_selector('#sgStrip article[data-index="3"] video')
                page.click('#sgPrev')
                page.wait_for_selector('#sgStrip article[data-index="0"] video')
                page.evaluate("()=>set({refs:[]},true)")
                page.click('#sgFree')
                page.fill('#sgTotal','20')
                page.press('#sgTotal','Tab')
                page.click('#sgDivide')
                page.click('#sgStart')
                page.wait_for_function("()=>live.project.segments?.textOnly && live.project.segments.status==='done'",timeout=30000)
                page.click('#sgPrev')
                page.click('#sgNext')
                page.wait_for_selector('#sgStrip article[data-index="3"] video')
                assert len(desk.project['segments']['parts'])==4
            page.close()
        b.close()
        assert not errors,errors
    srv.shutdown();srv.server_close()
    print('PASS browser, both languages, custom cuts, render, merge and reopen')


if __name__=='__main__':
    check_continuation()
    check()
