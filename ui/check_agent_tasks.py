"""Exercise native MCP waits on a disposable paused queue, without loading models."""
import json,sys,subprocess,tempfile,threading,time
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch
import server as s
import tela_mcp as m
from workspace import Desk


def test():
    with tempfile.TemporaryDirectory() as root,patch.object(Desk,'monitor',lambda self:None):
        s.DATA=Path(root)
        s.IN,s.JOBS,s.OUT=(s.DATA/x for x in ('inputs','jobs','outputs'))
        for d in (s.IN,s.JOBS,s.OUT):d.mkdir()
        s.VERSION='0.6.1'
        s.GPU='Test'
        desk=s.desk=Desk(s)
        desk.db['paused']=True
        paths=[]
        class Handler(s.Handler):
            def handle_ui(self,post):
                paths.append(self.path)
                return super().handle_ui(post)
        with s.LocalServer(('127.0.0.1',0),Handler) as srv:
            s.URL=m.BASE='http://127.0.0.1:'+str(srv.server_port)
            threading.Thread(target=srv.serve_forever,daemon=True).start()
            try:run(srv,desk,paths)
            finally:srv.shutdown()


def run(srv,desk,paths):
    def post(body,sid=None):
        conn=HTTPConnection('127.0.0.1',srv.server_port,timeout=12)
        headers={'Content-Type':'application/json'}
        if sid:headers['Mcp-Session-Id']=sid
        conn.request('POST','/mcp',json.dumps({'jsonrpc':'2.0',**body}),headers)
        return conn
    def request(body,sid=None):
        conn=post(body,sid)
        try:
            response=conn.getresponse()
            assert response.status in (200,202),response.read()
            return response.getheader('Mcp-Session-Id'),json.loads(response.read() or '{}')
        finally:conn.close()
    sid,init=request(dict(id='init',method='initialize',params=dict(clientInfo={'name':'Other client'},protocolVersion='2025-03-26')))
    assert init['result']['protocolVersion']=='2025-03-26'
    def msg(i,tool,**args):
        return dict(id=i,method='tools/call',params=dict(name='tela_'+tool,arguments=args))
    def call(i,tool,fail=False,**args):
        result=request(msg(i,tool,**args),sid)[1]['result']
        assert result['isError']==fail,str(result)[:300]
        answer=result['content'][0]['text']
        return answer if fail else json.loads(answer)
    def subscribers(n):
        deadline=time.monotonic()+5
        while time.monotonic()<deadline:
            with s.lock:
                if len(desk.task_waiters)==n:return
            time.sleep(.01)
        raise AssertionError(('waiters',n,len(desk.task_waiters)))

    config=m.Client().api('agent-config')
    assert config['command']==sys.executable and config['env']=={'TELA_UI_PORT':str(srv.server_port)}
    cur=call(1,'status')
    assert paths.count('/api/live')==0 and paths.count('/api/agent-status')==0
    ref=dict(pid=cur['pid'],rev=cur['rev'])
    changes=dict(prompt='测试',frames=24,refs=[])
    payload=dict(requestId='example-1',changes=changes)
    with patch.object(s,'build',side_effect=ValueError('bad model')):
        assert 'bad model' in call(2,'write',fail=True,operation='render',data=payload,**ref)
    assert desk.project['rev']==cur['rev'] and not desk.queue
    with patch.object(s,'build',return_value=['demo','--out','placeholder']):
        item=call(3,'write',operation='render',dataJson=json.dumps(payload),**ref)
    again=call(4,'write',operation='render',data=payload,**ref)
    assert again['duplicate'] and again['id']==item['id'] and len(desk.queue)==1
    assert 'requestId' in call(5,'write',fail=True,operation='render',data=dict(payload,changes={}),**ref)
    assert 'Stale' in call(6,'write',fail=True,operation='render',data=dict(payload,requestId='other'),**ref)
    assert call(7,'read',resource='draft',paths=['prompt','frames','refs'])==changes
    job=item['id']
    args=dict(id=job,pid=cur['pid'],seconds=9)
    short=call(8,'wait',id=job,seconds=1)
    assert short['timeout'] and short['queue']==[job] and short['paused']
    subscribers(0)
    with ThreadPoolExecutor(4) as pool:
        waiting=pool.submit(call,9,'wait',True,**args)
        subscribers(1)
        request(dict(method='notifications/cancelled',params={'requestId':9}),sid)
        assert 'cancelled' in waiting.result(3)
        subscribers(0)
        dropped=post(msg(10,'wait',**args),sid)
        subscribers(1)
        dropped.close()
        subscribers(0)
        assert len(desk.queue)==1
        # Use the actual command returned to a stdio-only client.
        import os
        proc=subprocess.Popen([config['command'],*config['args']],env={**os.environ,**config['env']},
                              stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf8')
        def send(body):
            proc.stdin.write(json.dumps({'jsonrpc':'2.0',**body})+'\n')
            proc.stdin.flush()
        try:
            send(dict(id=1,method='initialize',params={'protocolVersion':'2025-11-25'}))
            assert 'result' in json.loads(proc.stdout.readline())
            send(msg(2,'wait',**args))
            subscribers(1)
            send(dict(method='notifications/cancelled',params={'requestId':2}))
            assert json.loads(proc.stdout.readline())['result']['isError']
            subscribers(0)
            paths.clear()
            send(msg(3,'wait',**args))
            multi=pool.submit(call,11,'wait',**args)
            subscribers(2)
            time.sleep(1.7)
            assert paths.count('/api/agent-wait')==1 and not set(paths)&{'/api/live','/api/tasks','/api/agent-status'}
            with s.lock:
                desk.action('cancel',dict(pid=cur['pid'],id=job),'Test')
            result=multi.result(4)
            assert result['status']=='cancelled'
            assert json.loads(json.loads(proc.stdout.readline())['result']['content'][0]['text'])==result
            subscribers(0)
            assert call(12,'wait',**args)==result
            with s.lock:
                desk.project['segments']=dict(id='failed',index=0,status='error',error='clip failed')
            for i,(tool,params) in enumerate([
                ('read',dict(resource='segments')),
                ('read',dict(resource='segments',paths=['status','error'])),
                ('wait',dict(group='failed',seconds=1)),
            ],20):
                expected=call(i,tool,**params)
                assert expected['status']=='error' and expected['error']=='clip failed'
                send(msg(i,tool,**params))
                reply=json.loads(proc.stdout.readline())['result']
                assert not reply['isError'] and json.loads(reply['content'][0]['text'])==expected
            assert call(23,'read',fail=True,resource='segments',path='missing')
            assert call(24,'wait',fail=True,group='unknown',seconds=1)
        finally:
            proc.stdin.close()
            proc.wait(timeout=10)
        group=desk.project['segments']=dict(id='seg',status='preparing',index=0)
        waiting=pool.submit(call,13,'wait',group='seg',seconds=9)
        subscribers(1)
        with s.lock:
            group.update(status='merging',index=2)
            desk.notify_tasks()
        assert not waiting.done()
        with s.lock:
            group.update(status='done',result=job)
            desk.notify_tasks()
        assert waiting.result(3)['result']==job
        subscribers(0)
    print('PASS HTTP/stdio waits, cancellation, disconnect, timeout, concurrent listeners, group, retry and draft safety')


if __name__=='__main__':test()
