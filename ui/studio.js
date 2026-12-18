'use strict'
// Tela stores H3 durations as whole frames. Hundredths of a second round-trip every frame at 24 fps.
const h3Fps=24
const toSeconds=frames=>Number((frames/h3Fps).toFixed(2))
const toFrames=seconds=>Math.round(seconds*h3Fps)
const resultExt=j=>({still:'.png',image:'.png',ideogram:'.png',relay:'.png',seed:'.png',refmod:'.safetensors',wav:'.wav'}[j?.params?.pro?.tool]||'.mp4')
const resultFile=j=>j.id+resultExt(j)
const resultType=j=>({'.png':'image','.wav':'audio','.mp4':'video'}[resultExt(j)])
const studioNames={liteca:'LiteCa',h264_nvenc:'NVENC',libx264:'x264',render:'卸载模型',serve:'保留模型',off:'关闭',on:'开启',auto:'自动',host:'内存',sidecar:'独立 JSON',embed:'嵌入文件',none:'无',linear:'线性',vae:'TAEH3',still:'单帧输出',image:'H3 Image',ideogram:'Ideogram 4.6',relay:'RelayVSR 图片超分',seed:'SeedVR2 7B 图片超分',remake:'Viggle Remake',refmod:'创建 RefMod',wav:'配音导出 WAV'}
const studioAction=(actName,data={})=>act('studio',{act:actName,rev:live.project.rev,...data})
function studioSelect(items,val,attrs='',empty=''){
 const opts=(empty?['<option value="">'+esc(empty)+'</option>']:[]).concat(items.map(([k,t])=>'<option '+(k===val?'selected ':'')+'value="'+esc(k)+'">'+esc(t)+'</option>'))
 if(val&&!items.some(([k])=>k===val))opts.push('<option selected value="'+esc(val)+'">缺失 '+esc(val)+'</option>')
 return '<select '+attrs+'>'+opts.join('')+'</select>'
}
const availableFiles=kind=>Object.values(cfg.files).filter(f=>f.kind===kind&&f.installed).map(f=>[f.id,f.title+' '+f.code])
const mediaChoices=kind=>[...mediaIndex.values()].filter(m=>({visual:['image','video'],sound:['video','audio'],video:['video'],image:['image']}[kind]||[]).includes(m.type)).map(m=>[m.file,m.name])
function studioRow([key,title,type,hint],obj,prefix='op-'){
 if(key==='resident')title='生成后'
 if(type==='weight'&&cfg.upscalePaths?.[key])hint=cfg.upscalePaths[key]
 const val=obj[key]??'',attr='id="'+prefix+key+'" data-pro="'+key+'" title="'+esc(hint)+'"'
 let html
 if(type.includes('|')){
  const keys=type.split('|').filter(v=>key!=='tool'||!['still','image','ideogram'].includes(v))
  // A default that is already a choice needs no separate placeholder.
  const preset=key==='resident'?'serve':keys.find(v=>v===hint||studioNames[v]===hint)
  const items=keys.filter(Boolean).map(v=>{
   const rx={remake:/viggle/i,image:/h3[-_ ]?image/i,ideogram:/ideogram/i}[v]
   const missing=key==='tool'&&rx&&!Object.keys(cfg.studio.weights.extra).some(n=>rx.test(n))
   return [v,(key.endsWith('-quant')?v.toUpperCase():studioNames[v]||v)+(missing?' (缺少底模)':'')]
  })
  const attrs='id="'+prefix+key+'" data-pro="'+key+'"'+(preset?' data-default="'+esc(preset)+'"':'')
  const value=key.endsWith('-quant')&&!keys.includes(val)?'':val
  html=studioSelect(items,value||preset||'',attrs,preset?'':hint)
 } else if(type.startsWith('@')){
  const kind=type.slice(1),files=kind==='video'?availableFiles(kind):Object.keys(cfg.studio.weights[kind]||{}).map(v=>[v,v])
  html=studioSelect(files,val,attr,files.length?hint:'未找到匹配模型')
 }else if(['visual','image','video','sound'].includes(type))html=studioSelect(mediaChoices(type),val,attr,hint)
 else if(type==='memo')html='<textarea rows="4" '+attr+' placeholder="'+esc(hint)+'">'+esc(val)+'</textarea>'
 else{
  const [lo,hi,step]=type.split(':')
  if(key==='longFrames'){
   title='总时长（秒）'
   html='<input '+attr+' type="number" min="'+toSeconds(lo)+'" max="'+toSeconds(hi)+'" step="any" value="'+(val===''?'':toSeconds(val))+'" placeholder="'+esc(hint)+'">'
  }else html='<input '+attr+' '+(step?'type="number" min="'+lo+'" max="'+hi+'" step="'+step+'"':'type="text"')+' value="'+esc(val)+'" placeholder="'+esc(hint)+'">'
  if(type==='weight')html='<div class="opPath">'+html+'<button data-weight="'+key+'" title="选择超分模型">'+icon('folder')+'</button><button data-auto-weight="'+key+'" title="自动识别">'+icon('reset')+'</button></div>'
  if(type==='folder')html='<div class="opPath">'+html+'<button data-pick="'+key+'" title="选择目录">'+icon('folder')+'</button></div>'
 }
 return '<div class="opRow"><label for="'+prefix+key+'">'+esc(title)+'</label>'+html+'</div>'
}
let lastPreview='',previewJob='',previewIndex=0
const seenPreviews=new Set()
function jobPage(job){
 const params=job.params||(!job.mode&&jobs.find(entry=>entry.id===job.id)?.params)
 const tool=job.tool||params?.pro?.tool
 if(isUpscale(params||job)||['relay','seed'].includes(tool))return 'upscale'
 return imageTool(tool)?'image':'video'
}
function monitorPage(){
 return !srPage.hidden?'upscale':isImagePage()?'image':'video'
}
function monitorOwns(job){
 return !!job&&(job.pid||'local')===live.pid&&jobPage(job)===monitorPage()
}
function usesSamplingMonitor(job){
 if(!monitorOwns(job)||!srPage.hidden)return false
 return !isImagePage()||!!(job.previewEnabled||job.preview)
}
async function drawSampling(r){
 const pic=$('#sampleFrame'),button=$('#livePreview')
 const local=usesSamplingMonitor(r)
 const status=$('#samplingStatus')
 const enabled=local&&(r.previewEnabled||r.preview)
 const monitor=pic.closest('.monitor')
 if(local&&!monitor.classList.contains('sampling'))moving()?.pause()
 monitor.classList.toggle('sampling',Boolean(local))
 button.hidden=!enabled
 const message=enabled?(!r.preview&&/step [1-9]\d*\//.test(r.log||'')?'引擎未返回预览帧':'等待首张预览'):'当前任务未输出预览帧'
 if(status.textContent!==uiText(message))status.textContent=uiText(message)
 if(!local||!enabled||!r.preview||previewJob!==r.id){
  pic.hidden=true
  if(lastPreview)pic.removeAttribute('src')
  lastPreview=''
  previewJob=local?r.id:''
  previewIndex=0;seenPreviews.clear()
 }
 status.hidden=!local||!pic.hidden
 if(!enabled||!r.preview)return
 // Read buffered frames in order when the engine delivers a burst between UI polls.
 const index=previewIndex&&r.preview>previewIndex?Math.max(previewIndex+1,r.preview-15):r.preview
 const tag=r.id+'-'+index
 if(lastPreview===tag)return
 lastPreview=tag
 try{
  const res=await fetch('/api/preview?frame='+index+'&job='+encodeURIComponent(r.id),{headers:{'X-Local-UI':key},cache:'no-store'})
  if(lastPreview!==tag)return
  if(res.status!==200){lastPreview='';return}
  // The workspace allows data images, but not blob URLs.
  const data=await res.blob()
  const src=await new Promise((resolve,reject)=>{
   const reader=new FileReader()
   reader.onload=()=>resolve(reader.result)
   reader.onerror=reject
   reader.readAsDataURL(data)
  })
  if(lastPreview!==tag)return
  previewIndex=index
  // Old servers return the most recent image even for an indexed request.
  if(src.length<32768){
   if(seenPreviews.has(src))return
   if(seenPreviews.size>=64)seenPreviews.delete(seenPreviews.keys().next().value)
   seenPreviews.add(src)
  }
  pic.src=src
  await pic.decode()
  if(lastPreview!==tag)return
  if(pic.hidden)moving()?.pause()
  pic.hidden=false;status.hidden=true
 }catch{
  if(lastPreview===tag){pic.hidden=true;lastPreview='';say('实时预览加载失败')}
 }
}
const pageTitles={'采样与引导':'采样','参考与关键帧':'关键帧','音轨与续写':'音轨','重绘与修复':'重绘','结构与放大':'结构控制'}
const studioNav=(groups,sel)=>groups.map(g=>'<button type="button" data-page="'+esc(g)+'" aria-pressed="'+(g===sel)+'">'+esc(pageTitles[g]||g)+'</button>').join('')
function panel(title,groups,initial,footer=''){
 modal(title,'<div class="studioShell"><div class="studioNav">'+studioNav(groups,initial)+'</div><div class="studioContent"><div id="opBody"></div><div id="opAlert" role="alert" hidden></div><div class="opFooter" '+(footer?'':'hidden')+'>'+footer+'</div></div></div>')
}
const opError=e=>{const el=$('#opAlert');if(el){el.textContent=e.message||String(e);el.hidden=false}else say(e.message)}
const opBind=(id,f)=>{if($('#'+id))$('#'+id).onclick=async e=>{const b=e.currentTarget;b.disabled=true;try{await f(e)}catch(e){opError(e)}finally{b.disabled=false}}}
function activate(page){
 $$('.studioNav button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.page===page)))
 $('#opAlert').hidden=true;$('#opBody').scrollTop=0
}
let loraSig=''
function drawLoras(){
 const box=$('#loraStack'),rows=d.pro?.extraLoras||[]
 const mode=h3Family()
 const choices=Object.values(cfg.files).filter(f=>f.kind==='lora'&&f.installed&&(!f.mode||f.mode===mode)&&f.id!==d.lora&&(f.id!=='flowfl'||d.mode==='text'))
 const key=JSON.stringify([live.pid,d.lora,mode,canFold(),rows,choices.map(f=>[f.id,f.title,f.code])])
 if(key===loraSig)return
 loraSig=key
 const available=i=>choices.filter(f=>!rows.some((v,j)=>j!==i&&v.id===f.id)).map(f=>[f.id,f.title+' '+f.code])
 box.innerHTML=rows.map((r,i)=>{
  const items=available(i)
  if(!items.some(([id])=>id===r.id))items.unshift([r.id,'⚠ '+(cfg.files[r.id]?.title||r.id)])
  return '<div class="stackRow" data-idx="'+i+'">'+
   '<label>LoRA '+(i+2)+studioSelect(items,r.id,'data-val="id" aria-label="选择 LoRA"','无')+'</label>'+
   '<label>强度<input type="range" min="-2" max="2" step="0.05" data-val="strength" aria-label="强度" value="'+esc(r.strength)+'">'+
   '<input type="number" min="-2" max="2" step="0.05" data-val="strength" aria-label="强度" value="'+esc(r.strength)+'"></label>'+
   '<label>加载方式'+studioSelect([['branch','Branch'],['fold','Fold'],['ref','Ref']],r.load,'data-val="load" aria-label="加载方式"')+'</label></div>'
 }).join('')
 for(const fold of box.querySelectorAll('[data-val=load] option[value=fold]'))fold.disabled=!canFold()
 for(const slider of box.querySelectorAll('input[type=range]'))range(slider)
 const items=available(-1)
 $('#nextLoraRow').hidden=!d.lora||!items.length||rows.length>=64
 opts('#nextLora',[['','选择 LoRA',true],...items],'')
}
function initLoras(){
 const box=$('#loraStack'),group=$('#loraGroup')
 let lastScan=0
 async function scan(){
  if(Date.now()-lastScan<8000)return
  lastScan=Date.now()
  const before=cfg,fresh=await api('/api/state')
  if(cfg!==before)return
  const signature=files=>JSON.stringify(Object.values(files).filter(f=>f.kind==='lora'&&f.installed).map(f=>[f.id,f.title,f.code]))
  if(signature(fresh.files)===signature(cfg.files))return
  cfg=fresh;fillControls();drawLoras()
 }
 group.onpointerenter=group.onfocusin=safe(scan)
 function update(el){
  const rows=structuredClone(d.pro?.extraLoras||[])
  if(el.id==='nextLora'){
   if(!el.value||rows.some(r=>r.id===el.value)||d.lora===el.value)return
   rows.push({id:el.value,strength:1,load:canFold()?'fold':'branch'})
  }else{
   const i=+el.closest('.stackRow').dataset.idx
   if(el.dataset.val==='id'&&!el.value)rows.splice(i,1)
   else if(el.dataset.val==='strength'){
    if(el.value===''||!el.checkValidity()){el.value=rows[i].strength;return}
    rows[i].strength=el.valueAsNumber
   }else rows[i][el.dataset.val]=el.value
  }
  const pro={...d.pro}
  if(rows.length)pro.extraLoras=rows
  else delete pro.extraLoras
  set({pro});drawLoras()
 }
 box.oninput=e=>{
  if(e.target.type==='range'){range(e.target);e.target.nextElementSibling.value=e.target.value}
 }
 box.onchange=e=>{if(e.target.dataset.val)update(e.target)}
 $('#nextLora').onchange=e=>update(e.target)
}
function storyboard(x){
 return (x.shots||[]).map((r,i)=>'<div class="opShot" data-idx="'+i+'"><div class="opPath"><span>'+pad(i+1)+'</span><input type="number" data-val="frames" value="'+toSeconds(r.frames)+'" min="'+toSeconds(5)+'" max="'+toSeconds(100000)+'" step="any" aria-label="时长" required>秒<input type="number" data-val="seed" value="'+esc(r.seed??-1)+'" aria-label="种子">种子<button data-del="'+i+'" title="删除镜头">'+icon('x')+'</button></div><textarea rows="3" data-val="prompt" placeholder="这一镜的提示词">'+esc(r.prompt)+'</textarea></div>').join('')+'<button id="opAdd">'+icon('plus')+'添加镜头</button>'
}
function referenceRows(x){
 return d.refs.map((r,i)=>{
  const o=x.refs?.find(v=>v.file===r.file)||{}
  return '<div class="opRef" data-file="'+esc(r.file)+'"><span class="cut">'+esc(item(r.file)?.name||r.file)+'</span><input data-ref="size" placeholder="尺寸 / match" value="'+esc(o.size)+'"><input data-ref="window" placeholder="窗口 0-2" value="'+esc(o.window)+'"><label><input type="checkbox" data-ref="prompt" '+(o.prompt?'checked':'')+'>仅提示</label></div>'
 }).join('')||'<p>先在全能参考中添加素材。</p>'
}
// Use the same field definitions and draft for the inspector and the expanded editor.
const inspectorPages={
 shotPanel:{sections:['长视频','采样与引导','音轨与续写'],links:['故事板'],keys:['shots']},
 referencePanel:{sections:['参考与关键帧'],links:['逐项参考'],keys:['refs']},
 toolsPanel:{sections:['创作工具','重绘与修复','结构与放大'],links:[],keys:[]}
}
const activeTools=()=>$('.toolPanel:not([hidden])')
function showInspector(id){
 for(const tab of $$('.inspectorBar [role=tab]')){
  const active=tab.id===id
  tab.tabIndex=active?0:-1
  tab.classList.toggle('on',active)
  tab.setAttribute('aria-selected',String(active))
  document.getElementById(tab.getAttribute('aria-controls')).hidden=!active
 }
 $('#reset').hidden=id!=='genTab'
 $('#shotReset').hidden=id==='genTab'||id==='segmentsTab'
 refreshShotPanel()
}
function shotState(){
 return JSON.stringify([live.pid,d.mode,d.pro,d.refs,[...mediaIndex.values()].map(m=>[m.file,m.name])])
}
function refreshShotPanel(){
 const panel=activeTools()
 if(!panel||!live||!cfg?.studio)return
 const {sections,links}=inspectorPages[panel.id]
 const signature=shotState()
 if(signature===panel.signature&&cfg.studio===panel.spec)return
 if(panel.contains(document.activeElement)&&document.activeElement.matches('input,textarea,select'))return
 const scroll=panel.scrollTop,x=d.pro||{}
 const tao=/taomate|^upsampler[.]safetensors$/i.test(x.latent||'')
 const visible=([k])=>{
  if(['first','last','pins','ref-mask','refmod'].includes(k))return d.mode==='ref'
  if(k==='taoSteps'||k==='taoDenoise')return tao
  if(k==='split')return !tao
  if(k==='checkpoint')return ['image','ideogram','remake'].includes(x.tool)
  if(k==='picture')return ['relay','seed'].includes(x.tool)
  if(k==='imageScale')return x.tool==='seed'
  return true
 }
 panel.innerHTML=[...sections,...links].map(name=>{
  const rows=(cfg.studio.groups[name]||[]).filter(visible)
  let html=rows.map(([key,title,type,hint])=>studioRow([key,title,type,key==='longFrames'?'沿用生成时长':key==='target'&&tao?'自动两倍':hint],x,'shot-')).join('')
  if(name==='故事板')html=storyboard(x)
  if(name==='逐项参考')html=referenceRows(x)
  if(name==='创作工具')html+='<div class="opPath"><button id="readMeta">读取来源参数</button><button id="readJson">导入参数 JSON</button><input type="file" id="metaFile" accept=".json" hidden></div>'
  return '<section data-section="'+esc(name)+'"><div class="toolTitle">'+esc(pageTitles[name]||name)+'</div><div class="shotFields">'+html+'</div></section>'
 }).join('')
 panel.scrollTop=scroll;panel.signature=signature;panel.spec=cfg.studio
}
function initInspector(){
 initLoras()
 for(const b of $$('.inspectorBar [role=tab]')){
  b.onclick=()=>showInspector(b.id)
  b.onkeydown=e=>{
   if(!['ArrowLeft','ArrowRight','Home','End'].includes(e.key))return
   e.preventDefault()
   const tabs=[...$$('.inspectorBar [role=tab]:not([hidden])')]
   const id=tabs[e.key==='Home'?0:e.key==='End'?tabs.length-1:(tabs.indexOf(b)+(e.key==='ArrowLeft'?-1:1)+tabs.length)%tabs.length].id
   showInspector(id);$('#'+id).focus()
  }
 }
 bind('shotReset',()=>{
  const {sections,links,keys}=inspectorPages[activeTools().id]
  const pro={...d.pro}
  for(const key of [...keys,...[...sections,...links].flatMap(name=>(cfg.studio.groups[name]||[]).map(row=>row[0]))])delete pro[key]
  if(JSON.stringify(pro)!==JSON.stringify(d.pro||{})&&askUI('重置本页设置？'))set({pro},true)
 })
 for(const panel of $$('.toolPanel'))initToolPanel(panel)
}
function initToolPanel(panel){
 function save(pro,redraw=false){
  set({pro})
  if(redraw){panel.signature='';refreshShotPanel()}
  else panel.signature=shotState()
 }
 panel.onclick=safe(async e=>{
  const button=e.target.closest('button')
  if(!button)return
  if(button.id==='readJson')return $('#metaFile').click()
  if(button.id==='readMeta')return importSource()
  const pro=structuredClone(d.pro||{})
  if(button.id==='opAdd'){
   const shots=pro.shots??=[]
   if(shots.length>=64)return
   shots.push({prompt:'',frames:d.frames,seed:-1})
   save(pro,true)
   panel.querySelector('.opShot:last-of-type textarea')?.focus()
  }else if(button.hasAttribute('data-del')){
   pro.shots.splice(+button.closest('.opShot').dataset.idx,1)
   if(!pro.shots.length)delete pro.shots
   save(pro,true)
  }
 })
 panel.oninput=e=>{
  const field=e.target
  if(field.dataset.val==='prompt'){
   const pro=structuredClone(d.pro)
   pro.shots[+field.closest('.opShot').dataset.idx].prompt=field.value
   save(pro)
  }
 }
 panel.onchange=e=>{
  const field=e.target,k=field.dataset.pro
  if(field.id==='metaFile'){
   const file=field.files[0]
   field.value=''
   if(file)safe(importSource)(file)
   return
  }
  if(field.dataset.val){
   const key=field.dataset.val
   if(key==='prompt')return
   const pro=structuredClone(d.pro),shot=pro.shots[+field.closest('.opShot').dataset.idx]
   if(!field.checkValidity()||!field.value){
    field.value=key==='frames'?toSeconds(shot.frames):shot.seed
    return
   }
   shot[key]=key==='frames'?toFrames(field.value):field.valueAsNumber
   if(key==='frames')field.value=toSeconds(shot.frames)
   return save(pro)
  }
  if(field.dataset.ref){
   const pro=structuredClone(d.pro||{}),file=field.closest('[data-file]').dataset.file
   const refs=(pro.refs||[]).filter(r=>d.refs.some(v=>v.file===r.file))
   const row=refs.find(r=>r.file===file)||{file}
   if(!refs.includes(row))refs.push(row)
   row[field.dataset.ref]=field.type==='checkbox'?field.checked:field.value.trim()
   pro.refs=refs.filter(r=>r.prompt||r.window||r.size)
   if(!pro.refs.length)delete pro.refs
   return save(pro)
  }
  if(!k)return
  const x={...d.pro}
  let value=field.value.trim()
  if(k==='target'&&value){
   const size=snapSize(value)
   if(!size){field.value=x[k]||'';say('分辨率格式无效');return}
   value=field.value=size
  }
  if(!field.checkValidity()){
   field.reportValidity()
   field.value=x[k]===undefined?'':k==='longFrames'?toSeconds(x[k]):x[k]
   return
  }
  if(!value||value===field.dataset.default)delete x[k]
  else x[k]=k==='longFrames'?String(toFrames(value)):value
  if(k==='longFrames'&&x[k])field.value=toSeconds(x[k])
  if(k==='tool'){
   delete x.checkpoint
   if(!['relay','seed'].includes(x.tool))delete x.picture
   if(x.tool!=='seed')delete x.imageScale
   field.blur()
  }
  if(k==='latent')field.blur()
  save(x,k==='tool'||k==='latent')
 }
 panel.addEventListener('focusout',()=>setTimeout(refreshShotPanel,0))
}

async function importSource(file){
 await flush()
 const pid=live.pid,rev=live.project.rev,x=structuredClone(d.pro||{})
 if(!file&&!x.from)throw Error('请先选择来源文件')
 if(file?.size>2000000)throw Error('参数文件过大')
 const meta=file?JSON.parse(await file.text()):await api('/api/studio',{pid,rev,act:'inspect',file:x.from})
 if(!meta?.tela_version||typeof meta.prompt!=='string')throw Error('未找到 Tela 参数')
 if(pid!==live.pid||rev!==live.project.rev)throw Error('草稿已变化')
 const patch={prompt:meta.prompt.slice(0,32000)}
 const size=snapSize(meta.size)
 if(size){
  patch.size=size
  if(size!==meta.size)say('已按 '+cfg.sizeStep+' 像素对齐到 '+size)
 }
 for(const [k,lo,hi] of [['frames',2,651],['cfg',0,20],['seed',-1,4294967295]])if(typeof meta[k]==='number'&&meta[k]>=lo&&meta[k]<=hi&&(k==='cfg'||Number.isInteger(meta[k])))patch[k]=meta[k]
 for(const line of Array.isArray(meta.options)?meta.options:[]){
  if(typeof line!=='string')continue
  const [k,v]=line.split('=')
  if(k==='sampler'&&cfg.samplers.includes(v))patch.sampler=v
  if(k==='steps'&&Number.isInteger(+v)&&+v>0&&+v<=100)patch.steps=+v
  if(k==='shift'&&['6/3','12/3','3/3'].includes(v))patch.shift=v
  if(k==='spectral'&&cfg.studio.spectralSupported&&typeof v==='string'){
   const spec=v.trim(),low=spec.toLowerCase()
   if(low==='off'){patch.spectral=false;delete x.spectral}
   else if(low==='on'){patch.spectral=true;delete x.spectral}
   else if(low.startsWith('on:')||low.startsWith('fixed:')||low==='speed'||low.startsWith('speed:')){patch.spectral=true;x.spectral=spec}
  }
  if(k==='checkpoint'||k==='lora'){
   const f=Object.values(cfg.files).find(f=>f.installed&&f.kind===(k==='checkpoint'?'dit':'lora')&&v?.includes(f.name))
   if(f){patch[f.kind]=f.id;if(f.kind==='dit'&&f.mode)patch.mode=f.mode==='ref'?'ref':'text'}
  }
 }
 if(!askUI('载入提示词和兼容的生成参数？保留当前素材，原始引用需自行核对。'))return
 delete x.from;patch.pro=x
 const state=await api('/api/edit',{pid,rev,changes:patch})
 await apply(state,true)
}

let watchDir=null
async function startFolder(){
 if(!window.showDirectoryPicker)throw Error('需要使用本机 Edge 或 Chrome')
 const root=await showDirectoryPicker({mode:'read'}),pid=live.pid
 if(!askUI('同步「'+root.name+'」中的媒体到当前项目？新增或修改的文件将作为新素材导入，关闭网页停止同步。'))return
 const state=watchDir={pid,root},types=mediaAccept.split(',')
 async function scanFolder(h,path){
  for await(const child of h.values()){
   if(watchDir!==state||live.pid!==pid)return
   if(child.kind==='directory'){await scanFolder(child,path+'/'+child.name);continue}
   const ext=child.name.split('.').pop().toLowerCase()
   if(!types.includes('.'+ext))continue
   const file=await child.getFile(),id='twSync:'+pid+':'+path+'/'+file.name,stamp=file.size+':'+file.lastModified
   if(!file.size||file.size>512*1024*1024||localStorage[id]===stamp||watchDir!==state||live.pid!==pid)continue
   await api('/upload/'+ext,{folder:path},file);localStorage[id]=stamp
  }
 }
 async function poll(){
  if(watchDir!==state)return
  if(live.pid!==pid){watchDir=null;return}
  try{await scanFolder(root,root.name);setTimeout(poll,12000)}catch(e){watchDir=null;say(e.message)}
 }
 poll()
}
const presetKeys='mode dit lora text video audio size frames steps strength cfg shift sampler seed vram sound schedule spark spectral loraMode forceAudio anchor keepAudio'.split(' ')
const getPresets=()=>JSON.parse(localStorage.twRecipes||'[]')
const savedProKeys='tool checkpoint pictureVae pictureText pictureQuant pictureLora pictureStrength pictureLoras snapback extraLoras spectral shift knots guidance slg'.split(' ')
function paramsOf(draft,restore=false){
 const values=Object.fromEntries(presetKeys.filter(k=>Object.hasOwn(draft,k)).map(k=>[k,draft[k]]))
 const pro=restore?{...d.pro}:{}
 for(const k of savedProKeys){
  if(Object.hasOwn(draft.pro||{},k))pro[k]=structuredClone(draft.pro[k])
  else if(draft.pro)delete pro[k]
 }
 if(restore&&isImagePage()){
  delete values.mode
  if(draft.pro?.tool!==d.pro.tool&&imageMode()==='mask')throw Error(uiText('请先退出局部重绘'))
 }
 return {...values,pro}
}
const shortcuts={undoEdit:['撤销草稿','Ctrl+KeyZ'],redoEdit:['重做草稿','Ctrl+KeyY'],play:['播放 / 暂停','Space'],back:['上一帧','ArrowLeft'],next:['下一帧','ArrowRight'],run:['生成','Ctrl+Enter'],focus:['专注视图',''],settings:['工作台设置','']}
const hotkey=e=>(e.ctrlKey?'Ctrl+':'')+(e.altKey?'Alt+':'')+(e.shiftKey?'Shift+':'')+e.code
function runShortcut(e){
 if(dlg.open||e.isComposing||e.metaKey||e.target.closest('textarea,input,select,[contenteditable]')&&!(e.ctrlKey&&e.code==='Enter'))return false
 const code=hotkey(e)
 for(const [id,[,def]] of Object.entries(shortcuts)){
  if((localStorage['twKey:'+id]??def)!==code)continue
  if((!srPage.hidden||!wipePanel.hidden)&&id!=='run'){
   if(!wipePanel.hidden&&id==='fullscreen'){
    e.preventDefault();if(!e.repeat)$('#wipeFull').click();return true
   }
   if(!wipePanel.hidden&&(id==='back'||id==='next')){
    e.preventDefault()
    srPlayer.currentTime=Math.max(pairStart,Math.min(pairStart+wipeLength(),srPlayer.currentTime+(id==='back'?-1:1)/24))
    return true
   }
   if(id==='play'&&!wipePanel.hidden&&!e.target.closest('button')){
    e.preventDefault();if(!e.repeat)$('#wipePlay').click();return true
   }
   return false
  }
  if(e.target.closest('button')&&code==='Space')return false
  e.preventDefault()
  if(srPage.hidden&&window.segmentsUI?.active()&&window.segmentsUI.shortcut(id))return true
  if(id==='run')document.activeElement.blur()
  if(id==='undoEdit'||id==='redoEdit'){if(!e.repeat)studioAction(id==='undoEdit'?'undo':'redo').catch(e=>say(e.message));return true}
  if(!e.repeat||id==='back'||id==='next')$('#'+(!srPage.hidden?'srStart':id)).click()
  return true
 }
 return false
}
function batchVariants(n,mode,axis='',values=[]){
 const first=initialSeed()
 return Array.from({length:n},(_,i)=>{
  const row={seed:seedAt(first,mode,i),label:pad(i+1)+'-'+cleanLabel(d.label||uiText('批次'))}
  if(axis){
   const value=values[i]
   if(axis==='sampler')row.sampler=value
   else{
    if(!Number.isFinite(Number(value)))throw Error(uiText('请检查次数和对应取值'))
    if(axis.startsWith('lora:'))row.loraAdjustment={index:Number(axis.slice(5)),strength:Number(value)}
    else row[axis]=Number(value)
   }
  }
  return row
 })
}
async function openPanel(page){
 await flush()
 const pid=live.pid,rev=live.project.rev
 modal(page,'<div class="studioContent actionPanel"><div id="opBody"></div><div id="opAlert" role="alert" hidden></div></div>')
 const op=async(actName,data={})=>{
  if(pid!==live.pid||rev!==live.project.rev)throw Error('项目已更新，请重新打开')
  return api('/api/studio',{pid,rev,act:actName,...data})
 }
 async function commit(action,params){
  await op(action,params);closeDlg();await sync(true)
 }
 function row(t,content){return '<div class="opRow"><span>'+t+'</span>'+content+'</div>'}
 const button=(id,t)=>'<button id="'+id+'">'+t+'</button>'
 async function draw(name){
  activate(name)
  const pane=$('#opBody')
  pane.innerHTML=''
  if(name==='批量生成'){
   const picture=isImagePage()&&d.pro.tool!=='still'
   const ids=picture?pictureLoraRows().map(r=>r.id):[d.lora,...(d.pro?.extraLoras||[]).map(r=>r.id)]
   const axes=ids.flatMap((id,i)=>id?[['lora:'+i,uiText('LoRA 强度')+' '+(i+1)+' ('+id+')']]:[])
   pane.innerHTML=row('生成次数','<input id="opCount" type="number" value="'+Math.max(2,+$('#batchCount').value||2)+'" min="1" max="32">')+
   row('种子',studioSelect(seedModes,seedMode(),'id="opSeeds"'))+
   row('比较参数',studioSelect([['','无'],['steps','步数'],['cfg','CFG'],...axes,['sampler','采样器']],'','id="opAxis"'))+
   row('各次取值','<input id="opValues" placeholder="每次一个，用逗号分隔">')+
   '<div class="opFooter">'+button('opQueue','批量加入队列')+'</div>'
   $('#opAxis').onchange=()=>{$('#opValues').closest('.opRow').hidden=!$('#opAxis').value}
   $('#opAxis').onchange()
   opBind('opQueue',async()=>{
    const n=+$('#opCount').value,k=$('#opAxis').value,seed=$('#opSeeds').value,vals=$('#opValues').value.split(/[,，]/).map(v=>v.trim())
    if(!Number.isInteger(n)||n<1||n>32||k&&(vals.length!==n||vals.some(v=>!v)))throw Error('请检查次数和对应取值')
    const variants=batchVariants(n,seed,k,vals)
    await commit('batch',{variants,seedStep:seed===seedMode()?seedStep(seed):0})
    openTab('queue')
   })
  }
  if(name==='生成预设'){
   const presets=getPresets(),page=isImagePage()?'image':'video'
   const matches=r=>(r.page||'video')===page
   pane.innerHTML='<div class="opPath">'+button('undoChange','撤销草稿')+button('redoChange','重做草稿')+'</div><hr>'+row('预设名称','<div class="opPath"><input id="recipeName" maxlength="48">'+button('addRecipe','保存当前参数')+'</div>')+
    presets.map((r,i)=>!matches(r)?'':row(esc(r.name),'<div class="opPath">'+button('applyRecipe'+i,'载入')+button('delRecipe'+i,'删除')+'</div>')).join('')
   for(const id of ['undo','redo'])opBind(id+'Change',()=>commit(id))
   opBind('addRecipe',()=>{
    const title=$('#recipeName').value.trim()
    if(!title||presets.some(r=>matches(r)&&r.name===title))throw Error('请输入未使用的名称')
    presets.push({name:title,page,values:paramsOf(d)});localStorage.twRecipes=JSON.stringify(presets);draw(name)
   })
   presets.forEach((r,i)=>{
    opBind('applyRecipe'+i,async()=>{if(live.pid!==pid)throw Error('项目已切换');set(paramsOf(r.values,true),true);await flush();closeDlg()})
    opBind('delRecipe'+i,()=>{presets.splice(i,1);localStorage.twRecipes=JSON.stringify(presets);draw(name)})
   })
  }
  if(name==='素材管理'){
   const folders=(live.project.folders||[]).map(v=>[v,v])
   pane.innerHTML=row('本地文件夹',button('opSync',watchDir?'停止同步':'选择文件夹并同步'))+
    row('素材文件夹',studioSelect(folders,selectedBin.startsWith('/')?'':selectedBin,'id="opOld"','选择要整理的目录'))+
    row('新路径','<input id="opFolder" placeholder="可用 / 分隔层级">')+
    '<div class="opPath">'+button('opRename','重命名 / 移动')+button('opDelete','删除目录')+'</div><hr>'+
    '<div class="opPath">'+button('opAll','全选')+button('opMove','移至新路径')+button('opRemove','移出素材库')+'</div>'+
    pool.map(a=>'<label class="opAsset"><input type="checkbox" data-asset="'+esc(a.file)+'"><span class="cut">'+esc(a.name)+'</span><span class="cut">'+esc(binFor(a)==='/root'?'未归档':binFor(a))+'</span></label>').join('')
   opBind('opSync',async()=>{if(watchDir)watchDir=null;else await startFolder();draw(name)})
   opBind('opAll',()=>{const all=$$('[data-asset]'),v=all.some(el=>!el.checked);all.forEach(el=>el.checked=v)})
   const files=()=>$$('[data-asset]:checked').map(el=>el.dataset.asset),target=()=>$('#opFolder').value.trim()
   opBind('opMove',()=>commit('move',{files:files(),target:target()}))
   opBind('opRemove',()=>commit('hide',{files:files()}))
   opBind('opRename',()=>{if(!target())throw Error('请填写新路径');return commit('folder',{old:$('#opOld').value,target:target()})})
   opBind('opDelete',()=>{if(askUI('删除目录及子目录，素材移至未归档？'))return commit('folder',{old:$('#opOld').value})})
  }
  if(name==='项目文件'){
   pane.innerHTML=row('当前项目','<span class="cut">'+esc(live.project.name)+'</span>')+
    (live.pid==='general'?'':'<div class="opPath">'+button('opDup','复制项目')+button('opArchive',live.project.archived?'取消归档':'归档')+button('opExport','打包导出')+'</div><hr>')+
    row('项目包','<select id="opPacks"></select>')+'<div class="opPath">'+button('opImport','导入为新项目')+button('opOpen','打开项目包目录')+'</div><p class="opNote">项目包包含草稿和素材，不含模型和生成记录。</p>'
   opBind('opDup',()=>commit('duplicate'));opBind('opArchive',()=>commit('archive'))
   opBind('opExport',async()=>{const res=await op('export');await draw(name);opError('已保存到 '+res.path)})
   opBind('opOpen',()=>api('/api/folder',{id:'packages'}))
   opBind('opImport',async()=>{if(!$('#opPacks').value)throw Error('未选择项目包');await commit('import',{name:$('#opPacks').value})})
   const packs=await op('packages')
   if($('#opPacks'))opts('#opPacks',packs.names,packs.names[0])
  }

 }
 await draw(page)
}
// Skip each upstream revision independently. Manual checks always show both projects.
const updateProjects={workspace:'Tela Workspace',engine:'Tela 引擎'}
const engineUpdateNote='引擎与 WebUI 独立发布。新版引擎的功能可能尚未适配，更新前请查看发布说明。'
async function checkStartupUpdates(){
 let result
 try{result=await api('/api/updates')}catch{return}
 const pending=Object.entries(result).filter(([key,info])=>
  Object.hasOwn(updateProjects,key)&&info.release&&(info.status==='update'||info.status==='different')
  &&localStorage.getItem('twSkipUpdate:'+key)!==info.release)
 const notice=$('#startupUpdate')
 function next(){
  const entry=pending.shift()
  notice.hidden=!entry
  if(!entry){notice.replaceChildren();return}
  const [key,info]=entry
  const title=uiText(updateProjects[key])+' '+info.latest
  const message=info.status==='update'?'有新版':'与 GitHub 版本不同'
  const note=key==='engine'?engineUpdateNote:'下载新版后，用解压出的程序文件更新工作台。'
  notice.innerHTML='<strong id="startupUpdateTitle">'+esc(title)+'</strong>'+
   '<p>'+esc(uiText(message))+'</p><p class="startupUpdateNote">'+esc(uiText(note))+'</p>'+
   '<div class="updateActions"><button type="button" data-update="skip">跳过此版本</button>'+
   '<button type="button" data-update="later">下次再说</button>'+
   '<a class="primary" data-update="now" href="'+esc(info.download||info.url)+'" target="_blank" rel="noopener noreferrer">现在更新</a></div>'
  notice.onclick=e=>{
   const action=e.target.closest('[data-update]')?.dataset.update
   if(!action)return
   if(action==='skip')localStorage.setItem('twSkipUpdate:'+key,info.release)
   // Keep the original anchor in the document until its native navigation runs.
   setTimeout(next,0)
  }
 }
 next()
}

async function workspaceSettings(){
 await flush()
 const pid=live.pid,spec=cfg.studio
 const general=pid==='general',defaultPath=general?live.generalDefault:cfg.defaultOutputs
 let base=structuredClone(live.engine||{})
 const inParams=key=>key==='preview'||key==='preview-image'
 const engineFields=spec.globalGroups.flatMap(group=>spec.groups[group]).filter(([key])=>!inParams(key))
 const pages={'性能':[],'精度':[],'预览':[],'路径':[],'超分模型':[],'输出':[],'服务':[],'界面':[],'快捷键':[],'更新':[]}
 for(const [i,group] of spec.globalGroups.entries()){
  for(const field of spec.groups[group]){
   const key=field[0]
   if(inParams(key))continue
   const category=field[2]==='weight'?'超分模型':i===0?'性能':i===1?(key.startsWith('preview')?'预览':'精度'):i===2?(field[2]==='folder'?'路径':'输出'):'服务'
   if(!general||key!=='name')pages[category].push(studioRow(field,base))
  }
 }
 const row=(name,inner)=>'<div class="opRow"><span>'+name+'</span><div class="prefControls">'+inner+'</div></div>'
 pages['界面'].push(
  row('界面字号','<input type="range" aria-label="界面字号" id="fontSize" min="12" max="18"><output id="fontValue" for="fontSize"></output><button id="resetSize">默认</button>'),
  row('面板布局','<button id="restoreLayout" aria-pressed="false">还原布局</button>'),
  row('素材视图',studioSelect([['grid','网格视图'],['list','列表视图']],listMode?'list':'grid','id="binView" aria-label="素材视图"')),
  row('素材排序',studioSelect([['new','最新在前'],['old','最早在前']],sortNew?'new':'old','id="binOrder" aria-label="素材排序"')),
  row('自动跟随','<label><input type="checkbox" id="agentFollow">Agent 操作</label><label><input type="checkbox" id="logFollow">最新日志</label>'))
 pages['预览'].unshift(
  row('预览音量','<input type="range" id="previewVolume" aria-label="预览音量" min="0" max="100"><output id="volumeValue" for="previewVolume"></output><button id="resetVolume">默认</button>'),
  row('播放','<label><input type="checkbox" id="previewMute">静音</label><label><input type="checkbox" id="previewLoop">循环播放</label>'),'<hr>')
 if(general)pages['输出'].unshift(
  row('子目录','<input id="generalFolders" type="text" maxlength="150" value="'+esc(live.generalFolders)+'">'),
  row('文件命名','<input id="generalName" type="text" maxlength="100" value="'+esc(live.generalName)+'">'),
  '<p class="opNote">{category} / {day} / {model} / {date} / {seq} / {seed}</p>')
 const rootLabel=general?'输出目录':'项目根目录'
 pages['输出'].unshift(row(rootLabel,'<input type="text" id="videoDirectory" aria-label="'+rootLabel+'"  autocomplete="off" spellcheck="false">'+
  '<button id="chooseDirectory" title="选择文件夹" aria-label="选择文件夹">'+icon('folder')+'</button>'),
  row('','<button id="fold" title="打开当前项目成片目录">打开当前成片目录</button><button id="defaultDirectory">恢复默认</button>'),'<hr>')
 pages['服务'].push(row('模型状态','<span id="modelState" class="fill"></span><button id="opFree" disabled>卸载模型</button>'),row('运行环境','<button id="opDoctor">环境诊断</button>'),'<pre id="diag"></pre>')
 for(const [k,[caption,def]] of Object.entries(shortcuts))pages['快捷键'].push(row(caption,'<input readonly aria-label="'+esc(caption)+'" data-hot="'+k+'" placeholder="按下快捷键" value="'+esc(localStorage['twKey:'+k]??def)+'">'))
 pages['更新'].push('<div class="updateCheck"><button id="checkUpdates">检查更新</button></div>'+
  '<div id="updateResults" role="status"><p>分别检查 WebUI 和 Tela 引擎。</p></div>')
 let page='性能'
 panel('工作台设置',Object.keys(pages),page,'<button id="opClear">重置本页</button><div class="fill"></div><span id="applied" role="status"></span><button id="opCancel">取消</button><button class="primary" id="opApply">应用</button>')
 const pane=$('#opBody'),feedback=$('#applied')
 let feedbackTimer
 function clearFeedback(){
  clearTimeout(feedbackTimer)
  feedback.textContent=''
 }
 pane.addEventListener('input',clearFeedback)
 pane.addEventListener('click',clearFeedback)
 pane.innerHTML=Object.entries(pages).map(([name,rows])=>'<section data-settings="'+name+'" hidden>'+rows.join('')+'</section>').join('')
 syncModelState(live)
 function updateSettingControls(){
  const encoder=$('#op-video-codec'),preset=$('#op-video-preset')
  if(encoder&&preset){
   preset.disabled=!encoder.value||encoder.value==='auto'
   for(const option of preset.options){
    if(option.value)option.hidden=option.disabled=/^p[1-7]$/.test(option.value)!==(encoder.value==='h264_nvenc')
   }
   if(preset.disabled||preset.selectedOptions[0]?.disabled)preset.value=''
  }
  const cache=$('#op-step-cache'),threshold=$('#op-step-cache-thresh')
  if(cache&&threshold){
   threshold.disabled=cache.value==='liteca'
   cache.title=threshold.disabled?uiText('需 10 步以上的确定性采样，LCM 会跳过'):''
  }
 }
 function select(name){
  clearFeedback();page=name;activate(name)
  for(const el of pane.children)el.hidden=el.dataset.settings!==page
  pane.scrollTop=0
  $('#opClear').hidden=$('#opApply').hidden=page==='更新'
  updateSettingControls()
 }
 pane.addEventListener('change',updateSettingControls)
 $('.studioNav').onclick=e=>{if(e.target.dataset.page)select(e.target.dataset.page)}
 select(page)
 let outputBase=general?live.generalOutput:live.outputs||cfg.outputs,font=localStorage.twSize||''
 const output=$('#videoDirectory'),vol=$('#previewVolume'),mute=$('#previewMute'),layout=$('#restoreLayout')
 function setOutput(path){
  output.title=output.value=path;output.scrollLeft=0
  $('#defaultDirectory').disabled=path===defaultPath
 }
 setOutput(outputBase)
 output.oninput=()=>{$('#defaultDirectory').disabled=output.value===defaultPath;output.title=output.value}
 opBind('fold',()=>api('/api/folder',{id:'outputs'}))
 opBind('defaultDirectory',()=>setOutput(defaultPath))
 for(const btn of pane.querySelectorAll('[data-weight]'))btn.onclick=async()=>{
  try{
   const {path}=await api('/api/browse-weight',{})
   if(path&&btn.isConnected&&dlg.open)$('#op-'+btn.dataset.weight).value=path
  }catch(e){opError(e)}
 }
 for(const btn of pane.querySelectorAll('[data-auto-weight]'))btn.onclick=()=>{$('#op-'+btn.dataset.autoWeight).value=''}
 async function pick(el){
  const {path}=await api('/api/browse-output',{})
  if(path&&el.isConnected&&dlg.open){if(el===output)setOutput(path);else el.value=path}
 }
 opBind('chooseDirectory',()=>pick(output))
 for(const btn of pane.querySelectorAll('[data-pick]'))btn.onclick=()=>pick($('#op-'+btn.dataset.pick)).catch(opError)
 function size(v){font=v;applySize(font)}
 size(font)
 $('#fontSize').oninput=e=>size(e.target.value+'px')
 $('#resetSize').onclick=()=>size('')
 dlg.addEventListener('close',()=>applySize(),{once:true})
 function resetPanels(v){layout.setAttribute('aria-pressed',String(v));layout.textContent=v?'应用后还原':'还原布局'}
 layout.onclick=()=>resetPanels(layout.getAttribute('aria-pressed')!=='true')
 function volume(v){vol.value=v;range(vol);$('#volumeValue').value=v+' %'}
 volume(Math.round(playback.volume*100))
 mute.checked=playback.muted
 $('#previewLoop').checked=playback.loop
 vol.oninput=()=>{volume(vol.value);mute.checked=false}
 $('#resetVolume').onclick=()=>{volume(100);mute.checked=false}
 $('#agentFollow').checked=following
 $('#logFollow').checked=localStorage.twLogTail!=='0'
 const hotInputs=[...pane.querySelectorAll('[data-hot]')]
 for(const el of hotInputs)el.onkeydown=e=>{
  if(['Tab','Shift','Control','Alt','Escape','Meta'].includes(e.key))return
  e.preventDefault()
  const code=e.key==='Backspace'?'':hotkey(e)
  if(code&&hotInputs.some(i=>i!==el&&i.value===code))return opError('快捷键已使用')
  el.value=code;$('#opAlert').hidden=true
 }
 opBind('opDoctor',async()=>{const diag=$('#diag');diag.textContent='检查中…';const info=await api('/api/doctor');diag.textContent=JSON.stringify(info,null,2)})
 opBind('checkUpdates',async()=>{
  const button=$('#checkUpdates'),results=$('#updateResults')
  const status={current:'已是最新',update:'有新版',ahead:'本机版本较新',different:'与 GitHub 版本不同',unavailable:'暂时无法确认'}
  button.disabled=true;results.textContent='正在查询 GitHub…'
  try{
   const result=await api('/api/updates')
   results.innerHTML=Object.entries(updateProjects).map(([key,title])=>{
    const info=result[key]
    return '<section class="updateItem"><div class="updateHeading"><strong>'+esc(title)+'</strong><span>'+esc(status[info.status])+'</span></div>'+
     '<div class="updateVersions"><span>'+esc(uiText('本机版本'))+' <b>'+esc(info.installed||uiText('本地文件'))+'</b></span>'+
     (info.latest?'<span>GitHub <b>'+esc(info.latest)+'</b></span>':'')+'</div>'+
     (key==='engine'?'<p>'+esc(engineUpdateNote)+'</p>':'')+
     '<a href="'+esc(info.url)+'" target="_blank" rel="noopener noreferrer">'+(key==='engine'?'查看引擎发布说明':'查看 GitHub 提交')+'</a></section>'
   }).join('')
  }catch(error){
   results.textContent=uiText('无法检查更新')
   throw error
  }finally{button.disabled=false}
 })
 $('#opFree').onclick=()=>releaseMemory().catch(opError)
 opBind('opClear',()=>{
  clearFeedback()
  for(const el of pane.querySelectorAll('section:not([hidden]) [data-pro]')){
   el.value=el.dataset.default??''
   el.dataset.reset='true'
  }
  if(page==='界面'){size('');resetPanels(true);$('#binView').value='list';$('#binOrder').value='new';$('#agentFollow').checked=$('#logFollow').checked=true}
  if(page==='预览'){volume(100);mute.checked=$('#previewLoop').checked=false}
  if(page==='快捷键')for(const el of hotInputs)el.value=shortcuts[el.dataset.hot][1]
  if(page==='输出'){
   setOutput(defaultPath)
   if(general){$('#generalFolders').value='{category}/{day}';$('#generalName').value='{model}_{date}_{seq}'}
  }
  $('#opAlert').hidden=true
 })
 opBind('opCancel',closeDlg)
 opBind('opApply',async()=>{
  clearFeedback()
  $('#opAlert').hidden=true
  if(live.pid!==pid)throw Error('项目已切换')
  const options={...base}
  for(const [k] of engineFields){
   if(general&&k==='name')continue
   delete options[k]
   const el=$('#op-'+k)
   if(!el.checkValidity()){select(el.closest('section').dataset.settings);el.reportValidity();return}
   // Keep inherited settings implicit, including after a page reset.
   if(el.value===el.dataset.default&&(!Object.hasOwn(base,k)||el.dataset.reset))continue
   if(el.value.trim())options[k]=el.value.trim()
  }
  if(!output.value.trim()){select('输出');throw Error('请输入完整路径或选择文件夹')}
  const changed=engineFields.some(([k])=>options[k]!==base[k])
  const naming=general?{folders:$('#generalFolders').value.trim(),template:$('#generalName').value.trim()}:{}
  if(output.value.trim()!==outputBase||general&&(naming.folders!==live.generalFolders||naming.template!==live.generalName)){
   const state=await api('/api/output-folder',{pid,path:output.value.trim(),base:outputBase,...naming})
   cfg.outputs=state.outputs;outputBase=general?state.generalOutput:state.outputs;setOutput(outputBase);await apply(state)
  }
  if(changed){
   const saved=await studioAction('engine',{options,base})
   base=structuredClone(saved.engine)
   cfg=await api('/api/state')
   syncSuperModels()
   for(const [key,,type,hint] of engineFields)if(type==='weight'){
    const el=$('#op-'+key)
    el.value=base[key]||''
    el.title=el.placeholder=cfg.upscalePaths?.[key]||hint
   }
   paint()
  }
  for(const el of pane.querySelectorAll('[data-reset]'))delete el.dataset.reset
  if(font)localStorage.twSize=font;else delete localStorage.twSize
  if(layout.getAttribute('aria-pressed')==='true'){resetLayout();resetPanels(false)}
  setBinView($('#binView').value==='list',$('#binOrder').value==='new')
  setPlayback({volume:Number(vol.value)/100,muted:mute.checked,loop:$('#previewLoop').checked})
  setFollowing($('#agentFollow').checked)
  if($('#logFollow').checked&&localStorage.twLogTail==='0'&&tab==='log')$('#feed').scrollTop=$('#feed').scrollHeight
  localStorage.twLogTail=Number($('#logFollow').checked)
  for(const el of hotInputs)localStorage['twKey:'+el.dataset.hot]=el.value
  feedback.textContent=uiText('已应用')
  feedbackTimer=setTimeout(clearFeedback,1700)
 })
}
