"""First-run setup for the Windows launcher. Uses only the standard library."""
import hashlib
import os
from tela_versions import WINDOWS_X64
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import webbrowser
import zipfile

ROOT = Path(__file__).resolve().parents[1]
def latest_compatible(releases):
    tag = max(releases, key=lambda value: tuple(map(int, value.removeprefix('v').split('.'))))
    return tag, *releases[tag]


VERSION, ARCHIVE, SHA256 = latest_compatible(WINDOWS_X64)
URL = f'https://github.com/sfumato-ai/tela/releases/download/{VERSION}/{ARCHIVE}'
LOCAL = 'http://127.0.0.1:17861/'


def running():
    client = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with client.open(LOCAL, timeout=2) as response:
            return b'tela-local-ui' in response.read(65536)
    except OSError:
        return False


def download(dest):
    print(f'Downloading Tela {VERSION} from GitHub... / 正在下载引擎', flush=True)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(URL, timeout=45) as response, dest.open('wb') as out:
                size = int(response.headers.get('Content-Length', 0))
                while block := response.read(1024 * 1024):
                    out.write(block)
                    print(f'\r{out.tell() // 1048576} / {size // 1048576 or "?"} MiB', end='', flush=True)
                if size and out.tell() != size:
                    raise OSError('Incomplete download')
            print()
            return
        except OSError as exc:
            if attempt == 2:
                raise
            print(f'\nRetrying / 正在重试 ({exc})')
            time.sleep(2)


def install(root):
    runtime = root / 'runtime'
    target = runtime / 'tela'
    if target.exists():
        raise RuntimeError(f'Incomplete installation / 引擎目录不完整，请检查 {target}')
    runtime.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=runtime) as tmp:
        stage = Path(tmp)
        archive = root / ARCHIVE
        if not archive.is_file():
            archive = stage / ARCHIVE
            download(archive)
        digest = hashlib.sha256()
        with archive.open('rb') as stream:
            while block := stream.read(1024 * 1024):
                digest.update(block)
        if digest.hexdigest() != SHA256:
            raise RuntimeError(f'SHA-256 mismatch / 文件校验失败，请重新下载 {VERSION} {ARCHIVE}')
        unpack = stage / 'unpack'
        print('Extracting Tela... / 正在解压引擎', flush=True)
        with zipfile.ZipFile(archive) as package:
            package.extractall(unpack)
        files = list(unpack.rglob('bin/tela.exe'))
        if len(files) != 1 or not (files[0].parent / 'tela.dll').is_file():
            raise RuntimeError('Invalid Tela distribution / 引擎文件不完整')
        files[0].parents[1].rename(target)
    return target


def engine(root):
    custom = os.environ.get('TELA_HOME')
    if custom:
        path = Path(custom).expanduser().resolve()
        if not (path / 'bin/tela.exe').is_file():
            raise RuntimeError(f'Invalid TELA_HOME / 请检查或清除环境变量 TELA_HOME ({path})')
        return path
    for path in (root, root / 'runtime/tela'):
        if (path / 'bin/tela.exe').is_file():
            return path
    try:
        return install(root)
    except (OSError, zipfile.BadZipFile, RuntimeError) as exc:
        raise RuntimeError(f'{exc}\n{URL}\nSave the official ZIP beside the BAT and retry.\n将官方 ZIP 放在 BAT 旁边，然后重新启动。') from exc


def python_env(root):
    env = root / 'runtime/python'
    local = env / 'Scripts/python.exe'
    for exe in (Path(sys.executable), local):
        if exe.is_file() and subprocess.run([str(exe), '-B', '-c',
                'import PIL.Image; assert int(PIL.__version__.split(".")[0])>=10'],
                stderr=subprocess.DEVNULL).returncode == 0:
            return exe
    print('Installing Pillow... / 正在工作台独立环境安装依赖', flush=True)
    if not local.exists():
        subprocess.run([sys.executable, '-m', 'venv', str(env)], check=True)
    subprocess.run([str(local), '-m', 'pip', 'install', '--disable-pip-version-check',
                    '-r', str(root / 'requirements.txt')], check=True)
    return local


def main():
    quiet = '--quiet' in sys.argv
    if running():
        print('Tela Workspace   ' + LOCAL)
        if not quiet:
            webbrowser.open(LOCAL)
        return 0
    path = engine(ROOT)
    exe = python_env(ROOT)
    if not all(shutil.which(x) for x in ('ffmpeg', 'ffprobe')):
        print('FFmpeg missing / 分段、超分和音轨处理需要 ffmpeg 和 ffprobe')
    # The BAT owns the console and starts the server after this process exits.
    # 0 means the running instance has already handled this launch.
    if '--prepare' in sys.argv:
        return 10 if exe == Path(sys.executable) else 11
    # Also support invoking the launcher directly without a waiting parent.
    os.chdir(ROOT)
    os.environ['TELA_HOME'] = str(path)
    if exe != Path(sys.executable):
        os.execv(str(exe), [str(exe), '-X', 'utf8', '-B', 'ui/server.py'] + (['--quiet'] if quiet else []))
    import runpy
    runpy.run_path(str(ROOT / 'ui/server.py'), run_name='__main__')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
