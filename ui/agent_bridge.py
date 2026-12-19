"""Short-lived, single-recipient commands for an open local Workspace tab."""
import json, secrets, select, threading, time, traceback

lock=threading.Lock()
clients={}
pending={}


def tab_key(request):
    key=request['tab']
    if not isinstance(key,str) or not 12<=len(key)<=48:raise ValueError('Invalid tab')
    return key

def presence(request):
    limit=request.get('recent',100)
    if type(limit)!=int or limit<0:raise ValueError('Invalid event count')
    return dict(seen=time.monotonic(),visible=bool(request.get('visible')),
                focus=bool(request.get('focus')),recent=limit)

def notify(desk):
    # Never hold the bridge lock during disk, socket or Workspace operations.
    with lock:
        for client in clients.values():
            if client.get('desk') is desk:client['wake'].set()

def take_command(key):
    for token,entry in pending.items():
        if entry['tab']==key and not entry['sent']:
            entry['sent']=True
            return dict(id=token,steps=entry['steps'],pid=entry['pid'],rev=entry['rev'],agent=entry['agent'])

def changes(old,new,path=()):
    """Operations are [path] (delete), [path,value] (set), or [path,start,count,items]."""
    if type(old) is type(new) and old==new:return
    if isinstance(old,dict) and isinstance(new,dict):
        for k in old.keys()-new.keys():yield [path+(k,)]
        for k,v in new.items():
            if k not in old:yield [path+(k,),v]
            else:yield from changes(old[k],v,path+(k,))
    elif isinstance(old,list) and isinstance(new,list):
        # The bounded activity feed usually prepends one event and loses its oldest.
        if path==('events',) and old and new:
            for n,event in enumerate(new):
                if event==old[0]:
                    keep=min(len(old),len(new)-n)
                    if new[n:]==old[:keep]:
                        if keep<len(old):yield [path,keep,len(old)-keep,[]]
                        if n:yield [path,0,0,new[:n]]
                        return
                    break
        left=right=0
        common=min(len(old),len(new))
        while left<common and old[left]==new[left]:left+=1
        while right<common-left and old[-right-1]==new[-right-1]:right+=1
        if len(old)==len(new) and common-left-right==1:
            yield from changes(old[left],new[left],path+(left,))
        else:yield [path,left,len(old)-left-right,new[left:len(new)-right]]
    else:yield [path,new]

def stream(handler,desk,request):
    """Authenticated fetch stream. A reconnect always starts from a fresh snapshot."""
    key=tab_key(request)
    wake=threading.Event()
    client=dict(**presence(request),desk=desk,wake=wake)
    handler.close_connection=True
    handler.send_response(200)
    handler.send_header('Content-Type','application/x-ndjson; charset=utf-8')
    handler.send_header('Cache-Control','no-store, no-transform')
    handler.send_header('X-Content-Type-Options','nosniff')
    handler.send_header('Connection','close')
    handler.end_headers()
    handler.connection.settimeout(10)
    def send(msg):
        handler.wfile.write(json.dumps(msg,ensure_ascii=False,separators=(',',':')).encode()+b'\n')
        handler.wfile.flush()
    with lock:
        previous=clients.get(key)
        if previous and 'wake' in previous:previous['wake'].set()
        clients[key]=client
    base=None
    try:
        while True:
            wake.clear()
            if select.select([handler.connection],[],[],0)[0]:break
            with lock:
                if clients.get(key) is not client:break
                recent=client['recent']
                cmd=take_command(key)
            state=desk.snapshot(recent)
            clock=state.pop('clock')
            now=time.monotonic()
            if base is None:
                send(dict(snapshot=state,clock=clock))
                last=now
            else:
                delta=list(changes(base,state))
                # Clock-only messages also detect dead connections and keep timers moving.
                if delta or now-last>=(.9 if state['running'] else 6):
                    send(dict(delta=delta,clock=clock))
                    last=now
            base=state
            if cmd:send(dict(command=cmd))
            # The native engine writes progress to a file. Disk changes also
            # have no save notification. Never poll the browser for either.
            wake.wait(.4 if state['running'] else 2)
    except (OSError,ConnectionError):pass
    except Exception:traceback.print_exc()
    finally:
        with lock:
            if clients.get(key) is client:
                clients.pop(key)
                for entry in pending.values():
                    if entry['tab']==key and not entry['event'].is_set():
                        entry['error']='Tab disconnected. Inspect the tab before retrying.'
                        entry['event'].set()

def route(request,who,pid,rev):
    now=time.monotonic()
    op=request['op']
    with lock:
        for key in list(clients):
            if 'wake' not in clients[key] and now-clients[key]['seen']>12:del clients[key]
        if op in ('poll','ack','presence'):
            key=tab_key(request)
            if op=='presence':
                client=clients.get(key)
                if client and 'wake' in client:
                    client.update(presence(request))
                    client['wake'].set()
                return {}
            if op=='poll' and 'wake' not in clients.get(key,{}):clients[key]=presence(request)
            if op=='ack':
                entry=pending.get(request['id'])
                if entry and entry['tab']==key and entry['sent']:
                    entry['reply']=request['result']
                    entry['event'].set()
                return {}
            return take_command(key) or {}
        if op=='tabs':return [dict(tab=k,visible=v['visible'],focus=v['focus']) for k,v in clients.items()]
        if op!='dispatch' or not clients:raise ValueError('Open or refresh Tela Workspace in a browser')
        key=request.get('tab') or max(clients,key=lambda k:(clients[k]['focus'],clients[k]['visible'],clients[k]['seen']))
        if key not in clients:raise ValueError('Tab disconnected')
        if any(x['tab']==key for x in pending.values()):raise ValueError('Tab busy')
        steps=request['steps']
        if not isinstance(steps,list) or not steps:raise ValueError('Expected at least one operation')
        if request.get('pid')!=pid or request.get('rev')!=rev:raise ValueError('Project changed')
        token=secrets.token_hex(12)
        entry=pending[token]=dict(tab=key,event=threading.Event(),sent=False,steps=steps,agent=who,pid=pid,rev=rev)
        if 'wake' in clients[key]:clients[key]['wake'].set()
    try:
        if not entry['event'].wait(45):raise ValueError('No response. Inspect the tab before retrying.')
        if 'error' in entry:raise ValueError(entry['error'])
        return entry['reply']
    finally:
        with lock:pending.pop(token,None)
