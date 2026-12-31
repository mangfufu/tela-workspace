"""Local HTTP and stdio MCP adapter. Python 3.10+, no packages, no model subprocesses."""
import secrets
from contextvars import ContextVar
import argparse,base64,copy,json,os,re,sys,time,threading,urllib.request,urllib.error,select
from http.client import HTTPConnection
import agent_tasks
from pathlib import Path
from urllib.parse import quote
from concurrent.futures import ThreadPoolExecutor

from host import LOCAL_URL as BASE
AGENT='MCP'
endpoint=ContextVar('endpoint',default=None)
local_request=ContextVar('local_request',default=None)
GET='live state latents history tasks current guide updates doctor preview'.split()
POST='decode-check decode project-open project-info segments studio browse-output output-folder upscale-check upscale render check clear-history library bins edit project pause manual note cancel folder'.split()
SCHEMA={'type':'object','description':'Operation arguments. For edit, check or render, put draft fields in changes, e.g. {"changes":{"prompt":"...","frames":240}}. Only render accepts requestId.'}
STR={'type':'string'}
INT={'type':'integer'}
BOOL={'type':'boolean'}
WRITE=dict(pid=STR,rev=INT)
tools=[]


def tool(name,description,properties,required=()):
    tools.append(dict(name='tela_'+name,description=description,inputSchema=dict(
        type='object',properties=properties,required=list(required),additionalProperties=False)))


def enum(values):
    return dict(type='string',enum=values)


tool('status','Compact current project, revision, active render, queue, residency and segment progress. Call before writes.',{})
tool('read','Inspect workspace resources. Select one dot path or several paths (e.g. draft with paths ["refs","steps"]). History and tasks list uncleared jobs in the current project, newest first. Guide: index or path en.start / zh.start. Lists are paged. Logs default to the final 1200 characters.',
     dict(resource=enum(GET+['draft','assets','engine','segments','log','projects']),path=STR,paths=dict(type='array',minItems=1,items=STR),id=STR,limit=INT,offset=INT,full=BOOL),['resource'])
tool('write','Use current pid and rev. Put draft fields in data.changes. edit saves them, check previews them without saving, render applies them after validation and queues a job. Omit changes to use the current draft. Use data.requestId for safe render retries. Use dataJson only if the client cannot send objects. Destructive actions require confirmation. See tela_help.',
     dict(**WRITE,operation=enum(POST),data=SCHEMA,dataJson=STR,confirm=BOOL,full=BOOL),['pid','rev','operation'])
tool('import','Import a local media file into the project. Use edit to add the returned file id to draft.refs.',
     dict(**WRITE,path=STR,folder=STR,temporary=BOOL),['pid','rev','path'])
tool('wait','Wait for job id or segment group by event. No polling script needed. Choose seconds below your client timeout (up to 3600). On timeout use the same id/group and returned pid to continue. For new writes get the current project from tela_status. Cancelling this wait never cancels rendering.',
     dict(id=STR,group=STR,seconds=INT,pid=STR))
tool('tabs','List connected Workspace browser tabs. Reload the webpage once after a server update.',{})
tool('ui','Operate the live webpage including settings, font size, dialogs and monitor. List first, then target any visible element by returned handle or CSS selector. See tela_help for examples. Steps execute in order. Browser-native dialogs may need user interaction.',
     dict(**WRITE,tab=STR,steps=dict(type='array',minItems=1,items=dict(type='object',
          properties=dict(op=enum('list read click set focus blur key scroll wheel drag drop double context hover point media wait'.split()),
          target=STR,selector=STR,search=STR,value={},to=STR,offset=INT,limit=INT,ms=INT,delay=INT,
          dx=INT,dy=INT,x={'type':'number'},y={'type':'number'},key=STR,code=STR,ctrl=BOOL,alt=BOOL,shift=BOOL,
          muted=BOOL,loop=BOOL,play=BOOL,currentTime={'type':'number'},volume={'type':'number'},playbackRate={'type':'number'},blur=BOOL),
          required=['op'],additionalProperties=False))),['pid','rev','steps'])
