"""First-run setup for the Windows and Linux launchers. Uses only the standard library."""
import hashlib
import os
import platform
import tarfile
import host
from tela_versions import WINDOWS_X64, LINUX_X64, CUDA134
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from urllib.parse import urlsplit
import webbrowser
import zipfile

ROOT = Path(__file__).resolve().parents[1]
def latest_compatible(releases):
    tag = max(releases, key=lambda value: tuple(map(int, value.removeprefix('v').split('.'))))
    return tag, *releases[tag]


VERSION, ARCHIVE, SHA256 = latest_compatible(LINUX_X64 if host.LINUX else WINDOWS_X64)
URL = f'https://github.com/sfumato-ai/tela/releases/download/{VERSION}/{ARCHIVE}'
LOCAL = host.LOCAL_URL + '/'


def running():
    client = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with client.open(LOCAL, timeout=2) as response:
            return b'tela-local-ui' in response.read(65536)
    except OSError:
        return False


def release_sources(root):
    setting=root/'github-mirror.txt'
    prefix=os.environ.get('TELA_GITHUB_MIRROR','').strip()
    if not prefix and setting.is_file():
        prefix=setting.read_text(encoding='utf-8-sig').strip()
    if not prefix:return [URL]
    parsed=urlsplit(prefix)
    if (parsed.scheme!='https' or not parsed.hostname or parsed.username is not None
            or parsed.query or parsed.fragment or any(c.isspace() for c in prefix)):
        raise RuntimeError('Invalid GitHub mirror / 请填写 HTTPS 镜像前缀')
    return [prefix.rstrip('/')+'/'+URL,URL]


def download(dest,root=ROOT):
    sources=release_sources(root)
    for attempt in range(3):
        url=sources[min(attempt,len(sources)-1)]
        print(f'Downloading Tela {VERSION} from {urlsplit(url).hostname}... / 正在下载引擎', flush=True)
        try:
            digest=hashlib.sha256()
            with urllib.request.urlopen(url, timeout=45) as response, dest.open('wb') as out:
                size = int(response.headers.get('Content-Length', 0))
                while block := response.read(1024 * 1024):
                    digest.update(block)
                    out.write(block)
                    print(f'\r{out.tell() // 1048576} / {size // 1048576 or "?"} MiB', end='', flush=True)
                if size and out.tell() != size:
                    raise OSError('Incomplete download')
            if digest.hexdigest()!=SHA256:
                raise OSError('SHA-256 mismatch / 下载文件校验失败')
            print()
            return
        except OSError as exc:
            if attempt == 2:
                raise
            print(f'\nRetrying / 正在重试 ({exc})')
            time.sleep(2)


def unpack_linux(archive, dest):
    # The pinned tarball uses same-directory SONAME symlinks. Create them last
    # so even Python 3.10 never writes through an archive-provided link.
    links = []
    dest.mkdir()
    with tarfile.open(archive, 'r:gz') as bundle:
        for entry in bundle:
            path = dest / entry.name
            if Path(entry.name).is_absolute() or '..' in Path(entry.name).parts:
                raise RuntimeError('Unsafe archive path')
            if entry.isdir():
                path.mkdir(parents=True, exist_ok=True)
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            if entry.isfile():
                with bundle.extractfile(entry) as src, path.open('xb') as out:
                    shutil.copyfileobj(src, out, 1024 * 1024)
                path.chmod(0o755 if entry.mode & 0o111 else 0o644)
            elif entry.issym() and entry.linkname not in ('', '.', '..') and '/' not in entry.linkname:
                links.append((path, entry.linkname))
            else:
                raise RuntimeError('Unsupported archive entry')
    for path, name in links:
        if not (path.parent / name).is_file():
            raise RuntimeError('Missing library target')
        path.symlink_to(name)


