"""Tela 0.6.3 wire format, interrupted streams and controls. No inference or live projects."""
import base64
import io
import json
from pathlib import Path
import sys
import tempfile
import threading
from contextlib import closing
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from unittest.mock import patch

from PIL import Image
import catalog, compat, runtime, server as s
from workspace import Desk,blank


def reject(fn,*args):
    try:fn(*args)
    except ValueError:return
    raise AssertionError('Expected rejection')


def adapters(files,base):
    gate={'sigma':'0.76..1','blocks':'0,5..12'}
    low={'sigma':'0..0.75','blocks':'0,5..12'}
    params=dict(blank('fixture')['draft'],mode='text',dit='sing',lora='pikaref',loraMode='branch',
                prompt='Clouds',strength=.8,engine={'resident':'serve','preview-image':'on','preload-codecs':'off'},
                pro={'loraGate':gate,'extraLoras':[dict(id='pikaref',load='branch',strength=.3,gate=low)]})
    name=Path(files['pikaref']['path']).name
    for tool in ('','still'):
        if tool:params['pro']['tool']=tool
        argv=s.build(params,'test',files,base)
        _,launch,body=runtime.serve_plan(s,{'params':params},argv)
        assert 'lora='+name+':0.8:branch:sigma=0.76..1:blocks=0,5..12' in body['options'],body
        assert 'lora='+name+':0.3:branch:sigma=0..0.75:blocks=0,5..12' in body['options']
        assert launch[launch.index('--lora')+1]=='none'
        assert launch[launch.index('--preload-codecs')+1]=='off'
        if tool:
            assert runtime.use_service({'params':params},s,True)
            assert body['stream'] and body['partial_images']==params['steps']
        else:assert 'stream' not in body
    assert s.pro.lora_suffix(s,'fold',dict(blocks='0..49'))==':blocks=0..49'
    for data in (dict(sigma='1..0.2'),dict(sigma='nan..1'),dict(sigma='0..1:ref'),
                 dict(blocks='3..1'),dict(blocks='3,,4'),dict(blocks='-1'),dict(blocks='256'),dict(blocks='0:ref')):
        reject(s.pro.lora_suffix,s,'branch',data)
    reject(s.pro.lora_suffix,s,'ref',dict(blocks='3'))
    reject(s.pro.lora_suffix,s,'fold',gate)
    reject(s.pro.check_lora_stack,[dict(id='a',gate=gate),dict(id='a',gate={'sigma':'0..0.76'})])
    s.pro.check_lora_stack([dict(id='a',gate={'blocks':'0..15'}),dict(id='a',gate={'blocks':'16..34'})])
    with patch.object(s,'VERSION','0.6.2'),patch.object(s,'CAPS',None):
        reject(s.build,params,'test',files,base)
        assert not runtime.use_service({'params':params},s,True)
        assert 'stream' not in runtime.serve_plan(s,{'params':params},argv)[2]
    for tool in ('image','ideogram'):
        x=dict(tool=tool,checkpoint='h3_image.safetensors' if tool=='image' else 'ideogram_4.6_int8_convrot.safetensors',
               pictureLora='a.safetensors',pictureLoad='branch',pictureGate=gate,
               pictureLoras=[dict(id='a.safetensors',strength='0.25',load='branch',gate=low)])
        p=dict(params,pro=x,lora='',steps=80,cfg=1,sampler='euler')
        job={'params':p}
        argv=s.build(p,'img',files,base)
        launch,body=runtime.serve_plan(s,job,argv)[1:]
        assert body['partial_images']==64 and body['stream']
        assert 'lora=a.safetensors:0.25:branch:sigma=0..0.75:blocks=0,5..12' in body['options']
        assert runtime.use_service(job,s,True)
        p['engine']['preview-image']='off'
        argv=s.build(p,'img',files,base)
        disabled=runtime.serve_plan(s,job,argv)[2]
        assert disabled['stream'] is True and disabled['partial_images']==0
        p['engine']['preview-image']='on'