tool('help','Show the exact operation map and UI examples.',{})
HELP="""Use tela_status, tela_read draft/assets, tela_write edit {changes:{...}}, check {}, render {seedStep:0}, tela_wait {id:...}. No scripts or files needed. Never replace a changed draft. Full responses are opt-in.
Read several fields with resource=draft, paths=["prompt","refs","frames"]. History and tasks exclude cleared jobs and other projects. check {changes:{...}} validates proposed changes without saving. Authorized shortcut: render {changes:{...},requestId:"unique-id"}. This checks, edits, then queues. For a retry reuse the same requestId and payload. Clients unable to pass data objects can pass dataJson instead.
read live (path project, engine, events, projectDir, gpu, deletedProjects), state (files, studio.groups, plans, upscalers, sizes, folders), draft, projects, assets, history, tasks, current, log (id), segments, engine, guide, updates, doctor, preview.
write operation data:
project {act:new|switch|rename|delete|restore|purge,name,target}; project-info {target}; purge requires confirm:true plus original token,deletedAt,recycleFolder in data. project-open {path} absolute project directory, omit for native folder picker.
library {act:remove|restore,file}; bins {folder,file?,displayName?}; edit {changes:{refs:[{type,file}],view,prompt,pro,...}}.
decode-check/decode {inputs:[{file},{file,overlap:"auto"|22}], format:"mp4"|"png"|"safetensors"}. Read latents for file IDs. Use source in extend mode for continuation.
segments {act:probe|start|pause|resume|cancel|retry|select|repair|restore|merge|open,group?,source?,textOnly?,imageOnly?,clipImages?,images?,lengths?,cutBefore?,options?,prompts?,index?,version?,prompt?,gap?,cuts?,bridges?,mergeAudio?,id?}. Read guide en.segments or zh.segments for timing and carry, en.merge or zh.merge for repair and flowColor.
studio {act:undo|redo|inspect|packages|export|import|engine|order|batch|retry|duplicate|archive|folder|move|hide|release}. For engine send {act:engine,base:currentEngine,options:updatedEngine}. For batch send variants; retry uses id. Use read state path studio.groups to enumerate controls.
upscale-check/upscale {source} after editing upscaleSource and upscaleModel; pause {value:boolean}; cancel {id}; clear-history {ids,recycleIds}; note {text}; folder {id}; output-folder {base,path}; browse-output {}; manual {}.
ui steps: list optional target (container), selector, search, offset, limit. read target returns options, text, bounds. click/double/context/hover/focus/blur; set target,value (select option value, checkbox boolean, input or slider), optional blur:false. key key/code/ctrl/alt/shift; drag dx/dy pixels; drop to selector; scroll or wheel dx/dy; point x,y fractions. media target play/volume/muted/loop/currentTime/playbackRate. wait ms; action delay in ms. list defaults to current dialog. Read back effects, not just clicks. Browser file choosers, clipboard, autoplay or fullscreen may require a user gesture. Use import for uploads.
Font example: [{"op":"click","target":"#settings"},{"op":"click","target":"[data-page='界面']"},{"op":"set","target":"#fontSize","value":14},{"op":"click","target":"#opApply"},{"op":"read","target":"body"}]. Close via #close. UI writes share the active tab and local browser preferences."""


