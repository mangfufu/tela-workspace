"""Offline release comparison checks for the WebUI and engine."""
from unittest.mock import patch
from urllib.error import URLError
from io import BytesIO
import updates


def check():
    def compare(installed, tag, **fields):
        with patch.object(updates, 'github', return_value=dict(tag_name=tag, **fields)) as get:
            info = updates.check_release(updates.WORKSPACE, installed)
            get.assert_called_once_with(updates.WORKSPACE, 'releases/latest')
            return info

    assert compare('v0.3.0', 'v0.3.0')['status'] == 'current'
    assert compare('0.3.0', 'v0.3.0')['status'] == 'current'
    assert compare('v0.10.0', 'v0.9.9')['status'] == 'ahead'
    assert compare('v0.6.4', 'v0.6.4.0')['status'] == 'current'
    assert compare('v0.6.4.1', 'v0.6.4')['status'] == 'ahead'
    assert compare('v0.6.4.1', 'v0.6.5')['status'] == 'update'
    assert compare('v0.6.4.9', 'v0.6.4.10')['status'] == 'update'
    for linux,suffix in [(False,'Windows-x64.zip'),(True,'Linux-x64.tar.gz')]:
        package = 'Tela-Workspace-v0.6.4.1-'+suffix
        with patch.object(updates.host,'LINUX',linux):
            result=compare('v0.6.4','v0.6.4.1',assets=[{'name':package}])
            assert result['status']=='update'
            assert result['download'].endswith('/'+package)
    package = 'Tela-Workspace-v0.10.0-'+('Linux-x64.tar.gz' if updates.host.LINUX else 'Windows-x64.zip')
    info = compare('v0.9.9', 'v0.10.0', assets=[{'name': package}])
    assert info['status'] == 'update' and info['release'] == 'v0.10.0'
    assert info['download'].endswith('/releases/download/v0.10.0/' + package)
    assert 'download' not in compare('v0.3.0', 'v0.3.1')
    for tag in ('28b84ac0', 'main', 'v0.4.0-rc.1', 'v0.6.4.1-rc', 'v0.6.4.1.2', None):
        assert compare('v0.3.0', tag)['status'] == 'unavailable'
    for flag in ('draft', 'prerelease'):
        assert compare('v0.3.0', 'v0.4.0', **{flag: True})['status'] == 'unavailable'

    def fetch(repo, endpoint):
        assert endpoint == 'releases/latest'
        if repo == updates.WORKSPACE:
            raise TimeoutError()
        return {'tag_name': 'v0.5.25'}

    with patch.object(updates, 'github', fetch), patch.object(updates, '_cache', {}):
        result = updates.check('Tela 0.5.24')
        assert result['workspace']['status'] == 'unavailable'
        assert result['workspace']['installed'] == updates.WORKSPACE_VERSION
        assert result['engine']['status'] == 'update'
        assert result['workspace']['reason'] == 'timeout'
        with patch.object(updates, 'github', return_value={'tag_name':updates.WORKSPACE_VERSION}) as retry:
            assert updates.check('Tela 0.5.24')['workspace']['status']=='current'
            retry.assert_called_once_with(updates.WORKSPACE, 'releases/latest')
            assert updates.check('Tela 0.5.24')['engine']['status']=='update'
            assert retry.call_count == 1
            updates.check('Tela 0.5.24', refresh=True)
            assert retry.call_count == 3
    with patch.object(updates, 'urlopen',return_value=BytesIO(b'{"tag_name":"v0.5.25"}')) as get:
        assert updates.check_release(updates.ENGINE, '0.5.24')['status']=='update'
        assert get.call_args.kwargs['timeout'] == 20
    with patch.object(updates, 'urlopen',side_effect=URLError(TimeoutError())):
        assert updates.check_release(updates.ENGINE, '0.5.24')['reason']=='timeout'
    print('PASS stable versions, numeric order, packages, independent checks and offline fallback')


if __name__ == '__main__':
    check()
