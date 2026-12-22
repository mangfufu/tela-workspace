"""Stream a temporary two-up comparison without adding a project asset."""
import json
import math
import tempfile
import threading
from fractions import Fraction
from pathlib import Path

from segments import encoding, ff, require, run, source

_export_slot = threading.Lock()


def _streams(path):
    data = json.loads(run('ffprobe', '-v', 'error', '-protocol_whitelist', 'file',
                          '-show_streams', '-of', 'json', path))
    streams = data['streams']
    video = next((v for v in streams if v['codec_type'] == 'video'), None)
    require(video, '找不到视频流')
    return video, any(v['codec_type'] == 'audio' for v in streams)


def video_info(path):
    video, sound = _streams(path)
    w, h = video['width'], video['height']
    if any(int(side.get('rotation', 0)) % 180 for side in video.get('side_data_list', [])):
        w, h = h, w
    rate = video.get('avg_frame_rate') or '0/0'
    for rate in (rate, video.get('r_frame_rate'), '24'):
        try:
            if Fraction(rate)>0:break
        except (TypeError,ValueError,ZeroDivisionError):pass
    return w, h, rate, sound


def export(desk, params, stream):
    layout = params.get('layout')
    require(layout in ('horizontal', 'vertical','wipe'), '对比布局无效')
    options=params.get('encoding',{})
    require(isinstance(options,dict),'编码参数无效')
    opts=encoding({'fps':'source','preset':'veryfast','crf':17,**options})
    pos=params.get('wipePos',50)
    require(type(pos) in (float,int) and 0<=pos<=100,'划线位置无效')
    start = params.get('start', 0)
    require(type(start) in (float, int) and 0 <= start <= 86400 and math.isfinite(start), '时间无效')
    with desk.s.lock:
        require(params.get('pid') == desk.db['current'], '项目已切换')
        first, a = source(desk, params.get('original'))
        second, b = source(desk, params.get('output'))
        require(first != second, '请选择两个不同的视频')
    require(_export_slot.acquire(False), '正在导出另一条视频')
    try:
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / 'comparison.mp4'
            w, h, _, sound = video_info(a)
            ow, oh, rate, other_sound = video_info(b)
            # Match the monitor aspect, retaining the detail of the larger version.
            scale = max(1, ow / w, oh / h)
            if opts['fps']!='source':rate=str(opts['fps'])
            w, h = (max(2, round(n * scale / 2) * 2) for n in (w, h))
            stack = 'hstack' if layout == 'horizontal' else 'vstack'
            fit = (f'setpts=PTS-STARTPTS,fps={rate},scale={w}:{h}:force_original_aspect_ratio=decrease:'
                   f'force_divisible_by=2,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,format={opts["pixel"]}')
            operation=stack+'=shortest=1'
            if layout=='wipe':
                operation=f"blend=all_expr='if(lt(X,W*{pos/100:.9f}),A,B)':shortest=1"
                if 0<pos<100:operation+=f',drawbox=x={int(w*pos/100)}:y=0:w=2:h=ih:color=white:t=fill'
            graph = f'[0:v:0]{fit}[left];[1:v:0]{fit}[right];[left][right]{operation}[out]'
            # With two filtered inputs, -shortest can let unbounded apad run far
            # ahead of the encoder. Use the actual stacked video as the clock.
            has_audio = sound or other_sound
            picture = dest.with_name('picture.mp4') if has_audio else dest
            seek = ['-ss', start] if start else []
            ff('-protocol_whitelist', 'file', '-fflags', '+genpts', *seek, '-i', a,
               '-protocol_whitelist', 'file', '-fflags', '+genpts', '-i', b, '-filter_complex', graph, '-map', '[out]',
               '-c:v', opts['codec'], '-threads', '4', '-preset', opts['preset'], '-crf', opts['crf'],
               '-an', *([] if has_audio else ['-movflags', '+faststart']), picture)
            video, _ = _streams(picture)
            if has_audio:
                duration = video.get('duration')
                require(duration and float(duration) > 0, '无法确定对比视频时长')
                ff('-i', picture, '-protocol_whitelist', 'file', *(seek if sound else []), '-i', a if sound else b,
                   '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-af', f'apad=whole_dur={duration}',
                   '-c:a', 'aac', '-b:a', '192k', '-t', duration, '-movflags', '+faststart', dest)
            return stream(dest)
    finally:
        _export_slot.release()
