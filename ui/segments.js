// The segment monitor is independent of the normal viewer and draft.
window.segmentsUI=(()=>{
 const view=$('#segmentsView'),panel=$('#segmentsPanel'),toggle=$('#segmentsToggle')
 const film=$('#sgWatch'),windows=$('#windowSettings')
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
 const pos=i=>Math.max(0,Math.min(i,model.parts.length-3))
 const playSrc=(src,lo,hi)=>'<video playsinline preload="auto" controls data-lo="'+lo+'" data-hi="'+hi+'" src="'+esc(src)+'#t='+sec(lo)+','+sec(hi)+'"></video>'
 film.textContent=T('成片','Film')
 film.onclick=()=>watch(false)
 windows.textContent=T('分窗融合','Windowing')
 windows.onclick=()=>{
  window.closePair?.()
  if(active())browse()
  if(body.classList.contains('noRight')||body.classList.contains('focus'))$('#openRightPanel').click()
  showInspector('shotTab')
  $('#shotPanel').scrollTop=0
  $('#shot-window-frames')?.focus({preventScroll:true})
 }
 let loopController,watchingFilm=false
 const levels=new Map()
 function source(){
  return active()&&owner===live.pid?model?.source:''
 }
 function bindSource(){
  const file=source()
  if(!file||!item(file))return say(T('找不到分段源视频','Source video unavailable'))
  if(!matchingModels('ref').some(f=>f.id===d.dit))return say(T('分段需要支持全能参考的主模型','Select a reference-capable model for segments'))
  const list=d.refs.slice(),at=list.findIndex(r=>r.type==='video')
  if(!list.some(r=>r.file===file))list.splice(at<0?list.length:at,0,{file,type:'video'})
  const pro={...d.pro}
  if(pro.refs)pro.refs=pro.refs.filter(r=>list.some(a=>a.file===r.file))
  set({refs:list,mode:'ref',pro},true)
  syncSource()
 }
 function syncSource(){
  const b=$('#sgAddRef')
  if(!b)return
  b.hidden=!source()
  const videos=d.refs.filter(r=>r.type==='video')
  b.disabled=d.mode==='ref'&&videos.some(r=>r.file===source())
  b.textContent=b.disabled?T('已加入参考','In references'):T('加入参考','Add to references')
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
  const sampling=usesSamplingMonitor(live.running)
  toggle.disabled=!(still()||active()||monitorVideo()||latestVideo()||g||(owner===live.pid&&model))
  film.disabled=sampling||!result||!item(result)
  film.setAttribute('aria-pressed',String(!active()&&!film.disabled&&$('#videoPair').hidden&&showing===result))
  windows.disabled=!cfg.studio.groups['长视频']?.length
 }
 function setMode(on){
  if(on)window.closePair?.()
  loopController?.abort()
  view.hidden=!on
  refs()
  window.syncPair?.()
  toggle.classList.toggle('on',on)
  toggle.setAttribute('aria-pressed',String(on))
  $('#segmentsTab').hidden=!on
  document.body.classList.toggle('segmentMode',on)
  if(on){moving()?.pause();showInspector('segmentsTab')}
  $('#cmd').disabled=on
  $('#run').disabled=on&&busy(model)
  if(!on){
   ++request
   view.replaceChildren()
   if(!panel.hidden)showInspector('genTab')
  }
 }
 async function fresh(fallback=''){
  const source=monitorVideo()||fallback,pid=live.pid,id=++request
  if(!source&&still())return freshImages()
  if(!source)return say(T('请先在监视器打开视频','Open a video in the monitor first'))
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
 function freshImages(){
  if(!still())return say(T('请先选择参考图','Select a reference image'))
  if(!d.refs.some(r=>r.type==='image'))set({refs:[...d.refs,{file:still(),type:'image'}],mode:'ref'},true)
  owner=live.pid;step=120
  const frames=Math.max(5,Number(d.frames)||240)
  model={source:'',seconds:frames/24,options:defaults(),parts:[{at:0,end:frames}]}
  editing=true;manual=false;focus=offset=0
  setMode(true);divide()
 }
 function divide(){
  const n=total(),rows=[]
  for(let at=0;at<n;){
   let end=Math.min(at+step,n)
   if(n-end<5)end=n
   rows.push({at,start:at,end,prompt:''});at=end
  }
  model.parts=rows;focus=offset=0;paint()
 }
 function load(g){
  model=structuredClone(g);owner=live.pid;editing=false;manual=false
  focus=g.index||0;offset=pos(focus-2)
  stamp=JSON.stringify(g)
  setMode(true);paint()
 }
 toggle.onclick=safe(async()=>{
  if(active())return setMode(false)
  if(!monitorVideo()&&still()&&!busy(group())&&!(owner===live.pid&&model)&&!group())return freshImages()
  if(!monitorVideo()&&!busy(group())&&latestVideo()&&latestVideo()!==group()?.result+'.mp4'&&!(editing&&owner===live.pid)){
   return fresh(latestVideo())
  }
  if(owner===live.pid&&model&&!busy(group())&&!monitorVideo()){
   setMode(true);paint();sync();return
  }
  if(watchingFilm&&group()?.result&&showing===group().result+'.mp4'&&model?.id===group().id&&!editing&&stamp===JSON.stringify(group())){
   setMode(true);paint();return
  }
  if(owner===live.pid&&editing&&model?.source===monitorVideo()&&!busy(group())){setMode(true);paint();return}
  if(group()&&(busy(group())||!monitorVideo()||group().source===monitorVideo()||(watchingFilm&&showing===group().result+'.mp4')))load(group())
  else await fresh()
 })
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
   if(finished&&!film.disabled&&!busy(g))return watch(false)
   paint()
  }
  const label=$('#sgProgress')
  if(label&&model.task&&live.running?.id===model.task)label.textContent=live.running.stage
  mirror()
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
  const fix=i&&key&&selected(model.parts[i-1])&&!busy(model)?'<button data-join="'+i+'">'+(r.bridge?T('预览修复','Preview fix'):T('接缝','Join'))+'</button>':''
  const status=isRunning?'<span id="sgProgress">'+T('生成中','Rendering')+'</span>':old?T('上段已变更','Previous take changed'):r.scene?T('转场','Scene cut'):key?'V'+(r.selected+1):empty?T('待生成','Pending'):T('原片','Source')
  return '<article data-index="'+i+'" class="'+(i===focus?'picked ':'')+(isRunning?'rendering':'')+'"><header><b>'+String(i+1).padStart(2,'0')+'</b>'+fix+'<span>'+Number(sec(r.end-r.at).toFixed(2))+' s</span><span class="fill"></span>'+status+'</header><div>'+(empty?(still()?'<img alt="" src="'+esc(url({file:still()}))+'">':''):playSrc(src,from,from+r.end-r.at))+(isRunning?'<img id="sgPreview" hidden alt="">':'')+'</div></article>'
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
  manual=true;offset=next;focus=Math.max(offset,Math.min(offset+2,focus));paint()
 }
 function pick(i){
  focus=i;manual=true
  if(i<offset||i>offset+2)offset=pos(i-1)
  for(const a of view.querySelectorAll('article'))a.classList.toggle('picked',+a.dataset.index===i)
  $('#sgRuler').innerHTML=ruler();alignCuts();settings()
 }
 function paint(){
  const rows=model.parts,count=rows.length,locked=busy(model),ready=rows.every(selected)
  $('#run').disabled=locked
  const completed=rows.filter(selected).length
  view.innerHTML='<div id="sgStrip">'+button('Prev','‹',!offset)+rows.slice(offset,offset+3).map((r,i)=>card(r,i+offset)).join('')+button('Next','›',offset+3>=count)+'</div><div id="sgRuler">'+ruler()+'</div><footer><span>'+completed+' / '+count+'</span><span>'+Number(sec(total()).toFixed(2))+' s</span><span class="fill"></span>'+
    button('AddRef',T('加入参考','Add to references'))+
    button('Locate',T('定位当前段','Go to active clip'),!locked||model.status==='merging')+
    (locked?(model.status==='merging'?T('合成中','Merging'):model.stop?button('Cancel',T('正在停止','Stopping'),true):button('Pause',model.pause?T('继续','Resume'):T('本段后暂停','Pause after clip'))+button('Cancel',T('停止','Stop'))):
     editing?button('Start',T('生成全部','Render all')):(!ready?button('Resume',T('继续生成','Resume')):'')+
     button('Merge',T('合成','Merge'),!ready))+'</footer>'
  for(const v of view.querySelectorAll('video'))clipPlayer(v)
  alignCuts()
  for(const a of view.querySelectorAll('article'))a.onpointerdown=()=>pick(+a.dataset.index)
  const on=(id,fn)=>{const b=$('#sg'+id);if(b)b.onclick=safe(fn)}
  for(const b of view.querySelectorAll('[data-join]'))b.onclick=()=>{
   pick(+b.dataset.join)
   showInspector('segmentsTab')
   const target=$('#sgBridge')||$('#sgRepair')
   target?.scrollIntoView({block:'center'})
   target?.focus()
  }
  on('Prev',()=>navigate(-1));on('Next',()=>navigate(1))
  on('Locate',()=>{manual=false;focus=model.index;offset=pos(focus-1);paint()})
  on('AddRef',bindSource);syncSource()
  on('Pause',()=>action(model.pause?'resume':'pause'));on('Cancel',()=>action('cancel'))
  on('Start',()=>submit(false));on('Resume',()=>action('resume'))
  on('Merge',()=>action('merge',{join:model.options.join,options:model.options,bridges:rows.filter(r=>r.bridge?.enabled).map(r=>r.bridge.id),cuts:rows.map(r=>r.manual??null)}))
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
  settings();mirror()
 }
 let wheelAt=0
 view.addEventListener('wheel',e=>{
  e.preventDefault()
  if(Date.now()-wheelAt<220)return
  wheelAt=Date.now();navigate(Math.sign(e.deltaY||e.deltaX))
 },{passive:false})
 function watch(seam){
  const g=group(),file=seam?g?.result&&g.result+'.mp4':filmTarget()
  if(!file||!item(file))return
  window.closePair?.()
  if(active())setMode(false)
  preview(file,true)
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
 function settings(){
  const rows=model.parts,r=rows[focus],o=model.options,locked=busy(model),take=selected(r)
  const row=(text,control)=>'<label><span>'+text+'</span>'+control+'</label>'
  const num=(id,n)=>'<input id="sg'+id+'" type="number" step="any" value="'+n+'">'
  const box=(k,text)=>row(text,'<input type="checkbox" data-opt="'+k+'"'+checked(o[k])+'>')
  const enc=(k,label,values)=>row(label,'<select data-encoding="'+k+'">'+values.filter(v=>v!=='source'||model.source).map(v=>'<option value="'+v+'"'+(String(o[k]??defaults()[k])===v?' selected':'')+'>'+(v==='source'?T('原片','Source'):v)+'</option>').join('')+'</select>')
  const archive=[group(),...(live.project.segmentArchive||[])].filter(Boolean)
  const choices=archive.map(g=>'<option value="'+esc(g.id)+'"'+(g.id===model.id?' selected':'')+'>'+esc(g.source?item(g.source)?.name||g.source:T('图片参考','Image references'))+' ('+g.parts.length+') '+new Date(g.began*1000).toLocaleTimeString()+'</option>').join('')
  const joins=['smart','direct','fade'].map((k,i)=>'<option value="'+k+'"'+(k===o.join?' selected':'')+'>'+[T('智能切点','Smart cut'),T('直接拼接','Direct'),T('叠化','Dissolve')][i]+'</option>').join('')
  panel.innerHTML=(model.error?'<p role="alert">'+esc(model.error)+'</p>':'')+
   (choices?'<div><select id="sgGroup"'+disabled(locked)+'>'+(editing?'<option value="">'+T('新分段','New sequence')+'</option>':'')+choices+'</select></div>':'')+
   (monitorVideo()&&monitorVideo()!==model.source?button('New',T('用监视器视频新建分段','Split monitor video'),locked):!editing?button('New',T('新分段','New'),locked):'')+
   '<fieldset'+disabled(locked)+'>'+
   (still()&&(!editing||model.source)?button('Images',T('用参考图新建分段','New from images')):'')+
   (editing&&!model.source?row(T('总时长（秒）','Total seconds'),num('Total',sec(total()))):'')+
   (editing?row(T('分段帧率','Timeline FPS'),num('Timeline',hz())+(model.sourceRate>0&&model.sourceRate<=1000?button('Native',T('原片','Source')):'')):row(T('分段帧率','Timeline FPS'),String(hz())))+
   (editing?'<div>'+num('Step',sec(step))+button('Divide',T('按秒均分','Split by seconds'))+'</div>':'')+
   '<div><b>'+T('片段 ','Clip ')+(focus+1)+'</b><span class="fill"></span>'+sec(r.at)+' – '+sec(r.end)+' s</div>'+
   (editing?row(T('时长（秒）','Seconds'),num('Length',sec(r.end-r.at)))+
   '<div>'+button('Split',T('拆分','Split'),r.end-r.at<10)+button('Remove',T('移除切点','Remove cut'),rows.length<2)+'</div>':'')+
   '<label for="sgPrompt">'+T('本段提示词','Clip prompt')+'</label><textarea id="sgPrompt" rows="4" aria-describedby="sgHint">'+esc(r.pendingPrompt??(locked&&model.status!=='merging'&&!model.repairing&&model.index===focus?r.prompt||d.prompt:take?.prompt??r.prompt))+'</textarea><span id="sgHint">'+T('留空时沿用主提示词','Leave blank to use the main prompt')+'</span>'+
   (!editing?'<div>'+(take?'<select id="sgVersion">'+r.versions.map((v,i)=>'<option value="'+i+'"'+(i===r.selected?' selected':'')+'>V'+(i+1)+'</option>').join('')+'</select><a download href="/clip/'+esc(take.id)+'.mp4">'+icon('download')+'</a>':'')+button('Retry',T('重新生成','Retry'))+'</div>':'')+
   (editing?'<hr>'+row(T('衔接方式','Continuity'),'<select id="sgCarry">'+['off','single','multi'].map((k,i)=>'<option value="'+k+'"'+(o.carry===k?' selected':'')+'>'+[T('独立生成','Independent'),T('单帧锚定','First frame'),T('多帧续写','Multi-frame')][i]+'</option>').join('')+'</select>')+(model.source?box('scenes',T('识别转场','Detect cuts')):'')+box('overlap',T('重叠生成','Overlap'))+
    (o.overlap?row(T('重叠秒数','Overlap (s)'),num('Overlap',sec(o.overlap))):'')+box('auto',T('自动合成','Auto merge')):'')+
   (editing&&o.carry==='multi'?'<small>'+T('按 24 fps 对齐，最多使用重叠区内的 ','At 24 fps, use up to ')+(o.overlap*24/hz()>=5?5+17*Math.floor((o.overlap*24/hz()-5)/17):1)+T(' 帧。少于 5 帧时使用单帧。',' frames. Below 5 frames, use one frame.')+'</small>':'')+
   (!editing&&focus&&take&&selected(rows[focus-1])?'<hr><b>'+T('接缝 ','Join ')+focus+' → '+(focus+1)+'</b>'+
    row(T('修复范围','Repair span'),'<select id="sgGap">'+[12,29,46,63].map(n=>'<option value="'+n+'"'+(n===(r.bridge?.gap??29)?' selected':'')+'>'+n+T(' 帧',' frames')+' ('+(n/24).toFixed(2)+' s)</option>').join('')+'</select>')+
    button('Repair',T('双向修复','Repair join'))+'<small>'+T('使用上段结尾和本段开头重新生成过渡，保留原音轨。','Generate a transition using both clips. Keep original audio.')+'</small>'+
    (r.bridge?'<video id="sgBridge" controls loop playsinline preload="metadata" style="width:100%;max-height:30vh" src="/clip/'+esc(r.bridge.id)+'.mp4"></video>'+
    row(T('合成时使用修复','Apply on merge'),'<input type="checkbox" id="sgUse"'+checked(r.bridge.enabled)+'>')+button('Restore',T('移除修复','Discard repair')):''):'')+
   '<hr>'+row(T('合成方式','Join'),'<select id="sgJoin">'+joins+'</select>')+
   (o.overlap||rows.some(part=>part.bridge)?row(T('颜色匹配','Color match'),'<input type="range" id="sgMatch" min="0" max="100" value="'+(o.match??0)+'"><output>'+(o.match??0)+'%</output>'):'')+
   (rows.length>1?row(T('接缝校色','Seam correction'),'<input type="range" id="sgSeamMatch" min="0" max="100" value="'+(o.seamMatch??100)+'"><output>'+(o.seamMatch??100)+'%</output>'):'')+
   (rows.length>1?box('flowColor',T('光流局部校色','Motion-guided color')):'')+
   enc('fps',T('成片帧率','Output FPS'),['source','23.976','24','25','29.97','30','48','50','59.94','60','120'])+
   enc('codec',T('编码器','Encoder'),['libx264','libx265'])+
   enc('preset',T('编码预设','Preset'),['ultrafast','veryfast','fast','medium','slow','veryslow'])+
   row('CRF',num('Crf',o.crf??16))+enc('pixel',T('像素格式','Pixel format'),['yuv420p','yuv444p'])+
   (!editing&&focus&&r.start<r.at?row(T('切点偏移（帧）','Offset (frames)'),'<input type="number" min="'+(r.start-r.at)+'" max="0" id="sgCut" placeholder="'+(r.cut??T('自动','Auto'))+'" value="'+(r.manual??'')+'">'):'')+
   (model.result&&focus?button('Seam',T('循环预览接点','Loop join')):'')+'</fieldset>'
  const on=(id,fn,event='onclick')=>{const b=$('#sg'+id);if(b)b[event]=safe(()=>fn(b))}
  on('Images',freshImages)
  on('New',()=>!model.source&&!monitorVideo()?freshImages():fresh(model.source))
  on('Total',b=>{const n=Math.round(b.valueAsNumber*hz());if(n>=5){model.seconds=n/hz();rows.at(-1).end=n;divide()}else settings()},'onchange')
  on('Carry',b=>{o.carry=b.value;o.anchor=o.carry!=='off';if(o.carry==='multi'&&!o.overlap)o.overlap=Math.round(hz()*39/24);settings()},'onchange')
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
   o.overlap=Math.round(o.overlap*ratio)
   step=Math.max(5,Math.round(step*ratio))
   paint()
  }
  on('Timeline',b=>changeRate(b.valueAsNumber),'onchange')
  on('Native',()=>changeRate(+model.sourceRate.toFixed(6)))
  on('Divide',()=>{step=Math.max(5,Math.round(+$('#sgStep').value*hz())||5);divide()})
  on('Length',b=>{
   const n=Math.round(+b.value*hz())
   if(rows.length===1&&n>=5&&n<=total()-5){step=n;divide();return}
   if(focus===rows.length-1)change(focus,r.end-n)
   else change(focus+1,r.at+n)
   paint()
  },'onchange')
  on('Split',()=>{
   const at=Math.floor((r.at+r.end)/2)
   rows.splice(focus+1,0,{...r,at,start:at});r.end=at;paint()
  })
  on('Remove',()=>{
   const i=focus||1
   rows[i-1].end=rows[i].end;rows.splice(i,1);focus=i-1;offset=pos(offset);paint()
  })
  on('Prompt',b=>{if(editing)r.prompt=b.value;else r.pendingPrompt=b.value},'oninput')
  for(const b of panel.querySelectorAll('[data-encoding]'))b.onchange=()=>o[b.dataset.encoding]=b.value
  on('Crf',b=>o.crf=b.valueAsNumber,'onchange')
  on('Join',b=>o.join=b.value,'onchange')
  on('Overlap',b=>{o.overlap=Math.max(1,Math.round(+b.value*hz())||1);b.value=sec(o.overlap);settings()},'onchange')
  on('Retry',()=>action('retry',{index:focus,prompt:$('#sgPrompt').value}))
  on('Version',b=>action('select',{index:focus,version:+b.value}),'onchange')
  on('Cut',b=>r.manual=b.value===''?null:Math.min(0,Math.max(r.start-r.at,Math.round(+b.value))),'onchange')
  on('Seam',()=>watch(true))
  for(const b of panel.querySelectorAll('[data-opt]'))b.onchange=()=>{
   const k=b.dataset.opt;o[k]=k==='overlap'?(b.checked?Math.max(1,Math.round(hz()/2)):0):b.checked
   if(k==='flowColor'&&b.checked&&!cfg.flowColor){
    b.checked=o[k]=false
    say(T('请运行启动脚本并加上 --install-flow，然后重启工作台','Run the launcher with --install-flow and restart the workspace'))
   }
   if(k==='overlap')settings()
  }
 }
 async function submit(dry){
  if(!model||submitting||busy(model))return
  if(dry)return say(T('各段会在入队前单独预检','Each clip is checked before queuing'))
  if(!editing){
   if(model.parts.every(selected))return say(T('请选择片段重试或新建分段','Retry a clip or start a new sequence'))
   return action('resume')
  }
  if(!d.prompt?.trim()&&model.parts.some(r=>!r.prompt.trim()))return $('#prompt').focus(),say(T('请输入提示词','Enter a prompt'))
  if(!model.parts.every(r=>r.end-r.at>=5))return say(T('请检查片段时长','Check clip lengths'))
  submitting=true
  try{
   await action('start',{imageOnly:!model.source,source:model.source,lengths:model.parts.map(r=>r.end-r.at),prompts:model.parts.map(r=>r.prompt),options:model.options})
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
 return {leave(){if(active())setMode(false)},sync,syncButtons,active,submit,open,shortcut,source,browse,monitorChanged(file){watchingFilm=!!group()?.result&&file===group().result+'.mp4'}}
})()
