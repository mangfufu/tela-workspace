"""H3 prompt formatting. The draft stays editable, only the render receives the expanded text."""
import re

MENTION = re.compile(r'@「([^「」\n]+)」')
CUT = re.compile(r'(?m)^\s*\[(\d+(?:\.\d{1,3})?)s\]\s*')
BASE = ('integrated_multimodal_description','overall_soundscape','non_diegetic_music')
FULL = ('subject_definitions','summary','retention_analysis','detailed_description',*BASE[1:])
ROLES = {
    'character': ('character','appearance and clothing'),
    'scene': ('setting','layout and lighting'),
    'outfit': ('outfit','cut, fabric and colors'),
    'object': ('object','shape and materials'),
    'style': ('visual style','palette and texture'),
    'visual': ('visual subject','visible features'),
}

def validate(aliases):
    if not isinstance(aliases,dict):
        raise ValueError('素材标记无效')
    for name,row in aliases.items():
        if (not name or re.search(r'[「」\n\r\0]',name) or not isinstance(row,dict)
                or set(row)-{'file','slotId','role'} or not row.get('file')
                or not all(isinstance(v,str) and '\0' not in v for v in row.values())
                or row.get('role','visual') not in ROLES):
            raise ValueError('素材标记无效')

def audio_offset(p,media):
    """Number standalone audio after the video soundtracks Tela actually keeps."""
    videos=[r for r in p.get('refs',[]) if r['type']=='video'] if p['mode']=='ref' else []
    pro=p.get('pro',{})
    if len(videos)==1 and (p.get('forceAudio') or pro.get('audioFile')):
        # Forced audio (including a partial lock) replaces the single guide's
        # audio unless the guide is prompt-only. It occupies Audio 1.
        if not any(r.get('file')==videos[0]['file'] and r.get('prompt') for r in pro.get('refs',[])):
            return 0
    from segments import probe
    return sum(probe(media(r['file'],'video'))[1] for r in videos)

def references(p,media):
    refs=p.get('refs',[]) if p['mode']=='ref' else []
    counts={'image':0,'video':0,'audio':0}
    if any(r['type']=='audio' for r in refs):
        counts['audio']=audio_offset(p,media)
    rows=[]
    for r in refs:
        k=r['type']
        counts[k]+=1
        label={'image':'Picture','video':'Video','audio':'Audio'}[k]
        rows.append((r,f'<{label} {counts[k]}>'))
    return rows

def align(p,n,seconds):
    if p['mode']!='frames':return ''
    first,last=p.get('first'),p.get('last')
    if not first and not last:raise ValueError('请选择首帧或尾帧')
    if not last:
        return 'For the target video, at 0.00 seconds into the target video, <Picture 1> (from [Shot 1]) is fully referenced.\n\n'
    prefix='How the reference pictures align with the target video — '
    if first:
        return prefix+f'Picture 1 (from Shot 1) aligns with the 0.00-second mark of the target video; Picture 2 (from Shot {n}) aligns with the {seconds:.2f}-second mark of the target video.\n\n'
    return prefix+f'<Picture 1> (from [Shot {n}]) aligns with the {seconds:.2f}-second mark of the target video.\n\n'

def shots(text,seconds):
    parts=CUT.split(text)
    if not parts[0].strip():raise ValueError('请填写第一个镜头')
    result=['[Shot 1] '+parts[0].strip()]
    previous=0
    for start,body in zip(parts[1::2],parts[2::2]):
        ms=round(float(start)*1000)
        if not previous<ms<seconds*1000 or not body.strip():
            raise ValueError(f'请检查第 {len(result)+1} 个镜头的时间和内容')
        previous=ms
        result.append(f'[Shot {len(result)+1}] At {ms//60000:02}:{ms//1000%60:02}.{ms%1000:03}, '+body.strip())
    return result

