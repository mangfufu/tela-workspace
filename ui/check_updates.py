"""Offline release comparison checks for the WebUI and engine."""
from unittest.mock import patch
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
    package = 'Tela-Workspace-v0.10.0-Windows-x64.zip'
    info = compare('v0.9.9', 'v0.10.0', assets=[{'name': package}])
    assert info['status'] == 'update' and info['release'] == 'v0.10.0'
    assert info['download'].endswith('/releases/download/v0.10.0/' + package)
    assert 'download' not in compare('v0.3.0', 'v0.3.1')
    for tag in ('28b84ac0', 'main', 'v0.4.0-rc.1', None):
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
    print('PASS stable versions, numeric order, packages, independent checks and offline fallback')


if __name__ == '__main__':
    check()
