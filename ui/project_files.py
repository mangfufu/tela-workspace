"""Portable, declarative projects. Paths, machine settings and commands stay local."""
import copy, hashlib, json, os, re, secrets, shutil, tempfile
from pathlib import Path
import production as pro

FILE='project.tela'
ASSETS='素材'
OUTPUTS='成片'
JOB_FIELDS=('id','status','label','who','start','end','duration','outputName','params','outputSubdir','segment','assembly','workSeconds')
PROJECT_FIELDS=('name','rev','draft','inactiveDraft','folders','media','hidden','locations','archived','segments','segmentArchive')

def folder(project):
    if project.get('root') and project.get('dir'):
        return Path(project['root'])/project['dir']

def linked(path):
    return path.is_symlink() or bool(getattr(path.lstat(),'st_file_attributes',0)&0x400)

def require(ok,message='项目文件格式无效'):
    if not ok:raise ValueError(message)

def directory_key(base):
    st=base.stat()
    return [st.st_dev,st.st_ino]

def digest(data):
    return hashlib.sha256(data).hexdigest()

def encode(value):
    return json.dumps(value,ensure_ascii=False,separators=(',',':')).encode()

def convert(value,mapping):
    if isinstance(value,str):return mapping.get(value,value)
    if isinstance(value,list):return [convert(v,mapping) for v in value]
    if isinstance(value,dict):return {mapping.get(k,k):convert(v,mapping) for k,v in value.items()}
    return value

def draft_outputs(project):
    drafts=[project['draft'],project.get('inactiveDraft',{}).get('draft',{})]
    ids=set(re.findall(r'H3_[0-9a-f_]+\.(?:mp4|png|wav)',json.dumps(drafts)))
    for draft in drafts:
        options=draft.get('pro',{})
        for name in [draft.get('source'),options.get('anchor2'),*(r.get('file') for r in options.get('extendSources',[]))]:
            if isinstance(name,str) and re.fullmatch(r'H3_[0-9a-f_]+\.safetensors',name):ids.add(name)
    return ids

def segment_outputs(project):
    """Segments store generated takes by job ID, but source media by filename."""
    files=set()
    for group in [project.get('segments'),*project.get('segmentArchive',[])]:
        if not group:continue
        files.update((group.get('source'),group.get('track',{}).get('audioFile')))
        if group.get('task'):files.add(group['task']+'.mp4')
        if group.get('result'):files.add(group['result']+'.mp4')
        for row in group.get('parts',[]):
            if row.get('bridge'):files.add(row['bridge']['id']+'.mp4')
            for version in row.get('versions',[]):
                files.add(version['id']+'.mp4')
            for item in [row,*row.get('versions',[])]:
                files.update(item.get('images',[]))
                files.update(item.get('nextImages',[]))
    return {f for f in files if f}

def linked_jobs(project):
    """IDs needed for media resolution after a history-only clear."""
    refs=segment_outputs(project)
    refs.update(m['file'] for m in project['media'])
    ids={name.partition('.')[0] for name in refs if name.startswith('H3_')}
    drafts=[project['draft'],project.get('inactiveDraft',{}).get('draft',{})]
    ids.update(re.findall(r'(H3_[0-9a-f_]+)\.(?:mp4|png|wav|safetensors)',json.dumps(drafts)))
    return ids

def output_path(s,key):
    if key.endswith('.safetensors'):
        from latent_chain import resolve
        return resolve(s,key)[0]
    return s.clip_path(key)

def cleared_job(job):
    """Keep only the output identity and the decoder settings needed for reuse."""
    p=job['params']
    params={k:p[k] for k in ('mode','decodeFormat') if k in p}
    options=p.get('pro',{})
    keep={k:options[k] for k in ('tool','latentOutput') if k in options}
    if keep:params['pro']=keep
    if job.get('segment',{}).get('latent'):
        params.update({k:p[k] for k in ('video','audio','vram') if k in p})
    return dict(job,label='',who='',params=params)