def select_build(root):
    global ARCHIVE,SHA256,URL
    _,archive,digest=latest_compatible(LINUX_X64 if host.LINUX else WINDOWS_X64)
    if VERSION not in CUDA134:return
    newer=CUDA134[VERSION]['linux' if host.LINUX else 'windows']
    choice=os.environ.get('TELA_CUDA','').lower()
    if not choice:
        if (root/archive).is_file():choice='cu128'
        elif (root/newer[0]).is_file():choice='cu134'
        else:
            try:
                driver=subprocess.check_output(['nvidia-smi','--query-gpu=driver_version','--format=csv,noheader'],
                    timeout=5,text=True,stderr=subprocess.DEVNULL,creationflags=host.NO_WINDOW)
                if int(driver.split('.')[0])>=580:choice='cu134'
            except (OSError,ValueError,subprocess.TimeoutExpired,subprocess.CalledProcessError):pass
    selected=newer if choice=='cu134' else (archive,digest)
    if ARCHIVE==selected[0]:return
    ARCHIVE,SHA256=selected
    URL=f'https://github.com/sfumato-ai/tela/releases/download/{VERSION}/{ARCHIVE}'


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
            download(archive,root)
        digest = hashlib.sha256()
        with archive.open('rb') as stream:
            while block := stream.read(1024 * 1024):
                digest.update(block)
        if digest.hexdigest() != SHA256:
            raise RuntimeError(f'SHA-256 mismatch / 文件校验失败，请重新下载 {VERSION} {ARCHIVE}')
        unpack = stage / 'unpack'
        print('Extracting Tela... / 正在解压引擎', flush=True)
        if host.LINUX:
            unpack_linux(archive, unpack)
        else:
            with zipfile.ZipFile(archive) as package:
                package.extractall(unpack)
        files = list(unpack.rglob(str(host.PROGRAM)))
        if len(files) != 1 or not (files[0].parents[1] / host.LIBRARY).is_file() or not os.access(files[0], os.X_OK):
            raise RuntimeError('Invalid Tela distribution / 引擎文件不完整')
        files[0].parents[1].rename(target)
    return target


def engine(root):
    custom = os.environ.get('TELA_HOME')
    if custom:
        path = Path(custom).expanduser().resolve()
        if not (path / host.PROGRAM).is_file() or not os.access(path / host.PROGRAM, os.X_OK):
            raise RuntimeError(f'Invalid TELA_HOME / 请检查或清除环境变量 TELA_HOME ({path})')
        return path
    roots = [root, root / 'runtime/tela']
    if host.LINUX:
        if exe := shutil.which('tela'):
            roots.append(Path(exe).resolve().parents[1])
        roots.append(Path.home() / '.local')
    for path in roots:
        if (path / host.PROGRAM).is_file() and os.access(path / host.PROGRAM, os.X_OK):
            return path
    try:
        select_build(root)
        return install(root)
    except (OSError, zipfile.BadZipFile, tarfile.TarError, RuntimeError) as exc:
        raise RuntimeError(f'{exc}\n{URL}\nSave {ARCHIVE} next to the launcher and retry.\n将 {ARCHIVE} 放在启动脚本旁边，然后重试。') from exc


def python_env(root):
    env = root / 'runtime/python'
    local = env / host.PYTHON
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
    if '--install-flow' in sys.argv:
        import flow_color
        exe=python_env(ROOT)
        subprocess.run([str(exe),'-m','pip','install','--only-binary=:all:','--upgrade',
                        '--target',str(flow_color.PACKAGES),'numpy>=1.23','opencv-python-headless>=4.8'],check=True)
        print('Restart Tela Workspace / 请重启工作台')
        return 0
    if platform.machine().lower() not in ('amd64', 'x86_64') or (os.name != 'nt' and not host.LINUX):
        raise RuntimeError('Tela Workspace supports Windows x64 and Linux x86_64.')
    if '--headless' in sys.argv:
        os.environ['TELA_UI_HEADLESS'] = '1'
    quiet = '--quiet' in sys.argv or not host.desktop()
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
    if host.LINUX or exe != Path(sys.executable):
        os.execv(str(exe), [str(exe), '-X', 'utf8', '-B', 'ui/server.py'] + (['--quiet'] if quiet else []))
    import runpy
    runpy.run_path(str(ROOT / 'ui/server.py'), run_name='__main__')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
