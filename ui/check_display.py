"""Exercise language, settings and video wipe in a disposable local project."""
import tempfile,threading,subprocess
from pathlib import Path
from unittest.mock import patch
from playwright.sync_api import sync_playwright
import server as s
from workspace import Desk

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
            p.click('#opApply')
            p.wait_for_selector('dialog',state='hidden')
            assert 'cuda-graph' not in s.desk.db.get('engine',{})
            p.click('#studioManage')
            assert p.locator('.studioNav button').count()==4
            for btn in p.locator('.studioNav button').all():btn.click();inspect()
            p.click('#close')
            p.click('#studioTools')
            for btn in p.locator('.studioNav button').all():btn.click();inspect()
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
        b.close()
    srv.shutdown();srv.server_close()
    print('PASS: locales, settings, split view, keyboard, seek and playback')
if __name__=='__main__':test()
