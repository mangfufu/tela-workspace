"""Check the two public GitHub projects without modifying the installation."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import re
import subprocess
import threading
import time
from urllib.request import Request, urlopen

WORKSPACE = 'mangfufu/tela-workspace'
ENGINE = 'sfumato-ai/tela'
REVISION = re.compile(r'[0-9a-f]{40}')
_cache_lock = threading.Lock()
_cache = {}
VERSION = re.compile(r'(?<![\w.])v?(\d+)\.(\d+)\.(\d+)(?![\w.\-+])')


def github(repo, endpoint):
    request = Request(
        f'https://api.github.com/repos/{repo}/{endpoint}',
        headers={'User-Agent': 'Tela-Workspace', 'Accept': 'application/vnd.github+json'},
    )
    with urlopen(request, timeout=7) as response:
        return json.loads(response.read(2 * 1024 * 1024))


def local_revision(root):
    if not (root / '.git').exists():
        return ''
    try:
        result = subprocess.run(
            ['git', 'rev-parse', '--verify', 'HEAD'], cwd=root, capture_output=True,
            timeout=3, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
    except (OSError, subprocess.TimeoutExpired):
        return ''
    revision = result.stdout.decode('ascii', 'replace').strip()
    return revision if result.returncode == 0 and REVISION.fullmatch(revision) else ''


def source_hash(path):
    # Source files can have either Git's LF endings or Windows checkout endings.
    data = path.read_bytes().replace(b'\r\n', b'\n')
    return hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()


def check_workspace(root):
    revision = local_revision(root)
    result = {'installed': revision[:8], 'latest': 'main', 'status': 'unavailable',
              'url': f'https://github.com/{WORKSPACE}/commits/main/',
              'download': f'https://github.com/{WORKSPACE}/archive/refs/heads/main.zip'}
    try:
        head = github(WORKSPACE, 'commits/main')['sha']
        if not REVISION.fullmatch(head):
            return result
        result.update(release=head, latest=head[:8],
                      download=f'https://github.com/{WORKSPACE}/archive/{head}.zip')
        if revision:
            if revision == head:
                result['status'] = 'current'
                return result
            comparison = github(WORKSPACE, f'compare/{revision}...{head}?per_page=1')
            result['status'] = {
                'identical': 'current', 'ahead': 'update', 'behind': 'ahead',
                'diverged': 'different',
            }.get(comparison['status'], 'unavailable')
        else:
            tree = github(WORKSPACE, f'git/trees/{head}?recursive=1')
            files = [entry for entry in tree['tree']
                     if entry['type'] == 'blob' and re.fullmatch(
                         r'ui/(?!check_)[\w-]+\.(?:py|js|html|css)', entry['path'])]
            if not tree.get('truncated') and files:
                matches = all((root / entry['path']).is_file()
                              and source_hash(root / entry['path']) == entry['sha']
                              for entry in files)
                result['status'] = 'current' if matches else 'different'
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return result


def parse_version(value):
    match = VERSION.search(value)
    return tuple(map(int, match.groups())) if match else None


def check_engine(installed):
    result = {'installed': installed, 'latest': '', 'status': 'unavailable',
              'url': f'https://github.com/{ENGINE}/releases/latest'}
    try:
        tag = github(ENGINE, 'releases/latest')['tag_name']
        current, latest = parse_version(installed), parse_version(tag)
        if current and latest and VERSION.fullmatch(tag):
            result.update(latest=tag, release=tag)
            result['status'] = 'update' if latest > current else 'ahead' if latest < current else 'current'
            result['url'] = f'https://github.com/{ENGINE}/releases/tag/{tag}'
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return result


def check(root, engine_version):
    key = (root, engine_version)
    with _cache_lock:
        checked, cached = _cache.get(key, (0, None))
        if cached and time.monotonic() - checked < 90:
            return cached
        with ThreadPoolExecutor(max_workers=2) as pool:
            workspace = pool.submit(check_workspace, root)
            engine = pool.submit(check_engine, engine_version)
            result = {'workspace': workspace.result(), 'engine': engine.result()}
        _cache[key] = (time.monotonic(), result)
        return result
