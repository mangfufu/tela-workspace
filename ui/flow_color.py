"""Optional motion-guided seam grading. The flow transports colour, never pixels."""

from pathlib import Path
import subprocess, sys, tempfile
from importlib.util import find_spec

PACKAGES = (
    Path(__file__).resolve().parents[1]
    / "runtime"
    / f"flow-{sys.platform}-{sys.version_info.major}{sys.version_info.minor}"
)
if PACKAGES.is_dir():
    sys.path.insert(0, str(PACKAGES))


def available():
    return all(find_spec(name) for name in ("cv2", "numpy"))


def windows(cuts, parts, fades, bridges, hz):
    # Keep corrections disjoint and out of transitions, even for very short clips.
    result = []
    for i, k in enumerate(cuts[1:-1], 1):
        if parts[i].get("scene") or fades[i] or i in bridges:
            continue
        left = k - cuts[i - 1] - bridges.get(i - 1, (None, {}))[1].get("after", 0)
        right = cuts[i + 1] - k - bridges.get(i + 1, (None, {}))[1].get("before", 0)
        if i + 1 < len(fades):
            right -= fades[i + 1]
        span = min(19, left // 2, right // 2, round(hz * 19 / 24))
        if span >= 2:
            result.append((k, span))
    return result


def stream(src, dst, W, H, regions):
    try:
        import cv2 as cv
        import numpy as np
    except (ImportError, OSError) as exc:
        raise ValueError(
            "Install flow correction / 请运行启动脚本 --install-flow 后重启工作台"
        ) from exc
    cv.setNumThreads(5)
    w, h = W // 2, H // 2
    n = w * h
    grid = np.indices((h, w), dtype=np.float32)[::-1].transpose(1, 2, 0).copy()
    dis = cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_FAST)

    def planes(f):
        return [
            f[: 4 * n].reshape(H, W),
            f[4 * n : 5 * n].reshape(h, w),
            f[5 * n :].reshape(h, w),
        ]

    def sample(f):
        y, u, v = planes(f)
        return np.dstack((cv.resize(y, (w, h), interpolation=cv.INTER_AREA), u, v))

    def warp(x, flow):
        return cv.remap(
            x, grid + flow, None, cv.INTER_LINEAR, borderMode=cv.BORDER_REPLICATE
        )

    def blur(x, s):
        return cv.GaussianBlur(x, (0, 0), s)

    def avg(x, s):
        return cv.resize(
            blur(cv.resize(x, (w // 4, h // 4), interpolation=cv.INTER_AREA), s / 4),
            (w, h),
        )

    def calc(x, y):
        return dis.calc(x, y, None)

    def fields(raw, k, span):
        frames = {
            i: sample(raw[i]).astype(np.float32) for i in range(k - span, k + span)
        }
        gray = {i: v[:, :, 0].astype("uint8") for i, v in frames.items()}

        def flow(i, j):
            return calc(gray[i], gray[j])

        f = flow(k - 1, k)
        b = flow(k, k - 1)
        err = np.linalg.norm(f + warp(b, f), axis=2)
        A, B = frames[k - 1], warp(frames[k], f)
        # Fit the temporal trend on both sides of the join in aligned coordinates.
        past = warp(frames[k - 2], flow(k - 1, k - 2))
        future = warp(frames[k + 1], flow(k - 1, k + 1))
        delta = B - A - 0.5 * ((A - past) + (future - B))
        weight = (
            np.exp(-(err**2) / 1.6)
            * np.exp(-np.sum((B - A) ** 2, axis=2) / 130)
            * np.exp(-np.sum((future - B) ** 2 + (past - A) ** 2, axis=2) / 100)
            * ((A[:, :, 0] > 18) & (A[:, :, 0] < 232))
        ).astype("float32")
        weight[:4] = weight[-4:] = 0
        weight[:, :4] = weight[:, -4:] = 0

        def smooth(weights):
            return avg(weights[:, :, None] * delta, 10) / (
                avg(weights, 10)[:, :, None] + 0.025
            )

        d = smooth(weight)
        robust = weight / (1 + np.sum((delta - d) ** 2, axis=2) / 12)
        shift = smooth(robust).clip([-6, -4, -4], [6, 4, 4]).astype("float32")

        for start, direction, field in [(k - 1, -1, shift), (k, 1, -warp(shift, b))]:
            for j in range(span):
                i = start + direction * j
                if j:
                    field = warp(field, flow(i, i - direction))
                    field = blur(field, 1.15)
                yield i, field * (0.25 + 0.25 * np.cos(np.pi * j / span))

    noise = np.random.default_rng(17).uniform(-0.5, 0.5, (H, W)).astype("float32")
    pos = 0
    for k, span in regions:
        while pos < k - span:
            data = src.read(6 * n)
            if len(data) != 6 * n:
                raise ValueError("Incomplete video before join")
            dst.write(data)
            pos += 1
        # Only these frames need to be buffered, regardless of total runtime.
        raw = np.empty((2 * span, 6 * n), dtype=np.uint8)
        for frame in raw:
            if src.readinto(frame) != 6 * n:
                raise ValueError("Incomplete video at join")
        for i, d in fields(raw, span, span):
            for j, plane in enumerate(planes(raw[i])):
                m = cv.resize(d[:, :, j], (W, H)) if not j else d[:, :, j]
                plane[:] = np.rint(
                    plane + m + noise[: plane.shape[0], : plane.shape[1]]
                ).clip(0, 255)
        dst.write(raw)
        del raw
        pos = k + span
    while data := src.read(1024 * 1024):
        dst.write(data)


def encode(inputs, sound, size, hz, duration, regions, output, dest, ff):
    """Send the assembled YUV frames directly to the final encoder. Mux audio losslessly."""
    with (
        tempfile.TemporaryDirectory(dir=Path(dest).parent) as tmp,
        tempfile.TemporaryFile() as log,
    ):
        audio = Path(tmp) / "audio.m4a"
        video = Path(tmp) / "video.mp4"
        W, H = size
        common = ["ffmpeg", "-nostdin", "-v", "error", "-n"]
        raw = ["-pix_fmt", "yuv420p", "-f", "rawvideo"]
        decode = [*common, *inputs, "-frames:v", round(duration * hz), *raw, "pipe:1"]
        if sound != ["-an"]:
            decode.extend([*sound, "-t", duration, audio])
        encode_cmd = [
            *common,
            *raw,
            "-s",
            f"{W}x{H}",
            "-r",
            hz,
            "-i",
            "pipe:0",
            *output,
            video,
        ]
        kw = dict(stderr=log, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

        def error():
            log.seek(0)
            return ValueError(
                log.read(800).decode("utf8", "replace") or "Flow encoding failed"
            )

        with subprocess.Popen(
            list(map(str, decode)), stdout=subprocess.PIPE, **kw
        ) as a:
            with subprocess.Popen(
                list(map(str, encode_cmd)), stdin=subprocess.PIPE, **kw
            ) as b:
                try:
                    stream(a.stdout, b.stdin, W, H, regions)
                    b.stdin.close()
                    if a.wait(timeout=300) or b.wait(timeout=300):
                        raise error()
                except BaseException as exc:
                    a.kill()
                    b.kill()
                    if isinstance(exc, BrokenPipeError):
                        raise error() from exc
                    raise
        if sound == ["-an"]:
            video.rename(dest)
        else:
            ff(
                "-i",
                video,
                "-i",
                audio,
                "-map",
                "0:v",
                "-map",
                "1:a",
                "-c",
                "copy",
                "-movflags",
                "+faststart",
                dest,
            )
