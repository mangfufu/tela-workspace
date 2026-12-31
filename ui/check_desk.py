"""Verify CLI waits without connecting to a running workspace."""
import io,json,sys
from contextlib import redirect_stderr,redirect_stdout
from unittest.mock import patch
import desk,tela_mcp


def run(*args):
    output=io.StringIO()
    with patch.object(sys,'argv',['desk.py',*args]),redirect_stdout(output),redirect_stderr(io.StringIO()):
        desk.main()
    return json.loads(output.getvalue())


def test():
    def wait(name,args,stop):
        assert tela_mcp.endpoint.get()==(desk.URL,'Studio')
        assert name=='tela_wait' and not stop.is_set()
        if 'group' in args:
            assert args==dict(group='clips',pid='p1',seconds=8)
            return dict(timeout=True,segments={'id':'clips'})
        assert args==dict(id='job',seconds=1800)
        return dict(id='job',status='done',outputName='成片.mp4')

    with patch.object(desk.opener,'open',side_effect=AssertionError('unexpected CLI network request')), \
         patch.object(tela_mcp,'call',side_effect=wait) as rpc:
        initial=tela_mcp.endpoint.get()
        assert run('wait','--agent','Studio','--id','job')['outputName']=='成片.mp4'
        assert run('wait','--agent','Studio','--group','clips','--project','p1','--seconds','8')['timeout']
        assert tela_mcp.endpoint.get()==initial
        for args in (['wait'],['wait','--id','job','--group','clips'],['wait','--id','job','--seconds','0'],['submit','--id','job']):
            try:run(*args)
            except SystemExit as exc:assert exc.code==2
            else:raise AssertionError(args)
        assert rpc.call_count==2
        rpc.side_effect=KeyboardInterrupt()
        try:run('wait','--id','job')
        except SystemExit as exc:assert exc.code==130
        else:raise AssertionError('interrupt ignored')
        assert rpc.call_count==3 and rpc.call_args.args[2].is_set()
        assert tela_mcp.endpoint.get()==initial
    print('PASS desk wait, segment timeout, argument validation and interrupt')
    d=dict(mode='ref',pro={},keepAudio=True,forceAudio=False)
    def api(path,p=None):
        if path=='/api/live':return dict(pid='p1',project=dict(rev=1,draft=d))
        assert path=='/api/edit' and p['changes']=={'forceAudio':True},p
        return dict(project=dict(rev=2),events=['saved'])
    with patch.object(desk.opener,'open',return_value=io.BytesIO(b'name="tela-local-ui" content="abc"')),patch.object(desk,'request',api):
        assert run('stage','{"keepAudio":true}','--project','p1','--rev','1')['rev']==2
    print('PASS explicit source audio despite an unchanged extension default')


if __name__=='__main__':test()
