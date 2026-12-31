"""Event-driven task waits shared by MCP, stdio and the local CLI."""
import select, socket, threading, time
from contextlib import contextmanager


class RequestStop(threading.Event):
    """Wake an in-flight select on MCP cancellation, including session close."""
    wake=None

    def set(self):
        super().set()
        wake=self.wake
        if wake:wake.set()


class Signal:
    def __init__(self):
        self.reader,self.writer=socket.socketpair()
        self.writer.setblocking(False)

    def set(self):
        try:self.writer.send(b'1')
        except OSError:pass  # Already signalled (full) or just disconnected.


@contextmanager
def signal(stop):
    wake=Signal()
    try:
        if stop is not None:stop.wake=wake
        yield wake
    finally:
        if stop is not None:stop.wake=None
        wake.writer.close()
        wake.reader.close()


def group_summary(group):
    return {k:group[k] for k in ('id','index','status','result','task','error') if group.get(k) is not None}


def validate_submission(operation,data):
    """Reject misplaced draft fields before they can silently render an old draft."""
    allowed={'edit':{'changes','base','promptMode','compact'},
             'check':{'changes','seedStep'},
             'render':{'changes','seedStep','requestId'}}[operation]
    unknown=data.keys()-allowed
    if 'requestId' in unknown:raise ValueError('Use data.requestId only with render')
    if unknown:
        raise ValueError(f"Unexpected {operation} fields: {', '.join(sorted(unknown))}. "
                         "Put draft fields in data.changes, e.g. data={\"changes\":{\"frames\":240}}")
    if (operation=='edit' or 'changes' in data) and not isinstance(data.get('changes'),dict):
        raise ValueError('Expected an object in data.changes')


def wait(desk,p,peer,stop=None):
    """Subscribe and test under the queue lock, then sleep without holding it.

    The peer socket makes a disconnected HTTP request release its subscription
    even when a paused queue has no further transitions.
    """
    deadline=time.monotonic()+min(3600,max(1,int(p.get('seconds',45))))
    job,group,pid=p.get('id'),p.get('group'),p.get('pid')
    if job and group:raise ValueError('Specify either id or group')
    if any(v is not None and not isinstance(v,str) for v in (job,group,pid)):raise ValueError('Invalid target')
    s=desk.s
    merge=None
    with signal(stop) as wake:
        try:
            while True:
                with s.lock:
                    if stop and stop.is_set():raise ValueError('Wait cancelled; render unchanged')
                    if not (job or group):
                        job=(s.active or desk.decoding_chain or {}).get('id')
                        if not job:raise ValueError('Specify id or group')
                    if group:
                        pid=pid or desk.db['current']
                        project=desk.db['projects'].get(pid) or {}
                        g=project.get('segments') or {}
                        if g.get('id')!=group or project.get('deletedAt'):
                            raise ValueError('Group is not active in this project')
                        if g.get('status') not in ('rendering','preparing','merging'):
                            return dict(group_summary(g),pid=pid)
                    elif not (item:=desk.job_in_progress(job)):
                        j=s.job_record(job)
                        if not j and merge:
                            if merge.get('stop'):return dict(id=job,pid=pid,status='cancelled')
                            if merge.get('status')!='merging':
                                return dict(id=job,pid=pid,status='error',error=merge.get('error') or 'Merge failed')
                        else:
                            owner=desk.db['projects'].get(j.get('pid','local')) if j else None
                            if not owner or owner.get('deletedAt') or (pid and j.get('pid','local')!=pid):
                                raise ValueError('Unknown job in this project')
                            result={k:j[k] for k in ('id','status','outputDir','outputName','error') if k in j}
                            return dict(result,pid=j.get('pid','local'))
                    else:
                        if pid and item.get('pid','local')!=pid:raise ValueError('Unknown job in this project')
                        pid=item.get('pid','local')
                        if item.get('mergeSlot'):merge=desk.db['projects'][item['pid']]['segments']
                    remaining=deadline-time.monotonic()
                    if remaining<=0:
                        result=dict(timeout=True,**desk.agent_status(pid))
                        if group:result.update(group=group,segments=group_summary(g))
                        else:result['id']=job
                        return result
                    desk.task_waiters.add(wake)
                ready=select.select([wake.reader,peer],[],[],remaining)[0]
                if peer in ready:raise ConnectionAbortedError('Client disconnected')
                if wake.reader in ready:wake.reader.recv(65536)
        finally:
            with s.lock:desk.task_waiters.discard(wake)
