"""Local HTTP and stdio MCP adapter. Python 3.10+, no packages, no model subprocesses."""
import secrets
from contextvars import ContextVar
import argparse,base64,json,os,re,sys,time,threading,urllib.request,urllib.error
from pathlib import Path
from urllib.parse import quote
from concurrent.futures import ThreadPoolExecutor

from host import LOCAL_URL as BASE
AGENT='MCP'
endpoint=ContextVar('endpoint',default=None)
stdio_session=secrets.token_hex(24)
GET='live state history tasks current guide updates doctor preview'.split()
POST='project-open project-info segments studio browse-output output-folder upscale-check upscale render check clear-history library bins edit project pause manual note cancel folder'.split()
SCHEMA={'type':'object'}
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
tool('read','Inspect live project/draft, assets, engine, catalog, tasks, preview image or logs. Dot path selects a field (e.g. draft.refs). guide: index or path en.start / zh.start. Lists are paged. Logs default to the final 1200 characters.',
     dict(resource=enum(GET+['draft','assets','engine','segments','log','projects']),path=STR,id=STR,limit=INT,offset=INT,full=BOOL),['resource'])
tool('write','Run a validated Workspace operation. Read tela_help for payloads. edit changes the shared draft. check before render. Provide current pid and rev. Destructive operations require explicit confirmation.',
     dict(**WRITE,operation=enum(POST),data=SCHEMA,confirm=BOOL,full=BOOL),['pid','rev','operation'])
tool('import','Import a local media file into the project. Use edit to add the returned file id to draft.refs.',
     dict(**WRITE,path=STR,folder=STR,temporary=BOOL),['pid','rev','path'])
tool('wait','Wait locally for a job or a segment group, returning only terminal state or timeout. Default 1800 seconds for Codex, 45 otherwise. Pass a larger seconds value when the client allows.',
     dict(id=STR,group=STR,seconds=INT,pid=STR))
tool('prompt','Handle a user-requested H3 rewrite in this session. wait for the next click, take the id from promptRequest or a user handoff, then reply with id and text. Does not render or change the draft.',
     dict(action=enum(['wait','take','reply']),id=STR,text=STR,seconds=INT),['action'])
tool('tabs','List connected Workspace browser tabs. Reload the webpage once after a server update.',{})
tool('ui','Operate the live webpage including settings, font size, dialogs and monitor. List first, then target any visible element by returned handle or CSS selector. See tela_help for examples. Steps execute in order. Browser-native dialogs may need user interaction.',
     dict(**WRITE,tab=STR,steps=dict(type='array',minItems=1,items=dict(type='object',
          properties=dict(op=enum('list read click set focus blur key scroll wheel drag drop double context hover point media wait'.split()),
          target=STR,selector=STR,search=STR,value={},to=STR,offset=INT,limit=INT,ms=INT,delay=INT,
          dx=INT,dy=INT,x={'type':'number'},y={'type':'number'},key=STR,code=STR,ctrl=BOOL,alt=BOOL,shift=BOOL,
          muted=BOOL,loop=BOOL,play=BOOL,currentTime={'type':'number'},volume={'type':'number'},playbackRate={'type':'number'},blur=BOOL),
          required=['op'],additionalProperties=False))),['pid','rev','steps'])
tool('help','Show the exact operation map and UI examples.',{})
HELP="""For an H3 rewrite use tela_prompt(action='wait') before the user clicks, or take the id from status.promptRequest, then reply with id and text. The user applies the preview.
Use status, read draft/assets, write edit {changes:{...}}, check {}, render {seedStep:0}, wait {id:...}. Never replace a changed draft. Full responses are opt-in. Fields use the same names as the web app.
read live (path project, engine, events, projectDir, gpu, deletedProjects), state (files, studio.groups, plans, upscalers, sizes, folders), draft, projects, assets, history, tasks, current, log (id), segments, engine, guide, updates, doctor, preview.
write operation data:
project {act:new|switch|rename|delete|restore|purge,name,target}; project-info {target}; purge requires confirm:true plus original token,deletedAt,recycleFolder in data. project-open {path} absolute project directory, omit for native folder picker.
library {act:remove|restore,file}; bins {folder,file?,displayName?}; edit {changes:{refs:[{type,file}],view,prompt,pro,...}}.
segments {act:probe|start|pause|resume|cancel|retry|select|repair|restore|merge|open,group?,source?,textOnly?,imageOnly?,clipImages?,images?,lengths?,options?,prompts?,index?,version?,prompt?,gap?,cuts?,bridges?,id?}. Read guide en.segments or zh.segments for timing and carry, en.merge or zh.merge for repair and flowColor.
studio {act:undo|redo|inspect|packages|export|import|engine|order|batch|retry|duplicate|archive|folder|move|hide|release}. For engine send {act:engine,base:currentEngine,options:updatedEngine}. For batch send variants; retry uses id. Use read state path studio.groups to enumerate controls.
upscale-check/upscale {source} after editing upscaleSource and upscaleModel; pause {value:boolean}; cancel {id}; clear-history {ids,recycleIds}; note {text}; folder {id}; output-folder {base,path}; browse-output {}; manual {}.
ui steps: list optional target (container), selector, search, offset, limit. read target returns options, text, bounds. click/double/context/hover/focus/blur; set target,value (select option value, checkbox boolean, input or slider), optional blur:false. key key/code/ctrl/alt/shift; drag dx/dy pixels; drop to selector; scroll or wheel dx/dy; point x,y fractions. media target play/volume/muted/loop/currentTime/playbackRate. wait ms; action delay in ms. list defaults to current dialog. Read back effects, not just clicks. Browser file choosers, clipboard, autoplay or fullscreen may require a user gesture. Use import for uploads.
Font example: [{"op":"click","target":"#settings"},{"op":"click","target":"[data-page='界面']"},{"op":"set","target":"#fontSize","value":14},{"op":"click","target":"#opApply"},{"op":"read","target":"body"}]. Close via #close. UI writes share the active tab and local browser preferences."""