def picture_plan(layout,refs,lines,bindings,aliases):
    pictures=layout['pictures']
    labels=[label for row,label in refs if row['type']=='image']
    if len(labels)!=len(pictures) or not all(isinstance(v,str) for v in pictures):
        raise ValueError('请检查参考图片')
    if bindings is not None:
        for name,a in aliases.items():
            for row,label in refs:
                if a['file']==row['file'] and a.get('slotId')==row.get('slotId'):
                    bindings.setdefault(label,'@「'+name+'」')
    definitions=layout['definitions'].strip().splitlines()
    retained=layout['retention'].strip().splitlines()
    summary=[]
    used=set()
    records=layout['subjects']
    for entry in records:
        if (not isinstance(entry,dict) or type(entry['n'])!=int or entry['n']<1 or
                not isinstance(entry['sources'],list) or not entry['sources'] or
                not all(type(i)==int and 1<=i<=len(labels) for i in entry['sources']) or
                not all(isinstance(entry.get(k),str) for k in ('name','description','detail','role','keep')) or
                entry['role'] not in ROLES or entry['keep'] not in ('fully_preserved','partially_preserved','attribute_transfer','weak_reference')):
            raise ValueError('请检查主体定义')
        used.update(entry['sources'])
    for i,label in enumerate(labels,1):
        if (i not in used or any(label in line for line in lines)) and (not layout['existing'] or pictures[i-1] or
                (label not in layout['definitions'] and label not in layout['retention'])):
            definitions.append((label+' is a composition reference. '+pictures[i-1]).rstrip())
            retained.append(label+' (composition): weak_reference - Follow the composition.')
            summary.append('Follow the composition of '+label+'.')
    for e in records:
        subject=f"<Subject {e['n']}>"
        noun,features=ROLES[e['role']]
        sources=', '.join(labels[i-1] for i in e['sources'])
        name=' called “'+e['name']+'”' if e['name'] else ''
        description=' Features: '+e['description'] if e['description'] else ''
        shown=' | '.join(labels[i-1]+' '+pictures[i-1] for i in e['sources'] if pictures[i-1])
        extra=' Source details: '+shown if shown else ''
        definitions.append(f'{subject} is the {noun} in {sources}{name}.{description}{extra}')
        indices=[f'[Shot {i}]' for i,line in enumerate(lines,1) if subject in line]
        where=' (appears in '+', '.join(indices)+')' if indices else ''
        detail=e['detail'] or 'Follow the '+features+' from '+sources+'.'
        retained.append(f"{subject}{where}: {e['keep']} - {detail}")
        summary.append(f'Use {subject} as the {noun}.')
    valid=set(re.findall(r'<Subject \d+>','\n'.join(definitions)))
    if set(re.findall(r'<Subject \d+>','\n'.join(lines+[layout['summary']])))-valid:
        raise ValueError('请检查主体定义')
    return definitions,retained,summary