class Client:
    def __init__(self):
        self.base,self.agent=endpoint.get() or (BASE,AGENT)
        self.http=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with self.http.open(self.base,timeout=5) as response:
            self.token=re.search(rb'name="tela-local-ui" content="([a-f0-9]+)"',response.read())[1].decode()

    def api(self,name,data=None,path=None):
        headers={'X-Local-UI':self.token,'X-Tela-Client':quote(self.agent),'Content-Type':'application/json'}
        if path:
            if path.suffix.lower() not in ('.jpg','.png','.webp','.jpeg','.mp4','.mov','.webm','.mkv','.avi','.m4v','.mp3','.wav','.m4a','.flac','.safetensors'):
                raise ValueError('Unsupported media')
            headers.update({'X-Project':data['pid'],'X-Name':quote(path.name),'X-Folder':quote(data.get('folder','')),
                            'Content-Length':str(path.stat().st_size),'X-Reference-Only':'1' if data.get('temporary') else '0'})
            route='/upload/'+path.suffix[1:].lower()
            payload=path.open('rb')
        else:
            route='/api/'+name
            payload=None if data is None else json.dumps(data,ensure_ascii=False).encode()
        try:
            req=urllib.request.Request(self.base+route,data=payload,headers=headers)
            with self.http.open(req,timeout=120) as response:
                if name=='preview':return response.read()
                return json.load(response)
        except urllib.error.HTTPError as exc:
            try:message=json.load(exc)['error']
            except Exception:message='Workspace HTTP '+str(exc.code)
            raise ValueError(message) from exc
        finally:
            if path:payload.close()

    def wait(self,args,stop):
        # A single authenticated local request for stdio/CLI. Closing the
        # connection releases the server subscription on cancellation.
        conn=HTTPConnection(urllib.parse.urlsplit(self.base).netloc,timeout=10)
        try:
            conn.request('POST','/api/agent-wait',json.dumps(args).encode(),
                         {'X-Local-UI':self.token,'X-Tela-Client':quote(self.agent),'Content-Type':'application/json'})
            with agent_tasks.signal(stop) as wake:
                if not stop.is_set():
                    ready=select.select([wake.reader,conn.sock],[],[],args['seconds']+10)[0]
                    if not ready:raise TimeoutError('Workspace did not respond; render unchanged')
                if stop.is_set():raise ValueError('Wait cancelled; render unchanged')
            response=conn.getresponse()
            result=json.load(response)
            if response.status!=200:raise ValueError(result.get('error','Wait failed'))
            return result
        finally:conn.close()


def summary(s):
    g=s['project'].get('segments') or {}
    return dict(pid=s['pid'],rev=s['project']['rev'],name=s['project']['name'],resident=s['resident'],
        running={k:v for k,v in (s['running'] or {}).items() if k in ('stage','id','label','pid')},
        queue=[q['id'] for q in s['queue']],paused=s['paused'],
        segments=agent_tasks.group_summary(g))


PROJECT_READS=('draft','assets','engine','segments','projects','history','tasks')


def select_data(data,path,a,load_job=None):
    # Page job IDs before opening files. For a dot path resolve just its row.
    if load_job and path:
        index,_,path=path.partition('.')
        data=load_job(data[int(index)])
        if not data:raise ValueError('Job unavailable')
        load_job=None
    if path:
        for k in path.split('.'):data=data[int(k)] if isinstance(data,list) else data[k]
    if not a.get('full') and isinstance(data,list):
        start=max(0,a.get('offset',0))
        data=data[start:start+max(1,min(100,a.get('limit',12)))]
    if load_job:
        data=[j for key in data if (j:=load_job(key))]
        if not a.get('full'):
            data=[{k:v for k,v in j.items() if k in ('id','pid','label','status','outputName','outputDir','end','start','assembly','segment','workSeconds','error')} for j in data]
    return data


def select_fields(data,a,load_job=None):
    if 'path' in a and not isinstance(a['path'],str):raise ValueError('Expected a dot path')
    if any(type(a[k]) is not int for k in ('limit','offset') if k in a):
        raise ValueError('Expected integer limit and offset')
    if 'full' in a and type(a['full']) is not bool:raise ValueError('Expected boolean full')
    try:
        if 'paths' not in a:return select_data(data,a.get('path'),a,load_job)
        paths=a['paths']
        if a.get('path') or not isinstance(paths,list) or not paths or not all(isinstance(x,str) and x for x in paths):
            raise ValueError('Use one path or an array of paths')
        return {path:select_data(data,path,a,load_job) for path in paths}
    except IndexError as exc:raise ValueError('List index out of range') from exc


