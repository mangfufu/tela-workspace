"""Run a real JSON-RPC session and UI actions against a disposable Workspace."""
from pathlib import Path
from http.client import HTTPConnection
import json,sys,subprocess,tempfile,threading,time
from unittest.mock import patch
from playwright.sync_api import sync_playwright
import server as s
from workspace import Desk
import segments


def test():
    import tela_mcp as rpc
    with patch.object(rpc,'reply') as respond:
        def on_reply(response):
            assert response['id'] not in rpc.stops
        respond.side_effect=on_reply
        for _ in range(2):
            stop=rpc.stops[7]=threading.Event()
            rpc.handle(dict(id=7,method='ping'),stop)
            assert 7 not in rpc.stops
        assert respond.call_count==2
    with tempfile.TemporaryDirectory() as root,patch.object(Desk,'monitor',lambda self:None):
        s.DATA=Path(root)
        s.IN=s.DATA/'inputs'
        s.JOBS=s.DATA/'jobs'
        s.OUT=s.DATA/'output'
        for path in (s.IN,s.JOBS,s.OUT):path.mkdir()
        s.VERSION='0.5.23'
        s.GPU='Demo'
        s.desk=Desk(s)
        srv=s.LocalServer(('127.0.0.1',0),s.Handler)
        s.URL='http://127.0.0.1:'+str(srv.server_port)
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        child=subprocess.Popen([sys.executable,'-X','utf8','-B','-c',
          'import tela_mcp as m;m.BASE='+repr(s.URL)+';m.main()'],cwd=Path(__file__).parent,
          stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf8')
        def rpc(method,**params):
            child.stdin.write(json.dumps(dict(jsonrpc='2.0',id=1,method=method,params=params))+'\n')
            child.stdin.flush()
            response=json.loads(child.stdout.readline())
            assert 'result' in response,response.get('error')
            return response['result']
        def call(tool,**args):
            result=rpc('tools/call',name='tela_'+tool,arguments=args)
            assert not result['isError'],str(result)[:550]
            try:return json.loads(result['content'][0]['text'])
            except ValueError:return result['content'][0]['text']
        def ref():
            status=call('status')
            return dict(pid=status['pid'],rev=status['rev'])
        def ui(*steps):
            return call('ui',**ref(),steps=list(steps))['values']
        def click(target):return dict(op='click',target=target,delay=200)
        try:
            assert rpc('initialize',protocolVersion='2025-11-25')['capabilities']=={'tools':{}}
            assert len(rpc('tools/list')['tools'])>=8
            def http(method,sid=None,verb='POST',expected=200,**params):
                conn=HTTPConnection('127.0.0.1',srv.server_port,timeout=45)
                headers={'Content-Type':'application/json','Accept':'application/json, text/event-stream'}
                if sid:headers['Mcp-Session-Id']=sid
                body=dict(jsonrpc='2.0',method=method,params=params)
                if not method.startswith('notifications/'):body['id']=1
                conn.request(verb,'/mcp',json.dumps(body) if verb=='POST' else None,headers)
                res=conn.getresponse()
                data=res.read()
                conn.close()
                assert res.status==expected,(res.status,data[:250])
                return res.getheader('Mcp-Session-Id'),json.loads(data) if data else {}
            http('ping',expected=400)
            http('ping',verb='GET',expected=405)
            ids=[http('initialize',protocolVersion='2025-11-25',clientInfo={'name':name})[0] for name in ['First','Second']]
            assert ids[0] and ids[0]!=ids[1]
            http('notifications/initialized',ids[0],expected=202)
            http('notifications/cancelled',ids[0],expected=202,requestId=1)
            http('ping',ids[0],verb='DELETE',expected=204)
            http('ping',ids[0],expected=404)
            def rpc(method,**params):
                return http(method,ids[1],**params)[1]['result']
            assert len(rpc('tools/list')['tools'])>=8
            topics=call('read',resource='guide')['topics'].split()
            for lang in ('zh','en'):
                for topic in topics:
                    assert isinstance(call('read',resource='guide',path=lang+'.'+topic),str)
            assert 'repair' in call('help') and 'merge' in topics
            for lang in ('zh','en'):
                assert 'imageOnly' in call('read',resource='guide',path=lang+'.segments')
                assert 'flowColor' in call('read',resource='guide',path=lang+'.merge')
            assert call('read',resource='state',path='flowColor')==segments.flow_color.available()
            assert 'topics' not in call('status')
            media=s.DATA/'demo.mp4'
            segments.ff('-f','lavfi','-i','testsrc2=duration=12:size=240x128:rate=24','-c:v','libx264',media)
            item=call('import',**ref(),path=str(media))
            call('write',**ref(),operation='edit',data=dict(changes=dict(prompt='demo',view=item['file'],refs=[])))
            assert call('read',resource='draft',path='prompt')=='demo'
            assert call('write',**ref(),operation='segments',data={'act':'probe'})['frames']==288
            for rate,count in [('30',360),('30000/1001',360),('25',300)]:
                probe=call('write',**ref(),operation='segments',data=dict(act='probe',options=dict(timelineFps=rate)))
                assert probe['frames']==count
            with sync_playwright() as pw:
                browser=pw.chromium.launch(channel=None if s.host.LINUX else 'msedge',headless=True,args=['--disable-gpu'])
                page=browser.new_page(locale='zh-CN',viewport={'width':1440,'height':900})
                page.route('**/api/updates',lambda r:r.fulfill(json={'workspace':{'status':'current'},'engine':{'status':'current'}}))
                errors=[]
                page.on('pageerror',lambda e:errors.append(str(e)))
                page.goto(s.URL)
                page.wait_for_function("()=>!!live")
                for _ in range(15):
                    if call('tabs'):break
                    time.sleep(.15)
                assert call('tabs')
                assert ui(dict(op='list',search='settings'))[0]['count']
                assert call('ui',**ref(),steps=[dict(op='wait',ms=1) for _ in range(45)])['completed']==45
                failed=rpc('tools/call',name='tela_ui',arguments=dict(**ref(),steps=[click('#nonexistentTestButton')]))
                assert failed['isError'] and json.loads(failed['content'][0]['text'])['completed']==0
                initial=page.evaluate('getComputedStyle(document.body).fontSize')
                font=17 if initial!='17px' else 14
                ui(click('#settings'),click('[data-page="界面"]'),dict(op='set',target='#fontSize',value=font),click('#opApply'))
                assert page.evaluate('localStorage.twSize')==str(font)+'px'
                assert page.evaluate('getComputedStyle(document.body).fontSize')==str(font)+'px'
                ui(click('#resetSize'),click('#opApply'),click('#close'))
                assert page.evaluate('getComputedStyle(document.body).fontSize')==initial
                assert not page.evaluate('()=>showing')
                ui(dict(op='set',target='#search',value='demo'),click('#grid [data-file="'+item['file']+'"] .assetView'))
                page.wait_for_function('file=>showing===file',arg=item['file'])
                assert abs(page.evaluate("timelineRate('30000/1001')")-30000/1001)<1e-8
                ui(click('#segmentsToggle'),dict(op='wait',ms=700),dict(op='drag',target='[data-cut="1"]',dx=40))
                assert float(page.locator('#sgLength').input_value())>5
                ui(dict(op='media',target='#sgStrip article:first-of-type video',currentTime=1.5,muted=True))
                assert page.evaluate("document.querySelector('#sgStrip video').currentTime")>=1.4
                assert not errors,errors
                browser.close()
            print('PASS MCP initialize, discovery, upload, draft, split, font change/reset, drag, video seek')
        finally:
            child.stdin.close()
            child.wait(timeout=10)
            srv.shutdown()
            srv.server_close()


if __name__=='__main__':test()
