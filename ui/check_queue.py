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


if __name__=='__main__':test()
