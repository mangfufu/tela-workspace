"""Local Tela Workspace client. The shared draft changes only via explicit commands."""
import sys, re, json, argparse, os, time, urllib.request as http
from urllib.error import HTTPError
from urllib.parse import quote
from pathlib import Path

from host import LOCAL_URL as URL
agent=os.getenv('TELA_AGENT','Agent')
folder=''
opener=http.build_opener(http.ProxyHandler({}))
def request(path,p=None,file=None,temporary=False):
    body=json.dumps(p,ensure_ascii=False).encode('utf8') if p is not None else None
    headers={'X-Local-UI':token,'X-Tela-Client':quote(agent),'Content-Type':'application/json'}
    if temporary:headers['X-Reference-Only']='1'
    if file:
        headers.update({'X-Project':p['pid'],'X-Name':quote(file.name),'X-Folder':quote(folder),'Content-Length':str(file.stat().st_size)})
        body=file.open('rb')
    try:
        with opener.open(http.Request(URL+path,data=body,headers=headers),timeout=120) as r:return json.load(r)
    except HTTPError as ex:
        try:msg=json.load(ex)['error']
        except Exception:msg=str(ex)
        raise SystemExit(msg)
    finally:
        if file:body.close()
def main():
    global token,agent,folder
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=['status','assets','removed','remove','restore','edit','prompt','import','ref','check','submit','wait','note','pause','resume','cancel','new','switch','history','events','mkdir','move','preview','log','use','stage','studio','features','segments'])
    ap.add_argument('value',nargs='?')
    ap.add_argument('--agent',default=agent,help='Display name in the shared activity feed')
    ap.add_argument('--folder',default='',help='Project-relative asset folder')
    ap.add_argument('--name',help='Display name when moving an asset')
    ap.add_argument('--project')
    ap.add_argument('--rev',type=int)
    ap.add_argument('--temporary',action='store_true',help='仅作为临时输入导入')
    ap.add_argument('--upscale',metavar='FILE',help='检查或提交当前模型的视频超分')
    wait=ap.add_argument_group('wait')
    target=wait.add_mutually_exclusive_group()
    target.add_argument('--id',metavar='JOB_ID',help='Wait for a render')
    target.add_argument('--group',metavar='GROUP_ID',help='Wait for a segment group')
    wait.add_argument('--seconds',type=int,help='Wait timeout in seconds (default 1800, maximum 3600). Rendering continues on timeout.')
    a=ap.parse_args()
    agent=a.agent.strip()
    folder=a.folder
    if not agent:ap.error('需要 Agent 名称')
    if a.action=='wait':
        import agent_tasks,tela_mcp
        if a.value is not None or not (a.id or a.group):ap.error('wait 需要 --id 任务编号 或 --group 分段编号')
        if a.seconds is not None and a.seconds<1:ap.error('--seconds 须为正整数')
        args={'id':a.id} if a.id else {'group':a.group}
        args['seconds']=a.seconds or 1800
        if a.project:args['pid']=a.project
        stop=agent_tasks.RequestStop()
        context=tela_mcp.endpoint.set((URL,agent))
        try:
            result=tela_mcp.call('tela_wait',args,stop)
        except KeyboardInterrupt:
            stop.set()
            raise SystemExit(130)
        except (ValueError,OSError) as exc:
            raise SystemExit(str(exc))
        finally:
            tela_mcp.endpoint.reset(context)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return
    if any(x is not None for x in (a.id,a.group,a.seconds)):ap.error('--id、--group 和 --seconds 仅适用于 wait')
    if a.action in ('ref','import','mkdir','move','preview','use','switch','new','cancel','restore','remove') and not a.value:
        ap.error('请提供操作对象')
    with opener.open(URL,timeout=3) as r:
        token=re.search(r'name="tela-local-ui" content="([a-f0-9]+)"',r.read().decode())[1]
    l=request('/api/live');proj=l['project']
    p={'pid':a.project or l['pid'],'rev':proj['rev'] if a.rev is None else a.rev}
    if p['pid']!=l['pid']:raise SystemExit('当前项目已变更')
    v=a.value
    act=a.action
    if act in ('prompt','edit','note','stage','studio','segments') and v is None:v=sys.stdin.buffer.read().decode('utf-8-sig').strip()
    if act=='segments':
        cmd=json.loads(v)
        if not a.project or a.rev is None:ap.error('请指定项目和版本')
        cmd.setdefault('group',proj.get('segments',{}).get('id'))
        response=request('/api/segments',{**cmd,**p})
        result=response['project'].get('segments') if 'project' in response else response
    elif act=='studio':
        cmd=json.loads(v)
        if not a.project or a.rev is None:ap.error('请指定项目和版本')
        result=request('/api/studio',dict(cmd,**p))
    elif act=='features':result=request('/api/state')['studio']
    elif act=='events':result=l['events']
    elif act=='log':
        job=v or (l.get('running') or {}).get('id')
        if not job or not re.fullmatch('H3_[0-9a-f_]+',job):raise SystemExit('请指定任务编号')
        result=request('/api/log/'+job)
    elif act in ('mkdir','move'):
        result=request('/api/bins',dict(p,folder=v if act=='mkdir' else folder,displayName=a.name,file=v if act=='move' else None))['events'][0]
    elif act=='status':
        result={k:l[k] for k in ('pid','projects','running','queue','gpu','paused','outputs','engine','resident')}
        result.update(segments=proj.get('segments'),rev=proj['rev'],draft=proj['draft'],folders=proj.get('folders',[]))
    elif act in ('assets','removed'):
        result=[dict(m,folder=proj.get('locations',{}).get(m['file'],m.get('folder',''))) for m in proj['media']]
        if folder:result=[m for m in result if m['folder']==folder or m['folder'].startswith(folder+'/')]
        hidden=set(proj.get('hidden',[]))
        result=[m for m in result if (m['file'] in hidden)==(act=='removed')]
    elif act in ('remove','restore'):
        result=request('/api/library',dict(p,act=act,file=v))['events'][0]
    elif act=='history':result=[j for j in request('/api/history?pid='+quote(p['pid'])) if j.get('pid','local')==p['pid']]
    elif act=='stage':
        # Apply explicit draft changes in observable, revision-checked groups. Never render here.
        changes=json.loads(v)
        if not isinstance(changes,dict) or not changes.keys()<=proj['draft'].keys():raise SystemExit('只接受草稿字段')
        # Resolve the reference-mode alias before filtering unchanged fields.
        draft=proj['draft']
        if ('keepAudio' in changes and 'forceAudio' not in changes and changes.get('mode',draft['mode'])=='ref'
                and not changes.get('pro',draft['pro']).get('tool')):
            changes['forceAudio']=changes.pop('keepAudio')
        groups=[('label','mode','pro'),('refs','first','last','source','view',*[k for k in proj['draft'] if k.startswith('upscale')]),('dit','lora','loraMode','strength','text','video','audio'),('size','frames','anchor','sound','keepAudio','forceAudio'),('sampler','cfg','shift','steps','schedule','spark','spectral','vram','seed'),('prompt',)]
        result=[]
        for group in groups:
            part={k:changes[k] for k in group if k in changes and changes[k]!=proj['draft'][k]}
            if 'keepAudio' in part and 'forceAudio' in changes:part['forceAudio']=changes['forceAudio']
            if part:
                if result:time.sleep(0.75)
                l=request('/api/edit',dict(p,changes=part))
                p['rev']=l['project']['rev']
                result.append(l['events'][0])
        result=dict(**p,events=result)
    elif act in ('ref','import','preview','use'):
        if p['rev']!=proj['rev']:raise SystemExit('草稿版本已变更，请重新读取')
        if act in ('preview','use'):
            item=next((m for m in proj['media'] if m['file']==v),None)
            if not item:raise SystemExit('当前项目没有此素材')
        else:
            f=Path(v)
            item=request('/upload/'+f.suffix[1:],p,f,a.temporary)
        if act!='import':
            changes=dict(view=item['file'])
            if act in ('ref','use'):
                refs=proj['draft']['refs']
                if not any(m['file']==item['file'] for m in refs):
                    changes.update(refs=refs+[dict(file=item['file'],type=item['type'])])
                changes.update(mode='ref')
            l=request('/api/edit',dict(p,changes=changes))
        result=dict(item,rev=l['project']['rev'],pid=p['pid'])
    elif act in ('check','submit'):
        if a.upscale:
            if not a.project or a.rev is None:ap.error('超分需要指定项目和版本号')
            result=request('/api/'+('upscale' if act=='submit' else 'upscale-check'),dict(p,source=a.upscale))
        else:result=request('/api/'+('render' if act=='submit' else 'check'),p)
    else:
        if act in ('edit','prompt'):
            where='edit'
            p.update(changes=json.loads(v) if act=='edit' else {'prompt':v})
        elif act in ('new','switch'):
            where='project';p.update(act=act,name=v,target=v)
        elif act in ('pause','resume'):where='pause';p.update(value=act=='pause')
        elif act=='cancel':where='cancel';p.update(id=v)
        else:where='note';p.update(text=v)
        x=request('/api/'+where,p)
        result=dict(pid=x['pid'],rev=x['project']['rev'],event=x['events'][0] if x['events'] else None)
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