def restore_drafts(s,project,src):
    # Both pages own a draft. Upscaling belongs to the project and stays shared.
    defaults=project['draft']
    def read(raw):
        require(isinstance(raw,dict))
        draft=copy.deepcopy(defaults)
        for k,v in raw.items():
            if k in draft:
                old=draft[k]
                require(type(v)==type(old) or type(v) in (int,float) and type(old) in (int,float))
                draft[k]=v
        pro.validate(draft['pro'])
        pro.validate_prompt_slots(draft['promptSlots'])
        require(all(isinstance(r,dict) and isinstance(r.get('file'),str) and r.get('type') in s.kinds for r in draft['refs']))
        return draft
    project['draft']=read(src['draft'])
    if 'inactiveDraft' in src:
        other=src['inactiveDraft']
        require(isinstance(other,dict) and other.get('page') in ('image','video'))
        saved=read(other.get('draft'))
        require((saved['pro'].get('tool') in pro.compat.IMAGE_TOOLS)==(other['page']=='image'))
        project['inactiveDraft']=dict(page=other['page'],draft={k:v for k,v in saved.items() if not k.startswith('upscale')})

def duplicate(desk):
    """Copy media with new input IDs so edits never change the source project."""
    from workspace import safe_filename,unique_path
    source=desk.project
    root=desk.s.output_dir()
    name=source['name']+' 副本'
    dest=root/desk.unique_project_dir_name(name)
    dest.mkdir()
    clone={k:copy.deepcopy(source[k]) for k in PROJECT_FIELDS if k in source}
    # A copy contains inputs only, without links into the original render history.
    clone.pop('segments',None)
    clone.pop('segmentArchive',None)
    mapping={}
    # A generated clip used in the draft may never have been added to the library.
    linked_ids={m['file'] for m in clone['media']}
    for key in draft_outputs(clone)-linked_ids:
        if not output_path(desk.s,key).is_file():continue
        kind=next(k for k,exts in desk.s.kinds.items() if Path(key).suffix in exts)
        clone['media'].append(dict(file=key,name=key,type=kind,referenceOnly=True))
        clone.setdefault('hidden',[]).append(key)
    for item in clone['media']:
        key=item['file']
        src=output_path(desk.s,key) if key.startswith('H3_') else desk.resolve_asset(key) or desk.s.IN/key
        if not src.is_file():continue
        rel=item.get('diskPath') or safe_filename(item['name'],src.suffix)
        path=dest/ASSETS/rel
        require(path.resolve().is_relative_to(dest/ASSETS))
        path.parent.mkdir(parents=True,exist_ok=True)
        path=unique_path(path.parent,path.name)
        shutil.copy2(src,path)
        item['diskPath']=path.relative_to(dest/ASSETS).as_posix()
        mapping[key]=secrets.token_hex(16)+src.suffix.lower()
    clone=convert(clone,mapping)
    clone.update(name=name,rev=0,archived=False,root=str(root),dir=dest.name)
    return clone

