"""Isolated H3 latent workflow. --native runs ONLY the CPU safetensors stitcher."""
import json, sys, struct, tempfile, threading, time
from pathlib import Path
from unittest.mock import patch
import server as s
from workspace import Desk
import latent_chain as lc


def sample(t=7):
    n=24*t*4*4*4
    header=json.dumps({'__metadata__':{'format':'tela_av_latent_v1','family':'h3'},
                       'video':dict(dtype='F32',shape=[24,t,4,4],data_offsets=[0,n])}).encode()
    header+=b' '*(-len(header)%8)
    return struct.pack('<Q',len(header))+header+bytes(n)


def browser():
    from playwright.sync_api import sync_playwright
    srv=s.LocalServer(('127.0.0.1',0),s.Handler)
    s.URL='http://127.0.0.1:'+str(srv.server_port)
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(channel=None if s.host.LINUX else 'msedge',headless=True,args=['--disable-gpu'])
            errors=[]
            page=b.new_page(locale='zh-CN',viewport={'width':1280,'height':800})
            page.on('pageerror',lambda err:errors.append(str(err)))
            page.route('**/api/updates',lambda r:r.fulfill(json={'workspace':{'status':'current'},'engine':{'status':'current'}}))
            page.set_default_timeout(6000)
            try:
                page.goto(s.URL)
                page.wait_for_function("()=>!!window.segmentsUI&&!!live")
                # Task previews must resolve the same sources as the continuation picker.
                buttons=page.evaluate("""()=>{
                    const prior=jobs, weights=cfg.studio.weights, files=weights.latentFiles
                    try {
                        jobs=[...jobs,
                            {id:'gen',pid:live.pid,status:'done',params:{mode:'text',pro:{latentOutput:'safetensors'}}},
                            {id:'part',pid:live.pid,status:'done',segment:{latent:true},params:{mode:'ref'}}]
                        weights.latentFiles={'take.safetensors':'take.safetensors'}
                        const inputs=['gen','part','model:take','missing'].map(id=>({file:id+'.safetensors'}))
                        drawTaskPreview({params:{mode:'decode',decodeInputs:inputs}})
                        return [...document.querySelectorAll('#taskPreview [data-file]')].map(b=>b.disabled)
                    } finally {
                        jobs=prior
                        weights.latentFiles=files
                        document.getElementById('taskPreview').replaceChildren()
                    }
                }""")
                assert buttons==[False,False,False,True],buttons
                page.click('#toolsTab')
                assert page.input_value('#shot-latentOutput')=='mp4'
                page.click('#openLatents')
                page.set_input_files('#avPicker',[dict(name=f'{i}.safetensors',mimeType='application/octet-stream',buffer=sample()) for i in (1,2)])
                page.wait_for_selector('#avRows [data-field=overlap]')
                page.click('#avRows button[data-action="1"]')
                page.fill('#avRows [data-field=overlap]','5')
                page.select_option('#avFormat','safetensors')
                assert page.locator('#avCodec').is_hidden() and page.is_enabled('#avSubmit')
                page.click('#avSubmit')
                page.wait_for_selector('#avEditor',state='hidden')
                page.click('#modes [data-mode=extend]')
                page.click('#avSource')
                page.select_option('#avRows select',index=1)
                selection=page.input_value('#avRows select')
                page.click('#avSubmit')
                page.wait_for_selector('#avEditor',state='hidden')
                page.wait_for_function('f=>d.source===f',arg=selection)
                page.wait_for_function("()=>d.source.endsWith('.safetensors')")
                page.wait_for_selector('#refs .ref[data-slot=source] button')
                page.click('#segmentsToggle')
                page.select_option('#sgCarry','latent')
                assert page.locator('#sgNativeOverlap').is_visible() and not page.locator('#sgJoin').count()
                page.click('#sgSplit')
                page.click('#sgStrip article[data-index="1"] header')
                page.check('#sgHardCut')
                assert page.is_checked('#sgHardCut') and page.input_value('#sgCarry')=='latent'
                page.select_option('#sgCarry','multi')
                assert page.locator('#sgJoin').is_visible()
                assert not errors,errors
            finally:
                print('UI:',errors,page.locator('#avError').all_text_contents())
                b.close()
    finally:srv.shutdown();srv.server_close()


