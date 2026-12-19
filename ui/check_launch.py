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
import launch


def fixture():
    data = io.BytesIO()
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
        python.return_value=launch.ROOT/'runtime/python/Scripts/python.exe'
        assert launch.main()==11
    versions = {v: ('demo.zip', 'stamp') for v in ('v0.5.9', 'v0.5.23', 'v0.5.8')}
    assert launch.latest_compatible(versions) == ('v0.5.23', 'demo.zip', 'stamp')
    with TemporaryDirectory(prefix='Tela 测试 ') as tmp, patch.dict(os.environ, TELA_HOME=''), \
            patch.object(launch, 'SHA256', hashlib.sha256(fixture_data).hexdigest()):
        root = Path(tmp)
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
        assert (launch.engine(archive.parent) / 'bin/tela.exe').is_file()
        print('PASS download, nested ZIP, reuse, TELA_HOME, corruption check, offline setup')
