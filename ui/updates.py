"""Check the two public GitHub projects without modifying the installation."""
from concurrent.futures import ThreadPoolExecutor
import json
import host
import re
import threading
import time
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.request import Request, urlopen

WORKSPACE = 'mangfufu/tela-workspace'
ENGINE = 'sfumato-ai/tela'
# Bump with each Workspace release. Git checkouts and ZIP installs use the same version.
WORKSPACE_VERSION = 'v0.6.5'
GITHUB_TIMEOUT = 20
_cache_lock = threading.Lock()
_cache = {}
VERSION = re.compile(r'(?<![\w.])v?(\d+)\.(\d+)\.(\d+)(?:\.(\d+))?(?![\w.\-+])')


def github(repo, endpoint):
    request = Request(
        f'https://api.github.com/repos/{repo}/{endpoint}',
        headers={'User-Agent': 'Tela-Workspace', 'Accept': 'application/vnd.github+json'},
    )
    with urlopen(request, timeout=GITHUB_TIMEOUT) as response:
        return json.loads(response.read(2 * 1024 * 1024))


def parse_version(value):
    match = VERSION.search(value)
    return tuple(map(int, match.groups('0'))) if match else None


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
                suffix = 'Linux-x64.tar.gz' if host.LINUX else 'Windows-x64.zip'
                package = f'Tela-Workspace-{tag}-{suffix}'
                if any(asset.get('name') == package for asset in release.get('assets', [])):
                    result['download'] = f'{base}/download/{tag}/{package}'
    except HTTPError as exc:
        result['reason'] = 'http'
        result['code'] = exc.code
    except (OSError, HTTPException) as exc:
        result['reason'] = 'timeout' if isinstance(getattr(exc, 'reason', exc), TimeoutError) else 'network'
    except (ValueError, KeyError, TypeError):
        pass
    return result


def cached_release(repo, installed, refresh):
    key = (repo, installed)
    started = time.monotonic()
    with _cache_lock:
        checked, cached = _cache.get(key, (0, None))
        if not refresh and cached and started - checked < 90:
            return cached
    result = check_release(repo, installed)
    with _cache_lock:
        # Don't let a slow startup request overwrite a newer manual check.
        if result['status'] != 'unavailable' and _cache.get(key, (0,))[0] <= started:
            _cache[key] = (started, result)
    return result


def check(engine_version, refresh=False):
    with ThreadPoolExecutor(max_workers=2) as pool:
        workspace = pool.submit(cached_release, WORKSPACE, WORKSPACE_VERSION, refresh)
        engine = pool.submit(cached_release, ENGINE, engine_version, refresh)
        return {'workspace': workspace.result(), 'engine': engine.result()}
