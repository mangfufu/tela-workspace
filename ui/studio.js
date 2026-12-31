'use strict'
// Tela stores H3 durations as whole frames. Hundredths of a second round-trip every frame at 24 fps.
const h3Fps=24
const toSeconds=frames=>Number((frames/h3Fps).toFixed(2))
const toFrames=seconds=>Math.round(seconds*h3Fps)
const latentOutput=p=>['text','ref','frames','extend','dub'].includes(p?.mode)&&!p.pro?.tool&&p.pro?.latentOutput==='safetensors'
const resultExt=j=>latentOutput(j?.params)?'.safetensors':j?.params?.mode==='decode'?'.'+j.params.decodeFormat:({still:'.png',image:'.png',ideogram:'.png',relay:'.png',seed:'.png',refmod:'.safetensors',quantize:'.safetensors',request:'.safetensors',wav:'.wav'}[j?.params?.pro?.tool]||'.mp4')
const resultFile=j=>j.id+resultExt(j)
const resultType=j=>({'.png':'image','.wav':'audio','.mp4':'video'}[resultExt(j)])
const studioNames={mp4:'MP4',safetensors:'Safetensors',head:'开头',tail:'结尾',liteca:'LiteCa',h264_nvenc:'NVENC',libx264:'x264',render:'卸载模型',serve:'保留模型',off:'关闭',on:'开启',auto:'自动',host:'内存',sidecar:'独立 JSON',embed:'嵌入文件',none:'无',linear:'线性',vae:'TAEH3',still:'单帧输出',image:'H3 Image',ideogram:'Ideogram 4.6',relay:'RelayVSR 图片超分',seed:'SeedVR2 7B 图片超分',remake:'Viggle Remake',refmod:'创建 RefMod',quantize:'模型量化',request:'原生潜空间任务',wav:'配音导出 WAV'}
const studioAction=(actName,data={})=>act('studio',{act:actName,rev:live.project.rev,...data})
function studioSelect(items,val,attrs='',empty=''){
 const opts=(empty?['<option value="">'+esc(empty)+'</option>']:[]).concat(items.map(([k,t])=>'<option '+(k===val?'selected ':'')+'value="'+esc(k)+'">'+esc(t)+'</option>'))
 if(val&&!items.some(([k])=>k===val))opts.push('<option selected value="'+esc(val)+'">缺失 '+esc(val)+'</option>')
 return '<select '+attrs+'>'+opts.join('')+'</select>'
}
const availableFiles=kind=>Object.values(cfg.files).filter(f=>f.installed&&(f.kind===kind||kind==='video'&&f.kind==='audio')).map(f=>[f.id,f.title+' '+f.code])
const mediaChoices=kind=>[...mediaIndex.values()].filter(m=>({visual:['image','video'],sound:['video','audio'],video:['video'],image:['image']}[kind]||[]).includes(m.type)).map(m=>[m.file,m.name])
function studioRow([key,title,type,hint],obj,prefix='op-'){
 if(key==='resident')title='生成后'
 if(key==='window-blend')title='融合方式'
 if(key==='longFrames')hint=''
 if(key==='idle-unload-seconds')hint=englishUI?'0 keeps the model loaded':'0 不卸载'
 if(type==='weight'&&cfg.upscalePaths?.[key])hint=cfg.upscalePaths[key]
 const val=obj[key]??'',attr='id="'+prefix+key+'" data-pro="'+key+'" title="'+esc(hint)+'"'
 let html
 if(type.includes('|')){
  const keys=type.split('|').filter(v=>key!=='tool'||!['still','image','ideogram'].includes(v))
  // A default that is already a choice needs no separate placeholder.
  const preset=key==='resident'?'serve':keys.find(v=>v===hint||studioNames[v]===hint)
  const items=keys.filter(Boolean).map(v=>{
   const rx={remake:/viggle/i,image:/h3[-_ ]?image/i,ideogram:/ideogram/i}[v]
   const missing=key==='tool'&&rx&&!Object.keys(cfg.studio.weights.extra).length
   return [v,(key.endsWith('-quant')?v.toUpperCase():studioNames[v]||v)+(missing?' (缺少底模)':'')]
  })
  const attrs='id="'+prefix+key+'" data-pro="'+key+'"'+(preset?' data-default="'+esc(preset)+'"':'')
  const value=key.endsWith('-quant')&&!keys.includes(val)?'':val
  html=studioSelect(items,value||preset||'',attrs,preset?'':hint)
 } else if(type.startsWith('@')){
  const kind=type.slice(1),files=kind==='video'?availableFiles(kind):Object.keys(cfg.studio.weights[kind]||{}).map(v=>[v,v])
  html=studioSelect(files,val,attr,files.length?hint:'未找到匹配模型')
 }else if(['visual','image','video','sound'].includes(type))html=studioSelect(key==='anchor2'?latentUI.choices():mediaChoices(type),val,attr,hint)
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
let previewJob='',previewIndex=0,previewStream=null,previewRetry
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
 return !!job&&(!taskFocus||taskFocus.id===job.id)&&(job.pid||'local')===live.pid&&jobPage(job)===monitorPage()
}
function usesSamplingMonitor(job){
 if(!monitorOwns(job)||!srPage.hidden)return false
 return !isImagePage()||!!(job.previewEnabled||job.preview)
}
function drawSampling(r){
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
 const job=enabled?r.id:''
 if(previewJob!==job){
  previewStream?.abort();previewStream=null
  clearTimeout(previewRetry)
  previewJob=job;previewIndex=0
  pic.hidden=true;pic.removeAttribute('src')
  if(job)readPreviews(job)
 }
 status.hidden=!local||!pic.hidden
}
async function readPreviews(job){
 if(previewJob!==job||previewStream)return
 const ctrl=previewStream=new AbortController()
 const pic=$('#sampleFrame')
 try{
  const res=await fetch('/api/preview-stream?job='+encodeURIComponent(job)+'&after='+previewIndex,
   {headers:{'X-Local-UI':key},cache:'no-store',signal:ctrl.signal})
  if(res.status===204||res.status===403)return
  if(!res.ok)throw Error('Preview unavailable')
  const reader=res.body.getReader()
  let chunk=new Uint8Array()
  async function read(size){
   const bytes=new Uint8Array(size)
   let offset=0
   while(offset<size){
    if(!chunk.length){
     const part=await reader.read()
     if(part.done)throw Error('Stream closed')
     chunk=part.value
    }
    const count=Math.min(chunk.length,size-offset)
    bytes.set(chunk.subarray(0,count),offset)
    offset+=count;chunk=chunk.subarray(count)
   }
   return bytes
  }
  while(previewStream===ctrl){
   const header=new DataView((await read(8)).buffer)
   const seq=header.getUint32(0),size=header.getUint32(4)
   if(!size||size>16*1024*1024)throw Error('Invalid preview')
   const data=await read(size)
   if(seq<=previewIndex)continue
   const src=await new Promise((resolve,reject)=>{
    const file=new FileReader()
    file.onload=()=>resolve(file.result)
    file.onerror=reject
    file.readAsDataURL(new Blob([data],{type:'image/jpeg'}))
   })
   if(previewStream!==ctrl)return
   pic.src=src
   await pic.decode()
   if(previewStream!==ctrl)return
   previewIndex=seq
   if(pic.hidden)moving()?.pause()
   pic.hidden=false;$('#samplingStatus').hidden=true
  }
 }catch{
  if(previewStream===ctrl)previewRetry=setTimeout(()=>readPreviews(job),600)
 }finally{
  ctrl.abort()
  if(previewStream===ctrl)previewStream=null
 }
}
window.addEventListener('pagehide',()=>{
 clearTimeout(previewRetry);previewStream?.abort();previewStream=null;previewJob=''
})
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
// Ranges follow their LoRA when an additional row is promoted to the main slot.
function gateForLoad(row,mode){
 const gate={...row.gate}
 if(mode!=='branch')delete gate.sigma
 if(mode==='ref')delete gate.blocks
 return gate
}
function assignGate(obj,key,gate){
 if(gate?.sigma||gate?.blocks)obj[key]=gate
 else delete obj[key]
}
function videoLoraRows(){
 return [...(d.lora?[{id:d.lora,load:d.loraMode,strength:d.strength,gate:d.pro?.loraGate}]:[]),...(d.pro?.extraLoras||[])]
}
function setLoraRange(picture,index,gate,split=false,editing=false){
 const rows=structuredClone(picture?pictureLoraRows():videoLoraRows())
 const row=rows[index]
 if(!row)return
 if(gate.sigma)row.load='branch'
 assignGate(row,'gate',gate)
 if(split)rows.splice(index+1,0,{...row,gate:{...gate,sigma:'0..0.75'}})
 if(picture){
  savePictureRows(rows,!editing)
  if(editing){
   $('#pictureStack').signature=pictureStackKey()
   $('#pictureLoad'+(index||'')).value=row.load
  }
 }else{
  const pro={...d.pro},first=d.lora?rows.shift():null
  if(first)assignGate(pro,'loraGate',first.gate)
  if(rows.length)pro.extraLoras=rows
  else delete pro.extraLoras
  set({pro,loraMode:first?.load||d.loraMode},!editing)
  if(editing){
   loraSig=videoStackKey()
   const offset=index-Number(!!d.lora)
   const mode=offset<0?$('#loraLoad select'):$('#loraStack .stackRow[data-idx="'+offset+'"] [data-val=load]')
   mode.value=row.load
  }
 }
}
function appendLoraRange(box,picture,index,rows,expanded){
 const row=rows[index]
 if(!row||row.load==='ref'||!cfg.studio.loraGates)return
 let gate=row.gate||{}
 const panel=document.createElement('details')
 panel.className='loraRange'
 panel.dataset.row=index
 panel.open=expanded.has(index)
 let [lo,hi]=(gate.sigma||'').split('..')
 const limit=(value,placeholder,label)=>'<input type="number" step="any" min="0" max="1" placeholder="'+placeholder+'" aria-label="'+label+'" value="'+esc(value)+'">'
 panel.innerHTML='<summary>'+uiText('生效范围')+'<span></span></summary>'+
  '<div class="rangeControls"><label>Sigma<span>'+limit(lo,0,uiText('Sigma 下限'))+' – '+limit(hi,1,uiText('Sigma 上限'))+'</span></label>'+
  '<label>'+uiText('层号')+'<span><input type="text" maxlength="1024" placeholder="0,5..12" aria-label="'+uiText('层号')+'" value="'+esc(gate.blocks)+'"></span></label>'+
  '<div class="rangeActions"><button type="button" data-split>＋ '+uiText('分两阶段')+'</button><button type="button" data-clear>'+uiText('重置')+'</button></div></div>'
 const [low,high,blocks]=panel.querySelectorAll('input')
 const split=panel.querySelector('[data-split]')
 function refresh(){
  const summary=[gate.sigma&&'σ '+gate.sigma.replace('..','–'),gate.blocks&&uiText('层号')+' '+gate.blocks.replaceAll('..','–')].filter(Boolean).join(' · ')
  panel.querySelector('summary span').textContent=summary||uiText('全部')
  split.hidden=!!gate.sigma||rows.some((r,i)=>i!==index&&r.id===row.id)
  panel.querySelector('[data-clear]').hidden=!summary
 }
 refresh()
 split.title='σ 0.76–1 / 0–0.75'
 panel.querySelector('[data-clear]').onclick=()=>setLoraRange(picture,index,{})
 split.onclick=()=>setLoraRange(picture,index,{...gate,sigma:'0.76..1'},true)
 panel.onchange=e=>{
  const a=low.value===''?0:low.valueAsNumber,b=high.value===''?1:high.valueAsNumber
  const layers=blocks.value.replace(/\s/g,'').replaceAll('，',',').replace(/(\d)-(?=\d)/g,'$1..')
  const bad=layers&&layers.split(',').some(v=>{
   const [start,end=start]=v.split('..').map(Number)
   return !/^[0-9]{1,3}(?:\.\.[0-9]{1,3})?$/.test(v)||start>end||end>255
  })
  if(!low.validity.valid||!high.validity.valid||a>b||bad){
   say(bad?uiText('层号格式无效，请使用 0,5..12'):uiText('Sigma 需满足 0 ≤ 下限 ≤ 上限 ≤ 1'))
   low.value=lo||'';high.value=hi||'';blocks.value=gate.blocks||''
   return
  }
  const next={}
  if(low.value||high.value)next.sigma=String(a)+'..'+String(b)
  if(layers)next.blocks=layers
  // The native change fires during Tab or a mouse click into the next field.
  // Update in place so both inputs and their selection survive the save.
  gate=next
  lo=low.value;hi=high.value;blocks.value=layers
  refresh()
  setLoraRange(picture,index,next,false,true)
 }
 box.append(panel)
}
function expandedRanges(box){
 return new Set([...box.querySelectorAll('details.loraRange[open]')].map(el=>Number(el.dataset.row)))
}
let loraSig=''
const otherLoras=()=>Object.values(cfg.files).filter(f=>f.kind==='lora'&&f.installed&&f.id!==d.lora)
const videoStackKey=(choices=otherLoras())=>JSON.stringify([live.pid,d.lora,d.loraMode,d.pro?.loraGate,cfg.studio.loraGates,h3Family(),canFold(),d.pro?.extraLoras||[],choices.map(f=>[f.id,f.title,f.code])])
function drawLoras(){
 const box=$('#loraStack'),rows=d.pro?.extraLoras||[]
 const choices=otherLoras(),key=videoStackKey(choices)
 if(key===loraSig)return
 loraSig=key
 const expanded=expandedRanges($('#loraGroup'))
 $('#loraGroup > .loraRange')?.remove()
 const adapters=videoLoraRows()
 if(d.lora){
  const slot=document.createDocumentFragment()
  appendLoraRange(slot,false,0,adapters,expanded)
  box.before(slot)
 }
 const available=i=>choices.filter(f=>!rows.some((v,j)=>j!==i&&v.id===f.id)).map(f=>[f.id,f.title+' '+f.code])
 box.innerHTML=rows.map((r,i)=>{
  const items=available(i)
  if(!items.some(([id])=>id===r.id))items.unshift([r.id,cfg.files[r.id]?.installed?cfg.files[r.id].title:'⚠ '+(cfg.files[r.id]?.title||r.id)])
  return '<div class="stackRow" data-idx="'+i+'">'+
   '<label>LoRA '+(i+2)+studioSelect(items,r.id,'data-val="id" aria-label="选择 LoRA"','无')+'</label>'+
   '<label>强度<input type="range" min="-2" max="2" step="0.05" data-val="strength" aria-label="强度" value="'+esc(r.strength)+'">'+
   '<input type="number" step="any" data-val="strength" aria-label="强度" value="'+esc(r.strength)+'"></label>'+
   '<label>加载方式'+studioSelect([['branch','Branch'],['fold','Fold'],['ref','Ref']],r.load,'data-val="load" aria-label="加载方式"')+'</label></div>'
 }).join('')
 box.querySelectorAll('.stackRow').forEach((el,i)=>appendLoraRange(el,false,i+Number(!!d.lora),adapters,expanded))
 for(const fold of box.querySelectorAll('[data-val=load] option[value=fold]'))fold.disabled=!canFold()&&!fold.selected
 for(const slider of box.querySelectorAll('input[type=range]'))range(slider)
 const items=available(-1)
 $('#nextLoraRow').hidden=!d.lora||!items.length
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
   }else{
    if(el.dataset.val==='id')delete rows[i].gate
    if(el.dataset.val==='load')assignGate(rows[i],'gate',gateForLoad(rows[i],el.value))
    rows[i][el.dataset.val]=el.value
   }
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
 return (x.shots||[]).map((r,i)=>'<div class="opShot" data-idx="'+i+'"><div class="opPath"><span>'+pad(i+1)+'</span><input type="number" data-val="frames" value="'+toSeconds(r.frames)+'" min="'+toSeconds(5)+'" max="'+toSeconds(2147483629)+'" step="any" aria-label="时长" required>秒<input type="number" data-val="seed" value="'+esc(r.seed??-1)+'" aria-label="种子">种子<button data-del="'+i+'" title="删除镜头">'+icon('x')+'</button></div><textarea rows="3" data-val="prompt" placeholder="这一镜的提示词">'+esc(r.prompt)+'</textarea></div>').join('')+'<button id="opAdd">'+icon('plus')+'添加镜头</button>'
}
function referenceRows(x){
 return d.refs.map((r,i)=>{
  const o=x.refs?.find(v=>v.file===r.file&&v.slotId===r.slotId)||{}
  return '<div class="opRef" data-row="'+i+'" data-file="'+esc(r.file)+'"><span class="cut">'+esc(item(r.file)?.name||r.file)+'</span><input data-ref="size" placeholder="尺寸 / match" value="'+esc(o.size)+'"><input data-ref="window" placeholder="窗口 0-2" value="'+esc(o.window)+'"><label><input type="checkbox" data-ref="prompt" '+(o.prompt?'checked':'')+'>仅提示</label></div>'
 }).join('')||'<p>先在全能参考中添加素材。</p>'
}
// Use the same field definitions and draft for the inspector and the expanded editor.
const inspectorPages={
 windowPanel:{sections:['长视频'],links:[]},
 shotPanel:{sections:['采样与引导','音轨与续写'],links:['故事板'],keys:['shots','extendSources']},
 referencePanel:{sections:['参考与关键帧'],links:['逐项参考'],keys:['refs']},
 toolsPanel:{sections:['创作工具','重绘与修复','结构与放大'],links:[],keys:[]}
}
const activeTools=()=>$('.toolPanel:not([hidden])')
// Only active window options belong in the render draft. Keep the other values per project in this tab.
const windowSettings=new Map()
function defaultWindowSize(){
 // Start near half the video on a 4n+1 boundary, up to the suggested 141 frames.
 const frames=Number(d.pro?.longFrames||d.frames)
 return String(Math.min(141,Math.max(5,4*Math.ceil(frames/8)+1)))
}
function setWindowMode(on){
 const saved=windowSettings.get(live.pid)||{}
 const pro=on?{...saved.fields,...d.pro}:{...d.pro}
 const keys=cfg.studio.groups['长视频'].map(([key])=>key)
 if(on){
  pro['window-frames']||=defaultWindowSize()
  if(pro.spectral?pro.spectral!=='off':d.spectral){
   windowSettings.set(live.pid,{spectral:pro.spectral})
   pro.spectral='off'
  }
 }else{
  const fields=Object.fromEntries(keys.filter(k=>k in pro).map(k=>[k,pro[k]]))
  if(!Object.keys(fields).length)return
  windowSettings.set(live.pid,{fields})
  for(const k of keys)delete pro[k]
  if(pro.spectral==='off'&&'spectral' in saved){
   if(saved.spectral)pro.spectral=saved.spectral
   else delete pro.spectral
  }
 }
 set({pro},true)
}
function syncVideoMode(){
 const mode=window.segmentsUI?.active()?'segments':d.pro?.['window-frames']?'window':'single'
 $('#videoMode input[value="'+mode+'"]').checked=true
 $('#windowPanel').hidden=mode!=='window'||isImagePage()
 $('#duration').hidden=mode!=='single'||d.mode==='dub'
}
function showInspector(id){
 if($('#'+id).disabled)return
 for(const tab of $$('.inspectorBar [role=tab]')){
  const active=tab.id===id
  tab.tabIndex=active?0:-1
  tab.classList.toggle('on',active)
  tab.setAttribute('aria-selected',String(active))
  document.getElementById(tab.getAttribute('aria-controls')).hidden=!active
 }
 $('#reset').hidden=id!=='genTab'
 $('#videoMode').hidden=id!=='genTab'
 $('#shotReset').hidden=id==='genTab'
 refreshShotPanel()
}
function shotState(){
 return JSON.stringify([live.pid,d.mode,d.frames,d.pro,d.refs,[...mediaIndex.values()].map(m=>[m.file,m.name])])
}
function refreshShotPanel(){
 syncVideoMode()
 const panel=activeTools()||$('#windowPanel:not([hidden])')
 if(!panel||!live||!cfg?.studio)return
 const {sections,links}=inspectorPages[panel.id]
 const signature=shotState()
 if(signature===panel.signature&&cfg.studio===panel.spec)return
 if(panel.contains(document.activeElement)&&document.activeElement.matches('input,textarea,select'))return
 const scroll=panel.scrollTop,x=d.pro||{}
 const tao=cfg.studio.taoModels?.includes(x.latent)??/taomate|^upsampler[.]safetensors$/i.test(x.latent||'')
 const visible=([k])=>{
  if(k==='latentOutput')return !x.tool
  if(k==='extendEnd'||k==='anchorEnd')return d.mode==='extend'
  if(k==='prefix-noise-aug')return d.mode==='extend'||!!x.extendSources?.length
  if(['first','last','pins','ref-mask','refmod'].includes(k))return d.mode==='ref'
  const same=x.sameSizeRefine==='on'
  if(k==='taoSteps'||k==='taoDenoise')return tao||same
  if(same&&['latent','split','splitSigma','target','latentScale'].includes(k))return false
  if(k==='latentSampler')return !!x.latent||same
  if(k==='split'||k==='splitSigma')return !tao
  if(k.startsWith('quant'))return x.tool==='quantize'
  if(k==='rawRequest')return x.tool==='request'
  if(['concept','description','dtype','refRetention'].includes(k))return x.tool==='refmod'
  if(k==='checkpoint')return ['image','ideogram','remake'].includes(x.tool)
  if(k==='picture')return ['relay','seed'].includes(x.tool)
  if(k==='imageScale')return x.tool==='seed'
  return true
 }
 panel.innerHTML=[...sections,...links].map(name=>{
  const rows=(cfg.studio.groups[name]||[]).filter(visible)
  if(name==='长视频'&&['pin','warmup'].includes(x['window-blend'])){
   const noise=cfg.studio.groups['音轨与续写']?.find(([k])=>k==='prefix-noise-aug')
   if(noise)rows.push(noise)
  }
  const values=name==='长视频'?{longFrames:d.frames,...x}:x
  let html=rows.map(([key,title,type,hint])=>studioRow([key,title,type,key==='target'&&tao?'自动两倍':hint],values,'shot-')).join('')
  if(name==='音轨与续写'&&d.mode==='extend'){
   const t=(zh,en)=>englishUI?en:zh
   html+=(x.extendSources||[]).map((r,i)=>'<div class="opShot" data-extension="'+i+'">'+
    studioSelect(latentUI.choices(),r.file,'data-extend="file"',t('选择续写来源','Choose source'))+
    (cfg.studio.latentChain?studioSelect([['auto',t('自动','Auto')],['head',t('开头','Head')],['tail',t('结尾','Tail')]],r.end||'auto','data-extend="end" aria-label="'+t('截取位置','Take from')+'"'):'')+
    '<label>'+t('起点','Start')+'<input type="number" step="1" data-extend="at" value="'+esc(r.at??0)+'"></label>'+
    '<label>'+t('帧数','Frames')+'<input type="number" min="1" step="1" data-extend="frames" placeholder="'+t('自动','Auto')+'" value="'+esc(r.frames??'')+'"></label>'+
    '<label><input type="checkbox" data-extend="soft" '+(r.soft?'checked':'')+'>'+t('软约束','Soft')+'</label>'+
    '<label><input type="checkbox" data-extend="silent" '+(r.silent?'checked':'')+'>'+t('静音','Mute')+'</label>'+
    '<button data-remove-extension="'+i+'">'+t('移除','Remove')+'</button></div>').join('')+
    '<button id="addExtension">'+t('添加续写视频','Add continuation')+'</button>'
  }
  if(name==='长视频'&&x['window-frames']&&cfg.studio.windowDisablesCaches&&['step-cache','ref-cache'].some(k=>live.engine[k]&&live.engine[k]!=='off')){
   html+='<small role="status">'+(englishUI?'Windowing disables step and reference caching':'分窗将停用采样缓存和参考缓存')+'</small>'
  }
  if(name==='长视频')return '<div class="shotFields">'+html+'</div>'
  if(name==='故事板')html=storyboard(x)
  if(name==='逐项参考')html=referenceRows(x)
  if(name==='创作工具'&&x.renderOptions)html+='<div class="opPath"><small>'+esc(Object.entries(x.renderOptions).map(([k,v])=>k+'='+v).join(', '))+'</small><button id="clearImported">'+(englishUI?'Use workspace settings':'沿用工作台设置')+'</button></div>'
  if(name==='创作工具'&&cfg.studio.latentChain)html='<div class="opPath"><button id="openLatents">'+(englishUI?'Decode and stitch latents':'潜空间解码与拼接')+'</button></div>'+html
  if(name==='创作工具')html+='<div class="opPath"><button id="readMeta">读取来源参数</button><button id="readJson">导入参数 JSON</button><input type="file" id="metaFile" accept=".json" hidden></div>'
  return '<section data-section="'+esc(name)+'"><div class="toolTitle">'+esc(pageTitles[name]||name)+'</div><div class="shotFields">'+html+'</div></section>'
 }).join('')
 if(panel.id==='shotPanel'){
  const spectral=panel.querySelector('#shot-spectral')
  if(spectral)spectral.disabled=!!x['window-frames']
 }
 panel.scrollTop=scroll;panel.signature=signature;panel.spec=cfg.studio
}
function initInspector(){
 initLoras()
 const modes=$('#videoMode')
 modes.setAttribute('aria-label',englishUI?'Video generation mode':'视频生成方式')
 if(englishUI)modes.querySelectorAll('span').forEach((el,i)=>el.textContent=['Single video','Windowed','Segments'][i])
 modes.onclick=safe(async e=>{
  if(!e.target.matches('input'))return
  const mode=e.target.value
  $('#genPanel').scrollTop=0
  if(mode==='segments'){
   syncVideoMode()
   await window.segmentsUI.enter()
   return
  }
  window.segmentsUI.leave()
  const windowed=mode==='window'
  if(windowed!==!!d.pro?.['window-frames'])setWindowMode(windowed)
 })
 for(const b of $$('.inspectorBar [role=tab]')){
  b.onclick=()=>showInspector(b.id)
  b.onkeydown=e=>{
   if(!['ArrowLeft','ArrowRight','Home','End'].includes(e.key))return
   e.preventDefault()
   const tabs=[...$$('.inspectorBar [role=tab]:not([hidden]):not(:disabled)')]
   const id=tabs[e.key==='Home'?0:e.key==='End'?tabs.length-1:(tabs.indexOf(b)+(e.key==='ArrowLeft'?-1:1)+tabs.length)%tabs.length].id
   showInspector(id);$('#'+id).focus()
  }
 }
 bind('shotReset',()=>{
  const {sections,links,keys}=inspectorPages[activeTools().id]
  const pro={...d.pro}
  for(const key of [...keys,...[...sections,...links].flatMap(name=>(cfg.studio.groups[name]||[]).map(row=>row[0]))])delete pro[key]
  if(activeTools().id==='shotPanel'&&d.pro?.['window-frames']&&d.pro.spectral==='off')pro.spectral='off'
  if(JSON.stringify(pro)!==JSON.stringify(d.pro||{})&&askUI('重置本页设置？'))set({pro},true)
 })
 for(const panel of $$('.toolPanel,#windowPanel'))initToolPanel(panel)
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
  if(button.id==='clearImported'){const pro={...d.pro};delete pro.renderOptions;save(pro,true);return}
  if(button.id==='openLatents')return latentUI.open()
  if(button.id==='readJson')return $('#metaFile').click()
  if(button.id==='readMeta')return importSource()
  const pro=structuredClone(d.pro||{})
  if(button.id==='addExtension'){
   ;(pro.extendSources??=[]).push({file:'',at:0})
   return save(pro,true)
  }
  if(button.hasAttribute('data-remove-extension')){
   pro.extendSources.splice(+button.dataset.removeExtension,1)
   if(!pro.extendSources.length)delete pro.extendSources
   return save(pro,true)
  }
  if(button.id==='opAdd'){
   const shots=pro.shots??=[]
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
  if(field.dataset.extend){
   if(!field.reportValidity())return
   const pro=structuredClone(d.pro),r=pro.extendSources[+field.closest('[data-extension]').dataset.extension]
   r[field.dataset.extend]=field.type==='checkbox'?field.checked:field.type==='number'?(field.value?field.valueAsNumber:field.dataset.extend==='at'?0:null):field.value
   return save(pro)
  }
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
   const pro=structuredClone(d.pro||{}),{file,slotId}=d.refs[+field.closest('[data-row]').dataset.row]
   const refs=(pro.refs||[]).filter(r=>d.refs.some(v=>v.file===r.file&&v.slotId===r.slotId))
   const row=refs.find(r=>r.file===file&&r.slotId===slotId)||{file,...(slotId?{slotId}:{})}
   if(!refs.includes(row))refs.push(row)
   row[field.dataset.ref]=field.type==='checkbox'?field.checked:field.value.trim()
   pro.refs=refs.filter(r=>r.prompt||r.window||r.size)
   if(!pro.refs.length)delete pro.refs
   return save(pro)
  }
  if(!k)return
  const x={...d.pro}
  let value=field.value.trim()
  if(k==='window-frames'&&!value)value=field.value=defaultWindowSize()
  if(k==='target'&&value){
   const size=snapSize(value)
   if(!size){field.value=x[k]||'';say('分辨率格式无效');return}
   value=field.value=size
  }
  if(!field.checkValidity()){
   field.reportValidity()
   field.value=k==='longFrames'?toSeconds(x[k]||d.frames):x[k]??''
   return
  }
  if(!value||value===field.dataset.default)delete x[k]
  else x[k]=k==='longFrames'?String(toFrames(value)):value
  if(k==='longFrames')field.value=toSeconds(x[k]||d.frames)
  if(k==='tool'){
   for(const id of ['concept','description','dtype','refRetention','quantBase','quantFormat','quantAct','quantHess','quantHadamard','quantAV','quantKeep','quantMerge','rawRequest'])delete x[id]
   delete x.checkpoint
   if(!['relay','seed'].includes(x.tool))delete x.picture
   if(x.tool!=='seed')delete x.imageScale
   field.blur()
  }
  if(k==='latent'||k==='sameSizeRefine')field.blur()
  save(x,k==='tool'||k==='latent'||k==='sameSizeRefine'||k==='window-blend')
 }
 panel.addEventListener('focusout',()=>setTimeout(refreshShotPanel,0))
}