class Documents:
    def __init__(self,desk):
        self.desk=desk
        self.jobs={}
        self.refmods=set()
        self.warnings={}
        self.saved={}
        self.ready=False

    def observe(self,j):
        pid=j.get('pid','local')
        job={k:copy.deepcopy(j[k]) for k in JOB_FIELDS if k in j}
        job.get('params',{}).pop('engine',None)
        if job.get('status')=='missing':job['status']='done'
        self.jobs.setdefault(pid,{})[j['id']]=job
        if job.get('params',{}).get('pro',{}).get('tool')=='refmod':
            self.refmods.add((pid,j['id']))
        else:self.refmods.discard((pid,j['id']))
        if self.ready:self.desk.task_updated(pid,j['id'])
        self.saved.pop(pid,None)

    def save(self):
        if not self.ready:return
        db=self.desk.db
        for pid,p in db['projects'].items():
            base=folder(p)
            if pid=='general' or not base or p.get('deletedAt'):continue
            p.setdefault('documentId',secrets.token_hex(16))
            data=dict(format='Tela',version=1,id=p['documentId'],
                      project={k:p[k] for k in PROJECT_FIELDS if k in p},
                      cleared=db.get('clearedHistory',{}).get(pid,[]))
            stamp=(base,digest(encode(data)))
            if self.saved.get(pid)==stamp and pid not in self.warnings:continue
            try:
                require(base.is_dir() and base.resolve()==base and not linked(base),'项目目录已移动或不可用，请重新打开文件夹')
                require('directoryKey' not in p or p['directoryKey']==directory_key(base),'项目目录已被替换，请重新打开')
                require(sum(folder(other)==base for other in db['projects'].values())==1,'多个项目共用目录，请先复制项目')
                file=base/FILE
                existing=None
                if file.exists():
                    require(not linked(file) and file.is_file(),'项目文件已更换')
                    existing=file.read_bytes()
                    require(json.loads(existing).get('id')==p['documentId'],'项目文件已更换')
                # Cleared tasks may still resolve a clip used by this draft. Do not
                # export their old prompts or settings in the portable project.
                cleared=set(data['cleared'])
                refs=linked_jobs(p) if cleared else set()
                data['history']=[]
                for key,job in self.jobs.get(pid,{}).items():
                    if key not in cleared:
                        data['history'].append(job)
                    elif key in refs:
                        data['history'].append(cleared_job(job))
                raw=encode(data)
                if existing!=raw:
                    temp=tempfile.NamedTemporaryFile(dir=base,delete=False)
                    path=Path(temp.name)
                    try:
                        with temp:temp.write(raw)
                        path.replace(file)
                    finally:path.unlink(missing_ok=True)
                p['directoryKey']=directory_key(base)
                self.saved[pid]=stamp
                self.warnings.pop(pid,None)
            except (OSError,ValueError,AttributeError,RuntimeError) as exc:
                self.warnings[pid]='未能保存 project.tela，草稿保留在工作台。'+str(exc)

    def read(self,base):
        from workspace import blank,gpu_blackwell
        s=self.desk.s
        file=base/FILE
        require(file.is_file() and not linked(file),'所选目录没有有效的 project.tela')
        require(file.stat().st_size<=128*1024*1024,'项目文件过大')
        data=json.loads(file.read_bytes())
        require(data['format']=='Tela' and data['version']==1 and re.fullmatch('[0-9a-f]{32}',data['id']))
        src=data['project']
        require(isinstance(src['name'],str) and bool(src['name'].strip()) and '\0' not in src['name'] and type(src['rev'])==int)
        p=blank(src['name'],gpu_blackwell(s))
        for k in PROJECT_FIELDS:
            if k!='draft' and k in src:p[k]=src[k]
        restore_drafts(s,p,src)
        require(isinstance(p['media'],list) and isinstance(p['folders'],list) and isinstance(p.get('locations',{}),dict))
        require(isinstance(p.get('hidden',[]),list) and all(isinstance(v,str) for v in p.get('hidden',[])))
        for value in [*p['folders'],*p.get('locations',{}).values()]:
            require(isinstance(value,str))
            if value:self.desk.validate_folder(value)
        for sub in (ASSETS,OUTPUTS):
            path=base/sub
            require(not os.path.lexists(path) or (path.is_dir() and not linked(path)),'项目子目录无效')
        for item in p['media']:
            key=item['file']
            ext=Path(key).suffix
            require(isinstance(item['name'],str) and re.fullmatch(r'(?:[0-9a-f]{32}|H3_[0-9a-f_]+)\.[a-z0-9]+',key)
                    and ext in s.kinds[item['type']])
            if item.get('folder'):self.desk.validate_folder(item['folder'])
            if 'diskPath' in item:
                rel=item['diskPath']
                require(':' not in rel and '\\' not in rel and all(v not in ('','.','..') for v in rel.split('/'))
                        and Path(rel).suffix.lower()==ext and (base/ASSETS/rel).resolve().is_relative_to(base/ASSETS),'素材路径无效')
        require(isinstance(data['cleared'],list) and all(isinstance(x,str) for x in data['cleared']))
        jobs=[]
        for entry in data['history']:
            j={k:entry[k] for k in JOB_FIELDS if k in entry}
            require(re.fullmatch('H3_[0-9a-f_]+',j['id']) and isinstance(j['params'],dict))
            j['params'].pop('engine',None)
            filename=pro.label_file(j)
            # Early manifests dropped the type along with the cleared job's prompt.
            if not j['params'] and j['id'] in data['cleared'] and isinstance(filename,str):
                if filename.lower().endswith(('.safetensors','.png')):
                    j['params']=dict(mode='decode',decodeFormat=Path(filename).suffix[1:].lower())
            require(pro.valid_output_filename(filename,pro.extension(j['params'])))
            require(j['status'] in ('done','error','cancelled','interrupted','queued','running','missing'))
            if j['status'] in ('queued','running'):j['status']='interrupted'
            require(type(j.get('start',0)) in (int,float))
            sub=j.get('outputSubdir','')
            require(isinstance(sub,str) and (not sub or (':' not in sub and '\\' not in sub and
                    all(v not in ('','.','..') and v==v.rstrip('. ') for v in sub.split('/')))),'成片子目录无效')
            dest=base/OUTPUTS/sub
            require(dest.resolve()==dest and dest.is_relative_to(base/OUTPUTS),'成片子目录无效')
            j.update(outputDir=str(dest),documentId=data['id'])
            jobs.append(j)
        if 'segments' in p or 'segmentArchive' in p:
            from segments import validate_document
            validate_document(p)
        p.update(documentId=data['id'],root=str(base.parent),dir=base.name,portable=True)
        return p,jobs,data['cleared']

    def open(self,request,who):
        desk=self.desk
        s=desk.s
        require(request.get('pid')==desk.db['current'],'项目已切换')
        chosen=request.get('path')
        if not chosen:
            picked=s.pick_output('选择包含 project.tela 的文件夹')
            if picked.get('manual'):return picked
            chosen=picked['path']
        if not chosen:return dict(cancelled=True)
        with s.lock:
            desk.ensure(request,who)
            base=s.checked_output(chosen)
            require(base==Path(chosen) and base.name and not linked(base),'请选择本机项目目录')
            try:p,jobs,cleared=self.read(base)
            except (KeyError,TypeError,AttributeError,RecursionError,UnicodeError) as exc:raise ValueError('项目文件格式无效') from exc
            projects=desk.db['projects']
            pid=secrets.token_hex(6)
            for key,other in projects.items():
                if folder(other)==base:
                    require(other.get('documentId')==p['documentId'],'该目录已被其他项目使用')
                if other.get('documentId')==p['documentId']:
                    require(folder(other)==base or not folder(other).exists(),'此项目已在其他目录打开，请使用复制项目')
                    pid=key
                    require(not any(j.get('pid','local')==pid for j in desk.queue+([s.active] if s.active else [])),'项目仍有任务')
                    if folder(other)==base and not other.get('deletedAt') and other.get('directoryKey')==directory_key(base) and pid not in self.warnings:
                        desk.project_action(dict(act='switch',target=pid),who)
                        return desk.snapshot()
                    if pid in self.warnings:
                        # A local edit may be newer than the snapshot that was moved.
                        p.update({k:v for k,v in other.items() if k in PROJECT_FIELDS})
            known={m['file'] for key,other in projects.items() if key!=pid for m in other['media']}
            mapping={m['file']:secrets.token_hex(16)+Path(m['file']).suffix for m in p['media']
                     if m['file'] in known and not m['file'].startswith('H3_')}
            if mapping:p,jobs=convert(p,mapping),convert(jobs,mapping)
            for j in jobs:
                meta=s.JOBS/(j['id']+'.json')
                if meta.exists():
                    old=json.loads(meta.read_bytes())
                    require(old.get('pid','local')==pid or (old.get('documentId')==p['documentId'] and old.get('pid') not in projects),
                            '生成记录编号与本机其他项目冲突')
                    if not (s.job_dir(j)/pro.label_file(j)).exists() and (s.job_dir(old)/pro.label_file(old)).is_file():
                        j['outputDir']=str(s.job_dir(old))
            s.checked_output(chosen,True)
            for j in jobs:
                j['pid']=pid
                s.persist(j)
            self.saved.pop(pid,None)
            projects[pid]=p
            desk.db['current']=pid
            desk.db.setdefault('clearedHistory',{})[pid]=cleared
            desk.changes.pop(pid,None)
            desk.ensure_project_dirs(pid)
            desk.sync_project_folder(pid,force=True)
            desk.record(who,'打开项目',p['name'])
            return desk.snapshot()

    def info(self,request):
        desk=self.desk
        s=desk.s
        with s.lock:
            projects=desk.db['projects']
            target=request.get('target')
            require(request.get('pid')==desk.db['current'] and target in projects and projects[target].get('deletedAt'),'请重新选择已删除项目')
            p=projects[target]
            base=folder(p)
            result=dict(path=str(base or ''),counted=False,canRecycle=False,reason='',token='',
                        assets=dict(count=0,bytes=0),outputs=dict(count=0,bytes=0),other=dict(count=0,bytes=0))
            try:
                require(base and base.is_dir() and base.name and base.resolve()==base and not linked(base),'目录不存在或路径无效')
                require(p.get('directoryKey')==directory_key(base),'项目目录已更换，请重新打开')
                if os.name=='nt':require(re.fullmatch('[a-zA-Z]:',base.drive),'仅支持本机 Windows 回收站')
                else:
                    from recycle import trash_command
                    require(trash_command(),'缺少 gio 或 trash-put，无法移入回收站')
                user_dirs=[Path.home()/name for name in ('Desktop','Documents','Downloads','Pictures','Music','Videos','OneDrive','AppData')]
                system_dirs=[Path(os.environ[key]) for key in ('SystemRoot','ProgramFiles','ProgramFiles(x86)','ProgramData') if os.environ.get(key)]
                if os.name!='nt':
                    system_dirs.extend(map(Path,('/bin','/boot','/dev','/etc','/lib','/lib64','/proc','/sbin','/sys','/usr')))
                    user_dirs.extend(Path.home()/name for name in ('.local','.config','.ssh','.cache'))
                    require(not base.is_mount() and base.parent!=Path('/'),'不能回收系统目录')
                require(not any(base.is_relative_to(path.resolve()) for path in system_dirs),'不能回收系统目录')
                for protected in (s.HOME,s.DATA,s.MODELS,s.OUT,s.output_dir(),Path.home(),*user_dirs):
                    require(not protected.resolve().is_relative_to(base),'不能回收工作台、用户或公共根目录')
                require(not base.is_relative_to(s.MODELS) and not base.is_relative_to(s.JOBS) and not base.is_relative_to(s.IN),'不能回收工作台内部目录')
                file=base/FILE
                require(file.is_file() and not linked(file) and p.get('documentId') and
                        json.loads(file.read_bytes()).get('id')==p['documentId'],'无法核实项目文件归属')
                require(target not in self.warnings,'项目文件未完整保存')
                fingerprint=hashlib.sha256(encode([str(base),target,p['deletedAt'],base.stat().st_ino,digest(file.read_bytes())]))
                pending=[base]
                while pending:
                    for child in sorted(pending.pop().iterdir()):
                        require(not linked(child),'目录内有链接，无法安全回收')
                        rel=child.relative_to(base)
                        st=child.stat()
                        fingerprint.update(encode([str(rel),st.st_ino,st.st_mtime_ns,st.st_size]))
                        if child.is_dir():
                            pending.append(child)
                            continue
                        require(child==file or child.name.lower()!=FILE,'目录内还有其他项目')
                        group=result[{ASSETS:'assets',OUTPUTS:'outputs'}.get(rel.parts[0],'other')]
                        group['count']+=1
                        group['bytes']+=st.st_size
                result['counted']=True
                owned={m['file'] for m in p['media']}
                jobs=s.history()
                for j in jobs:
                    if s.job_dir(j).resolve().is_relative_to(base):
                        require(j.get('pid','local')==target,'其他项目也在此目录生成')
                        owned.add(pro.target(j['params'],j['id']))
                def shared(data):
                    if isinstance(data,str):return data in owned
                    if isinstance(data,list):return any(map(shared,data))
                    if isinstance(data,dict):return any(map(shared,data.values()))
                    return False
                for key,other in projects.items():
                    if key==target:continue
                    path=folder(other)
                    if path:
                        path=path.resolve()
                        require(not path.is_relative_to(base) and not base.is_relative_to(path),'目录与其他项目重叠')
                    require(not shared(other),'其他项目正在引用此项目的文件')
                for j in jobs:
                    if j.get('pid','local') in projects and j.get('pid','local')!=target:
                        require(not shared(j.get('params')),'其他项目的生成记录仍在引用此项目的文件')
                for job in desk.queue+([s.active] if s.active else []):
                    require(job.get('pid','local')!=target and not shared(job.get('params')) and
                            not s.job_dir(job).resolve().is_relative_to(base),'排队或运行中的任务仍在使用项目')
                result.update(canRecycle=True,token=fingerprint.hexdigest())
            except (ValueError,OSError,RuntimeError,AttributeError) as exc:result['reason']=str(exc)
            return result

    def recycle(self,request):
        from recycle import recycle_outputs
        info=self.info(request)
        require(info['canRecycle'],info['reason'])
        require(request.get('token')==info['token'],'项目内容有变化，请重新确认')
        path=Path(info['path'])
        try:
            recycle_outputs([path])
        except OSError as exc:
            from recycle import project_busy_hint
            try:hint=project_busy_hint(path)
            except (OSError,AttributeError):hint=''
            if hint:
                raise ValueError('项目未回收，请关闭正在使用以下文件或目录的程序后重试。'+hint) from exc
            raise ValueError('系统未完成回收，项目记录已保留。请检查目录占用和回收站设置后重试。') from exc
        try:path.lstat()
        except FileNotFoundError:return
        raise ValueError('文件夹未移入回收站，项目仍在列表中')
