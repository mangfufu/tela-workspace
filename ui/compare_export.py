"""Stream a temporary two-up comparison without adding a project asset."""
import json
import math
import tempfile
import threading
from fractions import Fraction
from pathlib import Path

from segments import ff, require, run, source

_export_slot = threading.Lock()


def video_info(path):
    data = json.loads(run('ffprobe', '-v', 'error', '-protocol_whitelist', 'file',
                          '-show_streams', '-of', 'json', path))
    streams = data['streams']
    video = next((v for v in streams if v['codec_type'] == 'video'), None)
    require(video, '找不到视频流')
    w, h = video['width'], video['height']
    if any(int(side.get('rotation', 0)) % 180 for side in video.get('side_data_list', [])):
        w, h = h, w
    rate = video.get('avg_frame_rate') or '0/0'
    if rate == '0/0' or not 0 < Fraction(rate) <= 120:
        rate = '24'
    return w, h, rate, any(v['codec_type'] == 'audio' for v in streams)


def export(desk, params, stream):
    layout = params.get('layout')
    require(layout in ('horizontal', 'vertical'), '请选择并排或竖排')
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
            scale = min(max(1, ow / w, oh / h), 4096 / max(w, h))
            w, h = (max(2, round(n * scale / 2) * 2) for n in (w, h))
            stack = 'hstack' if layout == 'horizontal' else 'vstack'
            fit = (f'setpts=PTS-STARTPTS,fps={rate},scale={w}:{h}:force_original_aspect_ratio=decrease:'
                   f'force_divisible_by=2,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p')
            graph = f'[0:v:0]{fit}[left];[1:v:0]{fit}[right];[left][right]{stack}=shortest=1[out]'
            audio = (['-map', '0:a:0' if sound else '1:a:0', '-af', 'apad', '-c:a', 'aac',
                      '-b:a', '192k', '-shortest'] if sound or other_sound else ['-an'])
            ff('-protocol_whitelist', 'file', '-ss', start, '-i', a,
               '-protocol_whitelist', 'file', '-i', b, '-filter_complex', graph, '-map', '[out]',
               '-c:v', 'libx264', '-threads', '4', '-preset', 'veryfast', '-crf', '17',
               *audio, '-movflags', '+faststart', dest)
            return stream(dest)
    finally:
        _export_slot.release()