class Client:
    def __init__(self):
        self.base,self.agent,self.session=endpoint.get() or (BASE,AGENT,stdio_session)
        self.http=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with self.http.open(self.base,timeout=5) as response:
            self.token=re.search(rb'name="tela-local-ui" content="([a-f0-9]+)"',response.read())[1].decode()

    def api(self,name,data=None,path=None):
        headers={'X-Local-UI':self.token,'X-Tela-Session':self.session,'X-Tela-Client':quote(self.agent),'Content-Type':'application/json'}
        if path:
            if path.suffix.lower() not in ('.jpg','.png','.webp','.jpeg','.mp4','.mov','.webm','.mkv','.avi','.m4v','.mp3','.wav','.m4a','.flac'):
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


def summary(s):
    g=s['project'].get('segments') or {}
    return dict(**({'promptRequest':s['promptRequest']} if 'promptRequest' in s else {}),pid=s['pid'],rev=s['project']['rev'],name=s['project']['name'],resident=s['resident'],
        running={k:v for k,v in (s['running'] or {}).items() if k in ('stage','id','label','pid')},
        queue=[q['id'] for q in s['queue']],paused=s['paused'],
        segments={k:g[k] for k in ('id','status','index','result','error','task') if g.get(k) is not None})


def call(name,a,stop):
    if name=='tela_help':return HELP
    c=Client()
    if name=='tela_prompt':
        return c.api('prompt-agent',a)
    if name=='tela_tabs':return c.api('ui',dict(op='tabs'))
    if name=='tela_read':
        key=a['resource']
        if key=='guide':
            section=a.get('path','')
            if not section:return {'path':'zh.start or en.start','topics':'start assets edit render wait segments merge ui projects'}
            lang,_,topic=section.partition('.')
            if lang not in ('zh','en') or not topic:raise ValueError('Expected zh.topic or en.topic')
            return json.loads(Path(__file__).with_name('mcp-guide.json').read_text('utf8'))[lang][topic]
        if key in ('draft','assets','engine','segments','projects'):
            s=c.api('live')
            data=s[key] if key in ('engine','projects') else s['project'].get('media' if key=='assets' else key)
        elif key=='log':
            if not re.fullmatch('H3_[0-9a-f_]+',a['id']):raise ValueError('Invalid job')
            data=c.api('log/'+a['id'])['log']
            if not a.get('full'):return data[-max(1,min(a.get('limit',1200),16000)):]
        elif key in GET:data=c.api(key)
        else:raise ValueError('Invalid resource')
        if a.get('path'):
            for k in a['path'].split('.'):data=data[int(k)] if isinstance(data,list) else data[k]
        if not a.get('full') and isinstance(data,list):
            start=max(0,a.get('offset',0))
            data=data[start:start+max(1,min(100,a.get('limit',12)))]
            if key in ('history','tasks'):
                data=[{k:v for k,v in j.items() if k in ('id','pid','label','status','outputName','outputDir','end','start','assembly','segment','workSeconds','error')} for j in data]
        return data
    s=c.api('live')
    if name=='tela_status':return summary(s)
    if name=='tela_wait':
        status=summary(s)
        job=a.get('id')
        group=a.get('group')
        if not job and not group:job=(s['running'] or {}).get('id')
        if not job and not group:raise ValueError('Specify id or group')
        deadline=time.monotonic()+min(3600,max(1,a.get('seconds',1800 if 'codex' in c.agent.lower() else 45)))
        while True:
            if status.get('promptRequest'):return dict(waitPaused=True,**status)
            if group:
                g=status['segments']
                if g.get('id')!=group:raise ValueError('Group is not active in this project')
                if g.get('status') not in ('rendering','preparing','merging'):return g
            elif job not in status['queue'] and job!=status['running'].get('id'):
                j=next((j for j in c.api('tasks') if j['id']==job),None)
                if not j:raise ValueError('Unknown job')
                return {k:j[k] for k in ('id','status','outputDir','outputName','error') if k in j}
            if time.monotonic()>=deadline:return dict(timeout=True,**status)
            if stop.wait(1.5):raise ValueError('Wait cancelled; render unchanged')
            status=c.api('agent-status')
    if (a['pid'],a['rev'])!=(s['pid'],s['project']['rev']):raise ValueError('Stale project or revision. Call tela_status.')
    if name=='tela_import':return c.api('',a,Path(a['path']).resolve(strict=True))
    if name=='tela_ui':return c.api('ui',dict(op='dispatch',steps=a['steps'],tab=a.get('tab'),pid=a['pid'],rev=a['rev']))
    if name!='tela_write' or a['operation'] not in POST:raise ValueError('Unknown operation')
    op=a['operation']
    p=dict(a.get('data',{}),pid=a['pid'],rev=a['rev'])
    if (op=='clear-history' or p.get('act') in ('delete','purge','import')) and a.get('confirm') is not True:
        raise ValueError('Confirm the requested destructive action explicitly')
    if op=='segments':p.setdefault('group',s['project'].get('segments',{}).get('id'))
    result=c.api(op,p)
    if a.get('full') or not isinstance(result,dict):return result
    if 'project' in result and 'running' in result:return summary(result)
    return {k:v for k,v in result.items() if k not in ('argv','params','cmd') or op in ('check','upscale-check')}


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
            result=dict(content=[content],isError=bool(isinstance(data,dict) and data.get('error')))
        else:
            return dict(id=ident,error=dict(code=-32601,message='Unknown method'))
        return dict(id=ident,result=result)
    except Exception as exc:
        if req.get('method')!='tools/call':
            return dict(id=ident,error=dict(code=-32602,message='Invalid parameters'))
        return dict(id=ident,result=dict(isError=True,content=[dict(type='text',text=str(exc)[:600])]))