async function importSource(file){
 await flush()
 const pid=live.pid,rev=live.project.rev,x={from:d.pro?.from}
 if(!file&&!x.from)throw Error('请先选择来源文件')
 if(file?.size>4*1024*1024)throw Error('参数文件过大')
 const meta=file?JSON.parse(await file.text()):await api('/api/studio',{pid,rev,act:'inspect',file:x.from})
 if(!meta?.tela_version||typeof meta.prompt!=='string')throw Error('未找到 Tela 参数')
 if(pid!==live.pid||rev!==live.project.rev)throw Error('草稿已变化')
 if(!file&&meta.workspace){
  const patch=meta.workspace
  if(!askUI(englishUI?'Restore this job’s models, media and settings?':'还原这次生成的模型、素材和参数？'))return
  return apply(await api('/api/edit',{pid,rev,changes:patch}),true)
 }
 const patch={prompt:meta.prompt,refs:[],source:'',first:'',last:'',mode:'text',lora:'',spectral:false,schedule:false}
 const unresolved=new Set(),skipped=new Set(),adapters=[],extensions=[]
 const engine=(k,v)=>{(x.renderOptions??={})[k]=String(v)}
 for(const k of ['crf','pix_fmt','video_codec','video_preset'])if(meta[k]!=null)engine(k.replace('_','-'),meta[k])
 const norm=v=>String(v).replaceAll('\\','/').toLowerCase()
 function match(value,rows){
  const name=norm(value),leaf=name.split('/').pop()
  const hits=rows.filter(r=>r.names.some(v=>v&&norm(v).split('/').pop()===leaf))
  const exact=hits.filter(r=>r.names.some(v=>v&&norm(v).includes('/')&&(name===norm(v)||name.endsWith('/'+norm(v)))))
  if(exact.length===1)return exact[0]
  if(hits.length===1)return hits[0]
  unresolved.add(leaf)
 }
 function media(v){
  if(latentUI.isFile(v))return match(v,latentUI.choices().filter(([id])=>latentUI.isFile(id)).map(([file,name])=>({file,type:'latent',names:[file,name]})))
  return match(v,[...mediaIndex.values()].map(m=>({...m,names:[m.file,m.name,m.diskPath]})))
 }
 const files=Object.values(cfg.files).filter(f=>f.installed).map(f=>({...f,names:[f.relative,f.name]}))
 const model=(v,kind)=>match(v,files.filter(f=>kind==='dit'?['extra','dit'].includes(f.kind):f.kind===kind))
 const weight=(v,kind)=>match(v,Object.keys(cfg.studio.weights[kind]||{}).map(id=>({id,names:[id]})))?.id
 const size=snapSize(meta.size||(meta.width&&meta.height?meta.width+'x'+meta.height:''))
 if(typeof meta.prompt_neg==='string')x.negative=meta.prompt_neg
 const lines=[...(Array.isArray(meta.options)?meta.options:[])]
 for(const key of ['steps','sampler','shift','spectral','knots'])if(meta[key]!=null)lines.push(key+'='+meta[key])
 if(meta.model&&!lines.some(v=>String(v).startsWith('checkpoint='))&&/\.safetensors$/i.test(meta.model))lines.push('checkpoint='+meta.model)
 for(const v of Array.isArray(meta.refs)?meta.refs:[])lines.push('ref='+v)
 if(meta.frames===1)x.tool='still'
 if(Array.isArray(meta.shots))x.shots=meta.shots
 if(typeof meta.size==='string'&&/^\d+(?:\.\d+)?mp$/i.test(meta.size))x.area=meta.size.slice(0,-2)
 // Resolve the checkpoint before handling text encoders and LoRAs, regardless of option order.
 const checkpoint=lines.find(line=>typeof line==='string'&&line.startsWith('checkpoint='))?.slice(11)
 if(checkpoint){
  const f=model(checkpoint,'dit')
  if(f){
   const family=f.family||checkpointFamily(f.name)
   if(['image','ideogram','remake'].includes(family)){
    x.tool=family
    x.checkpoint=weight(checkpoint,'extra')||''
   }else patch.dit=f.id
  }
 }
 if(meta.seconds&&!meta.frames)meta.frames=toFrames(meta.seconds)
 if(size){
  patch.size=size
  if(size!==meta.size)say(uiText('分辨率已调整为')+' '+size.replace('x',' × '))
 }
 for(const [k,lo,hi] of [['frames',2,2147483629],['cfg',0,3.4028234e38],['seed',-1,4294967295]])if(typeof meta[k]==='number'&&meta[k]>=lo&&meta[k]<=hi&&(k==='cfg'||Number.isInteger(meta[k])))patch[k]=meta[k]
 for(const line of lines){
  if(typeof line!=='string')continue
  const i=line.indexOf('=')
  if(i<=0)continue
  const k=line.slice(0,i),v=line.slice(i+1)
  if(['knots','guidance','slg','prefix-noise-aug','pins','denoise','ref-vlm-drop','window-frames','window-overlap','window-rope','keyframe-until','diff-diffusion','facefix','snapback'].includes(k)){x[k]=v;continue}
  if(['crf','pix-fmt','video-codec','video-preset'].includes(k)){engine(k,v);continue}
  if(k==='megapixels'){x.area=v;continue}
  if(k==='window-blend'){
   const [blend,first,second]=v.split(':')
   x[k]=blend
   if(blend==='warmup'&&first)x.warmSteps=first
   if(blend==='pin'&&first||second)x.carry=second||first
   continue
  }
  if(k==='ref-tokens'){
   const [token,drop,sigma]=v.split(':')
   x[k]=token
   if(drop)x.refDrop=drop
   if(sigma)x.refSigma=sigma
   continue
  }
  if(k==='video-vae-decode'){
   const f=model(v,'video')
   if(f)engine('decoder',f.id)
   continue
  }
  if(k==='quant'){
   const [part,value]=v.split('=')
   if(part==='dit'&&x.tool==='ideogram')x.pictureQuant=value
   else if(value&&['dit','text','vae-video-enc','vae-video-dec','attn','attn-dense','attn-sparse'].includes(part))engine(['dit','text'].includes(part)?part+'-quant':part,value)
   else skipped.add(line)
   continue
  }
  if(['controlnet','dial','refmod','latent-upscaler','plato-key','dwd-adapter','image-vae','preset','from'].includes(k)){
   if(k==='image-vae'&&v==='off'){x[k]=v;continue}
   const kind={controlnet:'control',dial:'dial',refmod:'refmod','latent-upscaler':'latent','plato-key':'plato','dwd-adapter':'adapter','image-vae':'pictureVae',preset:'preset',from:'latentFiles'}[k]
   if(k==='latent-upscaler'&&v.startsWith('none:')){
    x.sameSizeRefine='on'
    for(const t of v.split(':').slice(1)){
     const [arg,val]=t.split('='),field={denoise:'taoDenoise',steps:'taoSteps',sampler:'latentSampler'}[arg]
     if(field)x[field]=val
    }
    continue
   }
   const parts=v.match(/^(.+?\.(?:safetensors|txt))(?::(.*))?$/i)
   if(!parts){skipped.add(k);continue}
   const id=weight(parts[1],kind),mods=parts[2]?.split(':')||[]
   if(!id)continue
   if(k==='controlnet'){
    x.controlnet=id
    for(const [j,key] of ['power','start','end'].entries())if(mods[j])x[key]=mods[j]
   }else if(k==='dial'||k==='refmod'){
    if(x[k]){
     const more=k==='dial'?'dials':'modules'
     x[more]=[x[more],[id,...mods].join(':')].filter(Boolean).join('\n')
    }else{
     x[k]=id
     if(mods[0])x[k==='dial'?'dialPower':'retention']=mods[0]
     if(mods[1])x[k==='dial'?'dialHold':'copies']=k==='dial'?'on':mods[1]
    }
   }else if(k==='latent-upscaler'){
    x.latent=id
    for(const token of mods){
     const [key,value]=token.split('=')
     if(['steps','denoise','size','split'].includes(key))x[{steps:'taoSteps',denoise:'taoDenoise',size:'target',split:'splitSigma'}[key]]=value
     else if(key==='sampler')x.latentSampler=value
     else if(token.startsWith('x'))x.latentScale=token.slice(1)
     else if(token.includes('+'))x.split=token
     else skipped.add(k)
    }
   }else x[k==='from'?'nativeFrom':k]=id
   continue
  }
  if(k==='canvas'&&/\.safetensors$/i.test(v)){x.latentCanvas=weight(v,'latentFiles');continue}
  if(!['audio','control','checkpoint','lora','spectral','prompt-neg','spark','shift','text-encoder','vae','video-vae','audio-vae','ref','first-frame','last-frame','canvas','mask','dub','extend','ref-mask','sampler','steps'].includes(k))skipped.add(k)
  if(k==='prompt-neg')x.negative=v
  if(k==='spark')patch.spark=v==='on'
  if(k==='audio'){
   const [,name,start,end]=v.match(/^(.+?)(?::([\d.]+)s-([\d.]+)s)?$/)
   patch.forceAudio=name==='forced';patch.sound=name==='generate'
   if(!['generate','none','forced'].includes(name))x.audioFile=media(name)?.file
   if(start&&end){x.audioStart=start;x.audioEnd=end}
  }
  if(k==='shift'&&!['6/3','12/3','3/3'].includes(v))x.shift=v
  if(x.tool==='ideogram'&&['text-encoder','vae'].includes(k)){
   const group=k==='vae'?'pictureVae':'pictureText'
   x[group]=weight(v,group)||''
   continue
  }
  if(k==='vae')skipped.add(k)
  if(['text-encoder','video-vae','audio-vae'].includes(k)){
   const kind={'text-encoder':'text','video-vae':'video','audio-vae':'audio'}[k]
   const f=model(v,kind)
   if(f)patch[kind]=f.id
  }
  if(['control','ref','first-frame','last-frame','canvas','mask','dub','extend','ref-mask'].includes(k)){
   const a=v.match(/^(.+?\.(?:png|jpe?g|webp|mp4|webm|mov|mkv|avi|m4v|flac|wav|mp3|m4a|safetensors))(?::(.*))?$/i)
   if(!a){unresolved.add(k);continue}
   const m=media(a[1]),mods=(a[2]||'').split(':').filter(Boolean)
   if(!m)continue
   if(k==='ref'){
    const entry={file:m.file,type:m.type}
    if(patch.refs.some(r=>r.file===m.file))entry.slotId=crypto.randomUUID()
    patch.refs.push(entry)
    const row={file:m.file,slotId:entry.slotId}
    for(const token of mods){
     if(token==='prompt')row.prompt=true
     else if(token.startsWith('w'))row.window=token.slice(1)
     else row.size=token
    }
    if(mods.length)(x.refs??=[]).push(row)
   }else if(k==='extend'){
    extensions.push({file:m.file,end:mods.find(t=>t==='head'||t==='tail')||'auto',frames:+mods.find(t=>/^\d+$/.test(t))||null,at:+(mods.find(t=>t.startsWith('at='))?.slice(3)||0),soft:mods.includes('soft'),silent:mods.includes('no-audio')})
   }else if(k==='dub'){patch.mode='dub';patch.source=m.file}
   else if(k.endsWith('-frame'))patch[k.split('-')[0]]=m.file
   else{
    x[k]=m.file
    for(const token of mods){
     if(token==='invert')x.invert='on'
     if(/^(grow|feather)=\d+$/.test(token)){const [key,n]=token.split('=');x[key]=n}
    }
   }
  }
  if(k==='sampler'&&cfg.samplers.includes(v))patch.sampler=v
  if(k==='steps'&&Number.isInteger(+v)&&+v>0&&+v<=2147483647)patch.steps=+v
  if(k==='shift'&&['6/3','12/3','3/3'].includes(v))patch.shift=v
  if(k==='spectral'&&cfg.studio.spectralSupported&&typeof v==='string'){
   const spec=v.trim(),low=spec.toLowerCase()
   if(low==='off'){patch.spectral=false;delete x.spectral}
   else if(low==='on'){patch.spectral=true;delete x.spectral}
   else if(low.startsWith('on:')||low.startsWith('fixed:')||low==='speed'||low.startsWith('speed:')){patch.spectral=true;x.spectral=spec}
  }

  if(k==='lora'){
   if(v==='none'||v==='off'){adapters.length=0;continue}
   const [spec,...mods]=v.split(/:(?=(?:sigma|blocks)=)/i)
   const a=spec.match(/^(.+\.safetensors)(?::([-+0-9.eE]+))?(?::(branch|fold|ref))?$/i)
   if(!a){unresolved.add(k);continue}
   const gate=Object.fromEntries(mods.map(m=>m.split('=')))
   adapters.push({path:a[1],strength:a[2]||'1',load:a[3]||'branch',...(mods.length?{gate}:{})})
  }
 }
 if(patch.mode!=='dub'&&(patch.refs.length||x.control||x.refmod||x.canvas||x.latentCanvas||x.shots)){
  patch.mode='ref'
  for(const key of ['first','last'])if(patch[key]){x[key]=patch[key];patch[key]=''}
 }else if(patch.first||patch.last)patch.mode='frames'
 if(extensions.length){
  const [first,...rest]=extensions
  Object.assign(patch,{mode:'extend',source:first.file,anchor:first.frames||d.anchor,keepAudio:!first.silent})
  if(first.end&&first.end!=='auto')x.extendEnd=first.end
  x.at=String(first.at);x.soft=first.soft?'on':'off'
  if(rest.length)x.extendSources=rest
 }
 for(const a of adapters){
  if(['image','ideogram'].includes(x.tool)){
   const id=weight(a.path,'pictureLora')
   if(!id)continue
   if(!x.pictureLora){
    Object.assign(x,{pictureLora:id,pictureStrength:a.strength,pictureLoad:a.load})
    assignGate(x,'pictureGate',a.gate)
   }else (x.pictureLoras??=[]).push({id,strength:a.strength,load:a.load,...(a.gate?{gate:a.gate}:{})})
  }else{
   const f=model(a.path,'lora')
   if(!f)continue
   if(!patch.lora){
    Object.assign(patch,{lora:f.id,strength:+a.strength,loraMode:a.load})
    assignGate(x,'loraGate',a.gate)
   }else (x.extraLoras??=[]).push({id:f.id,strength:+a.strength,load:a.load,...(a.gate?{gate:a.gate}:{})})
  }
 }
 if(unresolved.size)throw Error((englishUI?'Missing or ambiguous files: ':'文件缺失或重名，请核对后再导入\n')+[...unresolved].join(', '))
 const warning=skipped.size?(englishUI?'Unmapped options: ':'未映射的选项：')+[...skipped].join(', ')+'\n':''
 if(!askUI(warning+(englishUI?'Replace the prompt, references and compatible settings?':'载入提示词、参考素材和可识别的生成参数？')))return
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
   if(!file.size||localStorage[id]===stamp||watchDir!==state||live.pid!==pid)continue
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
// Recipes include the active generation inputs, never the monitor, other prompt tabs or project settings.
const recipeInputs=['prompt','source','first','last','refs']
function paramsOf(draft,restore=false){
 const values=structuredClone(Object.fromEntries([...presetKeys,...recipeInputs].filter(k=>Object.hasOwn(draft,k)).map(k=>[k,draft[k]])))
 const pro=structuredClone(draft.pro||{})
 delete pro.from
 if(restore){
  if(!Object.hasOwn(draft,'refs')){
   // Older parameter-only recipes did not save media or the prompt.
   if(isImagePage())delete values.mode
   return {...values,pro:{...d.pro,...pro}}
  }
  const mediaTypes=['image','video','visual','sound']
  const fields=Object.values(cfg.studio.groups).flat().filter(([, ,type])=>mediaTypes.includes(type))
  const required=[values.source,values.first,values.last,...values.refs.map(r=>r.file),
   ...fields.map(([k])=>pro[k]),...(pro.extendSources||[]).map(r=>r.file)]
  if(required.some(f=>f&&!item(f)))throw Error(englishUI?'Recipe media missing in this project. Draft unchanged.':'当前项目缺少方案素材，已保留当前草稿')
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
  if(taskFocus&&['play','back','next'].includes(id))return false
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
   pane.innerHTML=row('生成次数','<input id="opCount" type="number" value="'+Math.max(2,+$('#batchCount').value||2)+'" min="1">')+
   row('种子',studioSelect(seedModes,seedMode(),'id="opSeeds"'))+
   row('比较参数',studioSelect([['','无'],['steps','步数'],['cfg','CFG'],...axes,['sampler','采样器']],'','id="opAxis"'))+
   row('各次取值','<input id="opValues" placeholder="每次一个，用逗号分隔">')+
   '<div class="opFooter">'+button('opQueue','批量加入队列')+'</div>'
   $('#opAxis').onchange=()=>{$('#opValues').closest('.opRow').hidden=!$('#opAxis').value}
   $('#opAxis').onchange()
   opBind('opQueue',async()=>{
    const n=+$('#opCount').value,k=$('#opAxis').value,seed=$('#opSeeds').value,vals=$('#opValues').value.split(/[,，]/).map(v=>v.trim())
    if(!Number.isSafeInteger(n)||n<1||k&&(vals.length!==n||vals.some(v=>!v)))throw Error('请检查次数和对应取值')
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
    opBind('applyRecipe'+i,async()=>{if(live.pid!==pid)throw Error('项目已切换');const patch=paramsOf(r.values,true)
     if('prompt' in patch&&recipeInputs.some(k=>JSON.stringify(patch[k])!==JSON.stringify(d[k]))&&!askUI(englishUI?'Restore this recipe’s prompt, references and settings?':'载入方案中的提示词、参考素材和生成参数？'))return
     await flush()
     if(live.pid!==pid)throw Error('项目已切换')
     const next=await api('/api/edit',{pid,rev:live.project.rev,changes:patch})
     await apply(next,true);closeDlg()})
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
    (live.pid==='general'?'':'<div class="opPath">'+button('opDup','复制项目')+button('opArchive',live.project.archived?'取消归档':'归档')+button('opExport','打包草稿和素材')+'</div><hr>')+
    row('项目包','<select id="opPacks"></select>')+'<div class="opPath">'+button('opImport','导入为新项目')+button('opOpen','打开项目包目录')+'</div>'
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
// Skip each project's releases independently. Manual checks always show both projects.
const updateProjects={workspace:'Tela Workspace',engine:'Tela 引擎'}
const engineUpdateNote='新版引擎的功能可能尚未适配'
async function checkStartupUpdates(){
 let result
 try{result=await api('/api/updates')}catch{return}
 const pending=Object.entries(result).filter(([key,info])=>
  Object.hasOwn(updateProjects,key)&&/^v?\d+\.\d+\.\d+(?:\.\d+)?$/.test(info.release)&&info.status==='update'
  &&localStorage.getItem('twSkipUpdate:'+key)!==info.release)
 const notice=$('#startupUpdate')
 function next(){
  const entry=pending.shift()
  notice.hidden=!entry
  if(!entry){notice.replaceChildren();return}
  const [key,info]=entry
  const title=uiText(updateProjects[key])+' '+info.latest
  notice.innerHTML='<strong id="startupUpdateTitle">'+esc(title)+'</strong>'+
   (key==='engine'?'<p class="startupUpdateNote">'+esc(uiText(engineUpdateNote))+'</p>':'')+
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
 const pages={'性能':[],'精度':[],'预览':[],'路径':[],'超分模型':[],'输出':[],'服务':[],'界面':[],'快捷键':[],'关于':[]}
 for(const [i,group] of spec.globalGroups.entries()){
  for(const field of spec.groups[group]){
   const key=field[0]
   if(inParams(key))continue
   const category=field[2]==='weight'?'超分模型':i===0?'性能':i===1?(key.startsWith('preview')?'预览':'精度'):i===2?(field[2]==='folder'?'路径':'输出'):'服务'
   if(!general||key!=='name')pages[category].push(studioRow(field,base))
   if(key==='strict-fastpath')pages[category].push('<p id="strictWarning" class="opNote" role="status" hidden>部分性能警告会中止生成</p>')
  }
 }
 const row=(name,inner)=>'<div class="opRow"><span>'+name+'</span><div class="prefControls">'+inner+'</div></div>'
 pages['界面'].push(
  row('界面字号','<input type="range" aria-label="界面字号" id="fontSize" min="12" max="18"><output id="fontValue" for="fontSize"></output><button id="resetSize">默认</button>'),
  row('面板布局','<button id="restoreLayout" aria-pressed="false">还原布局</button>'),
  row('素材视图',studioSelect([['grid','网格视图'],['list','列表视图']],listMode?'list':'grid','id="binView" aria-label="素材视图"')),
  row('素材排序',studioSelect([['new','最新在前'],['old','最早在前']],sortNew?'new':'old','id="binOrder" aria-label="素材排序"')),
  row('生成完成','<label><input type="checkbox" id="completionTone">提示音</label><button id="tryTone">'+icon('audio')+'试听</button>'),
  row('自动跟随','<label><input type="checkbox" id="agentFollow">Agent 操作</label><label><input type="checkbox" id="logFollow">最新日志</label>'))
 pages['预览'].unshift(
  row('预览音量','<input type="range" id="previewVolume" aria-label="预览音量" min="0" max="100"><output id="volumeValue" for="previewVolume"></output><button id="resetVolume">默认</button>'),
  row('播放','<label><input type="checkbox" id="previewMute">静音</label><label><input type="checkbox" id="previewLoop">循环播放</label>'),'<hr>')
 if(general)pages['输出'].unshift(
  row('子目录','<input id="generalFolders" type="text" maxlength="150" value="'+esc(live.generalFolders)+'">'),
  row('文件命名','<input id="generalName" type="text" maxlength="100" value="'+esc(live.generalName)+'">'),
  '<p class="opNote" id="nameTokens">{category} / {day} / {model} / {date} / {seq} / {seed}</p>')
 const rootLabel=general?'输出目录':'项目根目录'
 pages['输出'].unshift(row(rootLabel,'<input type="text" id="videoDirectory" aria-label="'+rootLabel+'"  autocomplete="off" spellcheck="false">'+
  '<button id="chooseDirectory" title="选择文件夹" aria-label="选择文件夹">'+icon('folder')+'</button>'),
  row('','<button id="fold" title="打开当前项目成片目录">打开当前成片目录</button><button id="defaultDirectory">恢复默认</button>'),'<hr>')
 pages['服务'].push(row('模型状态','<span id="modelState" class="fill"></span><button id="opLoad" disabled><span>装载模型</span></button><button id="opFree" disabled>卸载模型</button>'),row('运行环境','<button id="opDoctor">环境诊断</button>'),'<pre id="diag"></pre>')
 for(const [k,[caption,def]] of Object.entries(shortcuts))pages['快捷键'].push(row(caption,'<input readonly aria-label="'+esc(caption)+'" data-hot="'+k+'" placeholder="按下快捷键" value="'+esc(localStorage['twKey:'+k]??def)+'">'))
 pages['关于'].push('<div class="updateCheck"><button id="checkUpdates">检查更新</button></div>'+
  '<div id="updateResults" role="status"></div>')
 pages['关于'].push(...[
  ['Tela Workspace','mangfufu/tela-workspace'],
  ['Tela','sfumato-ai/tela']
 ].map(([title,repo])=>'<div class="repoRow"><div><strong>'+title+'</strong><div class="updateVersions">'+repo+'</div></div>'+
  '<a href="https://github.com/'+repo+'" target="_blank" rel="noopener noreferrer" aria-label="'+uiText('访问 GitHub')+' — '+title+'">'+uiText('访问 GitHub')+'</a></div>'))
 pages['关于'].push('<p class="updateVersions">'+uiText('觉得好用就点个star吧~')+'</p>')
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
  const strict=$('#op-strict-fastpath')
  if(strict)$('#strictWarning').hidden=strict.value!=='on'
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
  $('#opClear').hidden=$('#opApply').hidden=page==='关于'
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
 $('#completionTone').checked=completionTone.enabled()
 $('#tryTone').onclick=()=>completionTone.preview().catch(()=>opError('无法播放提示音'))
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
  const status={current:'已是最新',update:'有新版',ahead:'本机版本较新',unavailable:'暂时无法确认'}
  button.disabled=true;results.textContent='正在查询 GitHub…'
  try{
   const result=await api('/api/updates?refresh=1')
   results.innerHTML=Object.entries(updateProjects).map(([key,title])=>{
    const info=result[key]
    const reason={timeout:'GitHub 查询超时',network:'无法连接 GitHub',http:'GitHub HTTP '+info.code}[info.reason]
    return '<section class="updateItem"><div class="updateHeading"><strong>'+esc(title)+'</strong><span>'+esc(uiText(reason||status[info.status]||status.unavailable))+'</span></div>'+
     '<div class="updateVersions"><span>'+esc(uiText('本机版本'))+' <b>'+esc(info.installed||uiText('本地文件'))+'</b></span>'+
     (info.latest?'<span>GitHub <b>'+esc(info.latest)+'</b></span>':'')+'</div>'+
     (key==='engine'&&info.status==='update'?'<p>'+esc(uiText(engineUpdateNote))+'</p>':'')+
     '<a href="'+esc(info.url)+'" target="_blank" rel="noopener noreferrer">'+(key==='engine'?'查看引擎发布说明':'查看工作台发布说明')+'</a></section>'
   }).join('')
  }catch(error){
   results.textContent=uiText('无法检查更新')
   throw error
  }finally{button.disabled=false}
 })
 $('#opLoad').onclick=()=>loadModel().catch(opError)
 $('#opFree').onclick=()=>releaseMemory().catch(opError)
 opBind('opClear',()=>{
  clearFeedback()
  for(const el of pane.querySelectorAll('section:not([hidden]) [data-pro]')){
   el.value=el.dataset.default??''
   el.dataset.reset='true'
  }
  updateSettingControls()
  if(page==='界面'){size('');resetPanels(true);$('#binView').value='list';$('#binOrder').value='new';$('#agentFollow').checked=$('#logFollow').checked=$('#completionTone').checked=true}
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
  completionTone.setEnabled($('#completionTone').checked)
  for(const el of hotInputs)localStorage['twKey:'+el.dataset.hot]=el.value
  feedback.textContent=uiText('已应用')
  feedbackTimer=setTimeout(clearFeedback,1700)
 })
}

// Read only the submitted inputs. A draft also keeps references from inactive modes.
function drawTaskPreview(job){
 const panel=$('#taskPreview'),p=job.params||{},x=p.pro||{},refs=[],texts=[]
 let latents
 const ref=(file,label)=>{
  if(!file)return
  let asset=item(file)
  // Generated latents and segment sidecars are not playable media.
  if(!asset&&latentUI.isFile(file)){
   latents??=new Map(latentUI.choices())
   if(latents.has(file))asset={file,type:'latent',name:latents.get(file)}
  }
  const name=asset?.name||file
  const title=label+'  '+name
  const caption=asset&&name!==file?title:label
  refs.push('<button type="button" data-file="'+esc(file)+'" title="'+esc(title)+'" aria-label="'+esc(title)+'"'+(asset?'':' disabled')+'>'+
   '<span>'+(asset?thumb(asset):uiText('缺失'))+'</span><span class="cut">'+esc(caption)+'</span></button>')
 }
 const text=(label,value)=>{
  if(value?.trim())texts.push('<div><strong>'+esc(label)+'</strong><p>'+esc(value)+'</p></div>')
 }
 const source=uiText('原片'),negative=uiText('负面提示词')
 if(isUpscale(p))ref(p.source,source)
 else if(['seed','relay'].includes(x.tool))ref(x.picture,source)
 else if(p.mode==='decode'){
  for(const [i,r] of (p.decodeInputs||[]).entries())ref(r.file,'Latent '+(i+1))
 }else if(!['quantize','request'].includes(x.tool)){
  if(p.mode==='ref'||x.tool==='refmod'){
   const counts={image:0,video:0,audio:0}
   const kinds=englishUI?{image:'Picture',video:'Video',audio:'Audio'}:{image:'图',video:'视频',audio:'音频'}
   const group=live.project.segments
   for(const r of p.refs||[]){
    // A segment's temporary clip is not in the media library. Show its original.
    const kind=r.type||item(r.file)?.type
    const original=group&&job.segment?.group===group.id&&kind==='video'&&!item(r.file)&&group.source
    ref(original||r.file,kinds[kind]?kinds[kind]+' '+(++counts[kind]):uiText('参考'))
   }
  }
  ref(x.mask,uiText('黑白遮罩'))
  if(x.tool==='refmod')text(uiText('参考描述'),x.description)
  else{
   if(p.mode==='ref'||p.mode==='frames'){
    const frames=p.mode==='ref'?x:p
    ref(frames.first,uiText('首帧'))
    ref(frames.last,uiText('尾帧'))
    if(p.mode==='ref')ref(x['ref-mask'],uiText('参考遮罩'))
   }
   if(p.mode==='dub'||p.mode==='extend')ref(p.source,source)
   if(p.mode==='extend')ref(x.anchor2,uiText('第二段来源'))
   if(p.mode==='extend'||p.mode==='ref'){
    for(const [i,r] of (x.extendSources||[]).entries())ref(r.file,(englishUI?'Extension ':'续写 ')+(i+1))
   }
   ref(x.canvas,uiText('原始画面'))
   ref(x.control,uiText('引导画面'))
   ref(x.audioFile,uiText('指定音轨'))
   if(x.shots?.length){
    for(const [i,shot] of x.shots.entries()){
     text((englishUI?'Shot ':'镜头 ')+(i+1),shot.prompt)
     text(negative,shot.prompt_neg)
    }
   }else text(uiText('提示词'),p.prompt)
   if(x.tool!=='ideogram'&&p.cfg>1)text(negative,x.negative)
  }
 }
 panel.innerHTML=(refs.length?'<div class="taskRefs" data-raw>'+refs.join('')+'</div>':'')+
  (texts.length?'<div class="taskPrompts" data-raw tabindex="0">'+texts.join('')+'</div>':'')
 panel.onclick=e=>{
  const button=e.target.closest('button[data-file]')
  if(button&&!button.disabled)openMediaViewer(button.dataset.file)
 }
}
