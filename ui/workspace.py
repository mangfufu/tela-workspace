"""One local, shared workstation. Only validated Tela jobs are executable."""
import host
import project_files, agent_bridge, agent_tasks
import upscale as sr, production as pro, runtime
import copy,hashlib,json,time,os,re,shutil,subprocess,secrets,threading,tempfile
from pathlib import Path
from datetime import datetime
from collections import deque
ASSETS_SUB='素材'
OUTPUTS_SUB='成片'
DEFAULT_BINS=('角色','场景')
RESERVED_WIN={'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))}
def safe_segment(raw,fallback='project',limit=64):
    name=re.sub(r'[<>:"/\\|?*\x00-\x1f]+','_',str(raw or '').strip()).strip(' .')
    if not name or name in ('.','..'):name=fallback
    if name.upper().split('.')[0] in RESERVED_WIN:name='_'+name
    return name[:limit].rstrip(' .') or fallback
def safe_filename(raw,ext):
    base=Path(str(raw or '')).name
    stem=Path(base).stem if base else ''
    clean=safe_segment(stem,'file',140)
    return clean+ext.lower()
def unique_path(folder,filename):
    cand=folder/filename
    if not os.path.lexists(cand):return cand
    stem,ext=cand.stem,cand.suffix
    i=2
    while True:
        cand=folder/f'{stem} ({i}){ext}'
        if not os.path.lexists(cand):return cand
        i+=1
def blank(name,blackwell=None):
    from catalog import scan, reference_plan, installed_defaults
    project=dict(name=name,media=[],folders=list(DEFAULT_BINS),rev=0,draft=dict(pro={},mode='ref',dit='sing',lora='pikaref',text='awq',video='v8',audio='a32',
        size='1024x576',frames=124,steps=6,strength=1,cfg=1,shift='6/3',sampler='lcm',seed=-1,vram='auto',sound=True,
        schedule=True,spark=True,spectral=False,loraMode='fold',forceAudio=False,prompt='',first='',last='',refs=[],source='',upscaleSource='',upscaleModel='relayvsr',**sr.DEFAULTS,anchor=39,keepAudio=True,view='',label=''))
    project['draft']['promptSlots']={}
    files=scan()
    project['draft'].update(installed_defaults(files,blackwell))
    if reference_plan(files)=='v2turbo':
        project['draft'].update(dit='sing2',lora='pikaturbo',steps=4,shift='12/3',sampler='euler',schedule=False)
    return project

def gpu_blackwell(s):
    from catalog import is_blackwell
    return is_blackwell(getattr(s,'GPU',''),getattr(s,'GPU_CC',None))
labels=dict(mode='模式',dit='主模型',lora='LoRA',size='分辨率',frames='帧数',steps='步数',sampler='采样器',seed='种子',
    prompt='提示词',refs='参考素材',view='监视器',upscaleSource='超清源视频',upscaleModel='超清模型',**sr.LABELS,source='源视频',first='首帧',last='尾帧',strength='LoRA 强度',vram='显存预算',
    cfg='CFG',sound='声音',label='镜头名',text='文本编码器',video='视频 VAE',audio='音频 VAE',schedule='时间步',anchor='延续帧数',keepAudio='沿用音频',spark='Spark',spectral='Spectral',loraMode='LoRA 加载',forceAudio='沿用原声')

def describe(field,value,project):
    def filename(file):
        return next((a['name'] for a in project['media'] if a['file']==file),file or '无')
    if field=='pro':return '、'.join(pro.FIELDS[k][1] if k in pro.FIELDS else dict(shots='分镜',extraLoras='LoRA',refs='参考',mentions='提示词素材').get(k,k) for k in value) or '默认'
    if field=='prompt':return str(len(value))+' 字'
    if field=='promptSlots':return str(len(value))
    if field=='refs':return '、'.join(filename(m['file']) for m in value) or '无'
    if field in ('view','source','first','last','upscaleSource'):return filename(value)
    if field=='mode':return dict(ref='全能参考',text='文生视频',frames='首尾帧',dub='视频配音',extend='视频续写').get(value,value)
    if field in ('dit','lora'):
        from catalog import lib
        m=lib.get(value)
        if m:return m['title']+' '+m['code']
    if isinstance(value,bool):return '开' if value else '关'
    return str(value) or '无'

class Desk:
    def __init__(self,s,start_general=False):
        self.s=s
        self.start_general=start_general
        self.session_started=time.time()
        self.task_rev=int(self.session_started*1000000)
        self.task_changes=deque(maxlen=1024)
        self.documents=project_files.Documents(self)
        self.segment_owner=None
        self.queue=[]
        self.task_waiters=set()
        self.task_changed=threading.Condition(s.lock)
        self.request_jobs={}
        self.decoding_chain=None
        self.loading_model=False
        self.changes={};self.replaying=False
        self.counter=0
        self.gpu={}
        self.system={}
        self.last_poll=time.monotonic()
        self.sync_times={}
        self.path=s.DATA/'workspace.json'
        if self.path.exists():
            self.db=json.loads(self.path.read_text(encoding='utf8'))
        else:
            initial='general' if start_general else 'local'
            self.db=dict(projects={initial:blank('普通模式' if start_general else '本地项目',gpu_blackwell(s))},current=initial,events=[],paused=False)
            for f in sorted(s.IN.iterdir(),key=lambda f:f.stat().st_mtime,reverse=True):
                for k,suffix in s.kinds.items():
                    if f.suffix in suffix and re.fullmatch(r'[a-f0-9]{32}\.[a-z0-9]+',f.name):
                        self.project['media'].append(dict(type=k,file=f.name,name=f.name[:8]+f.suffix))
        pro.initialize(s,self)
        if pro.compat.supports(s,'resident'):
            self.db.setdefault('engine',{}).setdefault('resident','serve')
        self.db.pop('manual',None)
        for pid,project in self.db['projects'].items():
            # Recover the origin of older hidden inputs where the event log still records it.
            origins={e['file']:e['what'] for e in reversed(self.db['events']) if e.get('pid')==pid and e.get('file') and e['what'] in ('载入参考','导入素材','加入素材库')}
            for m in project['media']:
                if m['file'] in project.get('hidden',[]) and origins.get(m['file'])=='载入参考':
                    m.setdefault('referenceOnly',True)
            project['draft'].setdefault('pro',{})
            project['draft'].setdefault('promptSlots',{})
            if 'inactiveDraft' in project:project['inactiveDraft']['draft'].setdefault('promptSlots',{})
            project['draft'].setdefault('spectral',False)
            project['draft'].setdefault('loraMode','branch')
            project['draft'].setdefault('forceAudio',False)
            project['draft'].setdefault('upscaleSource','')
            project['draft'].setdefault('upscaleModel','relayvsr')
            for k,v in sr.DEFAULTS.items():project['draft'].setdefault(k,v)
            if not project.get('deletedAt'):
                self.ensure_project_dirs(pid,migrate=True)
        self.sync_project_folder(self.db['current'],force=True)
        for j in sorted(s.history(),key=lambda entry:entry.get('start',0)):
            if j.get('requestId'):self.request_jobs[(j.get('pid','local'),j['requestId'])]=j['id']
            if j['status']=='queued' and j.get('argv'):
                try:
                    s.check(re.fullmatch(r'H3_[0-9a-f_]+',j['id']),'任务编号无效')
                    # Only the group worker can recreate the temporary guides
                    # and associate the result with its version after a restart.
                    s.check(not j.get('segment'),'请从分段记录继续任务')
                    j['argv']=s.build(j['params'],j['id'],s.scan(),s.job_dir(j))
                    j['argv'][-1]=str(s.job_dir(j)/pro.label_file(j))
                    j['cmd']=host.command_line(j['argv'])
                    self.queue.append(j)
                except (ValueError,KeyError,TypeError,OSError):
                    j.update(status='interrupted',end=time.time());s.persist(j)
            self.documents.observe(j)
        self.queue.sort(key=lambda j:j.get('position',1e6))
        if self.queue:self.db['paused']=True
        for pid,project in self.db['projects'].items():
            group=project.get('segments')
            if group and group.get('status') in ('preparing','rendering','merging'):
                # Persisted by the renderer just before the worker saved its take.
                job=self.documents.jobs.get(pid,{}).get(group.get('task'))
                complete=False
                if job and job['status']=='done' and not group.get('stop'):
                    import segments
                    saved=s.job_record(job['id'])
                    if saved and saved['status']=='done' and segments.record_take(group,saved):
                        complete=all(row['versions'] for row in group['parts'])
                group.update(status='done' if complete else 'paused',task=None,pause=False,repairing=False)
        self.documents.ready=True
        self.record('系统','工作台已连接',s.VERSION)
        threading.Thread(target=self.monitor,daemon=True).start()
    @property
    def project(self):return self.db['projects'][self.db['current']]
    def unique_project_dir_name(self,name,exclude=None):
        base=safe_segment(name,'project',limit=180)
        used={v.get('dir','').lower() for k,v in self.db['projects'].items() if k!=exclude and v.get('dir')}
        root=self.s.output_dir()
        cand=base;i=2
        while cand.lower() in used or ((root/cand).exists() and self.db['projects'].get(exclude,{}).get('dir')!=cand):
            cand=f'{base}_{i}';i+=1
        return cand
    def ensure_project_dirs(self,pid,migrate=False):
        project=self.db['projects'][pid]
        if pid=='general':
            base=self.s.DATA/'general'
            project.update(root=str(self.s.DATA),dir='general')
            assets=base/ASSETS_SUB
            dest=self.general_root()
            assets.mkdir(parents=True,exist_ok=True)
            if not dest.exists() and dest==self.s.OUT.parent/'output':
                dest.mkdir(exist_ok=True)
            return base,assets,dest
        out_root=self.s.output_dir()
        changed=False
        if not project.get('dir'):
            project['dir']=self.unique_project_dir_name(project.get('name',pid),exclude=pid)
            changed=True
        if not project.get('root'):
            project['root']=str(out_root)
            changed=True
        base_root=Path(project['root'])
        pdir=base_root/project['dir']
        adir=pdir/ASSETS_SUB
        odir=(pdir if project.get('portable') else out_root/project['dir'])/OUTPUTS_SUB
        if project.get('documentId') and (not pdir.is_dir() or ('directoryKey' in project and project['directoryKey']!=project_files.directory_key(pdir))):
            self.documents.warnings[pid]='项目目录已移动，请重新打开文件夹'
            return pdir,adir,odir
        try:
            for sub in (odir,*(adir/b for b in DEFAULT_BINS)):sub.mkdir(parents=True,exist_ok=True)
        except OSError:return pdir,adir,odir
        folders=project.setdefault('folders',[])
        for b in DEFAULT_BINS:
            if b not in folders:folders.append(b);changed=True
        if migrate:
            locs=project.setdefault('locations',{})
            for m in project['media']:
                if m.get('diskPath') or m['file'].startswith('H3_'):continue
                src=self.s.IN/m['file']
                if not src.is_file():continue
                folder=locs.get(m['file'],m.get('folder',''))
                tdir=(adir/folder) if folder else adir
                try:
                    tdir.mkdir(parents=True,exist_ok=True)
                    if not tdir.resolve().is_relative_to(adir.resolve()):continue
                    ext=src.suffix.lower()
                    dst=unique_path(tdir,safe_filename(m.get('name',m['file']),ext))
                    shutil.copy2(src,dst)
                    m['diskPath']=dst.relative_to(adir).as_posix()
                    m['name']=dst.name
                    changed=True
                except OSError:continue
        if changed and self.documents.ready:self.save()
        return pdir,adir,odir
    def project_dir(self,pid=None):
        return self.ensure_project_dirs(pid or self.db['current'])[0]
    def assets_dir(self,pid=None):
        return self.ensure_project_dirs(pid or self.db['current'])[1]
    def general_root(self):
        return Path(self.db.get('generalOutput') or self.s.OUT.parent/'output')
    def output_plan(self,pid,p,key,files):
        base=self.outputs_dir(pid)
        if pid!='general':return base,p
        self.s.check(base.is_dir() and base.resolve()==base,'输出目录不可用')
        tool=p.get('pro',{}).get('tool')
        dit=p.get('dit','')
        model=Path(str(files.get(dit,{}).get('name') or dit or 'MiniMax-H3')).stem
        category='MiniMax-H3'
        if tool=='ideogram':
            category='Ideogram'
            model=Path(p['pro'].get('checkpoint') or 'Ideogram4.6').stem
            if re.fullmatch('ideogram_4.6_(?:int8|bf16)(?:_convrot)?',model,re.I):model='Ideogram4.6'
        elif p.get('mode') in self.s.UPSCALERS or tool in ('seed','relay'):
            family=p['mode'] if p.get('mode') in self.s.UPSCALERS else tool
            category='RelayVSR' if family.startswith('relay') else 'SeedVR2'
            model={'seedvr2-7b':'SeedVR2-7B','seedvr2-3b':'SeedVR2-3B'}.get(family,category)
        elif tool=='image':
            model=Path(p['pro'].get('checkpoint') or 'H3-Image').stem
        elif dit in ('sing','sing2'):
            model='Singularity-V1.3' if dit=='sing' else 'Singularity-V2'
        day=key[3:11]
        fields={'category':category,'model':safe_segment(model,limit=76).replace('{','_').replace('}','_'),
                'date':day,'day':day[:4]+'-'+day[4:6]+'-'+day[6:]}
        def render(t):
            for k,v in fields.items():t=t.replace('{'+k+'}',v)
            return t
        dest=base
        for part in self.db.get('generalFolders','{category}/{day}').split('/'):
            dest=dest/safe_segment(render(part),limit=90)
            self.s.check(dest.resolve()==dest,'输出目录无效')
            dest.mkdir(exist_ok=True)
        naming=render(self.db.get('generalName','{model}_{date}_{seq}'))
        return dest,dict(p,engine=dict(p.get('engine',{}),name=naming))
    def outputs_dir(self,pid=None):
        return self.ensure_project_dirs(pid or self.db['current'])[2]
    def resolve_asset(self,file_id):
        order=[self.db['current']]+[k for k in self.db['projects'] if k!=self.db['current']]
        for pid in order:
            proj=self.db['projects'].get(pid)
            if not proj:continue
            m=next((x for x in proj['media'] if x['file']==file_id and x.get('diskPath')),None)
            if not m:continue
            roots=dict.fromkeys([Path(proj['root']) if proj.get('root') else self.s.output_dir(),self.s.output_dir(),self.s.OUT])
            for root in roots:
                adir=root/proj.get('dir','')/ASSETS_SUB
                try:
                    cand=adir/m['diskPath']
                    if cand.is_file() and not cand.is_symlink() and cand.resolve(strict=True).is_relative_to(adir.resolve(strict=True)):
                        return cand
                except OSError:continue
        return None
    def save_upload(self,pid,folder,original,ext,writer,who,reference_only=False):
        adir=self.assets_dir(pid)
        self.s.check(adir.is_dir() and pid not in self.documents.warnings,'项目已移动，请重新打开文件夹')
        tdir=(adir/folder) if folder else adir
        tdir.mkdir(parents=True,exist_ok=True)
        self.s.check(tdir.resolve().is_relative_to(adir.resolve()),'目标目录无效')
        # Keep the slow transfer out of the queue lock and out of the asset scan.
        pending=tempfile.NamedTemporaryFile(dir=tdir,prefix='.tela-upload-',delete=False)
        temp=Path(pending.name)
        try:
            with pending as fp:writer(fp)
            with self.s.lock:
                project=self.db['projects'].get(pid)
                self.s.check(project and not project.get('deletedAt') and self.assets_dir(pid)==adir
                             and pid not in self.documents.warnings and tdir.resolve().is_relative_to(adir.resolve()),
                             '项目已移动，请重新打开文件夹')
                while True:
                    dst=unique_path(tdir,safe_filename(original,ext))
                    try:
                        if os.name=='nt':temp.rename(dst)  # refuses an existing destination
                        else:
                            try:os.link(temp,dst)
                            except FileExistsError:raise
                            except OSError:
                                # Filesystems without hard links still require exclusive creation.
                                with temp.open('rb') as src,dst.open('xb') as out:
                                    try:shutil.copyfileobj(src,out)
                                    except Exception:
                                        dst.unlink(missing_ok=True)
                                        raise
                        break
                    except FileExistsError:continue
                kind=next(k for k,v in self.s.kinds.items() if ext in v)
                asset=dict(file=secrets.token_hex(16)+ext,name=dst.name,type=kind,diskPath=dst.relative_to(adir).as_posix())
                if folder:asset['folder']=folder
                self.uploaded(pid,who,asset,reference_only)
                return asset
        finally:temp.unlink(missing_ok=True)
    def sync_project_folder(self,pid=None,force=False):
        pid=pid or self.db['current']
        now=time.monotonic()
        if not force and now-self.sync_times.get(pid,0)<2.0:return
        self.sync_times[pid]=now
        proj=self.db['projects'].get(pid)
        if not proj or proj.get('deletedAt'):return
        adir=self.assets_dir(pid)
        if not adir.is_dir() or pid in self.documents.warnings:return
        try:adir_res=adir.resolve(strict=True)
        except OSError:return
        ext_map={ext:kind for kind,exts in self.s.kinds.items() for ext in exts}
        known={m['diskPath']:m for m in proj['media'] if m.get('diskPath')}
        used_ids={m['file'] for m in proj['media']}
        folders=proj.setdefault('folders',[])
        locs=proj.setdefault('locations',{})
        seen_paths=set()
        changed=False
        for cur,dirs,files in os.walk(adir_res):
            cur_p=Path(cur)
            try:rel_dir=cur_p.relative_to(adir_res)
            except ValueError:continue
            dirs[:]=[d for d in dirs if not d.startswith('.') and not (cur_p/d).is_symlink()]
            folder_str='' if rel_dir==Path('.') else rel_dir.as_posix()
            if folder_str and not any(f==folder_str or f.startswith(folder_str+'/') for f in folders):
                try:self.validate_folder(folder_str);folders.append(folder_str);changed=True
                except ValueError:dirs[:]=[];continue
            for fn in sorted(files):
                if fn.startswith('.'):continue
                fp=cur_p/fn
                ext=fp.suffix.lower()
                if ext not in ext_map or fp.is_symlink():continue
                if ext=='.safetensors' and rel_dir.joinpath(fn).as_posix() not in known:
                    try:self.s.latent_chain.inspect_file(fp)
                    except (ValueError,OSError):continue
                try:
                    st=fp.stat()
                    if not st.st_size:continue
                except OSError:continue
                rel=(rel_dir/fn).as_posix() if folder_str else fn
                seen_paths.add(rel)
                if rel in known:
                    m=known[rel]
                    if m.get('name')!=fn:m['name']=fn;changed=True
                    continue
                fid=hashlib.sha256((pid+':'+rel).encode('utf8')).hexdigest()[:32]+ext
                if fid in used_ids:fid=secrets.token_hex(16)+ext
                used_ids.add(fid)
                asset=dict(file=fid,name=fn,type=ext_map[ext],diskPath=rel,time=st.st_mtime)
                if folder_str:asset['folder']=folder_str
                proj['media'].insert(0,asset)
                locs[fid]=folder_str
                changed=True
        missing=[m for m in proj['media'] if m.get('diskPath') and m['diskPath'] not in seen_paths]
        if missing:
            gone={m['file'] for m in missing}
            proj['media']=[m for m in proj['media'] if m['file'] not in gone]
            if 'hidden' in proj:proj['hidden']=[f for f in proj['hidden'] if f not in gone]
            for f in gone:locs.pop(f,None)
            changed=True
        if changed:
            self.counter+=1
            self.save()
    def save(self):
        self.notify_tasks()
        self.documents.save()
        t=self.path.with_suffix('.tmp')
        t.write_text(json.dumps(self.db,ensure_ascii=False),encoding='utf8')
        t.replace(self.path)
        agent_bridge.notify(self)
    def record(self,who,what,detail='',pid=None,**meta):
        self.counter+=1
        self.db['events'].insert(0,dict(at=time.time(),pid=pid or self.db['current'],who=who,what=what,detail=detail,**meta))
        self.save()
    def monitor(self):
        previous=host.cpu_times()
        while True:
            active=self.s.active
            if active or time.monotonic()-self.last_poll<30:
                gpu=host.gpu_sample()
                current=host.cpu_times()
                sample=host.system_sample(previous,current)
                previous=current
                with self.s.lock:
                    self.gpu,self.system=gpu,sample
                    # Save only a low-water mark, and only for the same render.
                    # No task writes or UI history refreshes on every sample.
                    if active and active is self.s.active and 'available' in sample:
                        free=sample['available']
                        active['minAvailableMiB']=min(free,active.get('minAvailableMiB',free))
                agent_bridge.notify(self)
                time.sleep(3 if active else 6)
            else:
                previous=None
                time.sleep(5)
    def job(self,pid,key):
        if not isinstance(key,str) or key not in self.documents.jobs.get(pid,{}):return None
        job=self.s.job_record(key)
        if job and job.get('pid','local')==pid:return job
    def output_job(self,pid,name):
        if not isinstance(name,str):return None
        job=self.job(pid,name.partition('.')[0])
        if job and job['status']=='done' and pro.target(job['params'],job['id'])==name:return job
    def history(self,include_cleared=False,pid=None):
        # Legacy list clients. Filter IDs before opening any per-job files.
        with self.s.lock:
            records=[]
            for owner,index in self.documents.jobs.items():
                if pid is not None and pid!=owner:continue
                project=self.db['projects'].get(owner)
                if not project or project.get('deletedAt'):continue
                hidden=set(self.db.get('clearedHistory',{}).get(owner,()))
                for key in index:
                    if key in hidden:
                        if include_cleared:
                            records.append(dict(project_files.cleared_job(index[key]),pid=owner,cleared=True))
                        continue
                    job=self.job(owner,key)
                    if job:records.append(job)
            return sorted(records,key=lambda j:j['id'],reverse=True)
    def task_updated(self,pid,key):
        self.task_rev+=1
        self.task_changes.append((pid,key))
    def task_page(self,pid,since=None):
        """Current project and cross-project queue. Slow clients can rebase."""
        with self.s.lock:
            project=self.db['projects'].get(pid)
            self.s.check(project and not project.get('deletedAt'),'项目不可用')
            delta=self.task_rev-since if since is not None else -1
            reset=not 0<=delta<=len(self.task_changes)
            result=dict(rev=self.task_rev,reset=reset,items=[],removed=[],notices=[])
            if not delta:return result
            hidden=set(self.db.get('clearedHistory',{}).get(pid,()))
            index=self.documents.jobs.get(pid,{})
            linked=None
            if reset:
                keys={(pid,key) for key in index if key not in hidden}
                if hidden:
                    linked=project_files.linked_jobs(project)
                    keys.update((pid,key) for key in linked & hidden)
                keys.update((j['pid'],j['id']) for j in [self.s.active,*self.queue] if j and 'mergeSlot' not in j)
            else:
                from itertools import islice
                keys=set(islice(reversed(self.task_changes),delta))
            for owner,key in sorted(keys,key=lambda v:v[1],reverse=True):
                job=None
                if owner!=pid:
                    other=self.documents.jobs.get(owner,{}).get(key,{})
                    if other.get('status') in ('queued','running'):job=self.job(owner,key)
                    elif other.get('status')=='done' and key not in self.db.get('clearedHistory',{}).get(owner,()):
                        result['notices'].append(dict(id=key,status='done',end=other.get('end'),pid=owner))
                elif key in hidden:
                    if linked is None:linked=project_files.linked_jobs(project)
                    if key in linked and key in index:
                        job=dict(project_files.cleared_job(index[key]),pid=pid,cleared=True)
                else:job=self.job(pid,key)
                if job:result['items'].append(job)
                elif not reset:result['removed'].append(key)
            return result
    def notify_tasks(self):
        # Job/segment transitions only. GPU telemetry does not wake MCP clients.
        with self.task_changed:
            self.task_changed.notify_all()
            for event in self.task_waiters:event.set()

    def job_in_progress(self,key):
        for j in (self.s.active,self.decoding_chain):
            if j and j['id']==key:return j
        return next((j for j in self.queue if j['id']==key),None)

    def agent_status(self,pid=None):
        with self.s.lock:
            # A wait follows its job even if another client switches projects.
            owner=pid or self.db['current']
            project=self.db['projects'].get(owner)
            self.s.check(project and not project.get('deletedAt'),'项目不可用')
            group=project.get('segments') or {}
            running=self.running_info() or {}
            if pid and running.get('pid')!=pid:running={}
            return dict(pid=owner,rev=project['rev'],name=project['name'],resident=runtime.loaded(),
                running={k:running[k] for k in ('id','pid','label','stage') if k in running},
                queue=[j['id'] for j in self.queue if not pid or j.get('pid','local')==pid],paused=self.db['paused'],
                segments=agent_tasks.group_summary(group))

    def running_info(self):
        s=self.s
        a=s.active
        running=self.decoding_chain
        if a:
            params=a.get('params') or {}
            log=s.tail(a['id'])
            stage='正在装载模型' if log else '准备中'
            # A ready HTTP service can still be waiting for its first request.
            if re.search(r'(?m)^(?:serve pid=\d+ reuse=[01]|ideogram pid=\d+ reuse=1)$',log):
                stage=runtime.image_stage(a['id']) or '生成中'
            for code,txt in [('text_encoder prefix','编码提示词'),('dit_stream','采样'),('decode video','解码'),('stages prompt','导出')]:
                if code in log:stage=txt
            if params.get('mode') in s.UPSCALERS:stage='超分 ×'+str(params.get('scale',2))
            if params.get('mode')=='decode':stage='导出' if params.get('decodeFormat')=='safetensors' else '解码'
            if stage not in ('导出','解码'):stage=pro.progress(log,a['start']) or stage
            pct=re.findall(r'serve (\d+)%',log)
            if pct:stage='生成中 '+pct[-1]+'%'
            packet=runtime.frame
            seq=packet[1] if packet and packet[0]==a['id'] else 0
            argv=a.get('argv',[])
            enabled='--preview' in argv and argv[argv.index('--preview')+1]!='off'
            if a.get('cancel'):
                stage='等待引擎结束' if s.process is not None and s.process is runtime.worker else '正在取消'
                if pct:stage+=' '+pct[-1]+'%'
            running=dict(cancelling=bool(a.get('cancel')),mode=params.get('mode',''),tool=(params.get('pro') or {}).get('tool',''),preview=seq,previewEnabled=enabled,id=a['id'],start=a['start'],stage=stage,log=log,who=a['who'],label=a['label'],pid=a['pid'])
        return running

    def project_names(self):
        return {k:v['name'] for k,v in sorted(self.db['projects'].items(),
                key=lambda item:self.db.get('lastOpened',{}).get(item[0],0),reverse=True) if not v.get('deletedAt')}

    def snapshot(self,event_limit=None):
        s=self.s
        self.last_poll=time.monotonic()
        with s.lock:
            pid=self.db['current']
            self.sync_project_folder(pid)
            running=self.running_info()
            events=(e for e in self.db['events'] if e['pid']==pid)
            if event_limit is not None:
                from itertools import islice
                events=list(islice(events,event_limit+1))
                more=len(events)>event_limit
                events=events[:event_limit]
            else:
                events=list(events)
                more=False
            return copy.deepcopy(dict(engine=self.db.get("engine",{}),resident=runtime.loaded(),loadingModel=self.loading_model,project=self.project,pid=pid,projects=self.project_names(),
                deletedTimes={k:v['deletedAt'] for k,v in self.db['projects'].items() if v.get('deletedAt')},
                archived=[k for k,v in self.db["projects"].items() if v.get("archived")],deletedProjects={k:v['name'] for k,v in self.db['projects'].items() if v.get('deletedAt')},
                events=events,moreEvents=more,paused=self.db['paused'],
                running=running,queue=[dict(id=j['id'],who=j['who'],label=j['label'],pid=j['pid'],**({'mergeSlot':True} if 'mergeSlot' in j else {})) for j in self.queue],
                gpu=self.gpu,system=self.system,seq=self.counter,clock=time.time(),sessionStarted=self.session_started,outputs=str(self.db.get('outputDir') or s.OUT),projectDir=str(self.project_dir(pid)),projectWarning=self.documents.warnings.get(pid,''),
                generalOutput=str(self.general_root()),generalDefault=str(s.OUT.parent/'output'),
                generalName=self.db.get('generalName','{model}_{date}_{seq}'),generalFolders=self.db.get('generalFolders','{category}/{day}'),
                taskRev=self.task_rev,historyRev=len(self.db.get('clearedHistory',{}).get(pid,[]))))
    def set_output(self,p,who,target):
        s=self.s
        with s.lock:
            self.ensure(p,who)
            if self.db['current']=='general':
                s.check(p.get('base')==str(self.general_root()),'输出目录已变更，请重新打开设置')
                folders=p.get('folders',self.db.get('generalFolders','{category}/{day}')).strip().replace('\\','/')
                template=p.get('template',self.db.get('generalName','{model}_{date}_{seq}')).strip()
                parts=folders.split('/')
                s.check(1<=len(parts)<=5 and all(v and safe_segment(v)==v for v in parts),'子目录格式无效')
                s.check(template and safe_segment(template,limit=100)==template,'文件命名格式无效')
                for value in parts+[template]:
                    rest=re.sub(r'\{(category|model|date|day)\}','',value)
                    if value==template:rest=rest.replace('{seq}','').replace('{seed}','').replace('{id}','')
                    s.check('{' not in rest and '}' not in rest,'命名变量无效')
                self.db.update(generalOutput=str(target),generalFolders=folders,generalName=template)
                self.record(who,'输出目录',str(target))
                return self.snapshot()
            s.check(p.get('base')==str(s.output_dir()),'输出目录已变更，请重新打开设置')
            previous=self.db.get('outputDir')
            if target!=s.output_dir():
                if target==s.OUT:self.db.pop('outputDir',None)
                else:self.db['outputDir']=str(target)
                try:
                    self.ensure_project_dirs(self.db['current'])
                    self.record(who,'项目根目录',str(target))
                except OSError:
                    if previous:self.db['outputDir']=previous
                    else:self.db.pop('outputDir',None)
                    raise
            return self.snapshot()
    def load_model(self,p,who):
        s=self.s
        with s.lock:
            self.ensure(p,who)
            pid=self.db['current']
            s.check(p.get('rev')==self.project['rev'],'项目已变化，请刷新')
            s.check(not self.loading_model and not s.active and not self.queue and not self.decoding_chain,'请在队列空闲时加载模型')
            s.check(not runtime.loaded(),'模型已装载')
            draft=copy.deepcopy(self.project['draft'])
            draft['engine']=pro.render_engine(draft,self.db.get('engine',{}))
            s.check(draft['engine'].get('resident')=='serve','请在服务设置中选择保留模型')
            args=pro.load_args(s,draft)
            job=dict(params=draft,argv=args)
            self.loading_model=True
        # The HTTP handler waits, but the editor, notifications and queue stay live.
        ready=False
        try:
            with s.lock:self.record(who,'正在装载模型',pid=pid)
            runtime.preload(s,job,args)
            ready=True
        finally:
            with s.lock:
                self.loading_model=False
                try:self.record(who,'模型已装载' if ready else '模型加载失败',pid=pid)
                finally:self.dispatch()
        return self.snapshot()

    def dispatch(self):
        s=self.s
        if s.active or self.loading_model or getattr(self,'decoding_chain',False) or self.db['paused'] or not self.queue:return
        j=self.queue.pop(0)
        if 'mergeSlot' in j:
            # The segment worker owns the inputs and the final job record.
            self.decoding_chain=dict(id=j['id'],pid=j['pid'],who=j['who'],label=j['label'],
                mergeSlot=True,mode='decode',start=time.time(),stage='连续解码',preview=0,previewEnabled=False,log='')
            self.db['projects'][j['pid']]['segments']['task']=None
            self.notify_tasks()
            j['mergeSlot'].set()
            return
        j.update(start=time.time(),status='running',started=True)
        s.active=j
        s.persist(j)
        self.record(j['who'],'开始渲染',j['label'],j['pid'],job=j['id'])
        threading.Thread(target=s.run,args=(j,j['argv']),daemon=True).start()
    def finished(self,j):
        self.record('Tela',dict(done='渲染完成',error='渲染失败',cancelled='已取消').get(j['status'],'任务结束'),j['label'],j['pid'],job=j['id'])
        self.dispatch()
    def ensure(self,p,who):
        self.s.check(p.get('pid',self.db['current'])==self.db['current'],'项目已切换，请重新操作')
    def move_assets(self,updates,old='',target=''):
        # Only move managed files. Linked render outputs keep their output paths.
        s=self.s
        pid=self.db['current']
        root=self.assets_dir(pid)
        s.check(root.is_dir() and pid not in self.documents.warnings and root.resolve()==root,'素材目录不可用')
        def checked(folder):
            if not folder:return root
            self.validate_folder(folder)
            s.check(all(safe_segment(x,limit=96)==x for x in folder.split('/')),'文件夹名称无效')
            path=root/folder
            s.check(path.resolve()==path and path.is_relative_to(root),'文件夹路径无效')
            return path
        old_dir=checked(old) if old else None
        if old_dir and target:
            dest=checked(target)
            s.check(not dest.is_relative_to(old_dir),'不能移入自身目录')
        moves=[]
        reserved=set()
        for asset in self.project['media']:
            fid=asset['file']
            if fid not in updates:continue
            folder=updates[fid]
            dest=checked(folder)
            if not asset.get('diskPath'):continue
            src=root/asset['diskPath']
            s.check(src.is_file() and src.resolve()==src and src.is_relative_to(root) and not src.is_symlink(),'素材路径已变化')
            if src.parent==dest:continue
            dst=dest/src.name
            i=2
            while dst.exists() or dst in reserved:
                dst=dest/f'{src.stem} ({i}){src.suffix}';i+=1
            reserved.add(dst)
            moves.append((asset,src,dst))
        busy=self.queue+([s.active] if s.active else [])
        for job in busy:
            if job.get('pid','local')!=pid:continue
            params=json.dumps(job.get('params',{}))
            s.check(not any(m['file'] in params for m,_,_ in moves),'素材正在被任务使用')
        if old_dir and old_dir.exists():
            tracked={src for _,src,_ in moves}
            for child in old_dir.rglob('*'):
                s.check(child.resolve()==child and not child.is_symlink() and (child.is_dir() or child in tracked),'目录包含未管理文件，无法移动或删除')
        moved=[]
        try:
            if target:checked(target).mkdir(parents=True,exist_ok=True)
            for asset,src,dst in moves:
                dst.parent.mkdir(parents=True,exist_ok=True)
                s.check(not dst.exists() and dst.parent.resolve()==dst.parent,'目标路径已变化')
                src.rename(dst)
                moved.append((src,dst))
            if old_dir and old_dir.is_dir():
                for child in sorted(old_dir.rglob('*'),key=lambda p:len(p.parts),reverse=True):
                    if child.is_dir():child.rmdir()
                old_dir.rmdir()
        except Exception:
            for src,dst in reversed(moved):
                src.parent.mkdir(parents=True,exist_ok=True)
                if not src.exists():dst.rename(src)
            raise
        for asset,src,dst in moves:
            asset.update(diskPath=dst.relative_to(root).as_posix(),name=dst.name)
        for asset in self.project['media']:
            if asset['file'] in updates:asset['folder']=updates[asset['file']]
        self.project.setdefault('locations',{}).update(updates)
    def validate_folder(self,name):
        self.s.check(isinstance(name,str) and bool(name)
            and all(0<len(v)<=96 and v.strip() and v not in ('.','..') and not re.search(r'[\\:\x00-\x1f]',v) for v in name.split('/')),
            '文件夹名称或层级无效')
    def clear_history(self,p,who):
        s=self.s
        pid=self.db['current']
        ids=p.get('ids')
        recycle=p.get('recycleIds',[])
        s.check(p.get('pid')==pid and isinstance(ids,list) and ids and
                all(isinstance(i,str) for i in ids),'请选择当前项目的生成记录')
        s.check(isinstance(recycle,list) and all(isinstance(i,str) for i in recycle)
                and set(recycle)<=set(ids),'请选择需要回收的成片')
        records={key:self.job(pid,key) for key in set(ids)}
        s.check(all(j and j['status'] in ('done','error','cancelled','interrupted','missing')
                    for j in records.values()),'任务状态已变化，请刷新生成记录')
        groups=self.db.setdefault('clearedHistory',{})
        hidden=set(groups.get(pid,[]))
        added=set(ids)-hidden
        requested=set(recycle)
        s.check(all(records[i]['status']=='done' and i in added and re.fullmatch(r'H3_[0-9a-f_]+',i)
                    for i in requested),'视频状态已变化，请刷新生成记录')
        result=dict(recycled=0,protected=0,failed=0,cleared=0)
        if requested:
            from recycle import recycle_outputs
            # Protect the actual inputs, including those of queued and running jobs.
            used=set()
            for params in ([v['draft'] for v in self.db['projects'].values()]+
                           [v.get('inactiveDraft',{}).get('draft',{}) for v in self.db['projects'].values()]+
                           [j.get('params',{}) for j in self.queue+([s.active] if s.active else [])]):
                used.update(params.get(k) for k in ('first','last','source','upscaleSource') if isinstance(params.get(k),str))
                used.update(f for f in params.get('pro',{}).values() if isinstance(f,str))
                for rows in (params.get('pro',{}).get('extendSources',[]),params.get('refs',[]),params.get('decodeInputs',[])):
                    used.update(r['file'] for r in rows if isinstance(r,dict) and isinstance(r.get('file'),str))
            for other_id,project in self.db['projects'].items():
                if other_id!=pid:used.update(m['file'] for m in project['media'])
                used.update(project_files.segment_outputs(project))
            names={key:pro.target(records[key]['params'],key) for key in requested}
            targets={}
            for ident in requested:
                name=names[ident]
                if name in used:
                    result['protected']+=1
                    continue
                # Never take a filesystem path from a client or from a job command.
                path=s.clip_path(name)
                s.check(path.is_file() and not project_files.linked(path) and path.resolve(strict=True)==path.absolute(),'成片路径已变化，操作已停止')
                targets[ident]=path
            if targets:
                try:recycle_outputs(list(targets.values()))
                except OSError:pass  # A batch may have partially completed. Check each original.
            removed=set()
            for ident,path in targets.items():
                try:path.lstat()
                except FileNotFoundError:removed.add(ident)
                except OSError:pass
            result.update(recycled=len(removed),failed=len(targets)-len(removed))
            added-=requested-removed
            if removed:
                files={names[i] for i in removed}
                proj=self.project
                proj['media']=[m for m in proj['media'] if m['file'] not in files]
                if 'hidden' in proj:proj['hidden']=[f for f in proj['hidden'] if f not in files]
                for f in files:proj.get('locations',{}).pop(f,None)
                for draft in (proj['draft'],proj.get('inactiveDraft',{}).get('draft',{})):
                    if draft.get('view') in files:
                        draft['view']=''
                        proj['rev']+=1
        if added:
            groups[pid]=sorted(hidden|added)
            for key in added:self.task_updated(pid,key)
            result['cleared']=len(added)
            detail=f"已回收 {result['recycled']} 个文件" if result['recycled'] else '文件已保留'
            self.record(who,'清除生成记录',str(len(added))+' 条 '+detail)
        return dict(self.snapshot(),clearResult=result)
    def project_action(self,p,who):
        s=self.s
        projects=self.db['projects']
        current=self.db['current']
        op=p['act']
        if getattr(self,'segment_owner',None) and op in ('delete','purge','rename'):
            s.check(p.get('target',current)!=self.segment_owner,'请先停止分段任务')
        if op in ('new','rename'):
            name=p['name'].strip() if isinstance(p.get('name'),str) else ''
            s.check(name and '\0' not in name,'请输入有效的项目名称')
        if op=='new':
            uid=secrets.token_hex(6)
            projects[uid]=blank(name,gpu_blackwell(s))
            self.db.setdefault('lastOpened',{})[uid]=time.time()
            self.db['current']=uid
            self.ensure_project_dirs(uid)
            self.record(who,'新建项目',name)
            return
        target=p.get('target',current if op=='rename' else None)
        if op=='switch' and target=='general' and target not in projects:
            projects[target]=blank('普通模式',gpu_blackwell(s))
        s.check(isinstance(target,str) and target in projects,'项目不存在')
        s.check(target!='general' or op=='switch','普通模式不支持项目管理操作')
        project=projects[target]
        if op in ('delete','purge'):
            s.check(p.get('pid')==current,'请指定当前项目')
            s.check(not any(j.get('pid','local')==target for j in self.queue+([s.active] if s.active else [])),
                    '项目还有排队或运行中的任务，请先完成或取消任务')
        if op=='purge':
            s.check(p.get('confirm') is True and target!=current and project.get('deletedAt')
                    and p.get('deletedAt')==project['deletedAt'] and p.get('expectedName')==project['name'],
                    '请重新确认要彻底删除的项目')
            s.check(type(p.get('recycleFolder',False))==bool,'无效的回收选项')
            if p.get('recycleFolder'):self.documents.recycle(p)
            elif project.get('documentId'):
                # Tag older local records before detaching so a later open can
                # distinguish them from unrelated jobs with the same ID.
                for key in self.documents.jobs.get(target,{}):
                    meta=s.JOBS/(key+'.json')
                    if not meta.is_file():continue
                    old=json.loads(meta.read_bytes())
                    if old.get('pid','local')==target and not old.get('documentId'):s.persist(old)
            previous=copy.deepcopy(self.db)
            del projects[target]
            self.db.get('lastOpened',{}).pop(target,None)
            self.db.get('clearedHistory',{}).pop(target,None)
            self.db['events']=[event for event in self.db['events'] if event.get('pid')!=target]
            try:self.record(who,'彻底删除项目')
            except OSError:
                self.db=previous
                raise
            self.changes.pop(target,None)
            self.documents.saved.pop(target,None)
            self.documents.jobs.pop(target,None)
            self.documents.refmods={entry for entry in self.documents.refmods if entry[0]!=target}
            self.documents.warnings.pop(target,None)
            return
        if op=='restore':
            s.check(project.get('deletedAt'),'项目已恢复')
            del project['deletedAt']
            self.ensure_project_dirs(target,migrate=True)
            self.record(who,'恢复项目',project['name'])
            return
        s.check(not project.get('deletedAt'),'项目已删除，请先恢复')
        s.check(p.get('expectedName',project['name'])==project['name'],'项目名称已变更，请重新打开项目列表')
        if op=='switch':
            self.db['current']=target
            self.db.setdefault('lastOpened',{})[target]=time.time()
            self.ensure_project_dirs(target)
            self.sync_project_folder(target,force=True)
            self.record(who,'切换项目',project['name'])
        elif op=='rename':
            old_dir=project.get('dir')
            project['name']=name
            if old_dir and target not in self.documents.warnings and not any(j.get('pid','local')==target for j in self.queue+([s.active] if s.active else [])):
                new_dir=self.unique_project_dir_name(name,exclude=target)
                root=Path(project.get('root') or s.output_dir())
                old_path,new_path=root/old_dir,root/new_dir
                if new_dir!=old_dir and old_path.is_dir() and not new_path.exists():
                    try:
                        old_path.rename(new_path)
                        project['dir']=new_dir
                        old_out=str((old_path/OUTPUTS_SUB).resolve())
                        new_out=str((new_path/OUTPUTS_SUB).resolve())
                        for jf in s.JOBS.glob('H3_*.json'):
                            try:
                                jd=json.loads(jf.read_text(encoding='utf8'))
                                if jd.get('pid','local')==target and jd.get('outputDir') and Path(jd['outputDir']).resolve().is_relative_to(old_out):
                                    jd['outputDir']=str(Path(new_out)/Path(jd['outputDir']).resolve().relative_to(old_out))
                                    s.persist(jd)
                            except (OSError,ValueError):continue
                    except OSError:pass
            self.record(who,'项目更名',name,target)
        elif op=='delete':
            if target==current:
                if self.start_general and 'general' not in projects:
                    projects['general']=blank('普通模式',gpu_blackwell(s))
                    self.ensure_project_dirs('general')
                next_id='general' if self.start_general else next((k for k,v in projects.items() if k!=target and not v.get('deletedAt')),None)
                if next_id is None:
                    next_id=secrets.token_hex(6)
                    projects[next_id]=blank('未命名项目',gpu_blackwell(s))
                    self.ensure_project_dirs(next_id)
                self.db['current']=next_id
            # Keep project identity, draft, asset links, and history intact for restore.
            project['deletedAt']=time.time()
            self.record(who,'删除项目',project['name'])
        else:raise ValueError('操作无效')
    def action(self,path,p,who,*,validate_only=False):
        s=self.s
        with s.lock:
            self.ensure(p,who)
            proj=self.project
            d=proj['draft']
            pid=self.db['current']
            if path=='copy-result':
                target=p.get('target')
                dest=self.db['projects'].get(target)
                s.check(pid=='general' and target!='general' and dest and not dest.get('deletedAt') and target not in self.documents.warnings,'请选择有效项目')
                job=self.job(pid,p.get('job'))
                s.check(job and job['status']=='done' and job['id'] not in self.db.get('clearedHistory',{}).get(pid,())
                        and pro.extension(job['params']) in ('.mp4','.png','.wav'),'请选择有效作品')
                source=s.clip_path(pro.target(job['params'],job['id']))
                s.check(source.is_file() and source.resolve()==source,'文件不可用')
                with source.open('rb') as inp:
                    self.save_upload(target,'',source.name,source.suffix,lambda out:shutil.copyfileobj(inp,out),who)
            elif path=='project':
                self.project_action(p,who)
            elif path=='clear-history':
                return self.clear_history(p,who)
            elif path=='library':
                file=p.get('file')
                op=p.get('act')
                s.check(op in ('remove','restore') and isinstance(file,str) and file,'素材操作无效')
                asset=next((m for m in proj['media'] if m['file']==file),None)
                if not asset:
                    job=self.output_job(pid,file)
                    if job:
                        asset=dict(file=file,name=job.get('label') or file,type={'.png':'image','.wav':'audio','.mp4':'video'}[Path(file).suffix],time=time.time())
                        if op=='restore':
                            proj['media'].insert(0,asset)
                            if file not in proj.get('hidden',[]):
                                self.record(who,'加入素材库',asset['name'],file=file)
                s.check(asset is not None,'当前项目没有此素材')
                hidden=proj.setdefault('hidden',[])
                if op=='remove' and file not in hidden:
                    hidden.insert(0,file)
                    if d['view']==file:
                        d['view']=''
                        proj['rev']+=1
                    self.record(who,'移出素材库',asset.get('name') or asset.get('label') or file)
                elif op=='restore' and file in hidden:
                    hidden.remove(file)
                    asset['referenceOnly']=False
                    self.record(who,'加入素材库',asset.get('name') or file,file=file)
            elif path=='bins':
                folder=p.get('folder','')
                file=p.get('file')
                if folder or not file:self.validate_folder(folder)
                folders=proj.setdefault('folders',[])
                adir=self.assets_dir(pid)
                s.check(adir.is_dir() and pid not in self.documents.warnings,'项目已移动，请重新打开文件夹')
                asset=None
                if file:
                    asset=next((m for m in proj['media'] if m['file']==file),None)
                    s.check(asset is not None,'当前项目没有此素材')
                    if p.get('displayName'):
                        new_name=p['displayName'].strip()
                        s.check(0<len(new_name)<=180 and not re.search(r'[\\/\x00-\x1f]',new_name),'素材名称无效')
                if folder:
                    tdir=adir/folder
                    tdir.mkdir(parents=True,exist_ok=True)
                    s.check(tdir.resolve().is_relative_to(adir.resolve()),'文件夹路径无效')
                if asset is not None:
                    new_name=asset['name']
                    if p.get('displayName'):
                        new_name=p['displayName'].strip()
                        asset['name']=new_name
                    if not asset['file'].startswith('H3_'):
                        src=self.resolve_asset(file) if asset.get('diskPath') else (s.IN/file)
                        if src and src.is_file():
                            tdir=(adir/folder) if folder else adir
                            tdir.mkdir(parents=True,exist_ok=True)
                            ext=src.suffix.lower()
                            target_name=safe_filename(new_name,ext)
                            dst=tdir/target_name
                            try:
                                if src.resolve()!=dst.resolve():
                                    dst=unique_path(tdir,target_name)
                                    if asset.get('diskPath'):src.replace(dst)
                                    else:shutil.copy2(src,dst)
                                asset['diskPath']=dst.relative_to(adir).as_posix()
                                asset['name']=dst.name
                            except OSError:pass
                    if folder:asset['folder']=folder
                    else:asset.pop('folder',None)
                    proj.setdefault('locations',{})[file]=folder
                if folder and folder not in folders:folders.append(folder)
                name=next((a['name'] for a in proj['media'] if a['file']==file),'')
                self.record(who,'移动素材' if file else '新建文件夹',(name+' → ' if file else '')+(folder or '未归档'),folder=folder,file=file)
            elif path=='edit':
                patch=p['changes']
                s.check(type(patch)==dict and all(k in d and (type(v)==type(d[k]) or type(d[k]) in (int,float) and type(v) in (int,float)) for k,v in patch.items()),'草稿参数无效')
                # Accept keepAudio from clients explicitly editing reference mode.
                # Its stored default belongs to extension and must not unmute old drafts.
                if ('keepAudio' in patch and 'forceAudio' not in patch and not self.replaying
                        and patch.get('mode',d['mode'])=='ref' and not patch.get('pro',d['pro']).get('tool')):
                    patch=dict(patch)
                    patch['forceAudio']=patch.pop('keepAudio')
                s.check(isinstance(patch.get('prompt',''),str) and '\0' not in patch.get('prompt','') and isinstance(patch.get('refs',[]),list),'提示词或参考素材超出限制')
                if 'size' in patch:s.resolution(patch['size'])
                if 'loraMode' in patch:s.option(patch['loraMode'],['branch','fold','ref'],'LoRA 加载')
                if 'mode' in patch:s.option(patch['mode'],['ref','frames','extend','text','dub'],'模式')
                if 'upscaleModel' in patch:s.option(patch['upscaleModel'],s.UPSCALERS,'超清模型')
                if 'pro' in patch:pro.validate(patch['pro'])
                if 'promptSlots' in patch:pro.validate_prompt_slots(patch['promptSlots'])
                sr.validate_patch(patch)
                if patch.get('upscaleSource'):
                    clip=patch['upscaleSource']
                    s.check(isinstance(clip,str) and Path(clip).suffix in s.kinds['image']|s.kinds['video'] and (
                        any(m['file']==clip and m['type'] in ('video','image') for m in proj['media']) or
                        self.output_job(pid,clip)
                    ),'请选择当前项目的图片或视频')
                if 'refs' in patch:
                    for ref in patch['refs']:s.media(ref['file'],s.option(ref['type'],('image','audio','video'),'素材'))
                for k in ('view','source','first','last','upscaleSource'):
                    if patch.get(k):
                        kind=next((t for t,v in s.kinds.items() if Path(patch[k]).suffix in v),'')
                        s.check(kind,'素材类型无效')
                        if kind=='latent':
                            s.check(k=='source' and patch.get('mode',d['mode'])=='extend','潜空间文件仅用于续写和解码')
                            s.latent_chain.resolve(s,patch[k])
                        else:s.media(patch[k],kind)
                same_revision=p.get('rev')==proj['rev']
                if not same_revision:
                    s.check(all(p.get('base',{}).get(k)==d[k] or v==d[k] for k,v in patch.items()),'同一项刚被其他窗口修改，已保留本次输入')
                    if 'prompt' in patch or 'promptSlots' in patch:
                        s.check(p.get('promptMode')==pro.prompt_mode(d),'同一项刚被其他窗口修改，已保留本次输入')
                # API clients can change modes without sending the browser's optimistic edits.
                if 'promptSlots' not in patch and not self.replaying:
                    patch=pro.switch_prompt(d,patch)
                if validate_only:return patch
                changed=[k for k in patch if d[k]!=patch[k]]
                if changed:
                    changes=[]
                    for k in changed:
                        if k=='promptSlots':continue
                        old=describe(k,d[k],proj)
                        new=describe(k,patch[k],proj)
                        changes.append(labels.get(k,k)+'  '+(old+' → ' if k not in ('refs','view') else '')+new)
                    if not self.replaying:
                        undo,redo=self.changes.setdefault(pid,([],[]))
                        if who=='手动':
                            undo.append(copy.deepcopy(({k:d[k] for k in changed},{k:patch[k] for k in changed})))
                        else:undo.clear()
                        redo.clear()
                    d.update(patch);proj['rev']+=1
                    prev=next(iter(self.db['events']),None)
                    if who=='手动' and changed==['prompt'] and prev and prev['pid']==pid and prev['who']==who and prev['what']=='编辑提示词' and time.time()-prev['at']<8:self.db['events'].pop(0)
                    self.record(who,'编辑提示词' if changed==['prompt'] else '调整工作台','  '.join(changes),fields=changed,rev=proj['rev'])
                # Browser edits can be acknowledged against the exact draft sent.
                # Merged edits and legacy/API clients still need a complete snapshot.
                if same_revision and p.get('compact') is True:
                    return dict(edited=copy.deepcopy(patch),rev=proj['rev'],seq=self.counter)
            elif path=='pause':
                self.db['paused']=bool(p['value'])
                self.record(who,'暂停队列' if self.db['paused'] else '继续队列')
                self.dispatch()
            elif path=='cancel':
                if s.active and p['id']==s.active['id']:
                    runtime.cancel(s.active,s.process)
                else:
                    j=next((j for j in self.queue if j['id']==p['id']),None)
                    s.check(j is not None,'任务已结束')
                    self.queue.remove(j)
                    if 'mergeSlot' in j:
                        self.db['projects'][j['pid']]['segments'].update(stop=True,task=None)
                        j['mergeSlot'].set()
                    else:
                        j.update(status='cancelled',end=time.time());s.persist(j)
                    self.record(who,'移出队列',j['label'],j['pid'])
            elif path=='note':
                s.check(who!='手动','需要客户端名称')
                s.check(0<len(str(p['text']).strip())<=2000,'操作记录需为 1–2000 字')
                self.record(who,'操作',str(p['text']))
            else:raise ValueError('无效操作')
            return self.snapshot()
    def uploaded(self,pid,who,asset,reference_only=False):
        with self.s.lock:
            asset['time']=time.time()
            proj=self.db['projects'][pid]
            proj['media'].insert(0,asset)
            if asset.get('folder') and asset['folder'] not in proj.setdefault('folders',[]):
                proj['folders'].append(asset['folder'])
            if reference_only:
                asset['referenceOnly']=True
                proj.setdefault('hidden',[]).insert(0,asset['file'])
            self.record(who,'载入参考' if reference_only else '导入素材',asset['name'],pid,file=asset['file'],folder=asset.get('folder',''))
    def agent_render(self,p,who,*,dry=False):
        """Validate proposed edits without applying them on preflight or a retry."""
        s=self.s
        with s.lock:
            self.ensure(p,who)
            pid,rev=p['pid'],p['rev']
            agent_tasks.validate_submission('check' if dry else 'render',
                                            {k:v for k,v in p.items() if k not in ('pid','rev')})
            token=p.get('requestId')
            receipt={}
            if 'requestId' in p:
                s.check(isinstance(token,str) and token.strip() and len(token)<=256,'Invalid requestId')
                signature=hashlib.sha256(json.dumps(p,sort_keys=True,separators=(',',':')).encode()).hexdigest()
                key=self.request_jobs.get((pid,token))
                if key:
                    j=s.job_record(key)
                    s.check(j and j.get('pid')==pid and j.get('requestHash')==signature,
                            'requestId already used; check the existing job before resubmitting')
                    return dict(j,duplicate=True,rev=self.project['rev'])
                receipt=dict(requestId=token,requestHash=signature)
            s.check(rev==self.project['rev'],'Stale project or revision. Call tela_status.')
            edit=None
            if 'changes' in p:
                edit=dict(pid=pid,rev=rev,changes=p['changes'],compact=True)
                edit['changes']=self.action('edit',edit,who,validate_only=True)
            request=dict(pid=pid,rev=rev,seedStep=p.get('seedStep',0))
            job=self.submit(request,who,dry=dry,edit=edit,receipt=receipt)
            return dict(job,rev=self.project['rev'])

    def submit(self,p,who,dry=False,upscale=False,prepared=None,segment=None,*,edit=None,receipt=None):
        s=self.s
        with s.lock:
            self.ensure(p,who)
            pid=self.db['current']
            step=p.get('seedStep',0)
            s.check(type(step) is int and step in (-1,0,1),'种子模式无效')
            if prepared is not None:
                p=copy.deepcopy(prepared)
                upscale=p['mode'] in s.UPSCALERS
            elif upscale:
                s.check(p.get('pid')==pid and p.get('rev')==self.project['rev'],'预览已变更，请重新选择素材')
                file=self.project['draft'].get('upscaleSource')
                s.check(file and file==p.get('source'),'请先选择图片或视频')
                chosen=next((m for m in self.project['media'] if m['file']==file and m['type'] in ('video','image')),None)
                if not chosen:
                    chosen=self.output_job(pid,file)
                s.check(chosen is not None,'请选择当前项目的图片或视频')
                draft=self.project['draft']
                p=s.upscale_params(file,chosen.get('name') or chosen.get('label') or file,draft)
                p['engine']={k:v for k,v in self.db.get('engine',{}).items() if k in ('video-codec','video-preset') or k in sr.PAIRS[p['mode']]}
            elif 'rev' in p:
                s.check(p.keys()<={'pid','rev','seedStep'},'请把草稿参数放入 data.changes，再通过 MCP 提交')
                s.check(p['rev']==self.project['rev'],'画面参数有更新，请检查后再提交')
                p=copy.deepcopy(self.project['draft'])
                if edit:p.update(copy.deepcopy(edit['changes']))
                p.pop('upscaleSource',None)
                p.pop('upscaleModel',None)
                for k in sr.DEFAULTS:p.pop(k,None)
            else:s.check(dry,'请通过共享草稿提交并提供版本号')
            p.pop('promptSlots',None)
            s.check(upscale or p.get('mode') not in s.UPSCALERS,'请通过超分入口提交')
            if upscale:
                # Use the current cache location even when retrying an older upscale.
                engine=p.setdefault('engine',{})
                cache=self.db.get('engine',{}).get('cache')
                if cache:engine['cache']=cache
                else:engine.pop('cache',None)
            else:
                p['engine']=pro.render_engine(p,copy.deepcopy(self.db.get('engine',{})))
                tool=p.get('pro',{}).get('tool')
                if not p.get('prompt','').strip() and (tool in ('relay','seed','refmod','request','quantize') or p.get('pro',{}).get('shots')):
                    p['prompt']=p['pro']['shots'][0]['prompt'] if p['pro'].get('shots') else tool
            prompt=pro.h3_prompt.compose(p,s.media) if not upscale else ''
            if segment and not segment.get('repair') and 'audioEnd' in self.project.get('segments',{}).get('track',{}):
                prompt=pro.h3_prompt.clip_audio(prompt,p['pro'])
            if isinstance(p.get('label'),str):p['label']=pro.clean_name(p['label'])
            if not upscale and p['seed']==-1:p['seed']=secrets.randbelow(2147483647)
            key=datetime.now().strftime('H3_%Y%m%d_%H%M%S_')+secrets.token_hex(3)
            files={} if upscale else s.scan()
            destination,naming=self.output_plan(pid,p,key,files)
            if segment:
                p['pro'].pop('latentOutput',None)
                sub='分段/'+segment['group']
                destination=destination/sub
                s.check(destination.resolve()==destination,'分段目录无效')
            s.check(self.project_dir(pid).is_dir() and pid not in self.documents.warnings,'项目已移动，请重新打开文件夹')
            destination.mkdir(parents=True,exist_ok=True)
            s.check(s.checked_output(str(destination),True)==destination,'请重新选择项目根目录')
            args=s.build(p,key,files,destination)
            reserved={pro.label_file(q) for q in self.queue+([s.active] if s.active else [])}
            filename=pro.output_name(naming,key,self.project['name'],destination,reserved)
            if segment:
                filename=f"{segment['index']+1:02}-V{segment['version']:02}-{key[-6:]}.mp4"
            args[-1]=str(destination/filename)
            if segment and segment.get('latent'):
                import latent_chain, segments
                parent=segment.get('parent')
                prior=segments.path_for(self,pid,parent) if parent else None
                args=latent_chain.render_args(args,destination/filename,prior,segment['overlap'],segment['noise'],p.get('sound'))
            cmd=host.command_line(args)
            if dry and p['mode']=='decode':return dict(cmd=cmd,size=p['size'],frames=p['frames'])
            if dry and upscale:
                self.record(who,'检查超分',p['label']+' '+p['size'])
                return dict(cmd=cmd,size=p['size'],source=p['source'])
            if dry:
                preview=s.DATA/'command-preview.txt'
                preview.write_text(prompt,encoding='utf8')
                if '--prompt' in args:args[args.index('--prompt')+1]='@'+str(preview)
                pro.supporting(s,p,'command-preview')
                args=[a.replace(key+'.shots.json','command-preview.shots.json').replace(key+'.neg.txt','command-preview.neg.txt') for a in args]
                self.record(who,'检查命令',p.get('label') or p.get('size',''))
                return dict(cmd=host.command_line(args))
            if not upscale and p['mode']!='decode':pro.supporting(s,p,key)
            if not upscale and p['mode']!='decode':(s.JOBS/(key+'.txt')).write_text(prompt,encoding='utf8')
            label=str(p.get('label','')).strip()[:80] or p['prompt'].strip().splitlines()[0][:42]
            label=pro.clean_name(label) or key
            j=dict(id=key,outputName=filename,who=who,params=p,pid=pid,outputDir=str(destination),label=label,start=time.time(),status='queued',started=False,cmd=cmd,argv=args)
            if not upscale and prompt!=p['prompt']:j['enginePrompt']=prompt
            if segment:
                if 'take' in segment:segment['take']['queuedAt']=j['start']
                j.update(segment=segment,outputSubdir=sub)
            # A combined edit/render shares the normal build and validation.
            # A failed preflight must not replace the visible draft.
            if edit:self.action('edit',edit,who)
            if receipt:j.update(receipt)
            s.persist(j);self.queue.append(j)
            if receipt:self.request_jobs[(pid,receipt['requestId'])]=key
            # Advance only a successfully queued render, under the same revision lock.
            if step and not upscale and '--seed' in args and self.project['draft']['seed']==p['seed']:
                self.project['draft']['seed']=(p['seed']+step) % (1<<32)
                self.project['rev']+=1
            self.record(who,'加入队列',label+'  '+p['size']+('' if upscale or p['mode']=='decode' else '  '+str(p['steps'])+' 步'),job=key)
            self.dispatch()
            return dict(j)