def read_project(desk,a):
    """Select under one project lock, before copying or crossing the stdio bridge."""
    with desk.s.lock:
        key=a['resource']
        pid=desk.db['current']
        if key in ('history','tasks'):
            index=desk.documents.jobs.get(pid,{})
            hidden=set(desk.db.get('clearedHistory',{}).get(pid,()))
            visible=(k for k in reversed(index) if k not in hidden)
            keys=sorted(visible,key=lambda k:index[k].get('start') or 0,reverse=True)
            jobs={}
            def load(k):
                if k not in jobs:jobs[k]=desk.job(pid,k)
                return jobs[k]
            return select_fields(keys,a,load)
        if key=='assets':
            desk.sync_project_folder(pid)
            data=desk.project['media']
        elif key=='projects':data=desk.project_names()
        elif key=='engine':data=desk.db.get('engine',{})
        elif key in ('draft','segments'):data=desk.project.get(key)
        else:raise ValueError('Invalid project resource')
        return copy.deepcopy(select_fields(data,a))


def call(name,a,stop):
    if name=='tela_help':return HELP
    local=local_request.get()
    if name=='tela_wait':
        agent=(endpoint.get() or (BASE,AGENT))[1]
        seconds=min(3600,max(1,int(a.get('seconds',1800 if 'codex' in agent.lower() else 45))))
        args=dict(a,seconds=seconds)
        if local:return agent_tasks.wait(local[0],args,local[1],stop)
        return Client().wait(args,stop)
    if name=='tela_status':return local[0].agent_status() if local else Client().api('agent-status')
    if name=='tela_read' and a['resource'] in PROJECT_READS:
        return read_project(local[0],a) if local else Client().api('agent-read',a)
    c=Client()
    if name=='tela_tabs':return c.api('ui',dict(op='tabs'))
    if name=='tela_read':
        key=a['resource']
        if key=='guide':
            section=a.get('path','')
            if not section:return {'path':'zh.start or en.start','topics':'start assets edit lora render wait segments merge latents ui projects'}
            lang,_,topic=section.partition('.')
            if lang not in ('zh','en') or not topic:raise ValueError('Expected zh.topic or en.topic')
            return json.loads(Path(__file__).with_name('mcp-guide.json').read_text('utf8'))[lang][topic]
        if key=='log':
            if not re.fullmatch('H3_[0-9a-f_]+',a['id']):raise ValueError('Invalid job')
            data=c.api('log/'+a['id'])['log']
            if not a.get('full'):return data[-max(1,min(a.get('limit',1200),16000)):]
        elif key in GET:data=c.api(key)
        else:raise ValueError('Invalid resource')
        return select_fields(data,a)
    if name=='tela_write' and 'dataJson' in a:
        if 'data' in a:raise ValueError('Use data or dataJson, not both')
        a=dict(a,data=json.loads(a['dataJson']))
    if name=='tela_write':
        extras=a.keys()-{'pid','rev','operation','data','dataJson','confirm','full'}
        if extras:raise ValueError('Unexpected arguments: '+', '.join(sorted(extras))+'. Use data.changes for draft fields.')
        if not isinstance(a.get('pid'),str) or type(a.get('rev')) is not int:
            raise ValueError('Use pid (string) and rev (integer) from tela_status')
        if not isinstance(a.get('data',{}),dict):raise ValueError('Expected a JSON object')
        if a['operation'] in ('edit','check','render'):
            agent_tasks.validate_submission(a['operation'],a.get('data',{}))
    s=local[0].agent_status() if local else c.api('agent-status')
    retry=name=='tela_write' and a.get('operation')=='render' and a.get('data',{}).get('requestId')
    if not retry and (a['pid'],a['rev'])!=(s['pid'],s['rev']):raise ValueError('Stale project or revision. Call tela_status.')
    if name=='tela_import':return c.api('',a,Path(a['path']).resolve(strict=True))
    if name=='tela_ui':return c.api('ui',dict(op='dispatch',steps=a['steps'],tab=a.get('tab'),pid=a['pid'],rev=a['rev']))
    if name!='tela_write' or a['operation'] not in POST:raise ValueError('Unknown operation')
    op=a['operation']
    p=dict(a.get('data',{}),pid=a['pid'],rev=a['rev'])
    if (op=='clear-history' or p.get('act') in ('delete','purge','import')) and a.get('confirm') is not True:
        raise ValueError('Confirm the requested destructive action explicitly')
    if op=='segments':p.setdefault('group',s['segments'].get('id'))
    if op=='render' and ('requestId' in p or 'changes' in p):op='agent-render'
    result=c.api('agent-check' if op=='check' and 'changes' in p else op,p)
    if isinstance(result,dict):result.pop('requestHash',None)
    if a.get('full') or not isinstance(result,dict):return result
    if 'project' in result and 'running' in result:return summary(result)
    return {k:v for k,v in result.items() if k not in ('argv','params','cmd','enginePrompt') or op in ('check','upscale-check','decode-check')}