def compose(p,media,*,template=False,style='',sound='',music='',bindings=None,layout=None):
    raw=p.get('prompt','')
    pro=p.get('pro',{})
    if p.get('mode') not in ('ref','text','frames') or pro.get('tool') or pro.get('shots'):
        return raw
    if not template and '@「' not in raw:return raw
    text=raw.strip()
    if not text:raise ValueError('请输入提示词')
    aliases=pro.get('mentions',{})
    validate(aliases)
    refs=references(p,media)
    mapped={}
    roles={}
    for name in MENTION.findall(text):
        binding=aliases.get(name,{})
        row=next(((r,label) for r,label in refs if r['file']==binding.get('file')
                  and r.get('slotId')==binding.get('slotId')),None)
        if not row:raise ValueError('请重新选择素材 @「'+name+'」')
        mapped[name]=row[1]
        if bindings is not None:bindings[row[1]]='@「'+name+'」'
        roles[row[1]]=binding.get('role','visual')
    # A typed mention is shorthand for its sole subject. Explicit picture chips stay pictures.
    if layout and not layout['existing']:
        for name,label in mapped.items():
            image=re.fullmatch(r'<Picture (\d+)>',label)
            if not image:continue
            targets=[e.get('n') for e in layout['subjects'] if isinstance(e,dict) and int(image[1]) in e.get('sources',[])]
            if len(targets)==1:mapped[name]=f'<Subject {targets[0]}>'
    text=MENTION.sub(lambda m:mapped[m[1]],text)
    if '@「' in text:raise ValueError('素材标记不完整')
    if re.search(r'(?m)^\s*(?:integrated_multimodal_description|subject_definitions|detailed_description)\s*:',text):
        return text
    seconds=int(pro.get('longFrames') or p['frames'])/24
    lines=shots(text,seconds)
    ambient=sound.strip() or ('Natural ambience and sounds synchronized with the visible actions.' if p.get('sound',True) else 'N/A')
    score=music.strip() or 'N/A'
    if not refs and layout is None:
        if style.strip():lines[0]='[Shot 1] '+style.strip()+' '+lines[0][9:]
        content='\n'.join(lines)
        return align(p,len(lines),seconds)+'integrated_multimodal_description: '+content+'\n\noverall_soundscape: '+ambient+'\n\nnon_diegetic_music: '+score

    definitions,retained,summary=[],[],[]
    if layout is not None:
        definitions,retained,summary=picture_plan(layout,refs,lines,bindings,aliases)
    count=0
    tasks=['reference generation']
    track=pro.get('audioFile')
    if not track and p.get('forceAudio'):
        track=next((r['file'] for r,_ in refs if r['type']=='audio'),None)
        if not track:track=next((r['file'] for r,_ in refs if r['type']=='video'),None)
    for row,label in refs:
        if layout is not None and (row['type']=='image' or layout['existing']):continue
        if row['type']=='image':
            role=roles.get(label,'visual')
            if role=='visual':
                definitions.append(label+' is a composition reference.')
                retained.append(label+' (composition): weak_reference - Follow the composition.')
                summary.append('Follow the composition of '+label+'.')
                continue
            count+=1
            subject=f'<Subject {count}>'
            noun,features=ROLES[role]
            definitions.append(f'{subject} is the {noun} in {label}.')
            indices=[f'[Shot {i}]' for i,line in enumerate(lines,1) if label in line]
            where=' (appears in '+', '.join(indices)+')' if indices else ''
            marker='weak_reference' if role=='style' else 'fully_preserved'
            retained.append(f'{subject}{where}: {marker} - Follow the {features} from {label}.')
            lines=[line.replace(label,subject) for line in lines]
            summary.append(f'Use {subject} as the {noun}.')
        elif row['type']=='video':
            definitions.append(f'{label} provides the motion and camera reference.')
            retained.append(f'{label}: weak_reference - Follow its motion and timing.')
            summary.append(f'Follow the movement in {label}.')
        else:
            definitions.append(f'{label} is the audio reference.')
            if row['file']!=track:
                retained.append(f'{label}: reference - Follow its rhythm and sound.')
                summary.append(f'Use {label} as an audio reference.')
                tasks.append('audio reference')
    if track and not (layout and layout['existing']):
        audio=next((label for r,label in refs if r['type']=='audio' and r['file']==track),None)
        if not audio:
            # The selected file may be a video or an external track supplied
            # through --audio, with no separate chip in the reference list.
            audio=f'<Audio {audio_offset(p,media)+1}>'
            video=next((label for r,label in refs if r['type']=='video' and r['file']==track),None)
            definitions.append(f'{audio} is the soundtrack of {video}.' if video else f'{audio} is the audio reference.')
        if pro.get('audioEnd'):
            span=f"from {pro.get('audioStart') or '0'}s to {pro['audioEnd']}s"
            retained.append(f'{audio}: partially_preserved - Keep the original audio {span}.')
            summary.append(f'Reuse {audio} {span}.')
            ambient=sound.strip() or 'Natural ambience outside the locked interval.'
        else:
            retained.append(f'{audio}: fully_copy - Keep the original audio track.')
            summary.append(f'Reuse {audio} unchanged.')
            ambient=sound.strip() or f'Original soundtrack from {audio}.'
        tasks.append('audio reuse')
    if style.strip():lines.insert(0,style.strip())
    overview=(layout or {}).get('summary') or '['+' + '.join(dict.fromkeys(tasks))+'] '+' '.join(summary)
    values=['\n'.join(definitions),overview,
            '\n'.join(retained),'\n'.join(lines),ambient,score]
    return '\n\n'.join(key+':\n'+value for key,value in zip(FULL,values))