def streams(base):
    def png(color):
        f=io.BytesIO()
        Image.new('RGB',(32,32),color).save(f,'PNG')
        return f.getvalue()
    partial=base64.b64encode(png('red')).decode()
    final=base64.b64encode(png('blue')).decode()
    seen=[]
    pending=threading.Event()
    disconnected=threading.Event()
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*a):pass
        def do_GET(self):self.reply(None)
        def do_POST(self):self.reply(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
        def reply(self,body):
            assert self.headers.get('Authorization')=='Bearer test'
            seen.append(self.path)
            self.send_response(200)
            self.send_header('Content-Type','text/event-stream; charset=utf-8')
            self.end_headers()
            def push(**fields):
                self.wfile.write(b': keepalive\r\nevent: data\r\ndata: '+json.dumps(fields).encode()+b'\r\n\r\n')
                self.wfile.flush()
            if body is None:
                if len(seen)==1:push(status='in_progress',progress=20)
                else:push(status='completed',progress=100)
                return
            if body.get('wait'):
                pending.set()
                self.connection.settimeout(4)
                # Windows can report a peer reset instead of EOF on cancellation.
                try:
                    if self.connection.recv(1):return
                except (ConnectionResetError,ConnectionAbortedError):
                    pass
                disconnected.set()
                return
            prefix='image_edit' if self.path.endswith('/edits') else 'image_generation'
            push(type=prefix+'.partial_image',partial_image_index=0,step=2,steps=4,b64_json=partial)
            if body.get('error'):push(type='error',error={'message':'bad reference'})
            elif not body.get('drop'):push(type=prefix+'.completed',b64_json=final)

    worker=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    port=worker.server_port
    threading.Thread(target=worker.serve_forever,daemon=True).start()
    log=io.BytesIO()
    try:
        def event_request(j,method,body):
            with closing(runtime._events(j,port,'test','/v1/images/'+method,body)) as events:
                return runtime._stream_image(j,events,log)
        for endpoint in ('generations','edits'):
            j={'id':endpoint}
            assert event_request(j,endpoint,{})['data'][0]['b64_json']==final
            assert runtime.frame[:2]==(endpoint,1) and b'serve 50%' in log.getvalue()
            assert Image.open(io.BytesIO(runtime.frame[2])).getpixel((0,0))[0]>200
            reject(event_request,j,endpoint,{'drop':True})
            reject(event_request,j,endpoint,{'error':True})
        j={'id':'cancel'}
        done=[]
        thread=threading.Thread(target=lambda:done.append(event_request(j,'edits',{'wait':True})),daemon=True)
        thread.start()
        assert pending.wait(3)
        runtime.cancel(j,None)
        thread.join(2)
        assert not thread.is_alive() and done==[None] and not runtime._stream_sockets
        assert disconnected.wait(2), 'cancel did not disconnect the image stream'
        seen.clear()
        calls=[]
        def request(route,**kw):
            calls.append((route,kw))
            return {'status':'in_progress','progress':50}
        route='/v1/videos/fixture'
        with closing(runtime._video_states({'id':'reconnect'},port,'test',route,request,True,False,log)) as states:
            assert [next(states)['progress'] for _ in range(3)]==[20,50,100]
        assert seen==[route+'/events']*2 and calls==[(route,{})]
        assert next(runtime._video_states({'id':'stop','cancel':True},port,'test',route,request,True,False,log))['status']=='cancelled'
        assert calls[-1]==(route,{'method':'DELETE'})
        assert not runtime._stream_sockets
    finally:
        worker.shutdown()
        worker.server_close()
        runtime.clear_preview()


def browser(base):
    from playwright.sync_api import sync_playwright
    s.desk=desk=Desk(s,start_general=True)
    desk.db['paused']=True
    desk.db['engine']={'resident':'serve'}
    desk.project['draft'].update(lora='pikaref',loraMode='fold',prompt='Clouds',mode='text')
    srv=s.LocalServer(('127.0.0.1',0),s.Handler)
    s.URL='http://127.0.0.1:'+str(srv.server_port)
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    errors=[]
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(channel=None if s.host.LINUX else 'msedge',headless=True,args=['--disable-gpu'])
            p=b.new_page(locale='zh-CN',viewport={'width':1440,'height':900})
            p.set_default_timeout(12000)
            p.route('**/api/updates',lambda r:r.fulfill(json={}))
            p.on('pageerror',lambda e:errors.append(str(e)))
            p.goto(s.URL)
            p.wait_for_function("()=>live?.pid==='general'")
            quick=p.locator('#loadModel')
            release=p.locator('#loadModel + #freeMemory')
            assert release.inner_text()=='释放显存' and release.is_enabled()
            assert quick.inner_text()=='装载模型' and quick.is_enabled()
            p.click('#settings')
            p.click('[data-page="服务"]')
            assert p.is_enabled('#opLoad') and p.is_disabled('#opFree')
            assert p.evaluate("""()=>{
                syncModelState({...live,resident:true})
                const ok=['#opLoad','#loadModel'].every(id=>document.querySelector(id).disabled)
                    && ['#opFree','#freeMemory'].every(id=>!document.querySelector(id).disabled)
                syncModelState({...live,queue:[{}]})
                const blocked=document.querySelector('#loadModel').disabled && document.querySelector('#opLoad').disabled
                syncModelState(live)
                return ok && blocked
            }""")
            p.click('#opCancel')
            entered,finish=threading.Event(),threading.Event()
            def test_load(server,job,args):
                entered.set()
                assert finish.wait(10)
                raise ValueError('模型加载失败')
            with patch.object(runtime,'preload',test_load):
                quick.click()
                assert entered.wait(5)
                try:
                    assert desk.snapshot()['loadingModel'] and quick.is_disabled() and release.is_disabled()
                    reject(s.pro.ops,desk,dict(act='release'),'Test')
                    reject(s.pro.ops,desk,dict(act='load',rev=desk.project['rev']),'Test')
                    p.fill('#prompt','Clouds at sunset')
                    p.evaluate('()=>flush()')
                    assert desk.project['draft']['prompt']=='Clouds at sunset'
                finally:finish.set()
                p.wait_for_function('()=>!requestingLoad && !live.loadingModel')
                assert quick.is_enabled() and release.is_enabled() and not desk.history()
            first=p.locator('#loraGroup > .loraRange')
            first.locator('summary').click()
            low=first.locator('input[type=number]').first
            high=first.locator('input[type=number]').last
            low.fill('0.12')
            low.press('Tab')
            p.evaluate('()=>flush()')
            assert high.evaluate('e=>document.activeElement===e')
            high.fill('0.85')
            high.press('Tab')
            p.evaluate('()=>flush()')
            assert desk.project['draft']['pro']['loraGate']=={'sigma':'0.12..0.85'}
            first.locator('[data-clear]').click()
            first.locator('[type=text]').fill('0,5-12')
            first.locator('[type=text]').press('Tab')
            first.locator('[data-split]').click()
            p.evaluate('()=>flush()')
            assert p.input_value('#loraLoad select')=='branch'
            assert p.locator('#loraGroup .loraRange').count()==2
            assert '未安装' not in p.locator('[data-key=lora] option:checked').inner_text()
            second=p.locator('#loraStack .loraRange')
            second.locator('summary').click()
            second.locator('input[type=number]').last.fill('0.6')
            second.locator('input[type=number]').last.press('Tab')
            p.evaluate('()=>flush()')
            saved=desk.project['draft']['pro']
            assert saved['loraGate']=={'blocks':'0,5..12','sigma':'0.76..1'},saved
            assert saved['extraLoras'][0]['gate']=={'blocks':'0,5..12','sigma':'0..0.6'}
            p.select_option('[data-key=lora]','')
            p.evaluate('()=>flush()')
            assert desk.project['draft']['pro']['loraGate']['sigma']=='0..0.6'
            p.select_option('#loraLoad select','fold')
            p.evaluate('()=>flush()')
            assert desk.project['draft']['pro']['loraGate']=={'blocks':'0,5..12'}
            p.click('#imagePage')
            p.wait_for_selector('.imagePage')
            p.select_option('#pictureFamily','ideogram')
            p.wait_for_selector('#picturePreviewToggle')
            assert p.locator('#previewNotice').is_hidden()
            p.select_option('#pictureLora','a.safetensors')
            picture=p.locator('#pictureStack .loraRange').first
            picture.locator('summary').click()
            picture.locator('[data-split]').click()
            p.evaluate('()=>flush()')
            assert p.locator('#pictureStack .loraRange').count()==2
            assert desk.project['draft']['pro']['pictureGate']['sigma']=='0.76..1'
            p.select_option('#pictureLora','')
            p.evaluate('()=>flush()')
            assert desk.project['draft']['pro']['pictureGate']['sigma']=='0..0.75'
            assert not errors,errors
            b.close()
    finally:
        srv.shutdown()
        srv.server_close()


def check():
    with (tempfile.TemporaryDirectory() as root,patch.object(Desk,'monitor',lambda self:None),
          patch.dict('os.environ',{'COMFYUI_MODELS':'off','HF_HUB_CACHE':'off'})):
        base=Path(root)
        s.DATA=base/'local-ui'
        s.IN=s.DATA/'inputs'
        s.JOBS=s.DATA/'jobs'
        s.OUT=base/'projects'
        for path in (s.IN,s.JOBS,s.OUT):path.mkdir(parents=True)
        s.VERSION='sfumato tela 0.6.3'
        s.GPU='Test GPU'
        s.MODELS=catalog.MODELS=base/'models'
        for name in ('loras/a.safetensors','diffusion_models/ideogram_4.6_int8_convrot.safetensors',
                     'diffusion_models/h3_image.safetensors',
                     *(catalog.ROOTS[catalog.lib[k]['kind']]+'/'+catalog.lib[k]['name'] for k in ('sing','pikaref','fl','flowfl','a32','v8','awq'))):
            f=s.MODELS/name
            f.parent.mkdir(exist_ok=True,parents=True)
            f.write_bytes(b'fixture')
        assert compat.supports(s,'lora-gates') and compat.supports(s,'serve-image-preview')
        adapters(s.scan(),base)
        streams(base)
        if '--browser' in sys.argv:browser(base)
    print('PASS Tela 0.6.3 LoRA ranges, image previews, cancellation, video reconnection'+(' and browser controls' if '--browser' in sys.argv else ''))


if __name__=='__main__':check()