def check():
    with tempfile.TemporaryDirectory() as root,patch.object(Desk,'monitor',lambda self:None):
        s.DATA=Path(root)
        if sys.platform=='win32':
            import io
            target=s.DATA/'测试 项目'/'成片'/'分段'/'01-V01.safetensors'
            target.parent.mkdir(parents=True)
            args=['tela','render','--ref',str(s.DATA/'参考.png'),'-o',str(target)]
            def ansi_writer(job,cmd,log,preview,cwd):
                assert cmd[:-1]==args[:-1] and cmd[-1].isascii() and not Path(cmd[-1]).is_absolute()
                file=cwd/cmd[-1]
                file.write_bytes(sample())
                file.with_suffix('.json').write_bytes(b'{}')
                return 0
            with patch.object(s,'_run_cli',ansi_writer):
                assert s.run_cli({},args,io.BytesIO())==0
            assert lc.checked(target).read_bytes()==sample() and target.with_suffix('.json').is_file()
            assert not list(target.parent.glob('.tela-*'))
            print('PASS Windows Unicode output, sidecar and working directory cleanup')
        s.IN=s.DATA/'参考 素材'
        s.JOBS=s.DATA/'jobs'
        s.OUT=s.DATA/'中文 项目'
        for folder in (s.IN,s.JOBS,s.OUT):folder.mkdir()
        s.VERSION='0.6.1'
        s.GPU='Demo'
        desk=s.desk=Desk(s)
        files=s.scan()
        for f in files.values():
            if not f['installed']:f.update(installed=True,path=f['name'])
        def put(i,t):
            name=str(i)*32+'.safetensors'
            (s.IN/name).write_bytes(sample(t))
            desk.uploaded('local','Test',dict(file=name,type='latent',name=name))
            return name
        def req(fmt,rows,dry=True):
            return lc.decode_job(desk,dict(pid='local',rev=desk.project['rev'],format=fmt,inputs=rows),'Test',dry)
        with patch.object(s,'scan',lambda:files),patch.object(s.runtime,'release',side_effect=AssertionError('no eviction')):
            a,b,c=put(1,7),put(2,7),put(3,1)
            rows=[dict(file=a),dict(file=b,overlap=5)]
            assert len(lc.choices(s))>=3
            assert req('mp4',rows)['frames']==39
            assert req('png',[dict(file=c)])['frames']==1
            assert ':overlap=auto' in req('safetensors',[dict(file=a),dict(file=b)])['cmd']
            for bad in ([dict(file=c),dict(file=a)], [dict(file=a),dict(file=b,overlap=22)], [dict(file='../x.safetensors')]):
                try:req('mp4',bad)
                except ValueError:pass
                else:raise AssertionError(bad)
            desk.action('edit',dict(pid='local',rev=desk.project['rev'],changes=dict(mode='extend',source=a,anchor=22,frames=90,prompt='Test')),'Test')
            assert '.safetensors:22' in desk.submit(dict(pid='local',rev=desk.project['rev']),'Test',dry=True)['cmd']
            variant=dict(desk.project['draft'],pro=dict(latentOutput='safetensors',extendEnd='tail',
                         extendSources=[dict(file=b,frames=5,end='head',at=44,silent=True)]))
            cmd=desk.submit(dict(pid='local'),'Test',prepared=variant,dry=True)['cmd']
            assert '--decode off' in cmd and ':tail' in cmd and ':head:no-audio' in cmd and cmd.rstrip("'\"").endswith('.safetensors'),cmd
            wrong=s.DATA/'wrong.safetensors'
            wrong.write_bytes(b'weights')
            try:lc.inspect_file(wrong)
            except ValueError:pass
            else:raise AssertionError('non-latent accepted')
            if '--native' in sys.argv:
                j=req('safetensors',rows,False)
                for _ in range(100):
                    if not s.active:break
                    time.sleep(.1)
                result=desk.documents.jobs['local'][j['id']]
                assert result['status']=='done',(result.get('error'),s.tail(j['id'])[-400:])
                key=j['id']+'.safetensors'
                assert lc.resolve(s,key)[1]['frames']==39
                print('PASS native CPU stitch, 22 + 22 - 5 = 39 frames')
            if '--browser' in sys.argv:
                desk.db['paused']=True
                browser()
        print('PASS latent sources, validation, continuation, individual decode, queue')


if __name__=='__main__':check()