def clip_audio(text,pro):
    """Align a preformatted H3 template to the render's actual audio lock.

    The editor stores the original timeline. Recalculate from the engine
    options on every render, including overlap, scene cuts and retries.
    """
    if 'retention_analysis:' not in text:return text
    span=f"from {pro.get('audioStart') or '0'}s to {pro['audioEnd']}s" if pro.get('audioEnd') else ''
    slot=r'(<Audio \d+>)'
    interval=r'from [\d.]+s to [\d.]+s'
    fields=re.split(r'(?m)^('+'|'.join(FULL)+r'):',text)
    for i in range(1,len(fields),2):
        key,body=fields[i:i+2]
        if key=='summary':
            body,n=re.subn(r'Reuse '+slot+r' (?:unchanged|'+interval+r')\.',
                           lambda m:f'Reuse {m[1]} {span}.' if span else '',body)
            if n and not span:body=body.replace(' + audio reuse]',']')
        elif key=='retention_analysis':
            pattern=slot+r': (?:partially_preserved - Keep the original audio '+interval+r'|fully_copy - Keep the original audio track)\.'
            body=re.sub(r'(?m)^'+pattern+r'[ \t]*(?=\r?$)',
                        lambda m:f'{m[1]}: partially_preserved - Keep the original audio {span}.' if span else '',body)
        elif key=='overall_soundscape':
            if re.fullmatch(r'Original soundtrack from '+slot+r'\.',body.strip()) or body.strip()=='Natural ambience outside the locked interval.':
                body=body.replace(body.strip(),'Natural ambience outside the locked interval.' if span else
                                  'Natural ambience and sounds synchronized with the visible actions.')
        fields[i+1]=body
    return fields[0]+''.join(fields[i]+':'+fields[i+1] for i in range(1,len(fields),2))

def preview(s,p):
    draft=p['draft']
    if not isinstance(draft,dict) or draft.get('mode') not in ('ref','text','frames'):
        raise ValueError('提示词模式无效')
    pro=draft.get('pro',{})
    if (not isinstance(pro,dict) or not isinstance(draft.get('prompt'),str)
            or not isinstance(draft.get('refs',[]),list)
            or any(not isinstance(r,dict) or r.get('type') not in ('image','audio','video')
                   or not isinstance(r.get('file'),str) for r in draft.get('refs',[]))
            or any(not isinstance(p.get(k,''),str) for k in ('style','sound','music'))):
        raise ValueError('提示词格式无效')
    if pro.get('tool') or pro.get('shots'):raise ValueError('请使用普通视频模式')
    bindings={}
    layout=p.get('layout')
    if layout is not None and (not isinstance(layout,dict) or not isinstance(layout.get('subjects'),list) or
           not isinstance(layout.get('pictures'),list) or not all(isinstance(layout.get(k),str) for k in ('definitions','retention','summary'))):
        raise ValueError('请检查主体定义')
    result=compose(draft,s.media,template=True,bindings=bindings,layout=layout,style=p.get('style',''),sound=p.get('sound',''),music=p.get('music',''))
    if p.get('clip') and pro.get('audioEnd'):
        # The preview uses known cuts. Auto-detected scene cuts are resolved
        # while preparing the actual guide, then reapplied at submission.
        import segments
        spec=p['clip']
        lengths=spec['lengths']
        g=segments.plan('',sum(lengths),lengths,spec['options'],[],spec['cuts'])
        span=segments.guide_span(g,len(lengths)-1,bool(g['parts'][-1].get('hardCut')))
        result=clip_audio(result,segments.audio_window(pro,*span))
    return dict(prompt=result,bindings=bindings)
