"""Exercise mode buttons through the browser and the actual command builder. No GPU."""
import json, tempfile, threading
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from playwright.sync_api import sync_playwright

import server as s
import catalog
from workspace import Desk, blank


def check_commands():
    files={k:dict(v,installed=True,path=v['name']) for k,v in catalog.lib.items() if v['kind'] in ('video','text','audio')}
    def add(k,kind,family,quant='int8'):
        files[k]=dict(id=k,kind=kind,name=k+'.safetensors',path=k+'.safetensors',mode=family,quant=quant,installed=True)
    for fam in ('ref','fl'):
        add(fam+'A','lora',fam)
        add(fam+'B','lora',fam)
        for q in ('int8','nvfp4','w4a8'):add(fam+q,'dit',fam,q)
    valid={'ref':{'ref','text','frames','dub'},'fl':{'text','frames','extend'}}
    ok=err=0
    with patch.object(s,'VERSION','0.5.24'), patch.object(s,'media',lambda file,kind:file):
        base=blank('review')['draft']
        for fam in ('ref','fl'):
            for mode in ('ref','text','frames','dub','extend'):
                for quant in ('int8','nvfp4','w4a8'):
                    for load in ('branch','fold'):
                        for other in ('ref','fl'):
                            params=dict(base,dit=fam+quant,lora=fam+'A',mode=mode,source='source.mp4',first='start.png',last='end.png',
                                prompt='test',refs=[dict(type='image',file='ref.png')],text='awq',video='v8',audio='a32',loraMode=load,
                                pro=dict(extraLoras=[dict(id=other+'B',load=load,strength=.4)],spectral='speed'))
                            expected=mode in valid[fam] and (load=='branch' or quant=='int8') and other==fam
                            try:argv=s.build(params,'check',files)
                            except ValueError as e:
                                if expected:raise
                                assert any(x in str(e) for x in ('Fold','不匹配')),str(e)
                                err+=1
                            else:
                                assert expected,(fam,mode,quant,load,other)
                                assert ('--spectral' in argv)==(mode not in ('dub','extend'))
                                assert ('--first-frame' in argv)==(mode=='frames')
                                assert argv.count('--lora')==2
                                ok+=1
    print(f'CLI matrix: {ok} accepted, {err} expected rejections')