def handle(req,stop):
    try:reply(rpc_result(req,stop))
    finally:
        if stops.get(req['id']) is stop:stops.pop(req['id'],None)



sessions={}
session_lock=threading.Lock()
versions=('2024-11-05','2025-03-26','2025-06-18','2025-11-25')


def http_request(h,url):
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
        agent=re.sub(r'[^\w .@+()-]',' ',str(info.get('name','')))[:40].strip()
        if agent in ('','手动','系统','Tela','manual'):agent='MCP'
        sid=secrets.token_hex(24)
        with session_lock:
            for key,x in list(sessions.items()):
                if not x['active'] and now-x['seen']>86400:del sessions[key]
            if len(sessions)>=256:return error(503,'Too many sessions')
            sessions[sid]=dict(agent=agent,channel=secrets.token_hex(24),seen=now,active={})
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
        stop=active[ident]=threading.Event()
    token=endpoint.set((url,session['agent'],session['channel']))
    try:
        return h.send(dict(jsonrpc='2.0',**rpc_result(req,stop)))
    finally:
        endpoint.reset(token)
        with session_lock:active.pop(ident,None)


def main():
    global AGENT
    ap=argparse.ArgumentParser()
    ap.add_argument('--agent',default=os.getenv('TELA_AGENT','MCP'))
    AGENT=ap.parse_args().agent
    with ThreadPoolExecutor(max_workers=6) as pool:
        for line in sys.stdin.buffer:
            try:req=json.loads(line)
            except ValueError:
                reply(dict(id=None,error=dict(code=-32700,message='Invalid JSON')))
                continue
            if not isinstance(req,dict):continue
            if req.get('method')=='notifications/cancelled':
                stop=stops.get(req.get('params',{}).get('requestId'))
                if stop:stop.set()
            if 'id' not in req:continue
            if type(req['id']) not in (str,int) or req['id'] in stops:
                reply(dict(id=None,error=dict(code=-32600,message='Invalid or duplicate request ID')))
                continue
            stop=stops[req['id']]=threading.Event()
            pool.submit(handle,req,stop)
        for stop in list(stops.values()):stop.set()


if __name__=='__main__':main()
