"""Check the two public GitHub projects without modifying the installation."""
from concurrent.futures import ThreadPoolExecutor
import json
import re
import threading
import time
from urllib.request import Request, urlopen

WORKSPACE = 'mangfufu/tela-workspace'
ENGINE = 'sfumato-ai/tela'
# Bump with each Workspace release. Git checkouts and ZIP installs use the same version.
WORKSPACE_VERSION = 'v0.3.1'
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


def parse_version(value):
    match = VERSION.search(value)
    return tuple(map(int, match.groups())) if match else None


def check_release(repo, installed):
    base = f'https://github.com/{repo}/releases'
    result = {'installed': installed, 'latest': '', 'status': 'unavailable', 'url': base + '/latest'}
    try:
        release = github(repo, 'releases/latest')
        tag = release['tag_name']
        if release.get('draft') or release.get('prerelease') or not VERSION.fullmatch(tag):
            return result
        current, latest = parse_version(installed), parse_version(tag)
        if current and latest:
            result.update(latest=tag, release=tag, url=f'{base}/tag/{tag}')
            result['status'] = 'update' if latest > current else 'ahead' if latest < current else 'current'
            if repo == WORKSPACE:
                package = f'Tela-Workspace-{tag}-Windows-x64.zip'
                if any(asset.get('name') == package for asset in release.get('assets', [])):
                    result['download'] = f'{base}/download/{tag}/{package}'
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return result


def check(engine_version):
    key = (WORKSPACE_VERSION, engine_version)
    with _cache_lock:
        checked, cached = _cache.get(key, (0, None))
        if cached and time.monotonic() - checked < 90:
            return cached
        with ThreadPoolExecutor(max_workers=2) as pool:
            workspace = pool.submit(check_release, WORKSPACE, WORKSPACE_VERSION)
            engine = pool.submit(check_release, ENGINE, engine_version)
            result = {'workspace': workspace.result(), 'engine': engine.result()}
        _cache[key] = (time.monotonic(), result)
        return result