def check():
    with tempfile.TemporaryDirectory() as temp, patch.object(Desk, 'monitor', lambda self: None):
        base = Path(temp)
        s.DATA, s.IN, s.JOBS, s.OUT = [base / k for k in ('data', 'inputs', 'jobs', 'projects')]
        for folder in (s.DATA, s.IN, s.JOBS, s.OUT):
            folder.mkdir()
        s.MODELS = catalog.MODELS = base / 'models'
        def install(*keys):
            for key in keys:
                f = catalog.lib[key]
                path = s.MODELS / catalog.ROOTS[f['kind']] / f['name']
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b'fixture')
        install('awq', 'v8', 'a32')
        def fixture(folder,name,**meta):
            path=s.MODELS/folder/(name+'.safetensors')
            path.parent.mkdir(exist_ok=True,parents=True)
            data=json.dumps({'__metadata__':meta}).encode()
            path.write_bytes(len(data).to_bytes(8,'little')+data)
            return next(k for k,f in catalog.scan().items() if f.get('path')==str(path))
        ref=fixture('diffusion_models','test_A_h3_ref2va_int8')
        fl=fixture('diffusion_models','test_B_h3_fl2va_int8')
        quant=fixture('diffusion_models','test_C',architecture='minimax_h3_ref2va',quantization='nvfp4')
        generic=fixture('diffusion_models','test_D',architecture='minimax_h3',quantization='int4')
        adapters=[fixture('loras',f'test_{i}_h3_ref2va') for i in range(2)]
        other=fixture('loras','test_h3_fl2va')
        models={ref,fl,quant,generic}
        # Independent expectations by capability. Vary the inventory, never the model picker.
        allowed={'ref':{ref,quant,generic},'text':models,'frames':models,
                 'dub':{ref,quant,generic},'extend':{fl,generic}}
        catalogued=catalog.scan()
        installed=set(models)
        def available():
            return {k:dict(f,installed=f['installed'] and (k not in models or k in installed))
                    for k,f in catalogued.items()}
        patcher=patch.object(catalog,'scan',available)
        patcher.start()
        original=s.scan
        s.scan=available
        s.VERSION='0.5.24'
        s.GPU='Test'
        s.desk=desk=Desk(s,start_general=True)
        for k in ('one', 'two'):
            Image.new('RGB', (32, 32)).save(base / (k+'.png'))
        server = s.LocalServer(('127.0.0.1', 0), s.Handler)
        s.URL = 'http://127.0.0.1:' + str(server.server_port)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(channel='msedge', headless=True, args=['--disable-gpu'])
                p = browser.new_page(locale='zh-CN', viewport={'width': 1600, 'height': 950})
                p.set_default_timeout(6000)
                errors = []
                p.on('pageerror', lambda e: errors.append(str(e)))
                p.route('**/api/updates', lambda r: r.fulfill(json={}))
                def mode(name):
                    p.click('#modes [data-mode='+name+']')
                    p.wait_for_selector('#modes [data-mode='+name+'][aria-pressed=true]')
                    p.evaluate('()=>flush()')
                    assert desk.project['draft']['mode'] == name
                def upload(slot, name):
                    with p.expect_file_chooser() as files:
                        p.click('#refs .empty[data-slot='+slot+']')
                    files.value.set_files(base / (name+'.png'))
                    p.wait_for_selector('#refs [data-slot='+slot+'][data-file]')
                def command(first=False, last=False):
                    with p.expect_response('**/api/check') as response:
                        p.click('#cmd')
                    text = response.value.json()
                    assert response.value.ok, text
                    cmd = text['cmd']
                    assert ('--first-frame' in cmd) == first and ('--last-frame' in cmd) == last, cmd
                    assert '--ref ' not in cmd and '--spectral speed' in cmd, (desk.project['draft']['pro'],cmd)
                    assert catalogued[ref]['name'] in cmd and cmd.count('--lora ') == 2
                    assert cmd.count(':1:fold') == 2
                    p.click('#workspaceDialog #close')
                model=p.locator('[data-key=dit]')
                for version,inventory in [('0.5.22',set()),('0.5.23',{fl}),('0.5.24',{generic}),
                                          ('0.5.22',{quant}),('0.5.24',{ref,fl,quant}),('0.5.24',{ref})]:
                    p.goto('about:blank')
                    installed.clear()
                    installed.update(inventory)
                    s.VERSION=version
                    desk.project['draft']=dict(blank('test')['draft'],prompt='Test')
                    desk.project['rev']+=1
                    p.goto(s.URL)
                    p.wait_for_selector('#modes [aria-pressed=true]')
                    assert p.is_visible('[data-key=spectral]')==(version!='0.5.22')
                    for name,valid in allowed.items():
                        expected=valid&inventory
                        assert p.is_disabled('#modes [data-mode='+name+']')==bool(not expected),(name,inventory)
                        if not expected:continue
                        mode(name)
                        choices=set(model.locator('option:enabled').evaluate_all('els=>els.map(x=>x.value)'))
                        assert choices==expected and model.input_value() in expected,(name,expected,choices)
                mode('ref')
                p.select_option('[data-key=lora]',adapters[0])
                p.select_option('[data-key=loraMode]','fold')
                p.select_option('[data-key=spectral]', 'speed')
                assert p.evaluate("()=>d.pro.spectral")== 'speed'
                p.select_option('#nextLora',adapters[1])
                mode('dub')
                assert p.is_disabled('[data-key=spectral]') and p.input_value('[data-key=spectral]')=='off'
                mode('frames')
                assert p.input_value('[data-key=spectral]')=='speed'
                assert not p.input_value('#prompt')
                p.fill('#prompt','Frame test')
                upload('first', 'one')
                command(True)
                upload('last', 'two')
                command(True, True)
                p.click('#refs [data-slot=first] button')
                command(False, True)
                mode('text')
                assert not p.input_value('#prompt')
                p.fill('#prompt','Text test')
                command()
                mode('ref')
                assert p.input_value('#prompt')=='Test'
                mode('frames')
                assert p.input_value('#prompt')=='Frame test'
                p.reload()
                p.wait_for_selector('#modes [data-mode=frames][aria-pressed=true]')
                command(False, True)
                installed.update([quant,fl])
                p.reload()
                p.wait_for_selector('#modes [data-mode=frames][aria-pressed=true]')
                model.select_option(quant)
                assert p.input_value('[data-key=loraMode]')=='branch'
                assert p.input_value('#loraStack [data-val=load]')=='branch'
                model.select_option(fl)
                assert not p.input_value('[data-key=lora]') and not p.locator('#loraStack .stackRow').count()
                p.select_option('[data-key=lora]',other)
                mode('ref')
                assert model.input_value() in {ref,quant} and not p.input_value('[data-key=lora]')
                assert not errors, errors
                browser.close()
        finally:
            server.shutdown()
            server.server_close()
            s.scan=original
            patcher.stop()
        print('PASS H3 inventory matrix, modes, keyframes, uploads, stacked adapters, reload and family switches')


if __name__ == '__main__':
    check_commands()
    check()
