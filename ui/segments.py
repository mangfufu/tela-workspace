"""Frame-based serial reference rendering and non-destructive assembly."""
import copy, json, re, secrets, subprocess, threading, time
from datetime import datetime
from fractions import Fraction
import math
import production as pro
import flow_color, compat, latent_chain

FPS = 24
OPTIONS = dict(prefixNoise=0,flowColor=False,carry='single',match=0,seamMatch=100,timelineFps='24',overlap=12, anchor=True, scenes=True, follow=True, auto=False, join='smart',fps='24',codec='libx264',crf=16,preset='fast',pixel='yuv420p')
BUSY = ('preparing', 'rendering', 'merging')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def run(*args):
    result = subprocess.run(list(map(str, args)), capture_output=True, timeout=300,
                            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    require(not result.returncode, result.stderr.decode('utf8', 'replace')[:450] or '媒体处理失败')
    return result.stdout


def timeline(options):
    # Persist the editing time base separately from H3 inference and delivery.
    rate=str(options.get('timelineFps', FPS))
    require(re.fullmatch(r'[0-9]+(?:[./][0-9]+)?',rate) and not re.search(r'/0+$',rate),'分段帧率无效')
    value=Fraction(rate)
    require(0<value<=1000,'分段帧率无效')
    return value


def probe(path, hz=FPS, details=False):
    data = json.loads(run('ffprobe', '-v', 'error', '-protocol_whitelist', 'file', '-show_entries',
                          'stream=codec_type,duration,width,height,avg_frame_rate:format=duration', '-of', 'json', path))
    streams = data['streams']
    v = next((a for a in streams if a['codec_type']=='video'), None)
    require(v, '找不到视频流')
    duration=float(v.get('duration') or data['format']['duration'])
    if details:
        return dict(seconds=duration,sourceRate=v.get('avg_frame_rate','0/0'),frames=round(duration*hz),
                    audio=any(a['codec_type']=='audio' for a in streams))
    return round(duration*hz), any(
        a['codec_type']=='audio' for a in streams), (v['width'], v['height'])


def ff(*args):
    return run('ffmpeg', '-nostdin', '-v', 'error', '-n', *args)


def source_args(src, start, hz=FPS):
    return ['-protocol_whitelist', 'file', '-fflags', '+genpts', *(['-ss', str(float(start/hz))] if start else []), '-i', src]


def clip(src, dst, start, count, audio, hz=FPS):
    # Pad only the model input. The assembly timeline never includes padding.
    # Match audio_clip and assemble, even if a different stream is marked default.
    af = ['-map', '0:a:0?', '-af', 'apad', '-c:a', 'aac'] if audio else ['-an']
    ff(*source_args(src, start, hz), '-map', '0:v:0', '-vf', f'fps={FPS},tpad=stop_mode=clone:stop_duration=2',
       '-t', count/FPS, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', 15, '-pix_fmt', 'yuv420p', *af, dst)


def audio_clip(src, dst, start, count, hz=FPS):
    """An audio-only input cannot accidentally add another visual reference."""
    ff(*source_args(src,start,hz),'-map','0:a:0','-vn','-af','apad','-t',count/FPS,
       '-ar',48000,'-c:a','pcm_s16le',dst)


def track_info(path):
    raw=run('ffprobe','-v','error','-protocol_whitelist','file','-select_streams','a:0',
            '-show_entries','stream=codec_name,duration','-of','json',path)
    streams=json.loads(raw)['streams']
    require(streams,'指定文件没有音轨')
    return streams[0]


def samples(src, start, n, hz=FPS):
    raw = ff(*source_args(src, start, hz), '-vf', f'fps={hz},scale=48:27:flags=area,format=rgb24',
             '-frames:v', n, '-f', 'rawvideo', '-')
    size = 48*27*3
    return [raw[i:i+size] for i in range(0, len(raw)-size+1, size)]


def diff(a, b):
    return sum(abs(i-j) for i,j in zip(a,b))/len(a)


def scene(src, at, hz=FPS):
    frames = samples(src, at-2, 4, hz)
    if len(frames)<4:return False
    a,b,c = [diff(x,y) for x,y in zip(frames, frames[1:])]
    return b>max(26, 2.2*max(a,c))


def best(left, right, offset, overlap, hz=FPS):
    if overlap<2:return 0
    a,b = samples(left,offset,overlap+1,hz),samples(right,0,overlap+1,hz)
    def score(i):
        motion = abs(diff(a[i-1], a[i])-diff(b[i-1], b[i]))
        return diff(a[i], b[i])+motion*.45+diff(a[i-1], b[i])*.35
    n = min(len(a),len(b))
    return min(range(1,n),key=score)-overlap if n>1 else 0


def encoding(options):
    opts={k:options.get(k,OPTIONS[k]) for k in ('fps','codec','crf','preset','pixel')}
    rate=str(opts['fps'])
    require(rate=='source' or re.fullmatch(r'[0-9]+(?:[.][0-9]+)?',rate) and 0<float(rate)<=1000,'输出帧率无效')
    require(opts['codec'] in ('libx264','libx265') and type(opts['crf']) is int and 0<=opts['crf']<=51
            and opts['preset'] in ('ultrafast','veryfast','fast','medium','slow','veryslow')
            and opts['pixel'] in ('yuv420p','yuv444p'),'合成编码参数无效')
    return opts

def correction(left,right,offset,n,hz,strength):
    # Compare corresponding low-motion pixels, ignoring clipped highlights and blacks.
    if not strength or n<2:return ''
    k=min(n,12)
    a,b=samples(left,offset+n-k,k,hz),samples(right,n-k,k,hz)
    return match_samples(a,b,strength) or ''


def match_samples(a,b,strength,absolute=False):
    # None means insufficient evidence. An empty filter is a valid neutral match.
    from statistics import median
    if min(len(a),len(b))<2:return None
    values=[]
    pairs=[]
    for i in range(0,len(a[0]),3):
        x,y=([pix[i:i+3] for pix in seq] for seq in (a,b))
        if any(max(map(max,z))-min(map(max,z))>14 or min(map(min,z))<9 or max(map(max,z))>246 for z in (x,y)):continue
        delta=[median(t)-median(u) for t,u in zip(zip(*x),zip(*y))]
        if absolute or max(map(abs,delta))<=34:
            values.append(delta)
            pairs.append([tuple(round(median(t)) for t in zip(*seq)) for seq in (x,y)])
    if len(values)<130:return None
    bias=[median(channel) for channel in zip(*values)]
    stable=[pair for pair,row in zip(pairs,values) if max(abs(t-u) for t,u in zip(row,bias))<7]
    if len(stable)<max(100,len(values)*.55):return None
    if absolute and len(stable)<48*27*.30:return None
    gain=strength/100
    filters=[]
    if max(map(abs,bias))>=1.5:
        # Stay in video range. An RGB round trip can lose the entire correction
        # for small offsets in dark scenes.
        r,g,b=bias
        shifts=(.257*r+.504*g+.098*b,-.148*r-.291*g+.439*b,.439*r-.368*g-.071*b)
        # Bound luma and chroma independently without abandoning the reference
        # when one channel crosses a threshold.
        shifts=[max(-cap,min(cap,v))*gain for v,cap in zip(shifts,(24,14,14))]
        filters.append('lutyuv='+':'.join(f'{c}=val+({round(d)})' for c,d in zip('yuv',shifts)))
    # LAB separates lightness spread from chroma. Ignore near-flat walls and
    # monochrome footage where ratios become unstable. Pillow may omit lcms.
    try:
        from PIL import Image, ImageCms
    except ImportError:
        return ''.join(f+',' for f in filters)
    pixels=Image.new('RGB',(len(stable),2))
    pixels.putdata([rgb for side in zip(*stable) for rgb in side])
    lab=ImageCms.profileToProfile(pixels,ImageCms.createProfile('sRGB'),ImageCms.createProfile('LAB'),outputMode='LAB')
    def spreads(y):
        line=[lab.getpixel((x,y)) for x in range(lab.width)]
        l=sorted(t[0] for t in line)
        a,b=(median(v) for v in list(zip(*line))[1:])
        return l[-len(l)//5]-l[len(l)//5],median(math.hypot(u-a,v-b) for _,u,v in line)
    def ratio(x,y,threshold):
        if min(x,y)<threshold or abs(x/y-1)<.025:return 1.
        return 1+max(-.08,min(.08,x/y-1))*gain
    (l1,c1),(l2,c2)=map(spreads,(0,1))
    contrast,saturation=ratio(l1,l2,24),ratio(c1,c2,8)
    if contrast!=1 or saturation!=1:
        filters.append(f'eq=contrast={contrast:.5f}:saturation={saturation:.5f}')
    return ''.join(f+',' for f in filters)


def yuv_samples(src,at,count,rate,grade=''):
    size=48*27
    raw=ff(*source_args(src,at,rate),'-vf',f'fps={rate},{grade}scale=48:27:flags=area,format=yuv444p',
           '-frames:v',count,'-f','rawvideo','-')
    return [raw[k:k+3*size] for k in range(0,len(raw)-3*size+1,3*size)]


def seam_filters(paths,parts,colors,cuts,fades,bridges,hz,strength):
    """Measure residual steps after grading. Ease each side over up to 2/3 s."""
    from statistics import median
    filters=['']*len(paths)
    if not strength:return filters
    for i in range(1,len(paths)):
        if i in bridges or fades[i] or parts[i].get('scene'):continue
        at=cuts[i]
        left=at-cuts[i-1]-fades[i-1]
        right=cuts[i+1]-at
        if i-1 in bridges:left-=bridges[i-1][1]['after']
        if i+1 in bridges:right-=bridges[i+1][1]['before']
        if i+1<len(fades):right-=fades[i+1]
        span=min(round(hz*2/3),left//2,right//2)
        if span<3:continue
        a=yuv_samples(paths[i-1],at-parts[i-1]['start']-3,3,hz,colors[i-1])
        b=yuv_samples(paths[i],at-parts[i]['start'],3,hz,colors[i])
        if len(a)!=3 or len(b)!=3:continue
        size=48*27
        keep=[k for k,y in enumerate(zip(*(f[:size] for f in a+b)))
              if min(y)>19 and max(y)<226 and max(y)-min(y)<14]
        if len(keep)<size*.2:continue
        shifts=[]
        for base in (0,size,2*size):
            steps=[]
            for pos in keep:
                k=base+pos
                trend=median((a[1][k]-a[0][k],a[2][k]-a[1][k],b[1][k]-b[0][k],b[2][k]-b[1][k]))
                steps.append(b[0][k]-a[2][k]-trend)
            center=median(steps)
            good=[t for t in steps if abs(t-center)<5]
            if len(good)<len(steps)*.6 or abs(center)>10:break
            shifts.append(sum(good)/len(good)*strength/100)
        if len(shifts)!=3 or max(map(abs,shifts))<.3:continue
        # geq uses zero-based frame numbers. Only process the two short tails.
        for idx,sign,edge in ((i-1,1,at-cuts[i-1]+fades[i-1]-1),(i,-1,0)):
            lo,hi=(edge-span+1,edge) if sign==1 else (0,span-1)
            ramp=f'(1+cos(PI*(N-{edge})/{span}))/4'
            # A stationary ordered threshold preserves fractional levels in 8-bit YUV.
            expr=[f"{c}='{c}(X,Y)+({sign*d:.5f})*{ramp}+(mod(3*X+5*Y,8)+0.5)/8'" for c,d in zip(('lum','cb','cr'),shifts)]
            filters[idx]+='geq='+':'.join(expr)+f":interpolation=nearest:enable='between(n,{lo},{hi})',"
    return filters


def bridge_color(paths,parts,colors,i,lo,hi,hz,path,start,gap,strength):
    """Match the inserted frames to the actual graded neighbours at both cuts."""
    from statistics import median
    if not strength or parts[i].get('scene'):return ''
    n=min(4,lo-parts[i-1]['start'],parts[i]['end']-hi)
    if n<2:return ''
    left=yuv_samples(paths[i-1],lo-parts[i-1]['start']-n,n,hz,colors[i-1])
    right=yuv_samples(paths[i],hi-parts[i]['start'],n,hz,colors[i])
    mid=yuv_samples(path,start,gap,24)
    if len(left)!=n or len(right)!=n or len(mid)!=gap:return ''
    size=48*27
    # Exclude moving subjects, clipped pixels and changes of scene.
    stable=[]
    for k in range(size):
        levels=[f[k] for f in left+mid+right]
        if min(levels)>21 and max(levels)<230 and max(levels)-min(levels)<=16:
            stable.append(k)
    if len(stable)<size*.15:return ''
    expr=[]
    for plane,name in enumerate(('lum','cb','cr')):
        indices=[plane*size+k for k in stable]
        offsets=[]
        for t in (0,(gap-1)//2,gap-1):
            a=t/(gap-1)
            near=mid[max(0,t-1):t+2]
            delta=[(1-a)*median(f[k] for f in left)+a*median(f[k] for f in right)
                   -median(f[k] for f in near) for k in indices]
            center=median(delta)
            good=[d for d in delta if abs(d-center)<=4]
            if len(good)<len(indices)*.55 or abs(center)>12:return ''
            offsets.append(round(sum(good)/len(good)*strength/100,3))
        x,y,z=offsets
        # Piecewise linear correction through three samples avoids frame-wise flicker.
        t=f'(2*N/{gap-1})'
        expr.append(f"{name}='{name}(X,Y)+({x})+({y-x:.4f})*{t}+({z-2*y+x:.4f})*max(0,{t}-1)+0.5'")
    return 'geq='+':'.join(expr)+':interpolation=nearest,'


def bridge_spec(prev,row,hz,gap):
    require(type(gap)==int and gap>=12 and (gap-12)%17==0,'修复长度应为 12、29、46 帧等，每次递增 17 帧')
    span=max(2,round(gap*hz/FPS))
    before=span//2
    after=span-before
    room=min(prev['end']-prev['at']-before,row['end']-row['at']-after)
    count=next((v for v in (39,22,5) if round(v*hz/FPS)<=room and v*hz/FPS<=room),0)
    require(count,'片段过短，请缩短修复范围')
    return dict(before=before,after=after,count=count,gap=gap)


def guide(path,dst,start,count):
    require(start>=0,'续写起点无效')
    ff(*source_args(path,0),'-vf',f'fps=24,trim=start_frame={start},setpts=N/(24*TB)',
       '-an','-r',24,'-fps_mode','cfr','-frames:v',count,'-crf',13,'-c:v','libx264',dst)
    require(probe(dst)[0]==count,'续写参考不足，请重新生成前段')


def assemble(paths, parts, source, audio, join, dest, options=None, bridges=None, soundtrack=None):
    bridges=bridges or {}
    colors=['']
    strength=(options or {}).get('match',0)
    anchor=None
    hz=timeline(options or {})
    sample=lambda frame:round(frame*48000/hz)
    opts=encoding(options or {})
    rate=str(opts['fps'])
    if rate=='source':
        rate=run('ffprobe','-v','error','-protocol_whitelist','file','-select_streams','v:0',
                 '-show_entries','stream=avg_frame_rate','-of','csv=p=0',source).decode().strip()
        require(re.fullmatch(r'[1-9][0-9]*/[1-9][0-9]*',rate),'无法读取原片帧率')
    fps=Fraction(rate)
    require(0<fps<=1000,'输出帧率无效')
    args, graph, cuts, fades = [], [], [0], [0]
    sizes = set()
    for i,(path,p) in enumerate(zip(paths,parts)):
        length, sound, size = probe(path,hz)
        sizes.add(size)
        require(length >= p['end']-p['start'], f'第 {i+1} 段视频过短')
        require(audio!='generated' or sound,'片段缺少声音，请统一声音设置')
        args.extend(['-protocol_whitelist','file','-i',path])
        n = p['at']-p['start']
        # Reused guide frames can hide a cast that only starts in the new material.
        # Sample the body of each clip against an unmodified scene reference.
        reset=not i or p.get('scene') or not n
        if reset:anchor=None
        grade=''
        if strength and ((i+1<len(parts) and parts[i+1]['start']<parts[i+1]['at']) or not reset):
            count=min(10,p['end']-p['at'])
            body=samples(path,n+(p['end']-p['at']-count)//2,count,hz)
            if reset:anchor=body
            else:
                grade=match_samples(anchor or [],body,strength,absolute=True)
                if grade is None:
                    grade=correction(paths[i-1],path,p['start']-parts[i-1]['start'],n,hz,strength)
        if not i:continue
        colors.append(grade)
        delta = 0 if i in bridges else p.get('manual')
        if delta is None:
            delta = best(paths[i-1],path,p['start']-parts[i-1]['start'],n,hz) if join=='smart' else 0
        require(type(delta)==int and -n<=delta<=0,'接点超出重叠区')
        require(p['at']+delta>cuts[-1],'相邻切点不能重合')
        p['cut'] = delta
        cuts.append(p['at']+delta)
        fades.append(min(5,n+delta,cuts[-1]-cuts[-2]-1) if join=='fade' and i not in bridges else 0)
    require(len(sizes)==1,'各段分辨率不同，请统一后再合成')
    cuts.append(parts[-1]['end'])
    seams=seam_filters(paths,parts,colors,cuts,fades,bridges,hz,(options or {}).get('seamMatch',100))
    for i,p in enumerate(parts):
        n = fades[i]
        begin,end = cuts[i]-n-p['start'], cuts[i+1]-p['start']
        graph.append(f'[{i}:v:0]fps={hz},trim=start_frame={begin}:end_frame={end},setpts=PTS-STARTPTS,setsar=1,{colors[i]}format=yuv420p,{seams[i]}settb=1/({hz})[v{i}]')
        if audio=='generated':
            graph.append(f'[{i}:a:0]aresample=48000,apad,atrim=start_sample={sample(begin)}:end_sample={sample(end)},asetpts=PTS-STARTPTS[a{i}]')
        if not i:
            video, track = 'v0','a0'
            continue
        # Blend only the shared frames. Frame-count trims avoid rounding drift
        # across a chain of joins, including a hard cut between dissolves.
        if n:
            point=cuts[i]-n
            graph.extend([
                f'[{video}]split[l{i}][aL{i}]',
                f'[l{i}]trim=end_frame={point}[left{i}]',
                f'[aL{i}]trim=start_frame={point},setpts=PTS-STARTPTS[tail{i}]',
                f'[v{i}]split[aR{i}][r{i}]',
                f'[aR{i}]trim=end_frame={n}[head{i}]',
                f'[r{i}]trim=start_frame={n},setpts=PTS-STARTPTS[right{i}]',
                f"[tail{i}][head{i}]blend=all_expr='A+(B-A)*N/{n+1}':shortest=1[mix{i}]"
            ])
            join_inputs=f'[left{i}][mix{i}][right{i}]concat=n=3'
        else:
            join_inputs=f'[{video}][v{i}]concat=n=2'
        graph.append(f'{join_inputs}:v=1:a=0,settb=1/({hz}),setpts=N[o{i}]')
        video = f'o{i}'
        if audio=='generated':
            mix = f'acrossfade=ns={sample(cuts[i])-sample(cuts[i]-n)}' if n else 'concat=n=2:v=0:a=1'
            graph.append(f'[{track}][a{i}]{mix}[t{i}]')
            track = f't{i}'
    sound = ['-an']
    if audio=='source':
        audio_path=soundtrack or source
        info=track_info(audio_path)
        args.extend(['-protocol_whitelist','file','-i',audio_path])
        sound = ['-map',f'{len(paths)}:a:0']
        # Keep the AAC packets from the original, not the overlapping previews.
        # If the lengths differ, trim/pad to the actual editing timeline.
        if info['codec_name']=='aac' and abs(float(info.get('duration') or 0)-float(cuts[-1]/hz))<.001:
            sound+=['-c:a','copy']
        else:sound+=['-af','apad','-c:a','aac','-b:a','192k']
    elif audio=='generated':
        sound = ['-map',f'[{track}]','-c:a','aac','-b:a','192k']
    last=0
    for i,(path,spec) in sorted(bridges.items()):
        lo,hi=cuts[i]-spec['before'],cuts[i]+spec['after']
        require(lo>max(last,cuts[i-1]) and hi<cuts[i+1]- (fades[i+1] if i+1<len(fades) else 0),'修复区间重叠，请缩短范围或调整切点')
        last=hi
        length,_,size=probe(path)
        start=spec['count']
        require(length>=2*start+spec['gap'] and size in sizes,'修复视频长度或尺寸不匹配')
        grade=bridge_color(paths,parts,colors,i,lo,hi,hz,path,start,spec['gap'],(options or {}).get('match',0))
        idx=args.count('-i')
        args.extend(['-protocol_whitelist','file','-i',path])
        graph.extend([
          f'[{video}]split[pre{i}][post{i}]',
          f'[pre{i}]trim=end_frame={lo},setpts=PTS-STARTPTS[p{i}]',
          f'[post{i}]trim=start_frame={hi},setpts=PTS-STARTPTS[q{i}]',
          f'[{idx}:v]fps=24,trim=start_frame={start}:end_frame={start+spec["gap"]},setpts=PTS-STARTPTS,{grade}fps={hz},tpad=stop_mode=clone:stop=2,trim=end_frame={hi-lo},setsar=1,format=yuv420p[b{i}]',
          f'[p{i}][b{i}][q{i}]concat=n=3:v=1:a=0,settb=1/({hz}),setpts=N[fixed{i}]'])
        video=f'fixed{i}'
    size=next(iter(sizes))
    regions=flow_color.windows(cuts,parts,fades,bridges,hz) if (options or {}).get('flowColor') else []
    if regions:require(min(size)>=32 and all(x%2==0 for x in size),'光流校色需要宽高均为偶数且至少 32 像素')
    convert=f',fps={hz if regions else rate}:round=near'
    graph.append(f'[{video}]trim=end_frame={cuts[-1]}{convert}[out]')
    inputs=[*args,'-filter_complex_threads',2,'-filter_complex',';'.join(graph),'-map','[out]']
    duration=float(cuts[-1]/hz)
    output=['-t',duration,'-r',rate,'-c:v',opts['codec'],'-crf',opts['crf'],'-preset',opts['preset'],'-pix_fmt',opts['pixel'],'-movflags','+faststart']
    if regions:
        flow_color.encode(inputs,sound,size,hz,duration,regions,['-vf',f'fps={rate}:round=near',*output],dest,ff)
    else:ff(*inputs,*sound,*output,dest)
    length,has_audio,_=probe(dest,hz)
    require(abs(length-cuts[-1])<=math.ceil(hz/(2*fps)),f'合成时长异常 {length} / {cuts[-1]}')
    require(audio=='none' or has_audio,'合成结果缺少音轨')


def plan(src, frames, lengths, options, prompts, cut_before=()):
    require(isinstance(lengths,list) and len(lengths)>=1 and
            all(type(n)==int and 5<=n for n in lengths) and sum(lengths)==frames,'请检查片段时长和总时长')
    require(isinstance(prompts,list) and all(isinstance(v,str) and '\0' not in v for v in prompts),'提示词无效')
    require(isinstance(cut_before,(list,tuple)) and all(type(i)==int and 0<i<len(lengths) for i in cut_before),'切镜位置无效')
    cuts=set(cut_before)
    require(src or options.get('fps')!='source','文字或图片分段请选择数值帧率')
    opt = {**OPTIONS, **{k:options[k] for k in OPTIONS if k in options}}
    require(type(opt['overlap'])==int and 0<=opt['overlap'] and opt['join'] in ('smart','direct','fade','latent')
            and all(type(opt[k])==bool for k in ('anchor','scenes','follow','auto','flowColor')),'分段设置无效')
    require(type(opt['prefixNoise']) in (float,int) and 0<=opt['prefixNoise']<=0.5,'前缀噪声范围为 0 到 0.5')
    if opt['carry']=='latent':
        edges=[0,*sorted(cuts),len(lengths)]
        require(all(b-a<=64 for a,b in zip(edges,edges[1:])),'Tela 连续解码最多支持 64 段')
        opt.update(anchor=True,join='latent',scenes=False,flowColor=False,match=0,seamMatch=0)
    else:require(opt['join']!='latent','连续解码需要潜空间续写')
    require(opt['carry'] in ('single','multi','off','latent') and type(opt['match'])==int and 0<=opt['match']<=100,'衔接设置无效')
    require(type(opt['seamMatch'])==int and 0<=opt['seamMatch']<=100,'接缝校色强度无效')
    encoding(opt)
    timeline(opt)
    parts,at = [],0
    for i,n in enumerate(lengths):
        overlap = min(opt['overlap'], lengths[i-1]-1) if i and i not in cuts else 0
        parts.append(dict(at=at,start=at-overlap,end=at+n,prompt=prompts[i] if i<len(prompts) else '',
                          versions=[],selected=-1))
        if i in cuts:parts[-1]['hardCut']=True
        at+=n
    if opt['carry']=='latent':
        for part,(origin,_,_) in zip(parts,latent_chain.layout(parts,timeline(opt),opt['overlap'])):
            if not part.get('hardCut'):part['start']=round(origin*timeline(opt)/FPS)
    return dict(id=secrets.token_hex(6),source=src,options=opt,parts=parts,status='idle',index=0)


def current(row):
    return row['versions'][row['selected']] if row['versions'] else {}


def path_for(desk, pid, key):
    require(isinstance(key,str) and re.fullmatch('H3_[0-9a-f_]+',key),'片段编号无效')
    require(key in desk.documents.jobs.get(pid,{}),'找不到项目片段')
    path = desk.s.clip_path(key+'.mp4')
    require(path.is_file() and path.resolve()==path,'片段文件不存在')
    return path


def source(desk, file):
    project=desk.project
    require(isinstance(file,str) and file and (
        any(m['file']==file and m['type']=='video' for m in project['media']) or
        (file.endswith('.mp4') and desk.output_job(desk.db['current'],file))
    ),'请在监视器打开当前项目的视频')
    return file,desk.s.media(file,'video')


def bind_video(draft,file):
    # Only the source slot gets the temporary clip. Retain auxiliary references.
    refs=draft['refs']
    if not any(r['type']=='video' and r['file']==file for r in refs):
        refs.insert(next((i for i,r in enumerate(refs) if r['type']=='video'),len(refs)),dict(type='video',file=file))
    draft.update(mode='ref',refs=refs)
    if 'refs' in draft['pro']:
        keep={r['file'] for r in refs}
        draft['pro']['refs']=[r for r in draft['pro']['refs'] if r.get('file') in keep]


def valid_images(files):
    return isinstance(files,list) and all(isinstance(f,str) and re.fullmatch(
        r'(?:[0-9a-f]{32}\.(?:png|jpg|jpeg|webp)|H3_[0-9a-f_]+\.png)',f) for f in files)


def check_images(s,files):
    require(valid_images(files),'片段参考图无效')
    for f in files:s.media(f,'image')
    return list(files)


def clip_images(row):
    return row.get('nextImages', (current(row) or {}).get('images',row.get('images')))


def apply_images(d,files,video):
    if files is None:return
    # Retain non-image reference order, slot IDs and matching per-reference options.
    refs=d['refs']
    previous=[v for v in refs if v['type']=='image']
    it=iter(files)
    def image(f):
        for i,v in enumerate(previous):
            if v['file']==f:return previous.pop(i)
        return dict(file=f,type='image')
    result=[]
    for v in refs:
        if v['type']!='image':result.append(v)
        elif (f:=next(it,None)):result.append(image(f))
    result.extend(image(f) for f in it)
    d['refs']=result
    if 'refs' in d['pro']:
        d['pro']['refs']=[v for v in d['pro']['refs'] if any(
            r['file']==v.get('file') and r.get('slotId')==v.get('slotId') for r in result)]
    if not video:
        if files:d['mode']='ref'
        else:bind_stills(d,True)


def bind_track(s,group,draft,source_has_audio):
    """Freeze the selected track and its timeline window for retry/merge."""
    x=draft['pro']
    source=group['source']
    standalone=[r['file'] for r in draft['refs'] if r['type']=='audio']
    file=x.get('audioFile')
    if not file and draft.get('forceAudio'):
        file=standalone[0] if len(standalone)==1 else source
    window=bool(x.get('audioStart') or x.get('audioEnd'))
    if not file:
        require(not window,'请指定音轨或选中沿用原声')
        group['audio']='generated' if draft.get('sound') else 'none'
        return
    require(not standalone or standalone==[file],'指定音轨与音频参考冲突，请只保留一条音轨')
    if file==source:
        require(source_has_audio,'原片没有音轨，请关闭沿用原声或指定其他音轨')
    else:track_info(pro.media(s,file,'sound'))
    group['audio']='generated' if window else 'source'
    if window or file!=source:
        track=group['track']=dict(audioFile=file)
        if window:
            start,end=x.get('audioStart') or '0',x.get('audioEnd') or '0'
            require(float(end)>float(start),'锁定终点必须晚于起点')
            track.update(audioStart=start,audioEnd=end)
    if standalone:
        # The saved prompt may refer to this particular slot by name.
        ref=next(r for r in draft['refs'] if r['type']=='audio')
        def matches(r):return r.get('file')==file and r.get('slotId')==ref.get('slotId')
        group['audioRef']=dict(slotId=ref.get('slotId'),
            refs=[r for r in x.get('refs',[]) if matches(r)],
            mentions={name:r for name,r in x.get('mentions',{}).items() if matches(r)})


def restore_audio_ref(g,d):
    """Keep the group's audio binding while allowing visual edits on retry."""
    if g['audio']!='source' and not g.get('track'):return
    saved=g.get('audioRef')
    file=g.get('track',{}).get('audioFile')
    stale={r['file'] for r in d['refs'] if r['type']=='audio' and (saved or r['file']!=file)}
    x=d['pro']
    if stale:
        d['refs']=[r for r in d['refs'] if r['file'] not in stale]
        if 'refs' in x:x['refs']=[r for r in x['refs'] if r.get('file') not in stale]
        if 'mentions' in x:x['mentions']={k:r for k,r in x['mentions'].items() if r['file'] not in stale}
    if saved:
        ref=dict(type='audio',file=file)
        if saved['slotId'] is not None:ref['slotId']=saved['slotId']
        d['refs'].append(ref)
        if saved['refs']:x.setdefault('refs',[]).extend(copy.deepcopy(saved['refs']))
        if saved['mentions']:x.setdefault('mentions',{}).update(copy.deepcopy(saved['mentions']))


def audio_window(track,start,count,hz):
    """Intersect the timeline lock with the guide, including overlap and padding."""
    offset=float(start/hz)
    lo=max(0,round(float(track.get('audioStart') or 0)-offset,3))
    hi=min(round(count/FPS,3),round(float(track['audioEnd'])-offset,3))
    return dict(audioStart=str(lo),audioEnd=str(hi)) if lo<hi else {}


def clip_track(s,g,d,video,wav,start,count,hz):
    x=d['pro']
    for k in ('audioFile','audioStart','audioEnd'):x.pop(k,None)
    d.update(forceAudio=False,sound=g['audio']=='generated')
    track=g.get('track',{})
    if g['audio']!='source' and not track:return
    file=track.get('audioFile',g['source'])
    if 'audioEnd' in track:
        window=audio_window(track,start,count,hz)
        if not window:return
        x.update(window)
    if file==g['source']:
        local=video
    else:
        audio_clip(pro.media(s,file,'sound'),s.IN/wav,start,count,hz)
        local=wav
        # A video chosen for its soundtrack may also have its own visual slot.
        # Only standalone audio slots should follow the temporary WAV.
        if any(r['file']==file and r['type']=='audio' for r in d['refs']):
            for r in [*d['refs'],*x.get('refs',[]),*x.get('mentions',{}).values()]:
                if r.get('file')==file:r['file']=local
    # A single guide can provide the sound directly. With auxiliary
    # guides the engine needs one explicit, unambiguous audio reference.
    if file==g['source'] and sum(r['type']=='video' for r in d['refs'])==1:
        d['forceAudio']=True
    else:x['audioFile']=local
    d['sound']=False


def merge_audio(g,choice):
    require(choice in ('plan','source','none') and (choice!='source' or g['source']),'分段音轨无效')
    if choice=='plan':return g['audio'],g.get('track',{}).get('audioFile')
    return choice,None


def edit(desk, p, who):
    s = desk.s
    with s.lock:
        desk.ensure(p,who)
        project,pid = desk.project,desk.db['current']
        require(p.get('rev')==project['rev'],'草稿已更新，请重试')
        op = p['act']
        group = project.get('segments',{})
        if op=='probe':
            file,src = source(desk,p.get('source') or project['draft'].get('view'))
            return dict(file=file,**probe(src,timeline(p.get('options',{})),details=True))
        require(p.get('group')==group.get('id'),'分段方案已变更')
        if op=='cancel' and group.get('stop'):return desk.snapshot()
        if op in ('pause','cancel','resume') and getattr(desk,'segment_owner',None)==pid:
            require(group['status']!='merging' or (op=='cancel' and group.get('task')),'正在合成')
            if op=='cancel':
                group['stop']=True
                key = group.get('task')
                if key and ((s.active and s.active['id']==key) or any(j['id']==key for j in desk.queue)):
                    desk.action('cancel',dict(pid=pid,id=key),who)
            group['pause']=op=='pause'
            desk.record(who,dict(pause='本段完成后暂停',resume='继续分段',cancel='停止分段')[op])
            return desk.snapshot()
        require(not getattr(desk,'segment_owner',None),'已有分段任务')
        draft = copy.deepcopy(project['draft'])
        if op=='open':
            old = project.get('segmentArchive',[])
            target = next((v for v in old if v['id']==p['id']),None)
            require(target,'找不到分段方案')
            old.remove(target)
            if group:old.insert(0,group)
            project['segments']=target
            desk.record(who,'打开分段',target['id'])
            return desk.snapshot()
        if op in ('start','retry','resume','repair'):
            model=s.scan().get(draft.get('dit'),{})
            require(model.get('installed') and model.get('kind') in ('dit','extra'),'请先选择已安装的主模型')
        latent=(p.get('options',{}) if op=='start' else group.get('options',{})).get('carry')=='latent'
        if latent and op in ('start','resume','retry','repair','merge'):
            require(compat.supports(s,'latentChain'),'潜空间续写需要 Tela 0.6.0+')
            require(op!='repair','连续解码不使用双向修复')
        if op=='start':
            require(draft.get('prompt','').strip() or (len(p.get('prompts',[]))==len(p['lengths']) and
                    all(v.strip() for v in p['prompts'])),'请输入提示词')
            require(not any(draft['pro'].get(k) for k in ('tool','window-frames','longFrames','shots','keyframes','pins')),
                    '请关闭分窗和故事板，使用普通全能参考')
            text_only=p.get('textOnly') is True
            require(not (text_only and (p.get('imageOnly') or p.get('source'))),'请选择一种分段来源')
            if text_only or p.get('imageOnly') is True:
                file,sound='',False
                frames=sum(p['lengths'])
                bind_stills(draft,text_only or ('clipImages' in p and not any(v['type']=='image' for v in draft['refs'])))
            else:
                file,src = source(desk,p.get('source'))
                bind_video(draft,file)
                frames,sound,_ = probe(src,timeline(p.get('options',{})))
            new = plan(file,frames,p['lengths'],p.get('options',{}),p.get('prompts',[]),p.get('cutBefore',[]))
            bind_track(s,new,draft,sound)
            if new['options']['prefixNoise']:
                require(compat.supports(s,'prefix-noise-aug'),'前缀噪声需要 Tela 0.6.0+')
            if 'clipImages' in p:
                pictures=p['clipImages']
                require(isinstance(pictures,list) and len(pictures)==len(new['parts']),'片段和图片组数量不一致')
                for part,files in zip(new['parts'],pictures):
                    part['images']=check_images(s,files)
            require(not new['options']['flowColor'] or flow_color.available(),'请运行启动脚本 --install-flow 后重启工作台')
            if group:project.setdefault('segmentArchive',[]).insert(0,group)
            group = project['segments'] = new
            if text_only:group['textOnly']=True
            group['size']=draft['size']
        else:
            require(group and re.fullmatch('[0-9a-f]{12}',group['id']),'没有分段方案')
        rows = group['parts']
        index = p.get('index',0)
        require(type(index)==int and 0<=index<len(rows),'片段编号无效')
        row = rows[index]
        if op=='select':
            v = p['version']
            require(type(v)==int and 0<=v<len(row['versions']),'版本不存在')
            if row['selected']!=v:invalidate(rows,index)
            row['selected']=v
            group.pop('result',None)
            desk.record(who,'选择片段版本',f'{index+1} / V{v+1}')
            return desk.snapshot()
        if op=='restore':
            require(index and row.get('bridge'),'没有修复版本')
            if row.pop('bridge').get('enabled'):group.pop('result',None)
            desk.record(who,'恢复原接缝',str(index))
            return desk.snapshot()
        require(op in ('start','retry','resume','merge','repair'),'分段操作无效')
        if op=='merge':
            require(all(current(r) for r in rows),'请先完成所有片段')
            mode = p.get('join',group['options']['join'])
            require(mode=='latent' if latent else mode in ('smart','direct','fade'),'合成方式无效')
            settings={**group['options'],**p.get('options',{})}
            strength=settings.get('match',0)
            require(type(strength)==int and 0<=strength<=100,'颜色匹配强度无效')
            require(group['source'] or settings.get('fps')!='source','纯图分段请选择数值帧率')
            seam=settings.get('seamMatch',100)
            require(type(seam)==int and 0<=seam<=100,'接缝校色强度无效')
            flow=settings.get('flowColor',False)
            require(type(flow)==bool,'光流校色设置无效')
            require(not flow or flow_color.available(),'请运行启动脚本 --install-flow 后重启工作台')
            manual = p.get('cuts', [r.get('manual') for r in rows])
            require(len(manual)==len(rows) and all(c is None or type(c)==int and r['start']-r['at']<=c<=0
                    for c,r in zip(manual,rows)),'接点超出范围')
            chosen=p.get('bridges',[r['bridge']['id'] for r in rows if r.get('bridge',{}).get('enabled')])
            require(isinstance(chosen,list) and all(any(r.get('bridge',{}).get('id')==key for r in rows) for key in chosen),'修复版本已更改')
            if latent:
                require(not (flow or strength or seam or chosen or any(v is not None for v in manual)),'连续解码不使用切点、修复或校色')
            audio_choice=p.get('mergeAudio',group.get('mergeAudio','plan'))
            merge_audio(group,audio_choice)
            if audio_choice=='source':
                track_info(s.media(group['source'],'video'))
            group['options'].update(encoding(settings),join=mode,match=strength,seamMatch=seam,flowColor=flow)
            group['mergeAudio']=audio_choice
            for r,c in zip(rows,manual):
                r['manual']=c
                if r.get('bridge'):r['bridge']['enabled']=r['bridge']['id'] in chosen
            indices=[]
        else:
            if op=='repair':
                if group.get('textOnly'):bind_stills(draft,True)
                apply_images(draft,clip_images(row),group['source'])
                require(index and current(row) and current(rows[index-1]),'请先生成接缝两侧的片段')
                require(draft['size']==group['size'],'请恢复分段时的分辨率')
                draft['_repair']=bridge_spec(rows[index-1],row,timeline(group['options']),p.get('gap',12))
                require(isinstance(p.get('prompt',''),str),'提示词无效')
                draft['prompt']=p.get('prompt','').strip() or current(row)['prompt']
            elif op!='start':
                if group['source']:
                    desk.s.media(group['source'],'video')
                    bind_video(draft,group['source'])
                    restore_audio_ref(group,draft)
                else:bind_stills(draft,group.get('textOnly',False) or
                    ('images' in row and not any(v['type']=='image' for v in draft['refs'])))
                require(draft['size']==group['size'],'请恢复分段时的分辨率')
            require(not any(draft['pro'].get(k) for k in ('tool','window-frames','longFrames','shots','keyframes','pins')),
                    '分段请使用普通全能参考，关闭分窗和故事板')
            if op=='retry' and 'images' in p:
                row['nextImages']=check_images(s,p['images'])
            if op=='retry' and 'prompt' in p:
                require(isinstance(p['prompt'],str) and '\0' not in p['prompt'],'提示词过长')
                row['prompt']=p['prompt']
            indices=[index] if op in ('retry','repair') else [i for i,r in enumerate(rows) if not current(r)]
            require(indices,'没有待生成片段')
        group['repairing']=op=='repair'
        group.update(status='preparing' if indices else 'merging',pause=False,stop=False,error='',task=None)
        desk.segment_owner=pid
        desk.record(who,'开始分段' if indices else '开始合成',str(len(rows)))
        threading.Thread(target=worker,args=(desk,pid,who,group,draft,indices,op),daemon=True).start()
        return desk.snapshot()


def guide_span(g,i,is_cut):
    row,opts=g['parts'][i],g['options']
    hz=timeline(opts)
    if opts['carry']=='latent':
        origin,count,_=latent_chain.layout(g['parts'],hz,opts['overlap'])[i]
        return origin,count,FPS
    start = row['at'] if is_cut else row['start']
    n = row['end']-start
    required=math.ceil(n*FPS/hz)
    count = 5+17*((required-5+16)//17)
    require(n>=5 and start>=0,'片段区间无效')
    return start,count,hz


def prepare(s,g,i,video):
    row,opts=g['parts'][i],g['options']
    src=s.media(g['source'],'video') if g['source'] else None
    is_cut=bool(row.get('hardCut') or src and i and opts['scenes'] and scene(src,row['at'],timeline(opts)))
    origin,count,hz=guide_span(g,i,is_cut)
    if src:clip(src,s.IN/video,origin,count,True,hz)
    return video,row['at'] if is_cut else row['start'],count,is_cut


def render(desk,pid,who,g,draft,i,prepared,preparing_at):
    s=desk.s
    video,start,count,is_cut=prepared
    row=g['parts'][i]
    opts=g['options']
    at=row['at']
    d = copy.deepcopy(draft)
    files=clip_images(row)
    apply_images(d,files,g['source'])
    d.update(frames=count,label=f'片段 {i+1:02}',prompt=row['prompt'].strip() or d['prompt'])
    ref = next((r for r in d['refs'] if r['file']==g['source']),None)
    tail=secrets.token_hex(16)+'.mp4'
    wav=secrets.token_hex(16)+'.wav'
    d['pro'].pop('extendSources',None)
    d['pro'].pop('prefix-noise-aug',None)
    image=secrets.token_hex(16)+'.png'
    parent=None
    try:
        if ref:
            ref['file']=video
            for binding in d['pro'].get('mentions',{}).values():
                if binding['file']==g['source'] and binding.get('slotId')==ref.get('slotId'):
                    binding['file']=video
        hz=timeline(opts)
        if opts['carry']=='latent':
            origin=latent_chain.layout(g['parts'],hz,opts['overlap'])[i][0]
            clip_track(s,g,d,video,wav,origin,count,FPS)
        else:clip_track(s,g,d,video,wav,start,count,hz)
        for r in d['pro'].get('refs',[]):
            if ref and r.get('file')==g['source'] and r.get('slotId')==ref.get('slotId'):
                r['file']=video
                r.pop('window',None)
        if i:
            d['pro'].pop('first',None)
            prev = g['parts'][i-1]
            if opts['carry']=='latent' and not is_cut:
                require(current(prev),'请先生成上一段')
                parent=current(prev)['id']
                latent_chain.checked(path_for(desk,pid,parent))
            elif not is_cut and opts['anchor'] and opts.get('carry')!='off' and current(prev):
                parent=current(prev)['id']
                path = path_for(desk,pid,parent)
                pos = min(at-1,start)-prev['start']
                room=math.floor((at-start)*FPS/timeline(opts))
                if opts.get('carry')=='multi' and room>=5:
                    if opts.get('prefixNoise'):d['pro']['prefix-noise-aug']=str(opts['prefixNoise'])
                    frames=5+17*((room-5)//17)
                    guide(path,s.IN/tail,round(pos*FPS/timeline(opts)),frames)
                    d['pro']['extendSources']=[dict(file=tail,frames=frames,at=0,silent=True)]
                else:
                    ff(*source_args(path,pos,timeline(opts)),'-frames:v',1,s.IN/image)
                    d['pro']['first']=image
        if i<len(g['parts'])-1:d['pro'].pop('last',None)
        if not g['source'] and (d['pro'].get('first') or d['pro'].get('extendSources')):
            d['mode']='ref'
        take=dict(start=start,scene=is_cut,parent=parent,preparingAt=preparing_at)
        j=queue_clip(desk,pid,who,g,d,i,take=take)
        with s.lock:
            if not j or g['stop']:return
            record=desk.documents.jobs[pid][j['id']]
            record_take(g,record)
            desk.record(who,'片段完成',d['label'],pid,job=j['id'])
    finally:
        for name in (image,tail,wav):
            (s.IN/name).unlink(missing_ok=True)


def record_take(g,record):
    info=record.get('segment',{})
    take=info.get('take')
    if not take or info.get('group')!=g['id']:return
    i=info['index']
    row=g['parts'][i]
    if len(row['versions'])+1!=info['version']:return
    files=clip_images(row)
    invalidate(g['parts'],i)
    row.update(start=take['start'],scene=take['scene'],selected=len(row['versions']))
    row['versions'].append(dict(id=record['id'],parent=take['parent'],prompt=record['params']['prompt'],
        prepareSeconds=round(max(0,take['queuedAt']-take['preparingAt']),3),
        queueSeconds=round(max(0,record['start']-take['queuedAt']),3),
        renderSeconds=round(max(0,record['end']-record['start']),3)))
    if files is not None:
        row['versions'][-1]['images']=files
        row.pop('nextImages',None)
    g.pop('result',None)
    g['task']=None
    return True


def queue_clip(desk,pid,who,g,d,i,repair=False,take=None):
    s=desk.s
    row=g['parts'][i]
    with s.lock:
        if g['stop']:return
        require(pid==desk.db['current'],'项目已切换，请返回原项目继续')
        info=dict(group=g['id'],index=i,version=len(row['versions'])+1,repair=repair)
        if take:info['take']=take
        opt=g['options']
        if opt['carry']=='latent':
            overlap=latent_chain.layout(g['parts'],timeline(opt),opt['overlap'])[i][2]
            info.update(latent=True,overlap=overlap,noise=opt['prefixNoise'],
                        parent=current(g['parts'][i-1])['id'] if overlap else None)
        # submit builds and validates before enqueueing. Do not repeat the
        # prompt preparation and model catalog scan in a separate dry run.
        j=desk.submit(dict(pid=pid),who,prepared=d,segment=info)
        g.update(task=j['id'],status='rendering')
        desk.record(who,'分段生成',d['label'],pid,job=j['id'])
    with desk.task_changed:
        desk.task_changed.wait_for(lambda:not desk.job_in_progress(j['id']))
        if g['stop']:return
        record=desk.documents.jobs[pid][j['id']]
        if record['status']!='done':
            # The portable job omits error messages containing local paths.
            failure='任务已取消' if record['status']=='cancelled' else (s.job_record(j['id']) or {}).get('error')
            raise ValueError(f'第 {i+1} 段未完成，{failure or "请查看运行日志"}')
        return j


def bind_stills(d,text_only):
    if text_only:
        d.update(mode='text',refs=[],forceAudio=False)
        for k in ('first','last','refs','ref-mask','refmod','extendSources'):
            d['pro'].pop(k,None)
        return
    d['refs']=[r for r in d['refs'] if r['type']=='image']
    require(d['refs'],'请在全能参考中添加图片')
    if 'refs' in d['pro']:
        d['pro']['refs']=[v for v in d['pro']['refs'] if any(r['file']==v.get('file') for r in d['refs'])]
    d.update(mode='ref',forceAudio=False)


def invalidate(rows,i):
    for row in rows[i:i+2]:row.pop('bridge',None)


def repair_join(desk,pid,who,g,d,i):
    s=desk.s
    a,b=g['parts'][i-1:i+1]
    spec=d.pop('_repair')
    n,gap=spec['count'],spec['gap']
    hz=timeline(g['options'])
    names=[secrets.token_hex(16)+'.mp4' for _ in range(2)]
    d.update(mode='ref',sound=False,forceAudio=False,frames=n*2+gap,label=f'修复接缝 {i:02}–{i+1:02}')
    d['refs']=[v for v in d['refs'] if v['type']=='image']
    for k in ('first','last','refs','audioFile','audioStart','audioEnd','extendSources'):
        d['pro'].pop(k,None)
    d['pro']['extendSources']=[]
    try:
        for row,name,offset,at in [(a,names[0],b['at']-spec['before'],0),(b,names[1],b['at']+spec['after'],n+gap)]:
            start=round((offset-row['start'])*FPS/hz)-(0 if at else n)
            guide(path_for(desk,pid,current(row)['id']),s.IN/name,start,n)
            d['pro']['extendSources'].append(dict(file=name,frames=n,at=at,silent=True))
        j=queue_clip(desk,pid,who,g,d,i,True)
        with s.lock:
            if not j or g['stop']:return
            require(probe(path_for(desk,pid,j['id']))[0]>=2*n+gap,'修复结果太短')
            b['bridge']=dict(spec,id=j['id'],enabled=False,left=current(a)['id'],right=current(b)['id'])
            desk.record(who,'接缝修复完成',d['label'],pid,job=j['id'])
    finally:
        for name in names:(s.IN/name).unlink(missing_ok=True)


def assembly_seconds(began,end,rows,jobs):
    """Count this run once, plus earlier renders actually used in the film."""
    keys={current(row)['id'] for row in rows}
    keys.update(row['bridge']['id'] for row in rows if row.get('bridge',{}).get('enabled'))
    seconds=max(0,end-began)
    for key in keys:
        job=jobs.get(key,{})
        start,stop=job.get('start'),job.get('end')
        if all(isinstance(t,(int,float)) and math.isfinite(t) for t in (start,stop)) and 0<start<stop<=began:
            seconds+=stop-start
    return seconds


def merge_latents(desk,pid,g,paths,rows,src,tmp,soundtrack=None):
    import runtime, host
    s=desk.s
    opts=g['options']
    spans=latent_chain.layout(rows,timeline(opts),opts['overlap'])
    chains=[]
    sections=[]
    for i,(path,(_,_,carry)) in enumerate(zip(paths,spans)):
        if carry:
            require(current(rows[i]).get('parent')==current(rows[i-1])['id'],f'第 {i+1} 段衔接已改变，请重做本段')
        else:
            chains.append([])
            sections.append(dict(start=rows[i]['at'],at=rows[i]['at'],scene=True))
        sections[-1]['end']=rows[i]['end']
        chains[-1].append(str(latent_chain.checked(path))+(f':overlap={carry}' if carry else ''))
    # Recover the selected decoders from the catalog, never a saved command line.
    params=desk.documents.jobs[pid][current(rows[0])['id']]['params']
    opts_engine=desk.db.get('engine',{})
    files=s.scan()
    flags=[]
    for flag,model in [('--video-vae-decode',opts_engine.get('decoder') or params.get('video')),('--audio-vae',params.get('audio'))]:
        if model:
            require(files.get(model,{}).get('installed'),'缺少解码器 '+str(model))
            flags.extend([flag,files[model]['path']])
    for key in ('device','ram-budget','spill-dir'):
        if opts_engine.get(key):flags+=['--'+key,opts_engine[key]]
    flags+=['--vram-budget',opts_engine.get('vram') or pro.budget(params['vram'])]
    decoded=[]
    with s.lock:runtime.release()
    try:
        for n,inputs in enumerate(chains):
            raw=tmp.with_suffix(f'.decode-{n}.mp4')
            require(not raw.exists() and not raw.is_symlink(),'解码输出已存在')
            decoded.append(raw)
            cmd=latent_chain.decode_args(s.EXE,flags,inputs,raw,final=True)
            result=subprocess.run(cmd,cwd=s.ENGINE,env=runtime.env_for(s,dict(params=dict(engine=opts_engine))),
                stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,creationflags=host.NO_WINDOW)
            require(not result.returncode,result.stdout.decode('utf8','replace')[-430:] or '连续解码失败')
        # Trim H3 padding once per continuous take, never at an internal overlap.
        assemble(decoded,sections,src,g['audio'],'direct',tmp,opts,soundtrack=soundtrack)
    finally:
        for raw in decoded:raw.unlink(missing_ok=True)


def merge(desk,pid,who,g,draft):
    s=desk.s
    key=datetime.now().strftime('H3_%Y%m%d_%H%M%S_')+secrets.token_hex(3)
    latent=g['options']['carry']=='latent'
    waited=0
    with s.lock:
        g.update(status='merging',task=None)
        desk.record(who,'合成片段',pid=pid)
        paths=[path_for(desk,pid,current(r)['id']) for r in g['parts']]
        audio,track=merge_audio(g,g.get('mergeAudio','plan'))
        soundtrack=pro.media(s,track,'sound') if track and audio=='source' else None
        src=s.media(g['source'],'video') if (audio=='source' and not soundtrack or g['options'].get('fps')=='source') else None
        dest,naming=desk.output_plan(pid,dict(draft,mode='ref',pro={}),key,s.scan()) if pid=='general' else (desk.outputs_dir(pid),None)
        require(dest.resolve()==dest and dest.is_dir(),'项目目录无效')
        tmp=dest/(key+'.tmp.mp4')
        rows=copy.deepcopy(g['parts'])
    try:
        bridges={i:(path_for(desk,pid,r['bridge']['id']),r['bridge']) for i,r in enumerate(rows) if r.get('bridge',{}).get('enabled')}
        if latent:
            ready=threading.Event()
            with s.lock:
                queued=time.monotonic()
                g['task']=key
                desk.queue.append(dict(id=key,pid=pid,who=who,label='分段合成',mergeSlot=ready))
                desk.dispatch()
                if not ready.is_set():desk.record(who,'合成排队',pid=pid)
            ready.wait()
            with s.lock:
                require(not g['stop'],'合成已取消')
                waited=time.monotonic()-queued
                desk.record(who,'连续解码',pid=pid)
            merge_latents(desk,pid,dict(g,audio=audio),paths,rows,src,tmp,soundtrack)
        else:assemble(paths,rows,src,audio,g['options']['join'],tmp,g['options'],bridges,soundtrack)
        with s.lock:
            params=dict(mode='ref',size=g['size'],frames=rows[-1]['end'],prompt='',label='分段合成',
                        engine={'name':desk.db.get('engine',{}).get('name','')})
            name=pro.output_name(naming or params,key,desk.db['projects'][pid]['name'],dest,
                {pro.label_file(q) for q in desk.queue+([s.active] if s.active else [])})
            tmp.rename(dest/name)
            end=time.time()
            s.persist(dict(id=key,pid=pid,params=params,who=who,label='分段合成',outputName=name,
                           outputDir=str(dest),start=g['began'],end=end,status='done',assembly=g['id'],
                           workSeconds=max(0,assembly_seconds(g['began'],end,rows,desk.documents.jobs[pid])-waited)))
            g.update(parts=rows,result=key)
            desk.record(who,'合成完成',name,pid,job=key)
    finally:
        if latent:
            with s.lock:
                if desk.decoding_chain and desk.decoding_chain['id']==key:
                    desk.decoding_chain=None
                else:
                    desk.queue[:]=[j for j in desk.queue if j['id']!=key]
                desk.notify_tasks()
                desk.dispatch()
        tmp.unlink(missing_ok=True)


def worker(desk,pid,who,g,draft,indices,op):
    state='done'
    try:
        with desk.s.lock:g['began']=time.time()
        if op=='repair':
            g.update(index=indices[0],status='preparing')
            repair_join(desk,pid,who,g,draft,indices[0])
            if g['stop']:state='cancelled'
            return
        # Prepare only the clip about to be queued. A pause or cancellation
        # should not cut the rest of a long video or leave temporary clips.
        for i in indices:
            with desk.s.lock:
                if g['stop'] or g['pause'] or desk.db['current']!=pid:
                    state='paused'
                    break
                preparing_at=time.time()
                g.update(index=i,status='preparing',task=None)
                desk.record(who,'切分参考视频' if g['source'] else '准备片段',f"{i+1}/{len(g['parts'])}",pid)
            video=secrets.token_hex(16)+'.mp4'
            try:
                prepared=prepare(desk.s,g,i,video)
                with desk.s.lock:
                    if g['stop'] or g['pause'] or desk.db['current']!=pid:
                        state='paused'
                        break
                render(desk,pid,who,g,draft,i,prepared,preparing_at)
            finally:(desk.s.IN/video).unlink(missing_ok=True)
        if g['stop']:state='cancelled'
        elif state=='paused' or not all(current(r) for r in g['parts']):state='paused'
        elif op=='merge' or g['options']['auto'] and not g['pause']:merge(desk,pid,who,g,draft)
    except Exception as exc:
        state='cancelled' if g['stop'] else 'error'
        with desk.s.lock:g['error']=str(exc)[:500] if state=='error' else ''
    finally:
        with desk.s.lock:
            g.update(status=state,task=None,pause=False,repairing=False)
            desk.segment_owner=None
            desk.record(who,{'done':'分段完成','paused':'分段已暂停','cancelled':'分段已停止','error':'分段失败'}[state],g['error'],pid)


def validate_document(project):
    """Only accept relative media IDs and frame positions from a portable project."""
    groups = project.get('segmentArchive',[])
    require(isinstance(groups,list),'无效的分段列表')
    for g in groups+([project['segments']] if 'segments' in project else []):
        require(re.fullmatch('[0-9a-f]{12}',g['id']) and
                (g['source']=='' or re.fullmatch(r'(?:[0-9a-f]{32}|H3_[0-9a-f_]+)\.(?:mp4|mov|webm|mkv|avi|m4v)',g['source'])),'无效的分段来源')
        rows=g['parts']
        lengths=[r['end']-r['at'] for r in rows]
        require(all(type(r.get('hardCut',False))==bool for r in rows),'切镜位置无效')
        expected=plan(g['source'],sum(lengths),lengths,g['options'],[r['prompt'] for r in rows],
                      [i for i,r in enumerate(rows) if r.get('hardCut')])
        if 'track' in g:
            track=g['track']
            require(isinstance(track,dict) and set(track) in ({'audioFile'},{'audioFile','audioStart','audioEnd'})
                    and re.fullmatch(r'(?:[a-f0-9]{32}|H3_[0-9a-f_]+)\.(?:mp4|mov|webm|mkv|avi|m4v|mp3|wav|m4a|flac)',track['audioFile']),
                    '分段音轨无效')
            pro.validate(track)
            if 'audioEnd' in track:require(float(track['audioEnd'])>float(track['audioStart']),'分段音轨无效')
        if 'audioRef' in g:
            saved=g['audioRef']
            file=g.get('track',{}).get('audioFile','')
            require(file.endswith(('.mp3','.wav','.m4a','.flac')) and isinstance(saved,dict)
                    and set(saved)=={'slotId','refs','mentions'}
                    and (saved['slotId'] is None or isinstance(saved['slotId'],str)),'分段音轨无效')
            pro.validate(dict(refs=saved['refs'],mentions=saved['mentions']))
            require(all(r.get('file')==file and r.get('slotId')==saved['slotId']
                        for r in [*saved['refs'],*saved['mentions'].values()]),'分段音轨无效')
        require(expected['options']=={**OPTIONS,**g['options']} and g['audio'] in ('source','none','generated')
                and type(g['index'])==int and 0<=g['index']<len(rows),'分段设置无效')
        merge_audio(g,g.get('mergeAudio','plan'))
        for i,(r,e) in enumerate(zip(rows,expected['parts'])):
            for record in [r,*r['versions']]:
                for field in ('images','nextImages'):
                    require(field not in record or valid_images(record[field]),'片段参考图无效')
            if r.get('bridge'):
                b=r['bridge']
                require(i and type(b['enabled'])==bool and re.fullmatch('H3_[0-9a-f_]+',b['id']) and b==dict(
                    bridge_spec(rows[i-1],r,timeline(g['options']),b['gap']),enabled=b['enabled'],id=b['id'],
                    left=current(rows[i-1])['id'],right=current(r)['id']),'接缝修复记录无效')
            require(type(r['start'])==int and r['at']==e['at'] and r['start'] in (e['start'],e['at'])
                    and type(r['selected'])==int and -1<=r['selected']<len(r['versions']),'分段时间线无效')
            for v in r['versions']:
                require(re.fullmatch('H3_[0-9a-f_]+',v['id']),'片段编号无效')
        if g.get('result'):require(re.fullmatch('H3_[0-9a-f_]+',g['result']),'合成编号无效')
        if g['status'] in BUSY:g.update(status='paused',task=None,pause=False)
