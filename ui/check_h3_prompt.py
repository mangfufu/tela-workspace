"""Local formatting and browser tests. No live service, GPU, or account calls."""
from unittest.mock import patch
import h3_prompt as h3

def check_formats():
    source='She turns.\n[2.125s] Close-up of her hand.'
    p=dict(mode='frames',first='start',last='end',frames=120,prompt=source)
    def format_prompt():return h3.compose(p,None,template=True)
    assert h3.compose(p,None)==source
    assert 'Picture 2 (from Shot 2) aligns with the 5.00-second' in format_prompt()
    assert '[Shot 2] At 00:02.125,' in format_prompt()
    p.update(first='')
    assert '<Picture 1> (from [Shot 2])' in format_prompt()
    p.update(first='start',last='')
    assert format_prompt().startswith('For the target video, at 0.00')
    p.update(mode='text')
    assert format_prompt().startswith('integrated_multimodal_description: [Shot 1]')
    p['prompt']='A\n[5s] B'
    try:format_prompt()
    except ValueError:pass
    else:raise AssertionError('cut at the end')
    p.update(mode='ref',prompt='@「雨」抬头',refs=[dict(type='image',file='a'),dict(type='image',file='b')],
             pro=dict(mentions={'雨':dict(file='b',role='character')}))
    # Picture 1 is a composition reference. Only Picture 2 has a defined subject.
    assert '<Picture 1> is a composition reference.' in format_prompt()
    assert '<Subject 1> is the character in <Picture 2>' in format_prompt()
    assert '<Subject 1>抬头' in format_prompt() and '<Subject 2>' not in format_prompt()
    bindings={}
    expanded=h3.compose(p,None,template=True,bindings=bindings)
    assert bindings=={'<Picture 2>':'@「雨」'}
    saved={**p,'prompt':expanded.replace('<Picture 2>',bindings['<Picture 2>'])}
    p['refs'].reverse()
    assert 'character in <Picture 1>' in h3.compose(saved,None)
    assert '<Subject 1>抬头' in format_prompt()
    p['refs'].pop(0)
    try:format_prompt()
    except ValueError:pass
    else:raise AssertionError('stale binding')
    p['refs']=[dict(type='video',file='v'),dict(type='audio',file='b'),dict(type='image',file='a')]
    with patch('segments.probe',return_value=(5,True,None)) as probe:
        assert '<Audio 2>抬头' in h3.compose(p,lambda *args:None)
        probe.reset_mock()
        kept=h3.compose(dict(p,forceAudio=True),lambda *args:None)
        assert 'Reuse <Audio 1> unchanged.' in kept and '<Audio 2>' not in kept
        assert '<Audio 1>抬头' in kept and kept.count('fully_copy')==1
        timed=dict(p,pro=dict(p['pro'],audioFile='b',audioStart='1',audioEnd='2'))
        ambient='Wind in the trees.'
        text=h3.compose(timed,None,template=True,sound=ambient)
        assert 'Reuse <Audio 1> from 1s to 2s.' in text and '<Audio 2>' not in text
        assert 'fully_copy' not in text and 'unchanged' not in text and ambient in text
        assert 'partially_preserved' in text
        from types import SimpleNamespace
        def clip_prompt(lengths,cuts,**opt):
            spec=dict(lengths=lengths,cuts=cuts,options=opt)
            return h3.preview(SimpleNamespace(media=None),dict(draft=timed,clip=spec,sound=ambient))['prompt']
        assert clip_prompt([12,48],[1]).count('from 0.5s to 1.5s.')==2
        assert clip_prompt([30,60],[],overlap=15,timelineFps='30').count('from 0.5s to 1.5s.')==2
        assert clip_prompt([48,48],[],overlap=22,carry='latent').count('from 0s to 0.583s.')==2
        outside=clip_prompt([48,48],[1])
        assert ambient in outside and 'audio reuse' not in outside and 'partially_preserved' not in outside
        assert timed['pro']['audioStart']=='1'
        video=dict(p,prompt='Rain.',refs=p['refs'][:1],forceAudio=True,pro=dict(audioEnd='1.25'))
        text=h3.compose(video,None,template=True,sound=ambient)
        assert 'Reuse <Audio 1> from 0s to 1.25s.' in text and ambient in text
        external=dict(video,forceAudio=False,pro=dict(audioFile='other'))
        assert 'Reuse <Audio 1> unchanged.' in h3.compose(external,None,template=True)
        probe.assert_not_called()
        prompt_only=dict(p,forceAudio=True,pro=dict(p['pro'],refs=[dict(file='v',prompt=True)]))
        assert 'Reuse <Audio 2> unchanged.' in h3.compose(prompt_only,lambda *args:None)
        guides=[*p['refs'],dict(type='video',file='another')]
        assert 'Reuse <Audio 3> unchanged.' in h3.compose(dict(p,refs=guides,forceAudio=True),lambda *args:None)
        assert 'Reuse <Audio 3> unchanged.' in h3.compose(dict(external,refs=[guides[0],guides[-1]],
            pro=dict(audioFile='another')),lambda *args:None,template=True)