output_lock=threading.Lock()
stops={}


def reply(data):
    with output_lock:
        sys.stdout.buffer.write(json.dumps(dict(jsonrpc='2.0',**data),ensure_ascii=False,allow_nan=False).encode()+b'\n')
        sys.stdout.buffer.flush()


def rpc_result(req,stop):
    ident=req['id']
    try:
        method=req['method']
        params=req.get('params',{})
        if method=='initialize':
            ver=params['protocolVersion']
            result=dict(protocolVersion=ver if ver in versions else versions[-1],
                        capabilities={'tools':{}},serverInfo=dict(name='tela-workspace',version='1.0.0'))
        elif method=='ping':result={}
        elif method=='tools/list':result={'tools':tools}
        elif method=='tools/call':
            data=call(params['name'],params.get('arguments',{}),stop)
            if isinstance(data,bytes) and data:
                content=dict(type='image',mimeType='image/jpeg',data=base64.b64encode(data).decode())
            else:
                content=dict(type='text',text='No preview' if isinstance(data,bytes) else data if isinstance(data,str) else json.dumps(data,ensure_ascii=False))
            # Transport and tool failures raise. A successful read or wait may
            # legitimately return an error field belonging to a failed job.
            failed=params['name']=='tela_ui' and isinstance(data,dict) and bool(data.get('error'))
            result=dict(content=[content],isError=failed)
        else:
            return dict(id=ident,error=dict(code=-32601,message='Unknown method'))
        return dict(id=ident,result=result)
    except Exception as exc:
        if req.get('method')!='tools/call':
            return dict(id=ident,error=dict(code=-32602,message='Invalid parameters'))
        return dict(id=ident,result=dict(isError=True,content=[dict(type='text',text=str(exc)[:600])]))


def handle(req,stop):
    # A client can reuse an ID as soon as it reads the response.
    try:result=rpc_result(req,stop)
    finally:
        if stops.get(req['id']) is stop:stops.pop(req['id'],None)
    reply(result)



sessions={}
session_lock=threading.Lock()
versions=('2024-11-05','2025-03-26','2025-06-18','2025-11-25')


def client_name(name):
    agent=re.sub(r'[^\w .@+()-]',' ',str(name or ''))[:40].strip()
    return 'MCP' if agent in ('','手动','系统','Tela','manual') else agent


