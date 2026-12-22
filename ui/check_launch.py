"""Exercise setup with a tiny local release fixture. No changes to the installation."""
import hashlib
import io
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch
import zipfile
import tarfile
import host
import launch


def fixture():
    data = io.BytesIO()
    if host.LINUX:
        with tarfile.open(mode='w:gz',fileobj=data) as z:
            for name in ('bin/tela','lib/libtela.so','presets/default.txt','LICENSE'):
                entry=tarfile.TarInfo('package/'+name)
                entry.mode=0o755 if name=='bin/tela' else 0o644
                entry.size=4
                z.addfile(entry,io.BytesIO(b'test'))
            entry=tarfile.TarInfo('package/lib/libtela.so.5')
            entry.type=tarfile.SYMTYPE
            entry.linkname='libtela.so'
            z.addfile(entry)
        return data.getvalue()
    with zipfile.ZipFile(data, 'w') as z:
        for name in ('bin/tela.exe', 'bin/tela.dll', 'presets/default.txt', 'LICENSE'):
            z.writestr('package/' + name, 'test')
    return data.getvalue()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = fixture_data
        self.send_response(200)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


fixture_data = fixture()
if __name__ == '__main__':
    with patch.object(launch.sys,'argv',['launch.py','--prepare','--quiet']), patch.object(launch,'running',return_value=True) as online, patch.object(launch,'engine',return_value=launch.ROOT) as engine, patch.object(launch,'python_env',return_value=Path(launch.sys.executable)) as python:
        assert launch.main()==0 and not engine.called
        online.return_value=False
        assert launch.main()==10
        python.return_value=launch.ROOT/'runtime/python'/host.PYTHON
        assert launch.main()==11
    with patch.dict(os.environ,TELA_UI_HEADLESS='1'):
        assert not host.desktop() and not host.show_folder(launch.ROOT)
    if host.LINUX:
        with patch.object(host,'desktop',return_value=True),patch.object(host.shutil,'which',return_value='xdg-open'),patch.object(host.subprocess,'run') as run:
            run.return_value.returncode=0
            assert host.show_folder(launch.ROOT)
            assert run.call_args.args[0]==['xdg-open',str(launch.ROOT)]
        assert host.command_line(['tela','a b'])=="tela 'a b'"
        assert host.memory_gib()>0
    with TemporaryDirectory() as tmp, patch.dict(os.environ,TELA_CUDA=''):
        for linux in (True,False):
            with patch.object(launch.host,'LINUX',linux):
                for driver,build in [('579.99','cu128'),('580.11','cu134'),('570.1','cu128')]:
                    with patch.object(launch.subprocess,'check_output',return_value=driver):
                        launch.select_build(Path(tmp))
                        assert build in launch.ARCHIVE and ('linux' in launch.ARCHIVE)==linux
    with patch.dict(os.environ,TELA_CUDA='cu128'):
        launch.select_build(Path(tmp))
    versions = {v: ('demo.zip', 'stamp') for v in ('v0.5.9', 'v0.5.23', 'v0.5.8')}
    assert launch.latest_compatible(versions) == ('v0.5.23', 'demo.zip', 'stamp')
    with TemporaryDirectory(prefix='Tela 测试 ') as tmp, patch.dict(os.environ, TELA_HOME='',PATH='',TELA_CUDA='cu128'), patch.object(Path,'home',return_value=Path(tmp)), \
            patch.object(launch, 'SHA256', hashlib.sha256(fixture_data).hexdigest()):
        root = Path(tmp)
        with patch.dict(os.environ,TELA_GITHUB_MIRROR='https://mirror.example/'):
            assert launch.release_sources(root)==['https://mirror.example/'+launch.URL,launch.URL]
        with patch.dict(os.environ,TELA_GITHUB_MIRROR=''):
            mirror=root/'github-mirror.txt'
            mirror.write_text('https://mirror.example/proxy/',encoding='utf-8-sig')
            with patch.object(launch.urllib.request,'urlopen') as fetch, patch.object(launch.time,'sleep'):
                bad,good=io.BytesIO(b'bad'),io.BytesIO(fixture_data)
                bad.headers=good.headers={}
                fetch.side_effect=[bad,good]
                launch.download(root/'probe',root)
                assert [c.args[0] for c in fetch.call_args_list]==launch.release_sources(root)
                assert (root/'probe').read_bytes()==fixture_data
            mirror.unlink()
        with HTTPServer(('127.0.0.1', 0), Handler) as srv:
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            with patch.object(launch, 'URL', f'http://127.0.0.1:{srv.server_port}/release.zip'):
                path = launch.engine(root)
            srv.shutdown()
        assert (path / 'presets/default.txt').read_text() == 'test'
        assert launch.engine(root) == path
        with patch.dict(os.environ, TELA_HOME=str(path)):
            assert launch.engine(root / 'elsewhere') == path
        archive = root / 'offline' / launch.ARCHIVE
        archive.parent.mkdir()
        archive.write_bytes(b'broken')
        try:
            launch.engine(archive.parent)
        except RuntimeError as exc:
            assert 'SHA-256' in str(exc)
        else:
            raise AssertionError('corrupt download accepted')
        assert not (archive.parent / 'runtime/tela').exists()
        archive.write_bytes(fixture_data)
        assert (launch.engine(archive.parent) / host.PROGRAM).is_file()
        if host.LINUX:
            assert os.access(path/host.PROGRAM,os.X_OK)
            assert (path/'lib/libtela.so.5').samefile(path/host.LIBRARY)
        print('PASS download, nested ZIP, reuse, TELA_HOME, corruption check, offline setup')
