"""Push and incremental sync checks with two isolated browser tabs, no GPU work."""
from pathlib import Path
import json,tempfile,threading,time
from unittest.mock import patch
from urllib.request import Request,build_opener,ProxyHandler
from urllib.error import HTTPError
from playwright.sync_api import sync_playwright
import agent_bridge as bridge,server as s,catalog
from workspace import Desk

def test():
    with tempfile.TemporaryDirectory() as tmp,patch.object(Desk,'monitor',lambda self:None):
        s.DATA=Path(tmp)
        s.JOBS=s.DATA/'jobs';s.IN=s.DATA/'inputs';s.OUT=s.DATA/'renders'
        s.MODELS=catalog.MODELS=s.DATA/'models'
        for path in (s.IN,s.JOBS,s.OUT,s.MODELS):path.mkdir()
        s.VERSION='0.5.25';s.GPU='Test'
        desk=s.desk=Desk(s)
        with s.lock:
            for i in range(101):desk.record('Test','操作',str(i))
            desk.project['draft']['promptSlots']={'image:text':dict(prompt='x'*120000,negative='')}
        with s.LocalServer(('127.0.0.1',0),s.Handler) as srv:
            s.URL='http://127.0.0.1:'+str(srv.server_port)
            threading.Thread(target=srv.serve_forever,daemon=True).start()
            try:run(desk)
            finally:srv.shutdown()

def run(desk):
    client=build_opener(ProxyHandler({}))
    def connect(token):
        body=json.dumps(dict(tab='test-stream-12345',visible=False)).encode()
        return client.open(Request(s.URL+'/api/events',data=body,headers={'X-Local-UI':token}),timeout=5)
    try:connect('invalid')
    except HTTPError as e:assert e.code==403
    else:raise AssertionError('stream accepted an invalid token')
    with connect(s.TOKEN) as stream:
        full=stream.readline()
        source=json.loads(full)['snapshot']
        assert len(full)>120000
        start=time.perf_counter()
        with s.lock:desk.record('Test','操作','push')
        payload=stream.readline()
        delay=(time.perf_counter()-start)*1000
        patch_data=json.loads(payload)['delta']
        assert len(payload)<1024 and b'push' in payload and delay<1500
        print('initial bytes',len(full),'update bytes',len(payload),'push ms',round(delay,1))
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel=None if s.host.LINUX else 'msedge',headless=True,args=['--disable-gpu'])
        a=b.new_page(locale='zh-CN')
        peer=b.new_page(locale='zh-CN')
        errors=[];requests=[]
        for page in (a,peer):
            page.set_default_timeout(6000)
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.on('request',lambda req:requests.append((req.url,req.post_data if req.url.endswith('/api/ui') else '')))
            page.route('**/api/updates',lambda route:route.fulfill(json={}))
            page.goto(s.URL)
            page.wait_for_function('()=>!!live')
        # Verify the exact event from the server, including the bounded list truncation.
        merged=a.evaluate('([s,d])=>{mergeDelta(s,d);return s}',[source,patch_data])
        assert merged['events']==desk.snapshot(100)['events']
        before={'a':{'list':[1,2,{'x':1}],'k':None,'del':3},'b':[1,2,3]}
        after={'a':{'list':[1,2,{'x':2}],'k':False,'__proto__':{'x':2}},'b':[0,1,2,3]}
        changes=list(bridge.changes(before,after))
        result=a.evaluate('([s,d])=>{mergeDelta(s,d);return JSON.stringify(s)}',[before,changes])
        assert json.loads(result)==after,result
        with a.expect_response('**/api/edit') as response:
            a.evaluate("async()=>{set({prompt:'测试 one'});await flush()}")
        assert len(response.value.body())<1024
        peer.wait_for_function("()=>d.prompt==='测试 one'")
        # Same-field conflict must keep the unsaved text, even on a pushed update.
        peer.evaluate("()=>{set({prompt:'peer draft'});clearTimeout(delay)}")
        a.evaluate("async()=>{set({prompt:'remote'});await flush()}")
        peer.wait_for_function("()=>deferredState?.project.draft.prompt==='remote'")
        peer.evaluate("()=>flush().catch(()=>{})")
        peer.wait_for_selector('#theirs')
        assert peer.evaluate('()=>d.prompt')=='peer draft'
        # Choosing the shared draft explicitly requests one fresh copy.
        assert not any('/api/live?' in url for url,_ in requests)
        peer.click('#theirs')
        peer.wait_for_function("()=>d.prompt==='remote'&&!conflict")
        # Simulate a lost response stream and a change during the reconnect.
        a.evaluate('()=>connection.abort()')
        with s.lock:desk.record('Test','操作','reconnect')
        a.wait_for_function("()=>live.events[0]?.detail==='reconnect'")
        a.evaluate('()=>{eventLimit=200;announce()}')
        a.wait_for_function("()=>live.events.length>100")
        a.wait_for_timeout(1700)
        assert sum(url.endswith('/api/events') for url,_ in requests)==3
        assert sum('/api/live?' in url for url,_ in requests)==1
        assert not any(data and '"poll"' in data for _,data in requests)
        assert not errors,errors
        b.close()
    for _ in range(35):
        if not bridge.route({'op':'tabs'},'Test',None,None):break
        time.sleep(.1)
    assert not bridge.route({'op':'tabs'},'Test',None,None)
    print('PASS authenticated stream, compact edits, ordered deltas, conflict, reconnect and cleanup')

if __name__=='__main__':test()