def http_request(h,url,desk=None):
    # The outer handler already validates loopback Host and Origin.
    sid=h.headers.get('Mcp-Session-Id')
    def error(status,message,code=-32600):
        return h.send(dict(jsonrpc='2.0',id=None,error=dict(code=code,message=message)),status=status)
    if h.command=='GET':
        return h.send(b'',status=405,headers={'Allow':'POST, DELETE'})
    if h.command=='DELETE':
        with session_lock:
            session=sessions.pop(sid,None)
            if session:
                for ev in session['active'].values():ev.set()
        return h.send(b'',status=204 if session else 404)
    if h.headers.get_content_type()!='application/json':return error(415,'Expected application/json')
    if h.headers.get('MCP-Protocol-Version',versions[-1]) not in versions:return error(400,'Unsupported protocol version')
    try:size=int(h.headers.get('Content-Length','0'))
    except ValueError:return error(400,'Invalid size')
    if not 0<size<=4194304:return error(413,'Invalid size')
    try:req=json.loads(h.rfile.read(size).decode('utf8'))
    except ValueError:return error(400,'Invalid JSON',-32700)
    if not isinstance(req,dict) or req.get('jsonrpc')!='2.0':return error(400,'Invalid request')
    method=req.get('method')
    params=req.get('params',{})
    ident=req.get('id')
    if not isinstance(method,str) or not isinstance(params,dict) or ('id' in req and type(ident) not in (str,int)):
        return error(400,'Invalid request')
    now=time.monotonic()
    if method=='initialize':
        info=params.get('clientInfo',{})
        if ident is None or not isinstance(info,dict) or not isinstance(params.get('protocolVersion'),str):
            return error(400,'Invalid initialization')
        agent=client_name(info.get('name'))
        sid=secrets.token_hex(24)
        with session_lock:
            for key,x in list(sessions.items()):
                if not x['active'] and now-x['seen']>86400:del sessions[key]
            if len(sessions)>=256:return error(503,'Too many sessions')
            sessions[sid]=dict(agent=agent,seen=now,active={})
        return h.send(dict(jsonrpc='2.0',**rpc_result(req,threading.Event())),headers={'Mcp-Session-Id':sid})
    if not sid:return error(400,'Initialize first')
    with session_lock:
        session=sessions.get(sid)
        if not session:return error(404,'Unknown session')
        session['seen']=now
        active=session['active']
        if ident is None:
            rid=params.get('requestId')
            if method=='notifications/cancelled' and type(rid) in (str,int) and rid in active:
                active[rid].set()
            return h.send(b'',status=202)
        if ident in active:return error(400,'Duplicate request ID')
        stop=active[ident]=agent_tasks.RequestStop()
    token=endpoint.set((url,session['agent']))
    local=local_request.set((desk,h.connection) if desk else None)
    try:
        result=rpc_result(req,stop)
    finally:
        local_request.reset(local)
        endpoint.reset(token)
        with session_lock:active.pop(ident,None)
    return h.send(dict(jsonrpc='2.0',**result))


def main():
    global AGENT
    ap=argparse.ArgumentParser()
    ap.add_argument('--agent',default=os.getenv('TELA_AGENT'))
    configured=ap.parse_args().agent
    AGENT=client_name(configured)
    # Long waits must never occupy the workers needed to query or cancel jobs.
    with ThreadPoolExecutor(max_workers=6) as pool,ThreadPoolExecutor(max_workers=8) as waits:
        for line in sys.stdin.buffer:
            try:req=json.loads(line)
            except ValueError:
                reply(dict(id=None,error=dict(code=-32700,message='Invalid JSON')))
                continue
            if not isinstance(req,dict):continue
            if req.get('method')=='initialize' and not configured and isinstance(req.get('params'),dict):
                info=req['params'].get('clientInfo')
                if isinstance(info,dict):AGENT=client_name(info.get('name'))
            if req.get('method')=='notifications/cancelled':
                stop=stops.get(req.get('params',{}).get('requestId'))
                if stop:stop.set()
            if 'id' not in req:continue
            if type(req['id']) not in (str,int) or req['id'] in stops:
                reply(dict(id=None,error=dict(code=-32600,message='Invalid or duplicate request ID')))
                continue
            stop=stops[req['id']]=agent_tasks.RequestStop()
            params=req.get('params')
            waiting=req.get('method')=='tools/call' and isinstance(params,dict) and params.get('name')=='tela_wait'
            (waits if waiting else pool).submit(handle,req,stop)
        for stop in list(stops.values()):stop.set()


if __name__=='__main__':main()
