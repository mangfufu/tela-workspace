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
    # Misplaced fields must never silently queue a previously edited draft.
    with patch.object(s,'build',return_value=['demo','--out','placeholder']) as build:
        for op in ('edit','check','render'):
            assert 'data.changes' in call(30,'write',fail=True,operation=op,data=changes,**ref)
        assert 'data.changes' in call(31,'write',fail=True,operation='render',changes=changes,**ref)
        assert 'data.changes' in call(32,'write',fail=True,operation='render',
                                     dataJson=json.dumps(dict(changes,requestId='bad-shape')),**ref)
        assert not build.called
        preview=call(33,'write',operation='check',data=dict(changes=changes),**ref)
        assert preview['cmd'] and build.call_args.args[0]['frames']==24
        assert (s.DATA/'command-preview.txt').read_text('utf8')==changes['prompt']
    assert not desk.queue and not desk.project['draft']['prompt'] and desk.project['rev']==cur['rev']
    with patch.object(s,'build',side_effect=ValueError('bad model')):
        assert 'bad model' in call(2,'write',fail=True,operation='render',data=payload,**ref)
    assert desk.project['rev']==cur['rev'] and not desk.queue
    with patch.object(s,'build',return_value=['demo','--out','placeholder']):
        item=call(3,'write',operation='render',dataJson=json.dumps(payload),**ref)
    again=call(4,'write',operation='render',data=payload,**ref)
    assert again['duplicate'] and again['id']==item['id'] and len(desk.queue)==1
    assert all(desk.queue[0]['params'][k]==v for k,v in changes.items())
    assert 'requestId' in call(5,'write',fail=True,operation='render',data=dict(payload,changes={}),**ref)
    assert 'Stale' in call(6,'write',fail=True,operation='render',data=dict(payload,requestId='other'),**ref)
    with patch.object(desk,'snapshot',side_effect=AssertionError('unexpected full snapshot')):
        assert call(7,'read',resource='draft',paths=['prompt','frames','refs'])==changes
        assert call(7,'read',resource='projects')[cur['pid']]==cur['name']
        assert call(7,'read',resource='assets')==[]
        assert call(7,'read',resource='engine')==desk.db['engine']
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
            # Fill every old worker with a wait. Status, read and write must
            # still finish before any wait times out or is cancelled.
            waits=range(40,46)
            for i in waits:send(msg(i,'wait',**args))
            subscribers(len(waits))
            paths.clear()
            def exchange(i,tool,**kwargs):
                send(msg(i,tool,**kwargs))
                response=json.loads(proc.stdout.readline())
                assert response['id']==i,response['id']
                return response['result']
            assert not exchange(46,'status')['isError']
            assert json.loads(exchange(47,'read',resource='draft',paths=['frames'])['content'][0]['text'])=={'frames':24}
            assert json.loads(exchange(48,'read',resource='history',limit=1)['content'][0]['text'])[0]['id']==job
            bad=exchange(49,'write',operation='render',pid=cur['pid'],rev=item['rev'],data=dict(frames=240))
            assert bad['isError'] and 'data.changes' in bad['content'][0]['text']
            assert paths.count('/api/agent-read')==2 and not set(paths)&{'/api/live','/api/history','/api/tasks'}
            for i in waits:send(dict(method='notifications/cancelled',params={'requestId':i}))
            replies=[json.loads(proc.stdout.readline()) for _ in waits]
            assert {r['id'] for r in replies}==set(waits) and all(r['result']['isError'] for r in replies)
            subscribers(0)
            assert len(desk.queue)==1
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
        check_scope(desk,pool,call,subscribers,job)
    print('PASS HTTP/stdio waits, cancellation, disconnect, timeout, concurrent listeners, group, retry and draft safety')


def check_scope(desk,pool,call,subscribers,cleared):
    def write(op,**data):
        status=call(50,'status')
        return call(51,'write',operation=op,confirm=True,pid=status['pid'],rev=status['rev'],data=data)
    write('clear-history',ids=[cleared],recycleIds=[])
    origin=call(52,'status')
    with patch.object(s,'build',side_effect=lambda *args:['demo','--out','placeholder']):
        jobs=[write('render',changes={'prompt':f'take {i}'})['id'] for i in range(3)]
        with s.lock:
            desk.project['segments']=dict(id='group-a',status='rendering',index=1)
        original=call(53,'status')
        pending=pool.submit(call,54,'wait',id=jobs[0],seconds=2)
        group=pool.submit(call,55,'wait',group='group-a',seconds=2)
        subscribers(2)
        other=write('project',act='new',name='Other')
        assert other['pid']!=origin['pid']
        with patch.object(s,'job_record',wraps=s.job_record) as records:
            for key in ('history','tasks'):
                assert call(56,'read',resource=key,full=True)==[]
            assert records.call_count==0
        write('render',changes={'prompt':'other project'})
        for waiting in (pending,group):
            result=waiting.result(4)
            assert result['timeout'] and result['pid']==original['pid']
            assert result['name']==original['name'] and result['rev']==original['rev']
            assert result['segments']==original['segments'] and result['queue']==jobs
        assert call(57,'wait',pid=other['pid'],id=jobs[0],seconds=1,fail=True)
        with s.lock:
            desk.db['projects'][original['pid']]['segments'].update(status='done')
        assert call(58,'wait',pid=result['pid'],group=result['group'])['status']=='done'
        write('project',act='switch',target=original['pid'])
    for key in ('history','tasks'):
        with patch.object(s,'job_record',wraps=s.job_record) as records:
            rows=call(59,'read',resource=key,limit=1,offset=1)
            assert [j['id'] for j in rows]==[jobs[1]] and records.call_count==1
            fields=call(60,'read',resource=key,paths=['0.id','0.params.prompt'])
            assert fields=={'0.id':jobs[2],'0.params.prompt':'take 2'} and records.call_count==2
        assert [j['id'] for j in call(61,'read',resource=key,full=True)]==jobs[::-1]
        assert call(62,'read',resource=key,path='3.id',fail=True)
    print('PASS scoped waits, paged reads, cleared history, proposed edits and saturated stdio waits')


if __name__=='__main__':test()
