"""Real FFmpeg audio, disposable projects, no model load."""
from array import array
import copy
from contextlib import ExitStack
from pathlib import Path
import tempfile, time
from unittest.mock import patch
from check_segments import simulate
import server as s
from workspace import Desk
import segments as seg


def pitch(path,seconds):
    pcm=array('h',seg.ff('-ss',seconds,'-i',path,'-map','0:a:0','-t',.5,'-ac',1,'-ar',16000,'-f','s16le','-'))
    return 2*sum(a<0<=b for a,b in zip(pcm,pcm[1:]))


def packets(path):
    return seg.ff('-i',path,'-map','0:a:0','-c:a','copy','-f','adts','-')


def check():
    with tempfile.TemporaryDirectory() as root,patch.object(Desk,'monitor',lambda self:None):
        s.DATA=Path(root)
        s.IN,s.OUT,s.JOBS=(s.DATA/name for name in ('inputs','output','jobs'))
        for folder in (s.IN,s.OUT,s.JOBS):folder.mkdir()
        s.GPU,s.VERSION='Demo','0.6.1'
        desk=s.desk=Desk(s)
        files=s.scan()
        for f in files.values():
            if not f['installed']:f.update(installed=True,path=f['name'])
        video,audio,other='a'*32+'.mp4','b'*32+'.wav','c'*32+'.mp4'
        # The second stream is marked default. A renderer that relies on
        # automatic FFmpeg selection would hear 1320 Hz instead of the first track.
        seg.ff('-f','lavfi','-i','testsrc2=duration=4:size=160x96:rate=24',
               '-f','lavfi','-i','sine=frequency=440:duration=2:sample_rate=48000',
               '-f','lavfi','-i','sine=frequency=880:duration=2:sample_rate=48000',
               '-f','lavfi','-i','sine=frequency=1320:duration=4:sample_rate=48000',
               '-filter_complex','[1:a][2:a]concat=n=2:v=0:a=1[a]','-map','0:v','-map','[a]',
               '-map','3:a','-disposition:a:0','0','-disposition:a:1','default',
               '-c:v','libx264','-threads',1,'-c:a','aac',s.IN/video)
        seg.ff('-i',s.IN/video,'-map','0:a:0','-c:a','pcm_s16le',s.IN/audio)
        seg.ff('-i',s.IN/video,'-an','-c:v','copy',s.IN/other)
        silent=s.DATA/'silent.mp4'
        seg.clip(s.IN/other,silent,0,24,True)
        assert not seg.probe(silent)[1]
        for file in (video,audio,other):
            desk.uploaded('local','Test',dict(file=file,type='audio' if file==audio else 'video',name=file))
        ref=dict(file=video,type='video')
        desk.project['draft'].update(prompt='Test',refs=[ref],mode='ref',pro={},forceAudio=False,sound=False,frames=90)
        def plan(temps=None,**changes):
            params=dict(desk.project['draft'],engine={},**changes)
            args=s.build(params,'test',files)
            return s.runtime.serve_plan(s,{'params':params},args,temps=temps)[2]
        with patch.object(s,'scan',lambda:files):
            assert plan()['audio']=='none' and plan(sound=True)['audio']=='generate'
            desk.action('edit',dict(pid='local',rev=desk.project['rev'],changes=dict(keepAudio=True,sound=False)),'Test')
            assert plan()['audio']=='forced'
            body=plan(pro=dict(audioFile=video),forceAudio=False)
            assert body['audio']=='forced' and len(body['refs'])==1
            body=plan(pro=dict(audioFile=audio,audioStart='1',audioEnd='2'))
            assert body['audio']=='forced:1s-2s' and len(body['refs'])==2
            body=plan(pro=dict(audioFile=audio),refs=[ref,dict(file=audio,type='audio')])
            assert body['audio']=='forced' and len(body['refs'])==2
            with ExitStack() as temps:
                body=plan(temps,pro=dict(audioFile=video),refs=[dict(file=other,type='video')])
                track=next(Path(v) for v in body['refs'] if v.endswith('.wav'))
                assert body['audio']=='forced' and len(body['refs'])==2 and abs(pitch(track,3)-880)<5
            assert not track.exists()
            with ExitStack() as temps:
                body=plan(temps,pro=dict(audioFile=video),refs=[ref,dict(file=other,type='video')])
                assert body['audio']=='forced' and len(body['refs'])==3
                assert sum(x.endswith('.wav') for x in body['refs'])==1
            try:plan(pro=dict(audioFile=video),refs=[ref,dict(file=audio,type='audio')])
            except ValueError as exc:assert '冲突' in str(exc)
            else:raise AssertionError('two different soundtracks')
            g={'source':video}
            seg.bind_track(s,g,dict(desk.project['draft'],pro=dict(audioFile=video,audioStart='1.25',audioEnd='3')),True)
            for start,window in [(0,('1.25','2.0')),(24,('0.25','2.0')),(48,('0','1.0')),(72,None)]:
                d=dict(desk.project['draft'],pro={})
                seg.clip_track(s,g,d,'clip.mp4','track.wav',start,48,24)
                if window:
                    assert (d['pro']['audioStart'],d['pro']['audioEnd'])==window and d['forceAudio']
                else:assert d['sound'] and not d['forceAudio'] and not d['pro']
            try:seg.bind_track(s,{'source':other},desk.project['draft'],False)
            except ValueError as exc:assert '没有音轨' in str(exc)
            else:raise AssertionError('accepted silent source')
            print('PASS reference audio, mute, generation, explicit source, external video, WAV and time window')
            def start(file,cut=False):
                desk.project['draft'].update(forceAudio=False,sound=False,pro=dict(audioFile=file))
                takes=[]
                def render(j,args):
                    if cut:
                        track=Path(args[args.index('--audio')+1])
                        takes.append((track.suffix,pitch(track,.25),'--extend' in args))
                    else:takes.append((args[args.index('--audio')+1],'--extend' in args))
                    simulate(j,args)
                p=dict(act='start',pid='local',rev=desk.project['rev'],source=video,
                       group=desk.project.get('segments',{}).get('id'),lengths=[48,48],cutBefore=[1] if cut else [],
                       options=dict(carry='multi',overlap=22,scenes=False,auto=True,match=100,
                                    flowColor=not cut and seg.flow_color.available()))
                with patch.object(s,'run',render):
                    seg.edit(desk,p,'Test')
                    for _ in range(600):
                        if not desk.segment_owner:break
                        time.sleep(.05)
                g=desk.project['segments']
                assert g['status']=='done' and g['audio']=='source',g.get('error') or g['status']
                for row in g['parts']:
                    take=seg.current(row)
                    assert take['prepareSeconds']>0 and take['queueSeconds']>=0 and take['renderSeconds']>=0
                seg.validate_document(desk.project)
                dst=s.clip_path(g['result']+'.mp4')
                assert seg.probe(dst)[:2]==(96,True)
                assert abs(pitch(dst,.25)-440)<5 and abs(pitch(dst,3)-880)<5
                assert {f.name for f in s.IN.iterdir() if f.is_file()}=={video,audio,other}
                return dst,takes
            dst,takes=start(video)
            assert takes==[('forced',False),('forced',True)],takes
            assert packets(dst)==packets(s.IN/video)
            first=seg.current(desk.project['segments']['parts'][0])
            assert abs(pitch(s.clip_path(first['id']+'.mp4'),.25)-440)<5
            print('PASS first stream in guides and original AAC packets across overlap, flow =',seg.flow_color.available())
            def run_group(act,renderer=simulate,expected='done',**kwargs):
                p=dict(pid='local',act=act,rev=desk.project['rev'],group=desk.project['segments']['id'],**kwargs)
                with patch.object(s,'run',renderer):
                    seg.edit(desk,p,'Test')
                    for _ in range(300):
                        if not desk.segment_owner:break
                        time.sleep(.05)
                g=desk.project['segments']
                assert g['status']==expected,g.get('error') or g['status']
                seg.validate_document(desk.project)
                return g
            draft=desk.project['draft']
            draft.update(refs=[ref,dict(type='audio',file=audio)],forceAudio=True,pro={})
            before=copy.deepcopy(draft)
            g=run_group('retry',index=1)
            params=desk.documents.jobs['local'][seg.current(g['parts'][1])['id']]['params']
            assert params['forceAudio'] and all(r['type']!='audio' for r in params['refs'])
            assert draft==before
            draft.update(refs=[ref])
            print('PASS original soundtrack retry ignores a new standalone track')
            d=dict(desk.project['draft'],pro={},refs=[dict(file=other,type='video'),dict(ref)])
            # The auxiliary video supplies both a visual reference and the track.
            seg.clip_track(s,dict(source=other,audio='source',track=dict(audioFile=video)),d,other,'track.wav',48,48,24)
            assert d['refs'][1]['file']==video and d['pro']['audioFile']=='track.wav'
            assert abs(pitch(s.IN/'track.wav',.25)-880)<5
            (s.IN/'track.wav').unlink()
            dst,takes=start(audio,True)
            assert len(takes)==2 and all(ext=='.wav' and abs(hz-want)<5 and not carried
                                        for (ext,hz,carried),want in zip(takes,(440,880))),takes
            print('PASS audio offsets, cut, timing and cleanup',takes)
            g=desk.project['segments']
            ids=[seg.current(r)['id'] for r in g['parts']]
            def remerge(choice):
                with patch.object(s,'run',side_effect=AssertionError('requested another render')):
                    seg.edit(desk,dict(act='merge',pid='local',rev=desk.project['rev'],group=g['id'],mergeAudio=choice),'Test')
                    for _ in range(300):
                        if not desk.segment_owner:break
                        time.sleep(.05)
                assert g['status']=='done',g.get('error') or g['status']
                assert [seg.current(r)['id'] for r in g['parts']]==ids and g['track']['audioFile']==audio
                return s.clip_path(g['result']+'.mp4')
            muted=remerge('none')
            assert not seg.probe(muted)[1]
            restored=remerge('source')
            assert restored!=muted and packets(restored)==packets(s.IN/video)
            assert muted.is_file() and dst.is_file()
            print('PASS mute and restore original without rerendering or overwriting previous results')

            alternate='d'*32+'.wav'
            seg.ff('-i',s.IN/video,'-map','0:a:1','-c:a','pcm_s16le',s.IN/alternate)
            desk.uploaded('local','Test',dict(file=alternate,type='audio',name=alternate))
            def change_track(file,slot,name):
                binding=dict(file=file,slotId=slot)
                draft.update(refs=[ref,dict(type='audio',**binding)],forceAudio=True,
                             pro=dict(mentions={name:binding},refs=[dict(**binding,window='')]))
            change_track(audio,'slot-a','Original')
            heard=[]
            def listen(j,args):
                wave=next(Path(p) for p in args if str(p).endswith('.wav'))
                heard.append(pitch(wave,.25))
                simulate(j,args)
            def pause_after_first(j,args):
                desk.project['segments']['pause']=True
                listen(j,args)
            g=run_group('start',pause_after_first,'paused',source=video,lengths=[48,48],cutBefore=[1],
                        prompts=['@「Original」']*2,options=dict(auto=True,scenes=False))
            change_track(alternate,'slot-b','Replacement')
            before=copy.deepcopy(draft)
            run_group('resume',listen)
            run_group('retry',listen,index=0)
            assert draft==before and len(heard)==3 and all(abs(hz-want)<5 for hz,want in zip(heard,[440,880,440])),heard
            for row in g['parts']:
                params=desk.documents.jobs['local'][seg.current(row)['id']]['params']
                x=params['pro']
                wav=x['audioFile']
                assert x['mentions']=={'Original':dict(file=wav,slotId='slot-a')}
                assert x['refs']==[dict(file=wav,slotId='slot-a',window='')]
                assert [r for r in params['refs'] if r['type']=='audio']==[dict(file=wav,slotId='slot-a',type='audio')]
            merged=s.clip_path(g['result']+'.mp4')
            assert abs(pitch(merged,.25)-440)<5 and abs(pitch(merged,3)-880)<5
            print('PASS resume and retry preserve the selected audio slot, mentions and merged track')


            draft.update(prompt='At 2.5s she says hello.',refs=[ref],forceAudio=True,sound=False,
                         pro=dict(audioStart='2.5',audioEnd='3.5'))
            draft['prompt']=s.pro.h3_prompt.compose(draft,s.media,template=True,sound='Wind.')
            original=draft['prompt']
            g=run_group('start',source=video,lengths=[48,48],cutBefore=[1],options=dict(auto=False,scenes=False))
            def prompt_at(i):
                job=s.job_record(seg.current(g['parts'][i])['id'])
                prompt=(s.JOBS/(job['id']+'.txt')).read_text('utf8')
                assert prompt==job['enginePrompt'] and job['params']['prompt']==original
                assert 'At 2.5s she says hello.' in prompt and 'Wind.' in prompt
                return prompt,job['argv'][job['argv'].index('--audio')+1]
            first,mode=prompt_at(0)
            assert mode=='generate' and not any(t in first for t in ('Reuse ','partially_preserved','audio reuse'))
            second,mode=prompt_at(1)
            assert mode=='forced:0.5s-1.5s' and second.count('from 0.5s to 1.5s.')==2
            assert 'from 2.5s' not in second and draft['prompt']==original
            run_group('retry',index=1)
            assert prompt_at(1)==(second,mode)
            print('PASS local lock in both template sections, unaffected dialogue, ambience and draft')

            def fail(j,args):
                with s.lock:
                    j.update(status='error',end=time.time(),error='MOCK_MISSING_AUDIO')
                    s.active=None
                    s.persist(j)
                    s.desk.finished(j)
            g=run_group('retry',fail,'error',index=1)
            assert '第 2 段' in g['error'] and 'MOCK_MISSING_AUDIO' in g['error']
            print('PASS render error reaches the corresponding segment')

        # A long soundtrack must not double the duration of the upscaled file.
        short=s.OUT/'short.mp4'
        seg.ff('-i',s.IN/video,'-frames:v',48,'-an','-c:v','libx264','-threads',1,short)
        assert seg.probe(short)[0]==48
        avi=s.IN/'audio.avi'
        seg.ff('-f','lavfi','-i','color=gray:s=96x64:d=2:r=24','-f','lavfi','-i',
               'sine=frequency=660:duration=1:sample_rate=48000','-c:v','mpeg4','-threads',1,'-c:a','wmav2',avi)
        with (s.OUT/'relay.log').open('wb') as log:
            for src,frequency in ((s.IN/video,440),(avi,660)):
                s.relay_audio(src,short,log)
                seconds=float(seg.run('ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',short))
                assert abs(seconds-2)<1/24 and abs(pitch(short,.25)-frequency)<6,(src,seconds)
                assert seg.probe(short)[0]==48
            s.relay_audio(avi,short,log,'none')
            assert not seg.probe(short)[1]
        print('PASS upscale audio length, AVI to AAC fallback and mute')

if __name__=='__main__':check()
