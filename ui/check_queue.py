"""Exercise queue ordering in a disposable workspace without loading a model."""
import tempfile, threading
from pathlib import Path
from unittest.mock import patch

import production as pro
import server as s
from workspace import Desk


def test():
    with tempfile.TemporaryDirectory() as root, patch.object(Desk,'monitor',lambda self:None), \
            patch.object(s,'scan',return_value={}), patch.object(s,'build',lambda *args:['demo','--out','placeholder']):
        s.DATA=Path(root)
        s.IN,s.JOBS,s.OUT=(s.DATA/k for k in ('inputs','jobs','outputs'))
        for path in (s.IN,s.JOBS,s.OUT):path.mkdir()
        s.VERSION='0.6.1';s.GPU='Test'
        desk=s.desk=Desk(s)
        desk.db['paused']=True
        with patch.object(pro,'inventory',return_value={'extra':{},'latent':{}}):
            assert pro.settings(s)['queueNext']
        a,b,c=(desk.submit({'pid':'local'},'test',prepared=dict(desk.project['draft'],prompt=label))['id']
               for label in ('first','second','third'))
        slot=threading.Event()
        desk.queue.insert(1,dict(id='merge',who='test',pid='other',label='merge',mergeSlot=slot))
        def order(key,**options):
            state=pro.ops(desk,dict(act='order',pid='local',id=key,**options),'test')
            return [row['id'] for row in state['queue']]
        def reject(key,**options):
            original=[j['id'] for j in desk.queue]
            try:order(key,**options)
            except ValueError:pass
            else:raise AssertionError('Accepted invalid queue change')
            assert original==[j['id'] for j in desk.queue]

        reject('merge',position='next')
        reject(c,position='next',delta=-1)
        reject(a,delta=-1)
        assert order(c,position='next')==[c,a,'merge',b]
        seq=desk.counter
        assert order(c,position='next')==[c,a,'merge',b] and desk.counter==seq
        assert order(c,delta=1)==[a,c,'merge',b]
        assert order(c,delta=-1)==[c,a,'merge',b]
        assert not slot.is_set() and not (s.JOBS/'merge.json').exists()
        assert desk.db['paused'] and not s.active

        desk=s.desk=Desk(s)
        assert [j['id'] for j in desk.queue]==[c,a,b]
        with patch.object(s,'run',lambda *args:None):
            desk.db['paused']=False
            desk.dispatch()
            assert s.active['id']==c
            reject(c,position='next')
            assert order(b,position='next')==[b,a] and s.active['id']==c
            s.active=None
            desk.dispatch()
            assert s.active['id']==b
            s.active=None
    print('PASS queue priority, ordering, project scope, merge slots, restart and dispatch')


def recovery():
    import time
    import segments
    import runtime
    from unittest.mock import Mock
    with tempfile.TemporaryDirectory() as root, patch.object(Desk,'monitor',lambda self:None), \
            patch.object(s,'scan',return_value={'sing':dict(installed=True,kind='dit',name='Demo')}), \
            patch.object(s,'build',lambda *args:['demo','--out','placeholder']):
        s.desk=s.active=None
        s.DATA=Path(root)
        s.IN,s.JOBS,s.OUT=(s.DATA/k for k in ('inputs','jobs','outputs'))
        for path in (s.IN,s.JOBS,s.OUT):path.mkdir()
        s.VERSION='0.6.1';s.GPU='Test'
        desk=s.desk=Desk(s)
        desk.db['paused']=True
        desk.project['draft'].update(dit='sing',mode='text',prompt='Example',sound=False)
        def staged():
            # Interrupt after submit, before the group worker can attach its take.
            with patch.object(segments,'threading'),patch.object(desk.task_changed,'wait_for',side_effect=InterruptedError):
                segments.edit(desk,dict(act='start',pid='local',rev=desk.project['rev'],textOnly=True,
                    group=desk.project.get('segments',{}).get('id'),lengths=[48],options=dict(auto=False)),'test')
                g=desk.project['segments']
                try:segments.render(desk,'local','test',g,desk.project['draft'],0,segments.prepare(s,g,0,'test.mp4'),time.time())
                except InterruptedError:pass
                assert len(desk.queue)==1 and g['task']==desk.queue[0]['id']
                return desk.queue[0]
        j=staged()
        desk=s.desk=Desk(s)
        g=desk.project['segments']
        assert not desk.queue and g['status']=='paused' and not g['task']
        assert s.job_record(j['id'])['status']=='interrupted'
        desk.db['paused']=False
        def finish(job,args):
            Path(args[-1]).write_bytes(b'clip')
            with s.lock:
                job.update(status='done',end=time.time())
                s.active=None
                s.persist(job)
                desk.finished(job)
        with patch.object(s,'run',finish):
            segments.edit(desk,dict(pid='local',rev=desk.project['rev'],act='resume',group=g['id']),'test')
            for _ in range(200):
                if not desk.segment_owner:break
                time.sleep(.01)
            assert g['status']=='done' and len(g['parts'][0]['versions'])==1,g.get('error')
            assert len([r for r in s.history() if r['status']=='done'])==1
        desk.db['paused']=True
        j=staged()
        Path(j['argv'][-1]).write_bytes(b'clip')
        s.persist(dict(j,status='done',end=time.time()))
        desk=s.desk=Desk(s)
        g=desk.project['segments']
        assert not desk.queue and g['status']=='done' and segments.current(g['parts'][0])['id']==j['id']
        desk=s.desk=Desk(s)
        assert len(desk.project['segments']['parts'][0]['versions'])==1
        print('PASS interrupted group resumes once and recovers a just-written take')

        def change():
            pro.ops(desk,dict(pid='local',act='engine',base=dict(desk.db['engine']),options=dict(resident='render')),'test')
        def service():
            return Mock(poll=Mock(return_value=None),weights_loaded=True)
        desk.db['engine']=dict(resident='serve')
        with patch.object(runtime,'worker',service()) as old:
            change()
            old.terminate.assert_called_once()
            assert not runtime.loaded()
        def cli(job,args,log,preview):
            assert not runtime.loaded()
            Path(args[-1]).write_bytes(b'clip')
            return 0
        with patch.object(runtime,'worker',service()),patch.object(s,'run_cli',cli):
            desk.submit(dict(pid='local',rev=desk.project['rev']),'test')
            s.active=j=desk.queue.pop()
            j.update(status='running',started=True)
            s.run(j,j['argv'])
            assert j['status']=='done' and not runtime.loaded(),j.get('error')
        print('PASS unload preference releases idle and pre-existing workers before CLI render')

if __name__=='__main__':
    test()
    recovery()
