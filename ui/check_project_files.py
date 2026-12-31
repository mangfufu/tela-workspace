"""Temporary projects only. The system trash call is always mocked."""
import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import server as s
from workspace import Desk

class ProjectTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name).resolve()
        for mock in (patch.object(Desk,'monitor',lambda self:None),
                     patch.multiple(s,HOME=self.root,OUT=self.root/'projects',DATA=None,IN=None,JOBS=None,desk=None)):
            mock.start()
            self.addCleanup(mock.stop)
        s.OUT.mkdir()
        self.install('one')

    def install(self,name):
        s.desk=None
        s.DATA=self.root/name
        s.IN=s.DATA/'inputs'
        s.JOBS=s.DATA/'jobs'
        s.IN.mkdir(parents=True)
        s.JOBS.mkdir()
        s.desk=Desk(s)
        self.d=s.desk

    def action(self,act,**params):
        return self.d.action('project',dict(pid=self.d.db['current'],act=act,**params),'Test')

    def open(self,path):
        with patch.object(s,'pick_output',return_value=dict(path=str(path))):
            return self.d.documents.open(dict(pid=self.d.db['current']),'Test')

    def sample(self):
        d=self.d
        (d.assets_dir()/'角色'/'cat.png').write_bytes(b'cat')
        d.sync_project_folder(force=True)
        key=d.project['media'][0]['file']
        d.action('edit',dict(rev=0,changes=dict(prompt='cat',first=key)),'Test')
        (d.outputs_dir()/'H3_123.mp4').write_bytes(b'clip')
        for ident,status in [('H3_123','done'),('H3_345','queued')]:
            s.persist(dict(id=ident,pid='local',status=status,label='Cat',params=dict(prompt='cat'),
                           argv=['ignored'],cmd='ignored',outputDir=str(d.outputs_dir())))
        d.save()
        return d.project_dir()

    def remove(self,target='local'):
        snap=self.action('delete',target=target)
        return dict(target=target,expectedName=snap['deletedProjects'][target],deletedAt=snap['deletedTimes'][target],confirm=True)

    def test_upscale_cache_location(self):
        d=self.d
        self.sample()
        source=d.project['media'][0]['file']
        d.project['draft']['upscaleSource']=source
        request=dict(pid='local',rev=d.project['rev'],source=source)
        original=dict(mode='relayvsr',source=source,label='Test',size='128x128')
        cache=self.root/'cache'
        cache.mkdir()
        with patch.object(s,'upscale_params',return_value=original.copy()), \
                patch.object(s,'build',return_value=['render','output']) as build:
            d.db['engine']['cache']=str(cache)
            d.submit(request,'Test',dry=True,upscale=True)
            saved=build.call_args.args[0]
            self.assertEqual(s.runtime.env_for(s,dict(params=saved))['TELA_CACHE'],str(cache))
            d.db['engine'].pop('cache')
            d.submit(request,'Test',dry=True,prepared=saved)
            self.assertNotIn('cache',build.call_args.args[0]['engine'])
            self.assertEqual(saved['engine']['cache'],str(cache))

    def test_move_and_new_install(self):
        path=self.sample()
        raw=(path/'project.tela').read_text('utf8')
        self.assertNotIn('argv',raw)
        self.assertNotIn(str(self.root).replace('\\','\\\\'),raw)
        moved=path.rename(self.root/'moved')
        self.d.snapshot()
        self.assertFalse(path.exists())
        self.assertEqual(self.open(moved)['pid'],'local')
        self.install('two')
        self.assertTrue(self.open('')['cancelled'])
        self.assertNotEqual(self.open(moved)['pid'],'local')
        self.assertEqual(s.resolve_input(self.d.project['draft']['first']).read_bytes(),b'cat')
        self.assertEqual(s.clip_path('H3_123.mp4').read_bytes(),b'clip')
        self.assertEqual({j['status'] for j in self.d.history()},{'done','interrupted'})
        self.assertFalse(self.d.queue)

    def test_archive_both_pages(self):
        self.sample()
        d=self.d
        d.project['inactiveDraft']=dict(page='image',draft=dict(prompt='image',pro={'tool':'still'},view=d.project['draft']['first']))
        name=Path(s.pro.archive(d,'Test')).name
        s.pro.archive(d,'Test',name)
        self.assertEqual(d.project['draft']['prompt'],'cat')
        secondary=d.project['inactiveDraft']['draft']
        self.assertEqual(secondary['prompt'],'image')
        self.assertEqual(secondary['view'],d.project['draft']['first'])
        self.assertTrue(s.resolve_input(secondary['view']).is_file())

    def test_separate_prompts(self):
        d=self.d
        def edit(**patch):
            return d.action('edit',dict(rev=d.project['rev'],changes=patch),'Test')['project']['draft']
        edit(mode='text',pro={'tool':'still','negative':'no glare'},prompt='lake')
        self.assertEqual(edit(mode='ref')['prompt'],'')
        self.assertNotIn('negative',d.project['draft']['pro'])
        edit(prompt='rain')
        self.assertEqual(edit(pro={'tool':'still','canvas':''})['prompt'],'')
        edit(prompt='trees')
        restored,_,_=d.documents.read(d.project_dir())
        self.assertEqual(restored['draft'],d.project['draft'])
        self.assertEqual(edit(pro={'tool':'still'})['prompt'],'rain')
        edit(prompt='')
        text=edit(mode='text')
        self.assertEqual((text['prompt'],text['pro']['negative']),('lake','no glare'))
        self.assertEqual(edit(mode='ref')['prompt'],'')
        self.assertEqual(edit(pro={'tool':'still','canvas':''})['prompt'],'trees')
        slots={'image:text':dict(prompt='字'*35000,negative='x'*6001)}
        self.assertEqual(edit(promptSlots=slots)['promptSlots'],slots)
        self.assertEqual(d.documents.read(d.project_dir())[0]['draft']['promptSlots'],slots)
        with self.assertRaises(ValueError):edit(promptSlots={'image:text':dict(prompt='bad\0input',negative='')})

    def test_user_limits(self):
        name='项目名称很长'*12
        self.action('new',name=name)
        self.assertEqual(self.d.project['name'],name)
        self.assertEqual(self.d.documents.read(self.d.project_dir())[0]['name'],name)
        self.d.validate_folder('/'.join('f'+str(i) for i in range(30)))
        with self.assertRaises(ValueError):self.d.validate_folder('a/b/../d')
        pid=self.d.db['current']
        for i in range(42):
            self.d.action('edit',dict(pid=pid,rev=self.d.project['rev'],changes=dict(steps=i+10)),'手动')
        self.assertEqual(len(self.d.changes[pid][0]),42)
        self.d.db['events']=[dict(at=i,pid=pid,who='Test',what='edit',detail='') for i in range(270)]
        self.d.record('Test','edit')
        self.assertEqual(len(self.d.snapshot()['events']),271)
        self.assertTrue(self.d.snapshot(100)['moreEvents'])
        self.assertEqual(len(self.d.snapshot(100)['events']),100)

    def test_custom_weight_output(self):
        path=self.d.outputs_dir()/'adapter.safetensors'
        path.write_bytes(b'fixture')
        s.persist(dict(id='H3_123',pid='local',status='done',params=dict(pro={'tool':'refmod'}),
                       outputDir=str(path.parent),outputName=path.name))
        self.assertEqual(s.clip_path('H3_123.safetensors'),path)

    def test_detach_duplicate(self):
        path=self.sample()
        d=self.d
        original=d.project['draft']['first']
        d.project['inactiveDraft']=dict(page='image',draft=dict(prompt='portrait',view=original,pro=dict(tool='still')))
        d.save()
        s.pro.ops(d,dict(act='duplicate',rev=1),'Test')
        other=d.project['inactiveDraft']['draft']
        self.assertNotEqual(original,other['view'])
        self.assertEqual(other['view'],d.project['draft']['first'])
        self.assertEqual(other['prompt'],'portrait')
        self.assertNotEqual(path,d.project_dir())
        self.assertTrue(s.resolve_input(d.project['draft']['first']).is_relative_to(d.project_dir()))
        params=self.remove()
        with patch.object(s.host,'show_folder',return_value=True) as start:
            s.open_folder('project','local')
            start.assert_called_once_with(path)
        self.action('purge',**params)
        self.assertTrue((path/'project.tela').exists())
        opened=self.open(path)
        self.assertEqual(opened['project']['draft']['prompt'],'cat')
        self.assertEqual(opened['project']['inactiveDraft']['draft']['prompt'],'portrait')
        self.assertEqual(len(self.d.history()),2)

    @patch('recycle.recycle_outputs')
    def test_recycle(self,recycle):
        path=self.sample()
        params=self.remove()
        d=self.d
        info=lambda:d.documents.info(dict(pid=d.db['current'],target='local'))
        self.assertTrue(info()['canRecycle'],info())
        self.assertEqual(info()['assets'],dict(count=1,bytes=3))
        self.assertEqual(info()['outputs'],dict(count=1,bytes=4))
        token=info()['token']
        (path/'other.txt').write_bytes(b'new')
        with self.assertRaises(ValueError):self.action('purge',**params,recycleFolder=True,token=token)
        d.queue.append(dict(pid='local'))
        self.assertFalse(info()['canRecycle'])
        d.queue.clear()
        d.project['draft']['view']='H3_123.mp4'
        self.assertFalse(info()['canRecycle'])
        d.project['draft']['view']=''
        recycle.assert_not_called()
        recycle.side_effect=OSError('aborted')
        with patch('recycle.project_busy_hint',return_value='folder [demo.exe]'):
            with self.assertRaisesRegex(ValueError,'demo.exe'):
                self.action('purge',**params,recycleFolder=True,token=info()['token'])
        self.assertTrue(path.exists())
        self.assertIn('local',d.db['projects'])
        recycle.reset_mock()
        recycle.side_effect=lambda paths:paths[0].rename(self.root/'mock-bin')
        self.action('purge',**params,recycleFolder=True,token=info()['token'])
        recycle.assert_called_once_with([path])
        self.assertNotIn('local',d.db['projects'])

    def test_legacy_and_collision(self):
        path=self.sample()
        # Simulate a pre-manifest local workspace, including a reference-only input.
        file=path/'project.tela'
        file.unlink()
        db=self.d.db
        project=self.d.project
        project.pop('documentId')
        project.pop('directoryKey')
        ref='a'*32+'.png'
        (s.IN/ref).write_bytes(b'legacy')
        project['media'].append(dict(file=ref,name='ref.png',type='image',referenceOnly=True))
        project['hidden']=[ref]
        self.d.path.write_text(json.dumps(db),'utf8')
        s.desk=None
        self.d=s.desk=Desk(s)
        self.assertTrue(file.is_file())
        self.assertTrue(s.resolve_input(ref).is_relative_to(path))
        self.assertEqual(len(json.loads(file.read_bytes())['history']),2)
        self.action('new',name=project['name'])
        self.assertNotEqual(path,self.d.project_dir())
        legacy=s.HOME/'outputs'/'videos'
        legacy.mkdir(parents=True)
        (legacy/'H3_456.mp4').write_bytes(b'old')
        self.assertEqual(s.clip_path('H3_456.mp4'),legacy/'H3_456.mp4')

    def test_replaced_directory(self):
        path=self.sample()
        self.remove()
        moved=path.rename(self.root/'moved')
        path.mkdir()
        (path/'project.tela').write_bytes((moved/'project.tela').read_bytes())
        info=self.d.documents.info(dict(pid=self.d.db['current'],target='local'))
        self.assertFalse(info['canRecycle'])

    def test_cleared_privacy(self):
        base=self.sample()
        self.d.db['clearedHistory']={'local':['H3_123','H3_345']}
        self.d.project['draft']['view']='H3_123.mp4'
        self.d.save()
        jobs=json.loads((base/'project.tela').read_bytes())['history']
        self.assertEqual([j['id'] for j in jobs],['H3_123'])
        self.assertNotIn('prompt',jobs[0]['params'])
        self.install('two')
        self.open(base)
        self.assertFalse(self.d.history())
        self.assertEqual(s.clip_path('H3_123.mp4').read_bytes(),b'clip')

    def test_cleared_segment_versions_on_another_install(self):
        import segments as seg
        from check_latents import sample
        d=self.d
        g=d.project['segments']=seg.plan('',96,[48,48],dict(carry='latent',overlap=22),[])
        g.update(audio='none',status='done',textOnly=True)
        first,second=g['parts']
        first.update(selected=0,versions=[dict(id='H3_11',prompt='first',images=['H3_44.png']),
                                          dict(id='H3_12',prompt='second')])
        second.update(selected=0,versions=[dict(id='H3_13',parent='H3_11',prompt='third')])
        dest=d.outputs_dir()/'分段'/g['id']
        dest.mkdir(parents=True)
        for key in ('H3_11','H3_12','H3_13','H3_44','H3_55'):
            image=key=='H3_44'
            name=key+('.png' if image else '.mp4')
            (dest/name).write_bytes(b'file')
            if not image:(dest/name).with_suffix('.safetensors').write_bytes(sample(7))
            params=dict(mode='ref',prompt='private',video='v8',audio='a32',vram='auto',pro={'tool':'still'} if image else {})
            s.persist(dict(id=key,pid='local',status='done',outputName=name,params=params,
                           outputDir=str(dest),outputSubdir='分段/'+g['id'],segment=dict(latent=not image)))
        d.project['segmentArchive']=[d.project.pop('segments')]
        with patch('recycle.recycle_outputs') as trash:
            result=d.clear_history(dict(pid='local',ids=['H3_44'],recycleIds=['H3_44']),'Test')
            self.assertEqual(result['clearResult']['protected'],1)
            trash.assert_not_called()
        d.clear_history(dict(pid='local',ids=list(d.documents.jobs['local'])),'Test')
        base=d.project_dir()
        self.install('second')
        self.open(base)
        pid=self.d.db['current']
        records=self.d.documents.jobs[pid]
        self.assertFalse(self.d.history())
        self.assertEqual(set(records),{'H3_11','H3_12','H3_13','H3_44'})
        self.assertNotIn('prompt',records['H3_11']['params'])
        self.assertEqual(records['H3_11']['params']['vram'],'auto')
        self.assertEqual(seg.path_for(self.d,pid,'H3_12'),dest/'H3_12.mp4')
        self.assertTrue(seg.latent_chain.checked(seg.path_for(self.d,pid,'H3_11')).is_file())
        self.assertEqual(s.clip_path('H3_44.png'),dest/'H3_44.png')

    def test_latent_queue_and_archive(self):
        from check_latents import sample
        import latent_chain as lc
        d=self.d
        key='H3_123'
        name=key+'.safetensors'
        (d.outputs_dir()/name).write_bytes(sample(7))
        s.persist(dict(id=key,pid='local',status='done',params=dict(mode='ref',pro=dict(latentOutput='safetensors')),
                       outputName=name,outputDir=str(d.outputs_dir())))
        d.db['paused']=True
        with patch.object(s,'VERSION','0.6.1'),patch('recycle.recycle_outputs') as trash:
            files=s.scan()
            for file in files.values():
                if not file['installed']:file.update(installed=True,path=file['name'])
            with patch.object(s,'scan',return_value=files):
                j=lc.decode_job(d,dict(pid='local',rev=0,format='mp4',inputs=[dict(file=name)]),'Test',False)
            result=d.clear_history(dict(pid='local',ids=[key],recycleIds=[key]),'Test')
            self.assertEqual(result['clearResult']['protected'],1)
            trash.assert_not_called()
            d.action('cancel',dict(pid='local',id=j['id']),'Test')
            d.action('edit',dict(pid='local',rev=d.project['rev'],changes=dict(mode='extend',source=name,anchor=22,frames=90)),'Test')
            d.clear_history(dict(pid='local',ids=[key]),'Test')
            d.documents.read(d.project_dir())
            package=Path(s.pro.archive(d,'Test'))
            s.pro.archive(d,'Test',package.name)
            path,info=lc.resolve(s,d.project['draft']['source'])
            self.assertEqual(info['frames'],22)
            self.assertEqual(path.read_bytes(),sample(7))

    def test_parallel_uploads(self):
        import threading
        from concurrent.futures import ThreadPoolExecutor
        barrier=threading.Barrier(3,timeout=8)
        d=self.d
        def upload(data):
            def write(fp):
                fp.write(data)
                fp.flush()
                barrier.wait()
                barrier.wait()
            return d.save_upload('local','','同名.wav','.wav',write,'Test')
        with ThreadPoolExecutor(2) as pool:
            pending=[pool.submit(upload,b) for b in (b'one',b'two')]
            barrier.wait()
            d.sync_project_folder(force=True)
            during=len(d.project['media'])
            barrier.wait()
            assets=[req.result() for req in pending]
        d.sync_project_folder(force=True)
        self.assertEqual(during,0)
        self.assertEqual(len(d.project['media']),2)
        self.assertEqual([(d.assets_dir()/r['diskPath']).read_bytes() for r in assets],[b'one',b'two'])
        def broken(fp):
            fp.write(b'partial')
            raise OSError('broken')
        with self.assertRaises(OSError):
            d.save_upload('local','','同名.wav','.wav',broken,'Test')
        self.assertFalse(list(d.assets_dir().glob('.tela-upload-*')))

    def test_incremental_tasks(self):
        d=self.d
        job=dict(pid='local',params={},status='error',start=1,end=2)
        for key in ('H3_123','H3_222','H3_333'):s.persist(dict(job,id=key))
        d.clear_history(dict(pid='local',ids=['H3_222','H3_333']),'Test')
        with patch.object(s,'job_record',wraps=s.job_record) as reads:
            page=d.task_page('local')
            self.assertTrue(page['reset'])
            self.assertEqual([j['id'] for j in page['items']],['H3_123'])
            self.assertFalse(d.task_page('local',page['rev'])['items'])
            reads.assert_called_once_with('H3_123')
            legacy=d.history(True)
            self.assertEqual(sum(bool(j.get('cleared')) for j in legacy),2)
            self.assertEqual(reads.call_count,2)
            reads.reset_mock()
            s.persist(dict(job,id='H3_456',status='queued'))
            s.persist(dict(job,id='H3_456',status='cancelled'))
            delta=d.task_page('local',page['rev'])
            self.assertFalse(delta['reset'])
            self.assertEqual([j['status'] for j in delta['items']],['cancelled'])
            reads.assert_called_once_with('H3_456')
            d.clear_history(dict(pid='local',ids=['H3_123']),'Test')
            reads.reset_mock()
            self.assertEqual(d.task_page('local',delta['rev'])['removed'],['H3_123'])
            reads.assert_not_called()
            self.assertTrue(d.task_page('local',0)['reset'])

    def test_subfolder(self):
        base=self.sample()
        dest=base/'成片'/'Test'
        dest.mkdir()
        (dest.parent/'H3_123.mp4').rename(dest/'H3_123.mp4')
        job=next(j for j in s.history() if j['id']=='H3_123')
        s.persist(dict(job,status='done',outputDir=str(dest),outputSubdir='Test'))
        self.d.save()
        self.action('rename',name='New')
        self.assertEqual(s.clip_path('H3_123.mp4').read_bytes(),b'clip')
        moved=self.d.project_dir().rename(self.root/'moved')
        self.install('two')
        self.open(moved)
        self.assertEqual(s.clip_path('H3_123.mp4'),moved/'成片'/'Test'/'H3_123.mp4')
        data=json.loads((moved/'project.tela').read_bytes())
        data['history'][0]['outputSubdir']='../other'
        (moved/'project.tela').write_text(json.dumps(data),'utf8')
        with self.assertRaises(ValueError):self.open(moved)

    def test_invalid(self):
        path=self.sample()
        file=path/'project.tela'
        obj=json.loads(file.read_bytes())
        obj['project']['media'][0]['diskPath']='../a.png'
        file.write_text(json.dumps(obj),'utf8')
        with self.assertRaises(ValueError):self.open(path)

if __name__=='__main__':unittest.main()