def browser(page,server):
    p=page
    orig=p.evaluate("()=>structuredClone(d)")
    def preview():
        p.wait_for_selector('#h3Apply:enabled',timeout=4000)
    p.evaluate("()=>set({mode:'text',prompt:'',refs:[],frames:120},true)")
    p.click('.compose>.bar [data-template]')
    assert p.locator('#h3Output').is_visible() and p.locator('#h3Apply').is_disabled()
    assert not p.locator('#h3Review').count()
    p.fill('.h3Shot>textarea','Morning light')
    preview()
    assert 'Morning light' in p.input_value('#h3Output')
    assert p.evaluate("document.activeElement.matches('.h3Shot>textarea')")
    assert p.locator('.h3Foot button').count()==1
    p.fill('#h3Output','Manual version')
    p.fill('.h3Shot>textarea','Late afternoon')
    preview()
    assert 'Late afternoon' in p.input_value('#h3Output')
    p.click('#h3Restore')
    assert p.input_value('#h3Output')=='Manual version'
    p.click('#close')
    p.evaluate("""()=>set({mode:'ref',prompt:'The door opens.',forceAudio:true,
        pro:{audioStart:'1',audioEnd:'2'},refs:['video','audio'].map(type=>({
            type,file:live.project.media.find(m=>m.type===type).file}))},true)""")
    p.click('.compose>.bar [data-template]')
    preview()
    assert p.inner_text('#h3Sources .h3Media:has(audio) b')=='Audio 1'
    assert '音频 1' in p.inner_text('#h3Insert')
    p.fill('#h3-sound','Distant thunder.')
    preview()
    timed=p.input_value('#h3Output')
    assert 'Reuse <Audio 1> from 1s to 2s.' in timed and 'Distant thunder.' in timed
    assert '<Audio 2>' not in timed and 'fully_copy' not in timed
    p.click('#h3Apply')
    p.click('.compose>.bar [data-template]')
    preview()
    assert p.input_value('#h3Output')==timed
    p.click('#close')
    # Reference prompts always show both section editors beside the full preview.
    p.evaluate("""()=>set({mode:'ref',prompt:'A turn',forceAudio:false,pro:{},refs:
        ['image','video'].map(type=>({type,file:live.project.media.find(m=>m.type===type).file}))},true)""")
    p.click('.compose>.bar [data-template]')
    preview()
    mixed=p.input_value('#h3Output')
    assert not p.locator('#h3ReviewToggle').count()
    assert p.locator('#h3-summary').is_visible() and p.locator('#h3-retention_analysis').is_visible()
    p.fill('#h3-summary','A slow turn.')
    assert 'A slow turn.' in p.input_value('#h3Output')
    p.locator('#h3Review button:visible').click()
    assert p.input_value('#h3Output')==mixed
    p.click('#h3Apply')
    p.click('.compose>.bar [data-template]')
    preview()
    assert p.input_value('#h3Output')==mixed and not p.locator('#h3People>label').count()
    p.click('.h3CreateSubject')
    preview()
    result=p.input_value('#h3Output')
    assert 'Use <Subject 1>' in result and result.count('Follow its motion and timing.')==1
    custom=result.replace('Follow the movement in <Video 1>.','Keep the framing.').replace('Follow its motion and timing.','Match the turn.')
    p.fill('#h3-summary',p.input_value('#h3-summary').replace('Follow the movement in <Video 1>.','Keep the framing.'))
    p.fill('#h3-retention_analysis',p.input_value('#h3-retention_analysis').replace('Follow its motion and timing.','Match the turn.'))
    assert p.input_value('#h3Output')==custom
    p.fill('.h3Shot>textarea','Second turn')
    preview()
    assert p.input_value('#h3Output')==custom.replace('A turn','Second turn')
    p.fill('.h3Shot>textarea','A turn')
    preview()
    p.fill('#h3Output',custom.replace('Match the turn.','Stay still.'))
    assert 'Stay still.' in p.input_value('#h3-retention_analysis')
    p.fill('#h3Output',custom)
    p.click('#h3Apply')
    p.click('.compose>.bar [data-template]')
    preview()
    assert not p.locator('#h3People>label').count() and p.input_value('#h3Output')==custom
    assert 'Match the turn.' in p.input_value('#h3-retention_analysis')
    p.fill('#h3-retention_analysis','Keep the original lighting.')
    p.click('#h3Apply')
    p.click('.compose>.bar [data-template]')
    preview()
    assert p.input_value('#h3-retention_analysis')=='Keep the original lighting.'
    p.click('#close')
    p.evaluate("async original=>{set(original,true);await flush()}",orig)
    p.evaluate("()=>set({mode:'ref',prompt:'',refs:[],frames:120},true)")
    p.fill('#prompt','@a')
    p.locator('#h3Picker [role=option]').first.wait_for()
    p.locator('#h3Picker select').select_option('character')
    p.press('#prompt','Enter')
    assert p.input_value('#prompt').startswith('@「')
    mention=p.input_value('#prompt')
    p.keyboard.insert_text('转头说“你好”。')
    p.evaluate('()=>flush()')
    assert p.evaluate('d.refs.length')==1
    assert not p.locator('.compose>.bar [data-mention]').count()
    p.click('#entry [data-mention]')
    p.locator('#h3Picker [role=option]').first.wait_for()
    p.keyboard.press('Escape')
    p.fill('#prompt','转头说“你好”。')
    p.press('#prompt','Home')
    p.click('#refs .h3At')
    assert p.input_value('#prompt')==mention+'转头说“你好”。'
    assert p.evaluate('d.refs.length')==1
    p.locator('.compose>.bar [data-template]').click()
    toggle=p.locator('.h3Picture .h3PresetToggle')
    field=p.locator('.h3Picture>div>textarea')
    toggle.click()
    p.locator('.h3Defaults button').first.wait_for()
    assert p.locator('.h3Defaults button').count()==8
    p.locator('.h3Defaults button').first.click()
    assert '正面全身' in field.input_value()
    field.fill('咖啡馆窗边')
    toggle.click()
    p.get_by_role('button',name='场景',exact=True).click()
    assert field.input_value().startswith('咖啡馆窗边 ') and '空间布局' in field.input_value()
    toggle.click()
    p.locator('.h3Defaults button').last.click()
    assert field.input_value().startswith('咖啡馆窗边 ') and '空间布局' not in field.input_value()
    field.fill('咖啡馆窗边')
    toggle.click()
    p.get_by_role('button',name='保存为预设').click()
    assert p.input_value('.h3Presets textarea')=='咖啡馆窗边'
    p.fill('.h3Presets input','窗边')
    p.locator('.h3Presets button').last.click()
    p.click('#close')
    p.locator('.compose>.bar [data-template]').click()
    toggle.click()
    p.get_by_role('button',name='编辑 窗边').click()
    p.fill('.h3Presets input','咖啡馆')
    p.locator('.h3Presets button').last.click()
    p.locator('.h3Custom button').first.click()
    assert field.input_value()=='咖啡馆窗边'
    p.click('.h3Zoom')
    p.wait_for_selector('#mediaViewer[open] #viewerMedia img')
    assert p.evaluate("document.querySelector('#viewerMedia img').src===document.querySelector('.h3Zoom img').src")
    p.keyboard.press('Escape')
    assert not p.locator('#mediaViewer').is_visible() and field.input_value()=='咖啡馆窗边'
    p.click('.h3Zoom')
    p.mouse.click(5,5)
    assert not p.locator('#mediaViewer').is_visible() and field.input_value()=='咖啡馆窗边'
    p.locator('.h3CreateSubject').click()
    assert not p.locator('.h3Empty').is_visible()
    for w,h in [(1431,1063),(1152,850),(960,720),(1920,1000)]:
        p.set_viewport_size(dict(width=w,height=h))
        left,middle,right=[p.locator(s).bounding_box() for s in ('#h3Sources','#h3People','.h3Script')]
        assert left['x']+left['width']<=middle['x'] and middle['x']+middle['width']<=right['x']
        assert left['y']==middle['y']==right['y'] and right['x']+right['width']<=w,(w,left,middle,right)
        output=p.locator('#h3Output').bounding_box()
        review=p.locator('#h3Review').bounding_box()
        assert review['x']+review['width']<=output['x'] and review['y']==output['y']
        apply=p.locator('#h3Apply').bounding_box()
        assert output['height']>=90 and output['y']+output['height']<=apply['y'] and apply['y']+apply['height']<=h,(w,output,apply)
    p.press('#h3Split','ArrowUp')
    assert p.locator('#h3Output').bounding_box()['height']>output['height']
    p.dblclick('#h3Split')
    p.locator('.h3Name').fill('小雨')
    p.locator('.h3Subject textarea').fill('长发、银耳环')
    p.click('#h3Shot')
    assert p.locator('#h3Rows input').input_value()==''
    assert p.input_value('#h3Duration')=='5'
    p.fill('#h3Rows input','8')
    assert p.input_value('#h3Duration')=='9'
    assert [s.split()[-2] for s in p.locator('.h3Span').all_text_contents()]==['8','1']
    p.locator('#h3Rows textarea').last.fill('手部特写')
    shot=p.locator('.h3Shot').last
    p.keyboard.insert_text('@小雨')
    p.locator('.h3Mentions button').first.wait_for()
    p.keyboard.press('Enter')
    assert shot.locator(':scope>textarea').input_value()=='手部特写<Subject 1>'
    p.click('.h3Thumb .h3At')
    assert shot.locator(':scope>textarea').input_value().endswith('<Picture 1>')
    shot.locator(':scope>textarea').fill('手部特写')
    shot.locator('summary').click()
    shot.locator('.h3Choices button').first.wait_for()
    assert not shot.locator('.h3Custom').count()
    assert shot.locator('.h3Choices span').all_text_contents()==['构图','景别','机位','运镜','焦点','切镜']
    shot.get_by_role('button',name='左三分').click()
    assert '左侧三分线' in shot.locator(':scope>textarea').input_value()
    shot.get_by_role('button',name='左三分').click()
    assert shot.locator(':scope>textarea').input_value()=='手部特写'
    for preset in ['近景','缓慢推进','动作衔接']:
        shot.get_by_role('button',name=preset,exact=True).click()
    assert shot.locator('[aria-pressed=true]').count()==3
    shot.get_by_role('button',name='固定',exact=True).click()
    assert '固定机位' in shot.locator(':scope>textarea').input_value() and '缓慢推进' not in shot.locator(':scope>textarea').input_value()
    shot.get_by_role('button',name='保存为预设').click()
    shot.locator('.h3Presets input').fill('手部动作')
    shot.locator('.h3Presets button').last.click()
    shot.locator('summary').click()
    assert not shot.locator('.h3Presets').is_visible()
    preview()
    assert '00:08.000' in p.input_value('#h3Output')
    assert 'holds a static shot' in p.input_value('#h3Output') and '手部特写' in p.input_value('#h3Output')
    field.focus()
    assert p.locator('#h3Output').evaluate('el=>el.scrollTop')==0
    shot.locator(':scope>textarea').focus()
    assert p.locator('#h3Output').evaluate('el=>el.scrollTop>0 && el.scrollHeight>el.clientHeight')
    p.fill('#h3Duration','6')
    assert p.locator('#h3Apply').is_disabled() and p.locator('#h3Duration').get_attribute('aria-invalid')=='true'
    p.fill('#h3Duration','12')
    assert p.locator('.h3Span').last.inner_text().endswith('4 s')
    assert p.evaluate('d.frames')==120
    p.locator('#h3Rows input').fill('1.75')
    preview()
    result=p.input_value('#h3Output')
    assert '咖啡馆窗边' in result and '长发、银耳环' in result and '00:01.750' in result
    assert '<Subject 1>转头' in result and 'character in <Picture 1>' in result and '[Shot 2] At ' in result,result
    p.click('#h3Apply')
    p.evaluate('()=>flush()')
    assert server.desk.project['draft']['frames']==288 and p.input_value('#duration input')=='12'
    assert p.input_value('#prompt')==result.replace('<Picture 1>',mention)
    p.locator('.compose>.bar [data-template]').click()
    assert p.input_value('#h3Duration')=='12'
    assert p.locator('.h3Name').input_value()=='小雨'
    assert p.locator('.h3Picture textarea').input_value()=='咖啡馆窗边'
    assert p.locator('.h3Subject textarea').input_value()=='长发、银耳环'
    assert p.locator('#h3Rows input').input_value()=='1.75'
    toggle.click()
    p.once('dialog',lambda dialog:dialog.accept())
    p.get_by_role('button',name='删除 咖啡馆').click()
    assert not p.locator('.h3Custom').count() and field.input_value()=='咖啡馆窗边'
    toggle.click()
    p.locator('.h3CreateSubject').click()
    p.locator('.h3Name').last.fill('咖啡馆')
    p.locator('.h3Subject select').nth(2).select_option('scene')
    p.locator('#h3Rows textarea').last.focus()
    p.locator('#h3Insert button').nth(1).click()
    preview()
    assert '<Subject 2> is the setting in <Picture 1>' in p.input_value('#h3Output')
    p.fill('#h3Duration','15')
    p.click('#close')
    assert p.evaluate('d.frames')==288
    p.click('#entry [data-revert]')
    assert p.evaluate('d.frames')==120
    assert p.input_value('#prompt').startswith('@「')
    # Preview edits stay local until Apply, and Revert restores the original.
    p.click('.compose>.bar [data-template]')
    p.fill('#h3Duration','7.5')
    preview()
    p.fill('#h3-summary','Keep the original framing.')
    before=p.input_value('#h3Output')
    assert 'Keep the original framing.' in before and '转头' in before
    p.fill('#h3Output',before.replace('转头','turns'))
    assert 'turns' in p.input_value('#h3Output') and 'turns' not in p.input_value('#prompt')
    p.click('#h3Apply')
    assert 'turns' in p.input_value('#prompt')
    p.click('#entry [data-revert]')
    p.evaluate('()=>flush()')
    p.evaluate("()=>api('/api/check',{pid:live.pid,rev:live.project.rev})")
    assert '<Subject 1>转头' in (server.DATA/'command-preview.txt').read_text('utf8')
    assert 'subject_definitions' not in server.desk.project['draft']['prompt']
    p.evaluate("()=>set({pro:{...d.pro,'window-frames':'69',longFrames:'240'}},true)")
    p.click('.compose>.bar [data-template]')
    assert p.input_value('#h3Duration')=='10'
    p.fill('#h3Duration','13.5')
    preview()
    p.click('#h3Apply')
    p.evaluate('()=>flush()')
    assert server.desk.project['draft']['pro']['longFrames']=='324'
    assert server.desk.project['draft']['frames']==120
    p.click('#entry [data-revert]')
    assert p.evaluate('d.pro.longFrames')=='240'
    p.evaluate("async original=>{set(original,true);await flush()}",orig)

if __name__=='__main__':
    check_formats()
    print('PASS H3 prompt formatting and reference bindings')
