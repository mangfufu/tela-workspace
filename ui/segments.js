// The segment monitor is independent of the normal viewer and draft.
window.segmentsUI=((syncAssets)=>{
 const view=$('#segmentsView'),panel=$('#segmentsPanel'),toggle=$('#segmentsToggle')
 const film=$('#sgWatch')
 const T=(zh,en)=>englishUI?en:zh
 const hz=()=>timelineRate(model?.options?.timelineFps)
 const sec=n=>+(n/hz()).toFixed(4)
 const active=()=>!view.hidden
 const group=()=>live.project.segments
 const busy=g=>['preparing','rendering','merging'].includes(g?.status)
 const selected=r=>r?.versions?.[r.selected]
 const disabled=b=>b?' disabled':''
 const checked=b=>b?' checked':''
 const button=(id,text,off=false)=>'<button id="sg'+id+'"'+disabled(off)+'>'+text+'</button>'
 const defaults=()=>({timelineFps:'24',carry:'multi',match:70,seamMatch:100,flowColor:false,anchor:true,overlap:39,join:'smart',fps:'24',codec:'libx264',crf:16,preset:'fast',pixel:'yuv420p',auto:false,scenes:true,follow:true})
 let model,owner,stamp='',offset=0,focus=0,manual=false,editing=false,submitting=false,step=120,drag,request=0
 const total=()=>model.parts.at(-1).end
 const still=()=>d.refs.find(r=>r.type==='image')?.file||(item(showing)?.type==='image'?showing:'')
 const monitorVideo=()=>item(showing)?.type==='video'?showing:''
 const emptyPrompt=T('本段提示词','Clip prompt')
 const freeLabel=T('自由分段','Freeform')
 const clipPrompt=r=>(r.pendingPrompt??r.prompt??'').trim()
 const sharedImages=()=>model.textOnly||(!model.source&&editing&&d.mode==='text')?[]:d.refs.filter(v=>v.type==='image').map(v=>v.file)
 const images=r=>r.pendingImages??r.nextImages??selected(r)?.images??r.images??sharedImages()
 const compose=$('.compose'),editor=document.createElement('section')
 editor.id='sgEditor'
 editor.hidden=true
 editor.innerHTML='<div id="sgFields"><div id="sgPictures"></div><textarea id="sgPrompt" aria-label="'+emptyPrompt+'"></textarea>'+
  '<div class="minor"><div class="promptStatus"></div><div class="fill promptActions"><span id="sgChars"></span>'+
  '<button id="sgClear" title="'+T('清空本段提示词','Clear clip prompt')+'">'+icon('trash')+'</button></div></div></div>'
 compose.append(editor)
 const syncClipPrompt=promptActions($('#sgPrompt'),$('#sgChars'),$('#sgClear'),T('清空本段提示词？','Clear this clip prompt?'))
 const header=compose.querySelector('.bar')
 header.insertAdjacentHTML('afterbegin','<div class="tabs" id="sgPromptTabs">'+button('Return',emptyPrompt)+button('Main',T('主提示词','Main prompt'))+'</div>')
 $('#editor').insertAdjacentHTML('beforebegin','<span id="sgCaption"></span>')
 function localEditor(on){
  editor.hidden=!on
  compose.classList.toggle('clipEditing',on)
  for(const [id,selected] of [['sgReturn',on],['sgMain',!on]]){
   const tab=document.getElementById(id)
   tab.classList.toggle('on',selected)
   tab.setAttribute('aria-pressed',String(selected))
  }
  $('#editor').setAttribute('aria-controls',on?'sgPrompt':'prompt')
  window.h3PromptUI?.refresh()
 }
 $('#sgMain').onclick=()=>{localEditor(false);$('#prompt').focus()}
 $('#sgReturn').onclick=()=>{localEditor(true);$('#sgPrompt').focus()}
 function promptPlaceholder(main){
  $('#sgPrompt').placeholder=main?.trim()?T('留空时沿用主提示词','Leave blank to use the main prompt'):T('输入本段提示词…','Enter a clip prompt…')
 }
 function editClip(r,locked){
  $('#sgReturn').textContent=T('第 '+(focus+1)+' 段提示词','Clip '+(focus+1)+' prompt')
  $('#sgCaption').textContent=sec(r.at)+' – '+sec(r.end)+' s'
  const input=$('#sgPrompt')
  input.disabled=locked
  input.value=r.pendingPrompt??(locked&&model.status!=='merging'&&!model.repairing&&model.index===focus?r.prompt||d.prompt:selected(r)?.prompt??r.prompt??'')
  promptPlaceholder(d.prompt)
  syncClipPrompt()
  window.h3PromptUI?.refresh()
  const list=$('#sgPictures')
  list.innerHTML=images(r).map((file,i)=>'<div class="ref" data-file="'+esc(file)+'" data-index="'+i+'">'+thumb({file,type:'image'})+'<button data-remove="'+i+'" title="'+T('移除本段参考图','Remove clip image')+'"'+disabled(locked)+'>'+icon('x')+'</button>'+(!locked&&window.h3PromptUI?.refCorner(i,true)||'')+'</div>').join('')+
   button('AddImage',icon('plus')+T('参考图','Image'),locked)
  $('#sgAddImage').onclick=()=>{
   const picker=document.createElement('input')
   picker.type='file';picker.multiple=true;picker.accept='.jpg,.jpeg,.png,.webp'
   picker.onchange=safe(()=>uploadImages(r,picker.files))
   picker.click()
  }
  list.onclick=e=>{
   if(e.target.closest('.h3At'))return window.h3PromptUI?.refMention(+e.target.closest('.ref').dataset.index,true)
   const del=e.target.closest('[data-remove]')
   if(del&&!locked)return updateImages(r,images(r).filter((_,i)=>i!==+del.dataset.remove))
   const file=e.target.closest('[data-file]')?.dataset.file
   if(file)openMediaViewer(file)
  }
 }
 function updateImages(r,files){
  if(!active()||busy(model)||!model.parts.includes(r))return
  if(editing)r.images=files
  else r.pendingImages=files
  if(r===model.parts[focus])editClip(r,false)
  refreshCards()
 }
 function addImage(a){
  if(!active()||editor.hidden)return false
  if(a.type!=='image')return false
  if(busy(model)){say(T('生成期间无法更换参考图','Cannot change reference images while rendering'));return true}
  const r=model.parts[focus]
  if(!images(r).includes(a.file))updateImages(r,[...images(r),a.file])
  return true
 }
 async function uploadImages(r,files){
  const pid=live.pid
  const added=[]
  for(const f of files){
   if(pid!==live.pid||!model.parts.includes(r))return
   const ext=f.name.split('.').pop().toLowerCase()
   if(!['jpg','jpeg','png','webp'].includes(ext))throw Error(T('请选择图片','Select an image'))
   const a=await api('/upload/'+ext,{folder:'',referenceOnly:true},f)
   added.push(a.file)
  }
  await syncAssets()
  if(pid===live.pid&&model.parts.includes(r))updateImages(r,[...images(r),...added])
 }
 editor.ondrop=safe(async e=>{
  e.preventDefault();e.stopPropagation();compose.classList.remove('drag')
  if(busy(model))return
  const file=e.dataTransfer.getData('application/tela')
  if(file){
   const a=item(file)
   if(!a||!addImage(a))say(T('请选择图片','Select an image'))
  }else await uploadImages(model.parts[focus],e.dataTransfer.files)
 })
 function placeholder(r){
  const files=images(r)
  const pictures=files.length?'<div class="sgRefs" style="--columns:'+Math.ceil(Math.sqrt(files.length))+'">'+files.map(file=>'<img alt="" src="'+esc(url({file}))+'">').join('')+'</div>':''
  return pictures+'<div class="sgCopy" data-raw><b></b><span></span></div>'
 }
 function refreshCards(){
  if(!active()||!model||owner!==live.pid)return
  promptPlaceholder(d.prompt)
  if(model.source)return
  for(const holder of view.querySelectorAll('.sgPlaceholder')){
   const i=+holder.closest('article').dataset.index,r=model.parts[i]
   if(!r)continue
   const files=images(r),shown=holder.querySelectorAll('img')
   if(files.length!==shown.length||files.some((file,n)=>shown[n].getAttribute('src')!==url({file}))){
    holder.innerHTML=placeholder(r)
    if(i===focus&&editing)editClip(r,false)
   }
   const own=clipPrompt(r),main=d.prompt?.trim()
   const label=holder.querySelector('.sgCopy b'),copy=holder.querySelector('.sgCopy span')
   const source=own||!main?emptyPrompt:T('主提示词','Main prompt')
   if(label.textContent!==source)label.textContent=source
   const text=own||main||''
   if(copy.textContent!==text)copy.textContent=text
  }
 }
 $('#prompt').addEventListener('input',refreshCards)
 const pos=i=>Math.max(0,Math.min(i,model.parts.length-3))
 const playSrc=(src,lo,hi)=>'<video playsinline preload="auto" controls data-lo="'+lo+'" data-hi="'+hi+'" src="'+esc(src)+'#t='+sec(lo)+','+sec(hi)+'"></video>'
 const clipLabel=on=>on?T('退出分段','Exit clips'):T('分段编辑','Edit clips')
 toggle.textContent=clipLabel(false)
 film.textContent=T('成片预览','Preview result')
 $('#videoCompare').textContent=T('视频对比','Compare videos')
 const previewing=()=>document.body.classList.contains('segmentPreview')
 film.onclick=()=>previewing()&&$('#videoPair').hidden?returnToClips():watch(false)
 function returnToClips(){
  if(!previewing())return
  loopController?.abort()
  moving()?.pause()
  window.closePair?.()
  document.body.classList.remove('segmentPreview')
  window.syncPair?.()
  alignCuts()
 }
 let loopController,watchingFilm=false
 const levels=new Map()
 function source(){
  return active()&&owner===live.pid?model?.source:''
 }
 function bindSource(){
  const file=source()
  if(!file||!item(file))return say(T('未找到分段源视频','Source video unavailable'))
  if(!matchingModels('ref').some(f=>f.id===d.dit))return say(T('请选择支持全能参考的模型','Select a model that supports references'))
  const list=d.refs.slice(),at=list.findIndex(r=>r.type==='video')
  if(!list.some(r=>r.file===file))list.splice(at<0?list.length:at,0,{file,type:'video'})
  const pro={...d.pro}
  if(pro.refs)pro.refs=pro.refs.filter(r=>list.some(a=>a.file===r.file))
  set({refs:list,mode:'ref',pro},true)
  localEditor(false)
  syncSource()
 }
 function syncSource(){
  const b=$('#sgAddRef')
  if(!b)return
  b.hidden=!source()
  const videos=d.refs.filter(r=>r.type==='video')
  b.disabled=d.mode==='ref'&&videos.some(r=>r.file===source())
  b.textContent=b.disabled?T('已加入参考','In references'):T('原片加入参考','Add source to refs')
 }
 function browse(){
  setMode(false)
 }
 // A saved sequence can outlive the video currently in the monitor.
 const latestVideo=()=>item(newestResult)?.type==='video'?newestResult:''
 function filmTarget(){
  const g=group(),file=monitorVideo()
  if(active())return editing?model.source:g?.result&&g.result+'.mp4'
  if(!file)return latestVideo()||g?.result&&g.result+'.mp4'
  const task=historyJobs().find(j=>resultFile(j)===file)
  if(task?.segment){
   const seq=[g,...(live.project.segmentArchive||[])].find(q=>q?.id===task.segment.group)
   return seq?.result&&seq.result+'.mp4'
  }
  if(task)return file
  return file===g?.source&&g.result?g.result+'.mp4':''
 }
 function syncButtons(){
  const g=group(),result=filmTarget()
  const back=previewing()&&$('#videoPair').hidden
  const caption=back?T('返回分段','Back to clips'):active()&&editing&&model?.source?T('原片预览','Preview source'):T('成片预览','Preview result')
  if(film.textContent!==caption)film.textContent=caption
  const sampling=usesSamplingMonitor(live.running)
  toggle.disabled=false
  film.disabled=!back&&(sampling||!result||!item(result))
  film.setAttribute('aria-pressed',String(back||(!active()&&!film.disabled&&$('#videoPair').hidden&&showing===result)))
 }
 function setMode(on){
  returnToClips()
  if(on){
   window.closePair?.()
   setWindowMode(false)
  }
  loopController?.abort()
  view.hidden=!on
  localEditor(on)
  refs()
  window.syncPair?.()
  toggle.textContent=clipLabel(on)
  toggle.classList.toggle('on',on)
  toggle.setAttribute('aria-pressed',String(on))
  panel.hidden=!on
  syncVideoMode()
  document.body.classList.toggle('segmentMode',on)
  if(on){
   moving()?.pause()
   if(document.body.classList.contains('noRight')||document.body.classList.contains('focus'))$('#openRightPanel').click()
   if($('#genPanel').hidden)showInspector('genTab')
   $('#genPanel').scrollTop=0
  }
  $('#cmd').disabled=on
  $('#run').disabled=on&&busy(model)
  if(!on){
   ++request
   view.replaceChildren()
   panel.replaceChildren()
   syncButtons()
  }
 }
 async function fresh(fallback=''){
  const source=monitorVideo()||fallback,pid=live.pid,id=++request
  if(!source&&still())return freshFree()
  if(!source)return say(T('请先在监视器中打开视频','Open a video in the monitor first'))
  const stale=()=>id!==request||pid!==live.pid||source!==(monitorVideo()||fallback)
  await flush()
  if(stale())return
  const a=await api('/api/segments',{act:'probe',source,pid,rev:live.project.rev})
  if(stale()||a.file!==source)return
  if(a.frames<5)throw Error(T('视频时长超出分段范围','Unsupported source duration'))
  owner=live.pid
  const [num,den=1]=String(a.sourceRate||'0').split('/').map(Number)
  step=120
  model={source:a.file,seconds:a.seconds??a.frames/24,sourceRate:num/den,options:defaults(),parts:[{at:0,end:a.frames}]}
  editing=true;manual=false;focus=offset=0
  setMode(true);divide()
 }
 function freshFree(){
  if(d.mode!=='text'&&still()&&!d.refs.some(r=>r.type==='image'))set({refs:[...d.refs,{file:still(),type:'image'}],mode:'ref'},true)
  ++request
  owner=live.pid;step=120
  const frames=Math.max(5,Number(d.frames)||240)
  model={source:'',monitorAtCreation:monitorVideo(),seconds:frames/24,options:defaults(),parts:[{at:0,end:frames}]}
  editing=true;manual=false;focus=offset=0
  setMode(true);divide()
 }
 function divide(){
  const n=total(),rows=[]
  for(let at=0;at<n;){
   let end=Math.min(at+step,n)
   if(n-end<5)end=n
   const prev=model.parts[rows.length]
   rows.push({at,start:at,end,prompt:prev?.prompt||'',images:prev?.images,hardCut:!!prev?.hardCut});at=end
  }
  model.parts=rows;focus=offset=0;paint()
 }
 function load(g){
  model=structuredClone(g);owner=live.pid;editing=false;manual=false
  focus=g.index||0;offset=pos(focus-2)
  stamp=JSON.stringify(g)
  setMode(true);paint()
 }
 toggle.onclick=safe(()=>active()?setMode(false):enter())
 async function enter(){
  if(active())return
  if(!monitorVideo()&&!busy(group())&&!(owner===live.pid&&model)&&(!group()||(group().result&&still())))return freshFree()
  if(owner===live.pid&&model&&!busy(group())&&!monitorVideo()){
   setMode(true);paint();sync();return
  }
  if(watchingFilm&&group()?.result&&showing===group().result+'.mp4'&&model?.id===group().id&&!editing&&stamp===JSON.stringify(group())){
   setMode(true);paint();return
  }
  if(owner===live.pid&&editing&&(model?.source===monitorVideo()||model?.monitorAtCreation===monitorVideo())&&!busy(group())){setMode(true);paint();return}
  if(group()&&(busy(group())||!monitorVideo()||group().source===monitorVideo()||(watchingFilm&&showing===group().result+'.mp4')))load(group())
  else await fresh()
 }
 async function action(op,data={}){
  const pid=owner,groupID=group()?.id
  await flush()
  if(pid!==live.pid)throw Error(T('项目已切换','Project changed'))
  const a=await api('/api/segments',{pid,rev:live.project.rev,act:op,group:groupID,...data})
  if(op==='start'||op==='open')editing=false
  await apply(a,false)
  sync()
 }
 function sync(completed=false){
  if(isImagePage()){if(active())setMode(false);return}
  const g=group()
  // An ordinary render may finish while an older sequence is still visible.
  if(completed&&active()&&!editing&&!busy(g)&&lastFinish&&lastFinish===monitorVideo()&&lastFinish!==g?.result+'.mp4'&&lastFinish!==model?.source){
   setMode(false)
  }
  syncButtons()
  if(owner!==live.pid){
   if(active())setMode(false)
   owner=live.pid;model=null;editing=false;stamp='';levels.clear()
   if(busy(g))load(g)
  }
  if(active())syncSource()
  if(!g)return
  if(!active()&&busy(g)&&g.id!==model?.id)load(g)
  if(!active())return
  if(editing&&!busy(g))return
  if(g.id!==model?.id){load(g);return}
  const next=JSON.stringify(g)
  if(stamp!==next){
   const prev=model.index,finished=g.result&&(g.result!==model.result||model.status==='merging'&&!busy(g))
   stamp=next;model=structuredClone(g)
   if(!manual&&prev!==g.index){
    focus=g.index;offset=pos(focus-2)
   }
   paint()
   if(finished&&!film.disabled&&!busy(g))watch(false)
  }
  const label=$('#sgProgress')
  if(label)label.textContent=model.task&&live.running?.id===model.task&&live.running.stage?uiText(live.running.stage):clipStage()
  if(busy(model)&&$('#sgStage'))$('#sgStage').textContent=clipStage()
  mirror()
 }
 function clipStage(){
  const waiting=model.task&&live.queue.some(j=>j.id===model.task)
  if(waiting&&live.paused)return T('队列已暂停','Queue paused')
  if(model.status==='merging')return waiting?T('等待合成','Queued for merge'):T('正在合成','Merging')
  if(model.status==='preparing')return model.source&&!model.repairing?T('准备原片','Preparing source'):T('准备片段','Preparing clip')
  if(waiting)return T('等待渲染','Queued')
  return T('正在生成','Rendering')
 }
 function mirror(){
  const img=$('#sgPreview'),sample=$('#sampleFrame')
  if(!img)return
  img.hidden=!model.task||live.running?.id!==model.task||sample.hidden||!sample.src
  if(!img.hidden&&img.src!==sample.src)img.src=sample.src
 }
 new MutationObserver(mirror).observe($('#sampleFrame'),{attributes:true,attributeFilter:['src','hidden']})
 function change(i,at){
  const a=model.parts[i-1],b=model.parts[i]
  if(!b||!a)return
  a.end=b.at=b.start=Math.min(b.end-5,Math.max(a.at+5,at))
 }
 function card(r,i){
  const v=selected(r),key=v?.id,isRunning=busy(model)&&model.status!=='merging'&&i===model.index
  const from=key?r.at-r.start:r.at,src=key?'/clip/'+key+'.mp4':model.source?url({file:model.source}):''
  const empty=!key&&!model.source
  const old=v?.parent&&selected(model.parts[i-1])?.id!==v.parent
  const fix=model.options.carry!=='latent'&&i&&key&&selected(model.parts[i-1])&&!busy(model)?'<button data-join="'+i+'">'+(r.bridge?T('预览修复','Preview fix'):T('接缝','Join'))+'</button>':''
  const status=isRunning?'<span id="sgProgress">'+clipStage()+'</span>':old?T('上段已变更','Previous take changed'):r.hardCut?T('切镜','Hard cut'):r.scene?T('转场','Scene cut'):key?'V'+(r.selected+1):empty?T('待生成','Pending'):T('原片','Source')
  return '<article data-index="'+i+'" class="'+(i===focus?'picked ':'')+(isRunning?'rendering':'')+'"><header><b>'+String(i+1).padStart(2,'0')+'</b>'+fix+'<span>'+Number(sec(r.end-r.at).toFixed(2))+' s</span><span class="fill"></span>'+status+'</header><div>'+(empty?'<div class="sgPlaceholder">'+placeholder(r)+'</div>':playSrc(src,from,from+r.end-r.at))+(isRunning?'<img id="sgPreview" hidden alt="">':'')+'</div></article>'
 }
 function ruler(){
  const visible=model.parts.slice(offset,offset+3)
  return visible.map((r,k)=>{
   const i=k+offset
   return '<button data-pick="'+i+'" class="'+(i===focus?'picked':'')+'" title="'+sec(r.at)+' s">'+(i+1)+'</button>'
  }).join('')+(editing?visible.slice(1).map((r,k)=>'<i data-cut="'+(offset+k+1)+'"></i>').join(''):'')
 }
 function alignCuts(){
  const line=$('#sgRuler')
  if(!line)return
  const buttons=line.querySelectorAll('button')
  line.querySelectorAll('i').forEach((el,k)=>{
   el.style.left=(buttons[k+1].offsetLeft-2)+'px'
  })
 }
 new ResizeObserver(alignCuts).observe(view)
 const clockAt=n=>Math.floor(n/hz()/60)+':'+(n/hz()%60).toFixed(1).padStart(4,'0')
 function clipPlayer(v){
  const article=v.closest('article'),r=model.parts[+article.dataset.index]
  const lo=+v.dataset.lo,hi=+v.dataset.hi
  const first=lo/hz(),last=(hi-1)/hz(),end=hi/hz()
  v.controls=false
  v.disablePictureInPicture=true
  v.oncontextmenu=e=>e.preventDefault()
  const controls=document.createElement('section')
  controls.className='sgControls'
  const btn=(id,title)=>'<button aria-label="'+title+'">'+icon(id)+'</button>'
  controls.innerHTML=btn('play',T('播放','Play'))+'<output></output><span class="fill"></span>'+btn('audio',T('静音','Mute'))+
    '<input class="sgVolume" type="range" aria-label="'+T('片段音量','Clip volume')+'" min="0" max="100" step="1">'+btn('expand',T('全屏','Fullscreen'))+
    '<input class="sgSeek" aria-label="'+T('片段进度','Clip position')+'" type="range" step="1" min="'+r.at+'" max="'+(r.end-1)+'" value="'+r.at+'">'
  article.append(controls)
  const [play,sound,full]=controls.querySelectorAll('button')
  const slider=controls.querySelector('.sgSeek'),readout=controls.querySelector('output')
  let raf=0,ended=false
  const draw=()=>{
   const now=Math.max(r.at,Math.min(r.end-1,r.at+Math.round(v.currentTime*hz())-lo))
   slider.value=ended?r.end-1:now
   range(slider)
   readout.textContent=clockAt(ended?r.end:now)+' / '+clockAt(r.end)
  }
  function tick(){
   if(!v.isConnected){v.pause();return}
   if(!v.seeking&&(v.currentTime>=end-.002||v.ended)){
    ended=true;v.pause();v.currentTime=last
   }
   draw()
   if(!v.paused)raf=requestAnimationFrame(tick)
  }
  v.onloadedmetadata=()=>{v.currentTime=first;draw()}
  v.onplay=()=>{
   for(const other of view.querySelectorAll('video'))if(other!==v)other.pause()
   if(ended||v.currentTime<first||v.currentTime>=last)v.currentTime=first
   ended=false;play.innerHTML=icon('pause');play.ariaLabel=T('暂停','Pause')
   cancelAnimationFrame(raf);tick()
  }
  v.onpause=()=>{
   cancelAnimationFrame(raf)
   play.innerHTML=icon('play');play.ariaLabel=T('播放','Play')
   if(v.currentTime>=end-.002||v.ended){ended=true;v.currentTime=last}
   draw()
  }
  v.onseeking=()=>{
   if(v.currentTime<first-.001)v.currentTime=first
   else if(v.currentTime>=end)v.currentTime=last
   if(v.currentTime<last-.001)ended=false
   draw()
  }
  v.onseeked=draw
  slider.oninput=()=>{ended=false;v.currentTime=first+(+slider.value-r.at)/hz();draw()}
  play.onclick=v.onclick=()=>v.paused?v.play().catch(()=>{}):v.pause()
  const volume=controls.querySelector('.sgVolume')
  const key=model.source+':'+r.at
  const saved=levels.get(key)||playback
  v.volume=saved.volume;v.muted=saved.muted
  function syncSound(){
   const silent=v.muted||v.volume===0
   volume.value=v.muted?0:Math.round(v.volume*100)
   volume.title=volume.value+'%'
   range(volume)
   sound.innerHTML=icon(silent?'silent':'audio')
   sound.ariaLabel=silent?T('取消静音','Unmute'):T('静音','Mute')
   levels.set(key,{volume:v.volume,muted:v.muted})
  }
  volume.oninput=()=>{v.volume=volume.valueAsNumber/100;v.muted=false;syncSound()}
  sound.onclick=()=>{if(!v.volume){v.volume=1;v.muted=false}else v.muted=!v.muted;syncSound()}
  syncSound()
  full.onclick=()=>document.fullscreenElement?document.exitFullscreen():article.requestFullscreen()
  draw()
 }
 function navigate(delta){
  const next=pos(offset+delta)
  if(next===offset)return
  localEditor(true)
  manual=true;offset=next;focus=delta>0?offset+2:offset;paint()
 }
 function pick(i){
  returnToClips()
  localEditor(true)
  focus=i;manual=true
  if(i<offset||i>offset+2){offset=pos(i-1);paint();return}
  $('#sgJump').value=String(i)
  for(const a of view.querySelectorAll('article'))a.classList.toggle('picked',+a.dataset.index===i)
  $('#sgRuler').innerHTML=ruler();alignCuts();settings()
 }
 function paint(){
  const rows=model.parts,count=rows.length,locked=busy(model),ready=rows.every(selected)
  syncButtons()
  $('#run').disabled=locked
  const completed=rows.filter(selected).length
  const jump='<select id="sgJump" aria-label="'+T('跳转片段','Jump to clip')+'">'+rows.map((r,i)=>'<option value="'+i+'"'+(i===focus?' selected':'')+'>'+T('片段 ','Clip ')+(i+1)+' / '+count+'　'+sec(r.at)+' – '+sec(r.end)+' s</option>').join('')+'</select>'
  view.innerHTML='<div id="sgStrip">'+button('Prev','‹',!offset)+rows.slice(offset,offset+3).map((r,i)=>card(r,i+offset)).join('')+button('Next','›',offset+3>=count)+'</div><div id="sgRuler">'+ruler()+'</div><footer>'+jump+'<span>'+T('已完成 ','Done ')+completed+' / '+count+'</span><span>'+Number(sec(total()).toFixed(2))+' s</span><span class="fill"></span>'+
    (editing&&!model.source?button('Append',icon('plus')+T('添加片段','Add clip')):'')+
    button('AddRef',T('加入参考','Add to references'))+
    button('Locate',T('定位当前段','Go to active clip'),!locked||model.status==='merging')+
    (locked?(model.status==='merging'?(model.task?T('等待合成','Queued for merge')+button('Cancel',T('取消','Cancel')):T('合成中','Merging')):model.stop?button('Cancel',T('正在停止','Stopping'),true):button('Pause',model.pause?T('继续','Resume'):T('本段后暂停','Pause after clip'))+button('Cancel',T('停止','Stop'))):
     editing?button('Start',T('生成全部','Render all')):(!ready?button('Resume',T('继续生成','Resume')):'')+
     button('Merge',T('合成','Merge'),!ready))+'</footer>'
  for(const v of view.querySelectorAll('video'))clipPlayer(v)
  alignCuts()
  for(const a of view.querySelectorAll('article'))a.onpointerdown=()=>pick(+a.dataset.index)
  const on=(id,fn)=>{const b=$('#sg'+id);if(b)b.onclick=safe(fn)}
  for(const b of view.querySelectorAll('[data-join]'))b.onclick=()=>{
   pick(+b.dataset.join)
   showInspector('genTab')
   const target=$('#sgBridge')||$('#sgRepair')
   target?.scrollIntoView({block:'center'})
   target?.focus()
  }
  $('#sgJump').onchange=e=>pick(+e.target.value)
  $('#sgPrev').setAttribute('aria-label',T('向左浏览','Scroll left'))
  $('#sgNext').setAttribute('aria-label',T('向右浏览','Scroll right'))
  on('Prev',()=>navigate(-1));on('Next',()=>navigate(1))
  on('Locate',()=>{manual=false;focus=model.index;offset=pos(focus-1);paint()})
  on('Append',()=>{
   const at=total()
   rows.push({at,start:at,end:at+step,prompt:''})
   model.seconds=total()/hz()
   focus=rows.length-1;offset=pos(focus-2);localEditor(true);paint()
   $('#sgPrompt').focus()
  })
  on('AddRef',bindSource);syncSource()
  on('Pause',()=>action(model.pause?'resume':'pause'));on('Cancel',()=>action('cancel'))
  on('Start',()=>submit(false));on('Resume',()=>submit(false))
  on('Merge',()=>action('merge',{join:model.options.join,mergeAudio:model.mergeAudio||'plan',options:model.options,bridges:rows.filter(r=>r.bridge?.enabled).map(r=>r.bridge.id),cuts:rows.map(r=>r.manual??null)}))
  const line=$('#sgRuler')
  line.onclick=e=>{if(e.target.dataset.pick)pick(+e.target.dataset.pick)}
  line.onpointerdown=e=>{
   if(!e.target.dataset.cut)return
   const i=+e.target.dataset.cut
   drag={i,x:e.clientX,at:model.parts[i].at};line.setPointerCapture(e.pointerId);e.preventDefault()
  }
  line.onpointermove=e=>{
   if(!drag)return
   const box=line.getBoundingClientRect()
   const visible=model.parts.slice(offset,offset+3)
   change(drag.i,drag.at+Math.round((e.clientX-drag.x)*(visible.at(-1).end-visible[0].at)/box.width))
   const handle=line.querySelector('[data-cut="'+drag.i+'"]')
   handle.style.transform='translateX(calc(-50% + '+(e.clientX-drag.x)+'px))'
   handle.dataset.time=clockAt(model.parts[drag.i].at)
   for(const a of view.querySelectorAll('article')){
    const r=model.parts[+a.dataset.index]
    a.querySelector('header span').textContent=sec(r.end-r.at)+' s'
   }
  }
  line.onlostpointercapture=()=>{if(drag){focus=drag.i-1;drag=null;paint()}}
  settings();refreshCards();mirror()
 }
 let wheelAt=0
 view.addEventListener('wheel',e=>{
  const scroll=e.target.closest('.sgCopy,.sgRefs')
  if(e.target.closest('select')||(scroll&&scroll.scrollHeight>scroll.clientHeight))return
  e.preventDefault()
  if(Date.now()-wheelAt<220)return
  wheelAt=Date.now();navigate(Math.sign(e.deltaY||e.deltaX))
 },{passive:false})
 function watch(seam){
  const g=group(),file=seam?g?.result&&g.result+'.mp4':filmTarget()
  if(!file||!item(file))return
  window.closePair?.()
  loopController?.abort()
  if(active()){
   view.querySelectorAll('video').forEach(v=>v.pause())
   document.body.classList.add('segmentPreview')
  }
  preview(file,!active())
  watchingFilm=!!g?.result&&file===g.result+'.mp4'
  syncButtons()
  const v=moving()
  if(!v)return
  if(!seam){v.currentTime=0;return}
  const at=(g.parts[focus].at+(g.parts[focus].cut||0))/hz()
  const begin=Math.max(0,at-1)
  loopController=new AbortController()
  const {signal}=loopController
  v.currentTime=begin
  v.addEventListener('timeupdate',()=>{
   if(v.currentTime>=at+1||v.ended)v.currentTime=begin
  },{signal})
  v.addEventListener('pause',()=>loopController.abort(),{signal,once:true})
  v.play().catch(()=>{})
 }
 function resizeFreeClip(n){
  const r=model.parts[focus],delta=n-(r.end-r.at)
  r.end+=delta
  for(const later of model.parts.slice(focus+1)){later.at+=delta;later.start+=delta;later.end+=delta}
  model.seconds=total()/hz()
  paint()
 }
 function resizeTotal(n){
  if(!Number.isSafeInteger(n)||n<5){
   settings()
   return say(T('每段至少 5 帧','Minimum 5 frames per clip'))
  }
  if(n===total())return
  const rows=model.parts
  // Keep existing cuts. A tail shorter than five frames belongs to the previous clip.
  const keep=rows.findIndex(r=>n-r.at<5)
  if(keep!==-1){
   const count=rows.length-keep
   if(!confirm(T('缩短后将删除末尾 '+count+' 个片段及其提示词和参考设置，是否继续？',
    'Remove the last '+count+' clip(s), including their prompts and references?')))return settings()
   rows.splice(keep)
   focus=Math.min(focus,keep-1)
   offset=pos(offset)
  }
  rows.at(-1).end=n
  model.seconds=n/hz()
  paint()
 }
 function settings(){
  const encodingOpen=$('#sgEncoding')?.open??false
  const rows=model.parts,r=rows[focus],o=model.options,locked=busy(model),take=selected(r)
  editClip(r,locked)
  const row=(text,control)=>'<label><span>'+text+'</span>'+control+'</label>'
  const num=(id,n)=>'<input id="sg'+id+'" type="number" step="any" value="'+n+'">'
  const box=(k,text)=>row(text,'<input type="checkbox" data-opt="'+k+'"'+checked(o[k])+'>')
  const enc=(k,label,values)=>row(label,'<select data-encoding="'+k+'">'+values.filter(v=>v!=='source'||model.source).map(v=>'<option value="'+v+'"'+(String(o[k]??defaults()[k])===v?' selected':'')+'>'+(v==='source'?T('原片','Source'):v)+'</option>').join('')+'</select>')
  const archive=[group(),...(live.project.segmentArchive||[])].filter(Boolean)
  const choices=archive.map(g=>'<option value="'+esc(g.id)+'"'+(g.id===model.id?' selected':'')+'>'+esc(g.source?item(g.source)?.name||g.source:freeLabel)+' ('+g.parts.length+') '+new Date(g.began*1000).toLocaleString(englishUI?'en-US':'zh-CN',{month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit',hour12:false})+'</option>').join('')
  const latent=o.carry==='latent',advanced=!!cfg.studio?.latentChain
  const carries=['off','single','multi']
  if(advanced)carries.push('latent')
  const overlap=5+17*Math.max(0,Math.floor((o.overlap*24/hz()-5)/17))
  const joins=['smart','direct','fade'].map((k,i)=>'<option value="'+k+'"'+(k===o.join?' selected':'')+'>'+[T('智能切点','Smart cut'),T('直接拼接','Direct'),T('叠化','Dissolve')][i]+'</option>').join('')
  const ready=rows.every(selected)
  const audioChoices=[]
  if(model.audio==='generated')audioChoices.push(['plan',T('片段声音','Clip audio')])
  if(model.audio==='source'&&model.track)audioChoices.push(['plan',T('指定音轨','Selected track')])
  if(model.source)audioChoices.push(['source',T('原片','Source')])
  audioChoices.push(['none',T('静音','Mute')])
  const audioSelected=model.mergeAudio&&model.mergeAudio!=='plan'?model.mergeAudio:
   audioChoices.some(([key])=>key==='plan')?'plan':model.audio
  const stage=editing?T('编辑分段','Editing clips'):locked?clipStage():model.status==='error'?T('任务失败','Failed'):model.result?T('已合成','Merged'):ready?T('待合成','Ready to merge'):T('未完成','Incomplete')
  const fallback=editing&&rows.length>1&&o.anchor&&o.carry==='multi'&&o.overlap*24/hz()<5
  panel.innerHTML=(model.error?'<p role="alert">'+esc(model.error)+'</p>':'')+
   '<div class="sgSummary"><b id="sgStage">'+stage+'</b><span class="fill"></span>'+T(rows.length+' 段','Clips '+rows.length)+'　'+sec(total())+' s</div>'+
   (choices?'<div><label for="sgGroup">'+T('分段记录','History')+'</label><select id="sgGroup"'+disabled(locked)+'>'+(editing?'<option value="">'+T('新分段','New sequence')+'</option>':'')+choices+'</select></div>':'')+
   '<fieldset'+disabled(locked)+'>'+
   '<b id="sgSourceTitle">'+(editing?T('分段来源','Clip source'):T('新建分段','New sequence'))+'</b><div id="sgSources" role="group" aria-labelledby="sgSourceTitle">'+button('Free',freeLabel)+button('New',T('视频分段','From video'))+'</div>'+
   (model.source?'<div class="sgFile"><span>'+T('原片','Source')+'</span><span>'+esc(item(model.source)?.name||model.source)+'</span></div>':'')+
   (editing&&!model.source?row(T('总时长（秒）','Total seconds'),num('Total',sec(total()))):'')+
   (editing?row(T('分段帧率','Timeline FPS'),num('Timeline',hz())+(model.sourceRate>0&&model.sourceRate<=1000?button('Native',T('原片','Source')):'')):row(T('分段帧率','Timeline FPS'),String(hz())))+
   (editing?'<div><label for="sgStep">'+T('每段秒数','Seconds per clip')+'</label>'+num('Step',sec(step))+button('Divide',T('按秒均分','Split'))+'</div>':'')+
   '<hr><div><b>'+T('片段 ','Clip ')+(focus+1)+'</b><span class="fill"></span>'+sec(r.at)+' – '+sec(r.end)+' s</div>'+
   (editing?row(T('时长（秒）','Seconds'),num('Length',sec(r.end-r.at)))+
   (focus?row(T('从这里切镜','Hard cut before clip'),'<input type="checkbox" id="sgHardCut"'+checked(r.hardCut)+'>'):'')+
   '<div>'+button('Split',T('拆分','Split'),r.end-r.at<10)+button('Remove',T('移除切点','Remove cut'),rows.length<2)+'</div>':'')+
   (!editing?'<div>'+(take?'<select id="sgVersion">'+r.versions.map((v,i)=>'<option value="'+i+'"'+(i===r.selected?' selected':'')+'>V'+(i+1)+'</option>').join('')+'</select><a download href="/clip/'+esc(take.id)+'.mp4">'+icon('download')+'</a>':'')+button('Retry',take?T('重做本段','Redo clip'):T('生成本段','Render clip'))+'</div>':'')+
   (editing?'<hr>'+row(T('衔接方式','Continuity'),'<select id="sgCarry">'+carries.map((k,i)=>'<option value="'+k+'"'+(o.carry===k?' selected':'')+'>'+[T('独立生成','Independent'),T('单帧锚定','First frame'),T('多帧续写','Multi-frame'),T('潜空间续写','Latent continuation')][i]+'</option>').join('')+'</select>')+
    (latent?row(T('重叠帧（24 fps）','Overlap (24 fps)'),'<input type="number" min="5" step="17" id="sgNativeOverlap" value="'+overlap+'">'):
    (model.source?box('scenes',T('识别转场','Detect cuts')):'')+box('overlap',T('重叠生成','Overlap'))+
    (o.overlap?row(T('重叠秒数','Overlap (s)'),num('Overlap',sec(o.overlap))):''))+
    (advanced&&(latent||o.carry==='multi'&&!fallback)?row(T('前缀噪声','Prefix noise'),'<input type="number" id="sgNoise" min="0" max="0.5" step="0.01" value="'+(o.prefixNoise??0)+'">'):'')+
    box('auto',T('自动合成','Auto merge')):'')+
   (latent?'<p role="status">'+T('单次渲染 · 每段保留潜空间文件','Single-run rendering · saves latents per clip')+'</p>':'')+
   (fallback?'<p role="status">'+T('重叠不足，将使用单帧锚定','Insufficient overlap. Using first frame.')+'</p>':'')+
   (!latent&&!editing&&focus&&take&&selected(rows[focus-1])?'<hr><b>'+T('接缝 ','Join ')+focus+' → '+(focus+1)+'</b>'+
    row(T('修复范围','Repair span'),'<select id="sgGap">'+[12,29,46,63].map(n=>'<option value="'+n+'"'+(n===(r.bridge?.gap??29)?' selected':'')+'>'+n+T(' 帧',' frames')+' ('+(n/24).toFixed(2)+' s)</option>').join('')+'</select>')+
    button('Repair',T('双向修复','Repair join'))+
    (r.bridge?'<video id="sgBridge" controls loop playsinline preload="metadata" style="width:100%;max-height:30vh" src="/clip/'+esc(r.bridge.id)+'.mp4"></video>'+
    row(T('合成时使用修复','Apply on merge'),'<input type="checkbox" id="sgUse"'+checked(r.bridge.enabled)+'>')+button('Restore',T('移除修复','Discard repair')):''):'')+
   '<hr>'+row(T('合成方式','Join'),latent?T('连续解码','Continuous decode'):'<select id="sgJoin">'+joins+'</select>')+
   (!editing&&audioChoices.length>1?row(T('合成音轨','Merge audio'),'<select id="sgMergeAudio">'+audioChoices.map(([key,label])=>'<option value="'+key+'"'+(audioSelected===key?' selected':'')+'>'+label+'</option>').join('')+'</select>'):'')+
   (!latent&&(o.overlap||rows.some(part=>part.bridge))?row(T('颜色匹配','Color match'),'<input type="range" id="sgMatch" min="0" max="100" value="'+(o.match??0)+'"><output>'+(o.match??0)+'%</output>'):'')+
   (!latent&&rows.length>1?row(T('接缝校色','Seam correction'),'<input type="range" id="sgSeamMatch" min="0" max="100" value="'+(o.seamMatch??100)+'"><output>'+(o.seamMatch??100)+'%</output>'):'')+
   (!latent&&rows.length>1?box('flowColor',T('光流局部校色','Motion-guided color')):'')+
   '<details id="sgEncoding"'+(encodingOpen?' open':'')+'><summary>'+T('导出设置','Export settings')+'</summary>'+
   enc('fps',T('成片帧率','Output FPS'),['source','23.976','24','25','29.97','30','48','50','59.94','60','120'])+
   enc('codec',T('编码器','Encoder'),['libx264','libx265'])+
   enc('preset',T('编码预设','Preset'),['ultrafast','veryfast','fast','medium','slow','veryslow'])+
   row('CRF',num('Crf',o.crf??16))+enc('pixel',T('像素格式','Pixel format'),['yuv420p','yuv444p'])+'</details>'+
   (!latent&&!editing&&focus&&r.start<r.at?row(T('切点偏移（帧）','Offset (frames)'),'<input type="number" min="'+(r.start-r.at)+'" max="0" id="sgCut" placeholder="'+(r.cut??T('自动','Auto'))+'" value="'+(r.manual??'')+'">'):'')+
   (model.result&&focus?button('Seam',T('循环预览接点','Loop join')):'')+'</fieldset>'
  const on=(id,fn,event='onclick')=>{const b=$('#sg'+id);if(b)b[event]=safe(()=>fn(b))}
  on('MergeAudio',b=>{model.mergeAudio=b.value},'onchange')
  const current=model.source?'New':'Free'
  if(editing)$('#sg'+current).setAttribute('aria-pressed','true')
  if(locked){$('#sgSourceTitle').hidden=true;$('#sgSources').hidden=true}
  if(editing&&(current!=='New'||!monitorVideo()||monitorVideo()===model.source))$('#sg'+current).disabled=true
  on('Free',freshFree)
  on('New',()=>monitorVideo()||model.source?fresh(model.source):say(T('请先在监视器中打开视频','Open a video in the monitor first')))
  on('Total',b=>resizeTotal(Math.round(b.valueAsNumber*hz())),'onchange')
  on('Carry',b=>{
   o.carry=b.value;o.anchor=o.carry!=='off'
   if(o.carry==='latent'){
    o.join='latent'
    o.overlap=Math.ceil((o.overlap*24/hz()<5?39:overlap)*hz()/24)
   }else{
    if(o.join==='latent')o.join='smart'
    if(o.carry==='multi'&&!o.overlap)o.overlap=Math.round(hz()*39/24)
    if(o.carry!=='multi')o.prefixNoise=0
   }
   settings()
  },'onchange')
  on('Noise',b=>{if(b.checkValidity()&&b.value)o.prefixNoise=+b.value;else settings()},'onchange')
  on('NativeOverlap',b=>{if(b.checkValidity()&&b.value)o.overlap=Math.ceil(+b.value*hz()/24);settings()},'onchange')
  on('Match',b=>{o.match=+b.value;b.nextElementSibling.textContent=b.value+'%';range(b)},'oninput')
  if($('#sgMatch'))range($('#sgMatch'))
  on('SeamMatch',b=>{o.seamMatch=+b.value;b.nextElementSibling.textContent=b.value+'%';range(b)},'oninput')
  if($('#sgSeamMatch'))range($('#sgSeamMatch'))
  if(model.repairing&&locked)$('#sgPause')?.setAttribute('hidden','')
  on('Repair',()=>action('repair',{index:focus,gap:+$('#sgGap').value,prompt:$('#sgPrompt').value}))
  on('Use',b=>{r.bridge.enabled=b.checked;const cut=$('#sgCut');if(cut)cut.disabled=b.checked},'onchange')
  if($('#sgCut'))$('#sgCut').disabled=!!r.bridge?.enabled
  on('Restore',()=>action('restore',{index:focus}))
  on('Group',b=>{if(b.value===group()?.id)load(group());else if(b.value)return action('open',{id:b.value})},'onchange')
  function changeRate(rate){
   const ratio=rate/hz(),newEnd=Math.round(model.seconds*rate)
   const bounds=rows.map((r,i)=>i===rows.length-1?newEnd:Math.round(r.end*ratio))
   if(!(rate>0&&rate<=1000)||bounds.some((n,i)=>n-(bounds[i-1]||0)<5)){
    settings();throw Error(T('请检查帧率，每段至少需要 5 帧','Check timeline FPS. Each clip needs at least 5 frames.'))
   }
   rows.forEach((r,i)=>{r.at=r.start=bounds[i-1]||0;r.end=bounds[i]})
   o.timelineFps=String(rate)
   o.overlap=latent?Math.ceil(overlap*rate/24):Math.round(o.overlap*ratio)
   step=Math.max(5,Math.round(step*ratio))
   paint()
  }
  on('Timeline',b=>changeRate(b.valueAsNumber),'onchange')
  on('Native',()=>changeRate(+model.sourceRate.toFixed(6)))
  on('Divide',()=>{
   const n=Math.round($('#sgStep').valueAsNumber*hz())
   if(!Number.isFinite(n)||n<5)return say(T('每段至少 5 帧','Minimum 5 frames per clip'))
   step=n;divide()
  })
  on('Length',b=>{
   const n=Math.round(+b.value*hz())
   if(!model.source&&n>=5)return resizeFreeClip(n)
   if(rows.length===1&&n>=5&&n<=total()-5){step=n;divide();return}
   if(focus===rows.length-1)change(focus,r.end-n)
   else change(focus+1,r.at+n)
   paint()
  },'onchange')
  on('HardCut',b=>{r.hardCut=b.checked;paint()},'onchange')
  on('Split',()=>{
   const at=Math.floor((r.at+r.end)/2)
   rows.splice(focus+1,0,{...r,at,start:at,hardCut:false});r.end=at;paint()
  })
  on('Remove',()=>{
   const i=focus||1
   rows[i-1].end=rows[i].end;rows.splice(i,1);focus=i-1;offset=pos(offset);paint()
  })
  on('Prompt',b=>{
   if(editing)r.prompt=b.value
   else r.pendingPrompt=b.value
   refreshCards()
  },'oninput')
  for(const b of panel.querySelectorAll('[data-encoding]'))b.onchange=()=>o[b.dataset.encoding]=b.value
  on('Crf',b=>o.crf=b.valueAsNumber,'onchange')
  on('Join',b=>o.join=b.value,'onchange')
  on('Overlap',b=>{o.overlap=Math.max(1,Math.round(+b.value*hz())||1);b.value=sec(o.overlap);settings()},'onchange')
  on('Retry',()=>{
   if(!cfg.clipImages&&r.pendingImages)return say(T('请重启工作台以启用分段参考图','Restart Workspace to enable clip images'))
   return action('retry',{index:focus,prompt:$('#sgPrompt').value,...(cfg.clipImages?{images:images(r)}:{})})
  })
  on('Version',b=>action('select',{index:focus,version:+b.value}),'onchange')
  on('Cut',b=>r.manual=b.value===''?null:Math.min(0,Math.max(r.start-r.at,Math.round(+b.value))),'onchange')
  on('Seam',()=>watch(true))
  for(const b of panel.querySelectorAll('[data-opt]'))b.onchange=()=>{
   const k=b.dataset.opt;o[k]=k==='overlap'?(b.checked?Math.max(1,Math.round(hz()/2)):0):b.checked
   if(k==='flowColor'&&b.checked&&!cfg.flowColor){
    b.checked=o[k]=false
    say(T('请使用 --install-flow 安装光流组件并重启工作台','Install optical flow with --install-flow and restart Workspace'))
   }
   if(k==='overlap')settings()
  }
 }
 async function submit(dry){
  if(!model||submitting||busy(model))return
  if(dry)return say(T('分段任务入队时自动预检','Clips are checked when queued'))
  returnToClips()
  if(!editing){
   if(model.parts.every(selected))return say(T('全部片段已生成','All clips rendered'))
   return action('resume')
  }
  const clipImages=model.parts.map(images)
  const textOnly=!model.source&&!clipImages.some(files=>files.length)
  if(!cfg.clipImages&&(textOnly||model.parts.some(r=>r.images)))return say(T('请重启工作台以启用分段编辑','Restart Workspace to enable clip editing'))
  const missing=model.parts.findIndex(r=>!r.prompt?.trim())
  if(!d.prompt?.trim()&&missing>=0){
   pick(missing);$('#sgPrompt').focus();return say(T('请填写本段提示词或主提示词','Enter a clip or main prompt'))
  }
  if(!model.parts.every(r=>r.end-r.at>=5))return say(T('每段至少 5 帧','Minimum 5 frames per clip'))
  submitting=true
  try{
   const cutBefore=model.parts.flatMap((r,i)=>i&&r.hardCut?[i]:[])
   await action('start',{...(cfg.clipImages?{clipImages}:{}),textOnly,imageOnly:!model.source&&!textOnly,source:model.source,cutBefore,lengths:model.parts.map(r=>r.end-r.at),prompts:model.parts.map(r=>r.prompt),options:model.options})
  }finally{submitting=false}
 }
 async function open(id,index){
  if(!srPage.hidden)leaveSuper()
  if(id!==group()?.id){
   owner=live.pid
   await action('open',{id})
  }
  load(group())
  if(Number.isInteger(index)&&model.parts[index]){offset=pos(index-1);focus=index;manual=true;paint()}
 }
 function shortcut(id){
  if(previewing())return false
  const v=view.querySelector('article.picked video')
  if(!v)return false
  if(id==='play'){if(v.paused)v.play().catch(()=>{});else v.pause()}
  else if(id==='back'||id==='next'){
   v.pause()
   v.currentTime=Math.min((+v.dataset.hi-1)/hz(),Math.max(+v.dataset.lo/hz(),v.currentTime+(id==='back'?-1:1)/hz()))
  }else if(id==='fullscreen'){
   if(document.fullscreenElement)document.exitFullscreen()
   else v.closest("article").requestFullscreen().catch(()=>{})
  }else return false
  return true
 }
 function promptContext(){
  if(!active()||editor.hidden||!model?.parts[focus])return null
  const row=model.parts[focus]
  const track=editing?d.pro:model.track
  let audio
  if(track?.audioEnd){
   const parts=model.parts.slice(0,focus+1),{carry,overlap,timelineFps}=model.options
   audio={audioFile:track.audioFile,audioStart:track.audioStart,audioEnd:track.audioEnd,
    clip:{lengths:parts.map(r=>r.end-r.at),cuts:parts.flatMap((r,i)=>i&&(r.hardCut||r.scene)?[i]:[]),
     options:{carry,overlap,timelineFps}}}
  }
  return {row,files:images(row),seconds:sec(row.end-row.at),video:model.source,locked:busy(model),
   audio,
   fps:hz(),resize:editing&&!model.source&&!busy(model)?resizeFreeClip:null}
 }
 return {promptContext,addImage,refreshCards,enter,leave(){if(active())setMode(false);else ++request},sync,syncButtons,active,previewing,returnToClips,submit,open,shortcut,source,browse,monitorChanged(file){watchingFilm=!!group()?.result&&file===group().result+'.mp4'}}
})(()=>sync(true))
