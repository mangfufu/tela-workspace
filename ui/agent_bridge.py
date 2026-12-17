"""Short-lived, single-recipient commands for an open local Workspace tab."""
import secrets, threading, time

lock=threading.Lock()
clients={}
pending={}


def route(request,who,pid,rev):
    now=time.monotonic()
    op=request['op']
    with lock:
        for key in list(clients):
            if now-clients[key]['seen']>12:del clients[key]
        if op in ('poll','ack'):
            key=request['tab']
            if not isinstance(key,str) or not 12<=len(key)<=48:raise ValueError('Invalid tab')
            clients[key]=dict(seen=now,visible=bool(request.get('visible')),focus=bool(request.get('focus')))
            if op=='ack':
                entry=pending.get(request['id'])
                if entry and entry['tab']==key and entry['sent']:
                    entry['reply']=request['result']
                    entry['event'].set()
                return {}
            for token,entry in pending.items():
                if entry['tab']==key and not entry['sent']:
                    entry['sent']=True
                    return dict(id=token,steps=entry['steps'],pid=entry['pid'],rev=entry['rev'],agent=entry['agent'])
            return {}
        if op=='tabs':return [dict(tab=k,visible=v['visible'],focus=v['focus']) for k,v in clients.items()]
        if op!='dispatch' or not clients:raise ValueError('Open or refresh Tela Workspace in a browser')
        key=request.get('tab') or max(clients,key=lambda k:(clients[k]['focus'],clients[k]['visible'],clients[k]['seen']))
        if key not in clients:raise ValueError('Tab disconnected')
        if any(x['tab']==key for x in pending.values()):raise ValueError('Tab busy')
        steps=request['steps']
        if not isinstance(steps,list) or not 1<=len(steps)<=40:raise ValueError('Expected 1–40 operations')
        if request.get('pid')!=pid or request.get('rev')!=rev:raise ValueError('Project changed')
        token=secrets.token_hex(12)
        entry=pending[token]=dict(tab=key,event=threading.Event(),sent=False,steps=steps,agent=who,pid=pid,rev=rev)
    try:
        if not entry['event'].wait(45):raise ValueError('No response. Inspect the tab before retrying.')
        return entry['reply']
    finally:
        with lock:pending.pop(token,None)
