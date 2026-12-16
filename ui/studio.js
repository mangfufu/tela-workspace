'use strict'
// Tela stores H3 durations as whole frames. Hundredths of a second round-trip every frame at 24 fps.
const h3Fps=24
const toSeconds=frames=>Number((frames/h3Fps).toFixed(2))
const toFrames=seconds=>Math.round(seconds*h3Fps)
const resultExt=j=>({still:'.png',image:'.png',ideogram:'.png',relay:'.png',seed:'.png',refmod:'.safetensors',wav:'.wav'}[j?.params?.pro?.tool]||'.mp4')
const resultFile=j=>j.id+resultExt(j)
const resultType=j=>({'.png':'image','.wav':'audio','.mp4':'video'}[resultExt(j)])
const studioNames={render:'单次渲染',serve:'常驻服务',off:'关闭',on:'开启',auto:'自动',host:'内存',sidecar:'独立 JSON',embed:'嵌入文件',none:'无',linear:'线性',vae:'TAEH3',still:'单帧输出',image:'H3 Image',ideogram:'Ideogram 4.6',relay:'RelayVSR 图片超分',seed:'SeedVR2 7B 图片超分',remake:'Viggle Remake',refmod:'创建 RefMod',wav:'配音导出 WAV'}
const studioAction=(actName,data={})=>act('studio',{act:actName,rev:live.project.rev,...data})
function studioSelect(items,val,attrs='',empty=''){
 const opts=(empty?['<option value="">'+esc(empty)+'</option>']:[]).concat(items.map(([k,t])=>'<option '+(k===val?'selected ':'')+'value="'+esc(k)+'">'+esc(t)+'</option>'))
 if(val&&!items.some(([k])=>k===val))opts.push('<option selected value="'+esc(val)+'">缺失 '+esc(val)+'</option>')
 return '<select '+attrs+'>'+opts.join('')+'</select>'
}
const availableFiles=kind=>Object.values(cfg.files).filter(f=>f.kind===kind&&f.installed).map(f=>[f.id,f.title+' '+f.code])
const mediaChoices=kind=>[...mediaIndex.values()].filter(m=>({visual:['image','video'],sound:['video','audio'],video:['video'],image:['image']}[kind]||[]).includes(m.type)).map(m=>[m.file,m.name])
function studioRow([key,title,type,hint],obj){
 const val=obj[key]??'',attr='id="op-'+key+'" data-pro="'+key+'" title="'+esc(hint)+'"'
 let html
 if(type.includes('|')){
  const keys=type.split('|')
  // A default that is already a choice needs no separate placeholder.
  const preset=keys.find(v=>v===hint||studioNames[v]===hint)
  const items=keys.map(v=>{
   const rx={remake:/viggle/i,image:/h3.image/i,ideogram:/ideogram/i}[v]
   const missing=key==='tool'&&rx&&!Object.keys(cfg.studio.weights.extra).some(n=>rx.test(n))
   return [v,(studioNames[v]||v)+(missing?' (缺少底模)':'')]
  })
  const attrs='id="op-'+key+'" data-pro="'+key+'"'+(preset?' data-default="'+esc(preset)+'"':'')
  html=studioSelect(items,val||preset||'',attrs,preset?'':hint)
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
  if(type==='folder')html='<div class="opPath">'+html+'<button data-pick="'+key+'" title="选择目录">'+icon('folder')+'</button></div>'
 }
 return '<div class="opRow"><label for="op-'+key+'">'+esc(title)+'</label>'+html+'</div>'
}
let lastPreview='',mutedSample='',previewJob=''
const samplingOn=engine=>!!engine?.preview&&engine.preview!=='off'
function hideSampling(r){
 mutedSample=r.id
 drawSampling(r)
}
async function toggleSampling(){
 const r=live.running,button=$('#livePreview')
 if(r?.pid===live.pid&&(r.preview||samplingOn(jobs.find(j=>j.id===r.id)?.params?.engine))){
  mutedSample=mutedSample===r.id?'':r.id
  return drawSampling(r)
 }
 const base=live.engine||{}
 const options={...base,preview:samplingOn(base)?'off':'linear'}
 button.disabled=true
 try{
  await studioAction('engine',{base,options})
  if(r||live.queue.length)say('下次生成时生效')
 }finally{button.disabled=false}
}
async function drawSampling(r){
 const pic=$('#sampleFrame'),button=$('#livePreview')
 const local=r&&r.pid===live.pid
 const current=local&&(r.preview||samplingOn(jobs.find(j=>j.id===r.id)?.params?.engine))
 const enabled=current?mutedSample!==r.id:samplingOn(live.engine)
 button.setAttribute('aria-pressed',String(enabled))
 if(!local||!enabled||!r.preview||previewJob!==r.id){
  pic.hidden=true
  if(lastPreview)pic.removeAttribute('src')
  lastPreview=''
  previewJob=local?r.id:''
 }
 if(!local||!enabled||!r.preview)return
 const tag=r.id+'-'+r.preview
 if(lastPreview===tag)return
 lastPreview=tag
 try{
  const res=await fetch('/api/preview',{headers:{'X-Local-UI':key},cache:'no-store'})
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
  pic.src=src
  await pic.decode()
  if(lastPreview!==tag)return
  if(pic.hidden)moving()?.pause()
  pic.hidden=false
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
function extras(x){
 return (x.extraLoras||[]).map((r,i)=>'<div class="opExtra" data-idx="'+i+'">'+
 studioSelect(availableFiles('lora'),r.id,'data-val="id" aria-label="附加 LoRA"','选择 LoRA')+
 '<input type="number" min="-2" max="2" step="0.05" data-val="strength" aria-label="强度" value="'+esc(r.strength)+'">'+
 studioSelect(['branch','fold','ref'].map(k=>[k,k]),r.load,'data-val="load" aria-label="加载策略"')+
 '<button data-del="'+i+'" title="移除">'+icon('x')+'</button></div>').join('')+'<button id="opAdd">'+icon('plus')+'添加 LoRA</button>'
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
async function studioOptions(initial){
 await flush()
 const spec=cfg.studio,groups=Object.keys(spec.groups).filter(g=>!spec.globalGroups.includes(g))
 groups.unshift('创作工具','附加 LoRA','逐项参考','故事板')
 const names=[...new Set(groups)],x=structuredClone(d.pro||{}),pid=live.pid,rev=live.project.rev
 let page=initial||names[0]
 panel('镜头工具',names,page,'<button id="opClear">重置本页</button><div class="fill"></div><button id="opCancel">取消</button><button class="primary" id="opApply">应用</button>')
 opBind('opCancel',closeDlg)
 function render(name){
  page=name;activate(name)
  const wrap=$('#opBody'),list=name==='故事板'?'shots':name==='附加 LoRA'?'extraLoras':name==='逐项参考'?'refs':''
  const needsModel=['image','ideogram','remake'].includes(x.tool)
  const visible=([k])=>{
   if(k==='checkpoint')return needsModel
   if(k==='picture')return ['relay','seed'].includes(x.tool)
   if(k==='imageScale')return x.tool==='seed'
   return true
  }
  let html=(spec.groups[name]||[]).filter(visible).map(row=>studioRow(row,x)).join('')
  if(name==='附加 LoRA')html=extras(x)
  if(name==='逐项参考')html=referenceRows(x)
  if(name==='故事板')html=storyboard(x)
  if(name==='创作工具')html+='<div class="opPath"><button id="readMeta">读取来源参数</button><button id="readJson">导入参数 JSON</button><input type="file" id="metaFile" accept=".json" hidden></div><p class="opNote">常规视频保持默认。专用底模从 diffusion_models 扫描，RefMod 使用当前参考素材。</p>'
  if(name==='创作工具'){
   html=html.replace('<div class="opRow"><label for="op-from">','<hr><div class="opRow"><label for="op-from">')
   const hints={refmod:'使用全能参考中的素材制作 RefMod，完成后可在「关键帧」里复用。',remake:'需要 Viggle 专用底模、一段参考视频和人物参考。请关闭主面板的视频 LoRA。',image:'选择 H3 Image 底模，并关闭主面板的视频 LoRA。',ideogram:'使用 Ideogram 4.6 底模，图片编辑沿用全能参考中的图片。',wav:'先在主面板选择视频配音，再指定视频。',relay:'RelayVSR 固定放大 2 倍。',seed:'使用 SeedVR2 7B Sharp INT8。',still:'使用当前底模，输出单帧 PNG。'}
   html=html.replace('常规视频保持默认。专用底模从 diffusion_models 扫描，RefMod 使用当前参考素材。',hints[x.tool]||'导入参数会保留当前素材。')
  }
  wrap.innerHTML=html
  async function restoreMeta(meta){
   if(!meta?.tela_version||typeof meta.prompt!=='string')throw Error('未找到 Tela 参数')
   if(pid!==live.pid||rev!==live.project.rev)throw Error('草稿已变化')
   const patch={prompt:meta.prompt.slice(0,32000)}
   if(typeof meta.size==='string'&&/^\d+x\d+$/.test(meta.size)&&meta.size.split('x').every(v=>+v>0&&+v%32===0))patch.size=meta.size
   for(const [k,lo,hi] of [['frames',2,651],['cfg',0,20],['seed',-1,4294967295]])if(typeof meta[k]==='number'&&meta[k]>=lo&&meta[k]<=hi&&(k==='cfg'||Number.isInteger(meta[k])))patch[k]=meta[k]
   for(const line of Array.isArray(meta.options)?meta.options:[]){
    if(typeof line!=='string')continue
    const [k,v]=line.split('=')
    if(k==='sampler'&&cfg.samplers.includes(v))patch.sampler=v
    if(k==='steps'&&Number.isInteger(+v)&&+v>0&&+v<=100)patch.steps=+v
    if(k==='shift'&&['6/3','12/3','3/3'].includes(v))patch.shift=v
    if(k==='checkpoint'||k==='lora'){
     const f=Object.values(cfg.files).find(f=>f.installed&&f.kind===(k==='checkpoint'?'dit':'lora')&&v?.includes(f.name))
     if(f){patch[f.kind]=f.id;if(f.kind==='dit')patch.mode=f.mode==='ref'?'ref':'text'}
    }
   }
   if(!askUI('载入提示词和兼容的生成参数？保留当前素材，原始引用需自行核对。'))return
   delete x.from;patch.pro=x
   const state=await api('/api/edit',{pid,rev,changes:patch})
   await apply(state,true);closeDlg()
  }
  opBind('readMeta',async()=>{if(!x.from)throw Error('请先选择来源文件');await restoreMeta(await api('/api/studio',{pid,rev,act:'inspect',file:x.from}))})
  opBind('readJson',()=>$('#metaFile').click())
  if($('#metaFile'))$('#metaFile').onchange=async e=>{
   try{const f=e.target.files[0];if(!f)return;if(f.size>2000000)throw Error('参数文件过大');await restoreMeta(JSON.parse(await f.text()))}catch(e){opError(e)}
  }
  opBind('opClear',()=>{if(list)delete x[list];else for(const [k] of spec.groups[name])delete x[k];render(name)})
  opBind('opAdd',()=>{(x[list]??=[]).push(list==='shots'?{prompt:'',frames:d.frames,seed:-1}:{id:'',strength:1,load:'branch'});render(name);wrap.scrollTop=wrap.scrollHeight})
  wrap.onclick=async e=>{
   const b=e.target.closest('button')
   if(!b)return
   if(b.dataset.del!==undefined){x[list].splice(+b.dataset.del,1);render(name)}
  }
  wrap.oninput=e=>{
   const el=e.target,k=el.dataset.pro,f=el.dataset.val,r=el.dataset.ref
   if(k){if(el.value==='')delete x[k];else x[k]=k==='longFrames'?String(toFrames(el.value)):el.value}
   if(k==='tool'){delete x.checkpoint;if(!['relay','seed'].includes(x.tool))delete x.picture;if(x.tool!=='seed')delete x.imageScale;render(name);return}
   if(f)x[list][+el.closest('[data-idx]').dataset.idx][f]=f==='frames'?toFrames(el.value):el.type==='number'?Number(el.value):el.value
   if(r){
    const file=el.closest('[data-file]').dataset.file
    x.refs??=[]
    let row=x.refs.find(v=>v.file===file)
    if(!row)x.refs.push(row={file})
    row[r]=el.type==='checkbox'?el.checked:el.value
   }
  }
 }
 $('.studioNav').onclick=e=>{if(e.target.dataset.page)render(e.target.dataset.page)}
 render(page)
 opBind('opApply',async()=>{
  if(live.pid!==pid||live.project.rev!==rev)throw Error('项目有更新，请重新打开面板')
   if(['remake','ideogram','image'].includes(x.tool)&&!x.checkpoint)throw Error('请安装并选择对应的专用底模')
   if(['relay','seed'].includes(x.tool)&&!x.picture)throw Error('请选择图片超分源')
   if(x.from)throw Error('请先读取来源参数或清空来源')
   if(x.extraLoras?.some(r=>!r.id))throw Error('请选择附加 LoRA')
   if(x.shots?.some(r=>!r.prompt.trim()||r.frames<5||r.frames>100000))throw Error('请填写故事板的提示词和有效时长')
   if(x.refs)x.refs=x.refs.filter(r=>d.refs.some(f=>f.file===r.file))
   for(const k of ['extraLoras','refs','shots'])if(!x[k]?.length)delete x[k]
   const a=await api('/api/edit',{pid,rev,changes:{pro:x}})
   await apply(a,true)
  closeDlg()
 })
}


let watchDir=null
async function startFolder(){
 if(!window.showDirectoryPicker)throw Error('需要使用本机 Edge 或 Chrome')
 const root=await showDirectoryPicker({mode:'read'}),pid=live.pid
 if(!askUI('同步「'+root.name+'」中的媒体到当前项目？新增或修改的文件将作为新素材导入，关闭网页停止同步。'))return
 const state=watchDir={pid,root},types=$('#files').accept.split(',')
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
const presetKeys='mode dit lora text video audio size frames steps strength cfg shift sampler seed vram sound schedule spark loraMode forceAudio anchor keepAudio'.split(' ')
const getPresets=()=>JSON.parse(localStorage.twRecipes||'[]')
const paramsOf=draft=>Object.fromEntries(presetKeys.filter(k=>Object.hasOwn(draft,k)).map(k=>[k,draft[k]]))
const shortcuts={undoEdit:['撤销草稿','Ctrl+KeyZ'],redoEdit:['重做草稿','Ctrl+KeyY'],play:['播放 / 暂停','Space'],back:['上一帧','ArrowLeft'],next:['下一帧','ArrowRight'],run:['生成','Ctrl+Enter'],focus:['专注视图',''],settings:['工作台设置',''],studioTools:['镜头工具','']}
const hotkey=e=>(e.ctrlKey?'Ctrl+':'')+(e.altKey?'Alt+':'')+(e.shiftKey?'Shift+':'')+e.code
function runShortcut(e){
 if(dlg.open||e.isComposing||e.metaKey||e.target.closest('textarea,input,select,[contenteditable]')&&!(e.ctrlKey&&e.code==='Enter'))return false
 const code=hotkey(e)
 for(const [id,[,def]] of Object.entries(shortcuts)){
  if((localStorage['twKey:'+id]??def)!==code)continue
  if(!srPage.hidden&&id!=='run'){
   if(id==='play'&&!wipePanel.hidden&&!e.target.closest('button')){
    e.preventDefault();if(!e.repeat)$('#wipePlay').click();return true
   }
   return false
  }
  if(e.target.closest('button')&&code==='Space')return false
  e.preventDefault()
  if(id==='run')document.activeElement.blur()
  if(id==='undoEdit'||id==='redoEdit'){if(!e.repeat)studioAction(id==='undoEdit'?'undo':'redo').catch(e=>say(e.message));return true}
  if(!e.repeat||id==='back'||id==='next')$('#'+(!srPage.hidden?'srStart':id)).click()
  return true
 }
 return false
}
async function studioManage(page='批量生成'){
 await flush()
 const pid=live.pid,rev=live.project.rev,groups=['批量生成','生成预设','素材管理','项目文件']
 panel('工作台工具',groups,page)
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
   pane.innerHTML=row('生成次数','<input id="opCount" type="number" value="2" min="1" max="32">')+
   row('种子',studioSelect(seedModes,seedMode(),'id="opSeeds"'))+
   row('比较参数',studioSelect([['','无'],['steps','步数'],['cfg','CFG'],['strength','LoRA 强度'],['sampler','采样器']],'','id="opAxis"'))+
   row('各次取值','<input id="opValues" placeholder="每次一个，用逗号分隔">')+
   '<div class="opFooter">'+button('opQueue','批量加入队列')+'</div>'
   opBind('opQueue',async()=>{
    const n=+$('#opCount').value,k=$('#opAxis').value,seed=$('#opSeeds').value,vals=$('#opValues').value.split(/[,，]/).map(v=>v.trim())
    if(!Number.isInteger(n)||n<1||n>32||k&&(vals.length!==n||vals.some(v=>!v)))throw Error('请检查次数和对应取值')
    const first=initialSeed()
    const variants=Array.from({length:n},(_,i)=>({seed:seedAt(first,seed,i),label:pad(i+1)+'-'+cleanLabel(d.label||uiText('批次')),...(k?{[k]:k==='sampler'?vals[i]:Number(vals[i])}:{})}))
    await commit('batch',{variants,seedStep:seed===seedMode()?seedStep(seed):0})
    openTab('queue')
   })
  }
  if(name==='生成预设'){
   let presets=getPresets()
   pane.innerHTML='<div class="opPath">'+button('undoChange','撤销草稿')+button('redoChange','重做草稿')+'</div><hr>'+row('预设名称','<div class="opPath"><input id="recipeName" maxlength="48">'+button('addRecipe','保存当前参数')+'</div>')+
    presets.map((r,i)=>row(esc(r.name),'<div class="opPath">'+button('applyRecipe'+i,'载入')+button('delRecipe'+i,'删除')+'</div>')).join('')
   for(const id of ['undo','redo'])opBind(id+'Change',()=>commit(id))
   opBind('addRecipe',()=>{
    const title=$('#recipeName').value.trim()
    if(!title||presets.some(r=>r.name===title))throw Error('请输入未使用的名称')
    presets.push({name:title,values:paramsOf(d)});localStorage.twRecipes=JSON.stringify(presets);draw(name)
   })
   presets.forEach((r,i)=>{
    opBind('applyRecipe'+i,async()=>{if(live.pid!==pid)throw Error('项目已切换');set(paramsOf(r.values),true);await flush();closeDlg()})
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
    '<div class="opPath">'+button('opDup','复制项目')+button('opArchive',live.project.archived?'取消归档':'归档')+button('opExport','打包导出')+'</div><hr>'+
    row('项目包','<select id="opPacks"></select>')+'<div class="opPath">'+button('opImport','导入为新项目')+button('opOpen','打开输出目录')+'</div><p class="opNote">项目包位于输出目录的 Tela Projects 文件夹，包含草稿和素材，不含模型和历史记录。</p>'
   opBind('opDup',()=>commit('duplicate'));opBind('opArchive',()=>commit('archive'))
   opBind('opExport',async()=>{const res=await op('export');await draw(name);opError('已保存到 '+res.path)})
   opBind('opOpen',()=>api('/api/folder',{id:'outputs'}))
   opBind('opImport',async()=>{if(!$('#opPacks').value)throw Error('未选择项目包');await commit('import',{name:$('#opPacks').value})})
   const packs=await op('packages')
   if($('#opPacks'))opts('#opPacks',packs.names,packs.names[0])
  }

 }
 $('.studioNav').onclick=e=>{if(e.target.dataset.page)draw(e.target.dataset.page).catch(opError)}
 await draw(page)
}
async function workspaceSettings(){
 await flush()
 const pid=live.pid,spec=cfg.studio
 let base=structuredClone(live.engine||{})
 const engineFields=spec.globalGroups.flatMap(group=>spec.groups[group])
 const pages={'性能':[],'精度':[],'预览':[],'路径':[],'输出':[],'服务':[],'界面':[],'快捷键':[]}
 for(const [i,group] of spec.globalGroups.entries()){
  for(const field of spec.groups[group]){
   const key=field[0]
   const category=i===0?'性能':i===1?(key.startsWith('preview')?'预览':'精度'):i===2?(field[2]==='folder'?'路径':'输出'):'服务'
   pages[category].push(studioRow(field,base))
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
 pages['输出'].unshift(row('视频输出目录','<input type="text" id="videoDirectory" aria-label="视频输出目录" autocomplete="off" spellcheck="false">'+
  '<button id="chooseDirectory" title="选择文件夹" aria-label="选择文件夹">'+icon('folder')+'</button>'),
  row('','<button id="fold" title="打开当前输出目录">打开输出目录</button><button id="defaultDirectory">恢复默认</button>'),'<hr>')
 pages['服务'].push(row('常驻模型','<button id="opFree">释放常驻模型</button>'),row('运行环境','<button id="opDoctor">环境诊断</button>'),'<pre id="diag"></pre>')
 for(const [k,[caption,def]] of Object.entries(shortcuts))pages['快捷键'].push(row(caption,'<input readonly aria-label="'+esc(caption)+'" data-hot="'+k+'" placeholder="按下快捷键" value="'+esc(localStorage['twKey:'+k]??def)+'">'))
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
 function select(name){
  clearFeedback();page=name;activate(name)
  for(const el of pane.children)el.hidden=el.dataset.settings!==page
  pane.scrollTop=0
 }
 $('.studioNav').onclick=e=>{if(e.target.dataset.page)select(e.target.dataset.page)}
 select(page)
 let outputBase=live.outputs||cfg.outputs,font=localStorage.twSize||''
 const output=$('#videoDirectory'),vol=$('#previewVolume'),mute=$('#previewMute'),layout=$('#restoreLayout')
 function setOutput(path){
  output.title=output.value=path;output.scrollLeft=0
  $('#defaultDirectory').disabled=path===cfg.defaultOutputs
 }
 setOutput(outputBase)
 output.oninput=()=>{$('#defaultDirectory').disabled=output.value===cfg.defaultOutputs;output.title=output.value}
 opBind('fold',()=>api('/api/folder',{id:'outputs'}))
 opBind('defaultDirectory',()=>setOutput(cfg.defaultOutputs))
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
 opBind('opFree',async()=>{await studioAction('release');$('#diag').textContent='已释放'})
 opBind('opClear',()=>{
  clearFeedback()
  for(const el of pane.querySelectorAll('section:not([hidden]) [data-pro]')){
   el.value=el.dataset.default??''
   el.dataset.reset='true'
  }
  if(page==='界面'){size('');resetPanels(true);$('#binView').value='list';$('#binOrder').value='new';$('#agentFollow').checked=$('#logFollow').checked=true}
  if(page==='预览'){volume(100);mute.checked=$('#previewLoop').checked=false}
  if(page==='快捷键')for(const el of hotInputs)el.value=shortcuts[el.dataset.hot][1]
  if(page==='输出')setOutput(cfg.defaultOutputs)
  $('#opAlert').hidden=true
 })
 opBind('opCancel',closeDlg)
 opBind('opApply',async()=>{
  clearFeedback()
  $('#opAlert').hidden=true
  if(live.pid!==pid)throw Error('项目已切换')
  const options={}
  for(const [k] of engineFields){
   const el=$('#op-'+k)
   if(!el.checkValidity()){select(el.closest('section').dataset.settings);el.reportValidity();return}
   // Keep inherited settings implicit, including after a page reset.
   if(el.value===el.dataset.default&&(!Object.hasOwn(base,k)||el.dataset.reset))continue
   if(el.value.trim())options[k]=el.value.trim()
  }
  if(!output.value.trim()){select('输出');throw Error('请输入完整路径或选择文件夹')}
  const changed=engineFields.some(([k])=>options[k]!==base[k])
  if(output.value.trim()!==outputBase){
   const state=await api('/api/output-folder',{pid,path:output.value.trim(),base:outputBase})
   outputBase=cfg.outputs=state.outputs;setOutput(outputBase);await apply(state)
  }
  if(changed){
   const saved=await studioAction('engine',{options,base})
   base=structuredClone(saved.engine)
   cfg=await api('/api/state')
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
