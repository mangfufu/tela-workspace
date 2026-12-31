// The source owns playback and audio. Clip the muted output to the picture, excluding letterboxing.
const wipePanel=$('#wipe'), wipeStage=$('#srStage'), wipeVideo=$('#wipeVideo'), wipeArea=$('#wipeArea'), wipeLine=$('#wipeLine')
let wipePos=50,wipeFile='',wipeOptions='',wipeSource='',wipeTick=0
function positionWipe(x){
 wipePos=Math.max(0,Math.min(x,100))
 wipeLine.style.left=wipePos+'%'
 wipeLine.setAttribute('aria-valuenow',Math.round(wipePos))
 updateComparisonClip()
}
function sizeWipe(){
 if(wipePanel.hidden||!srPlayer.videoWidth)return
 wipeStage.classList.toggle('narrow',wipeStage.clientWidth<=425)
 const mode=$('#pairLayout').value,split=mode!=='wipe'
 wipeArea.hidden=split
 const w=$('#wipeView').clientWidth,h=$('#wipeView').clientHeight
 const ratio=Math.min(w/srPlayer.videoWidth/(mode==='horizontal'?2:1),h/srPlayer.videoHeight/(mode==='vertical'?2:1))
 const cellW=w/(mode==='horizontal'?2:1),cellH=h/(mode==='vertical'?2:1)
 const width=srPlayer.videoWidth*ratio*compareZoom.scale,height=srPlayer.videoHeight*ratio*compareZoom.scale
 const dx=mode==='horizontal'?Math.min(width,cellW):0,dy=mode==='vertical'?Math.min(height,cellH):0
 const left=(w-dx-width)/2+compareZoom.x,top=(h-dy-height)/2+compareZoom.y
 const box={inset:'auto',width:width+'px',height:height+'px',left:left+'px',top:top+'px'}
 Object.assign(srPlayer.style,box)
 Object.assign(wipeVideo.style,box,{transform:'none',left:left+dx+'px',top:top+dy+'px'})
 const clip=[Math.max(0,-top),Math.max(0,left+width-cellW),Math.max(0,top+height-cellH),Math.max(0,-left)]
 srPlayer.style.clipPath='inset('+clip.join('px ')+'px)'
 wipeArea.style.width=Math.min(w,width)+'px'
 wipeArea.style.height=Math.min(h,height)+'px'
 wipeArea.style.transform='none'
 if(!split){
  const x=Math.max(0,left),y=Math.max(0,top)
  Object.assign(wipeArea.style,{left:x+'px',top:y+'px',width:(Math.min(w,left+width)-x)+'px',height:(Math.min(h,top+height)-y)+'px'})
 }
 positionWipe(wipePos)
}
const compareZoom={scale:1,x:0,y:0}
function updateComparisonClip(){
 if($('#pairLayout').value!=='wipe'){wipeVideo.style.clipPath=srPlayer.style.clipPath;return}
 const left=parseFloat(wipeArea.style.left||0)+parseFloat(wipeArea.style.width||0)*wipePos/100
 wipeVideo.style.clipPath='inset(0 0 0 '+Math.max(0,left-parseFloat(wipeVideo.style.left||0))+'px)'
}
function paintCompareZoom(){
 const {x,y,scale}=compareZoom
 const images=$('#srImages')
 images.style.setProperty('--image-zoom','translate('+x+'px,'+y+'px) scale('+scale+')')
 const cut=Number($('#srSplit').value)/100*images.clientWidth
 images.style.setProperty('--clip-x',((cut-images.clientWidth/2-x)/scale+images.clientWidth/2)+'px')
 wipeStage.classList.toggle('zoomed',scale>1)
 sizeWipe()
}
function resetCompareZoom(){
 Object.assign(compareZoom,{scale:1,x:0,y:0});paintCompareZoom()
}
function compareSurface(){
 if(!$('#srImages').hidden)return $('#srImages')
 if(!wipePanel.hidden)return $('#wipeView')
}
function comparePoint(e){
 const rect=compareSurface().getBoundingClientRect()
 const layout=wipePanel.hidden?'wipe':$('#pairLayout').value
 const w=rect.width/(layout==='horizontal'?2:1),h=rect.height/(layout==='vertical'?2:1)
 return {w,h,x:(e.clientX-rect.left)%w-w/2,y:(e.clientY-rect.top)%h-h/2}
}
function clampCompare({w,h}){
 const max=(compareZoom.scale-1)/2
 for(const [k,d] of [['x',w],['y',h]])compareZoom[k]=Math.max(-max*d,Math.min(max*d,compareZoom[k]))
 paintCompareZoom()
}
wipeStage.addEventListener('wheel',e=>{
 if(!compareSurface()||!e.deltaY||e.target.closest('#wipeTools'))return
 e.preventDefault()
 const p=comparePoint(e),z=compareZoom
 const delta=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?p.h:1)
 const next=Math.max(1,Math.min(12,z.scale*Math.exp(-Math.max(-400,Math.min(400,delta))*.0018)))
 const k=next/z.scale
 z.x=z.x*k+p.x*(1-k);z.y=z.y*k+p.y*(1-k);z.scale=next
 clampCompare(p)
},{passive:false})
let compareDrag
wipeStage.addEventListener('pointerdown',e=>{
 if(!compareSurface()||!e.isPrimary||e.button!==0||e.target.closest('#wipeTools,#wipeLine'))return
 const split=$('#srSplit'),r=split.getBoundingClientRect()
 if(e.target===split&&Math.abs(e.clientX-r.left-r.width*split.value/100)<16)return
 if(compareZoom.scale<=1)return
 e.preventDefault();e.stopPropagation()
 wipeStage.setPointerCapture(e.pointerId)
 compareDrag={id:e.pointerId,x:e.clientX-compareZoom.x,y:e.clientY-compareZoom.y}
},true)
wipeStage.addEventListener('pointermove',e=>{
 if(compareDrag?.id!==e.pointerId||!compareSurface())return
 compareZoom.x=e.clientX-compareDrag.x;compareZoom.y=e.clientY-compareDrag.y
 clampCompare(comparePoint(e))
})
wipeStage.addEventListener('lostpointercapture',()=>{compareDrag=null})
wipeStage.addEventListener('dblclick',e=>{
 if(compareSurface()&&!e.target.closest('#wipeTools')){e.preventDefault();resetCompareZoom()}
})
$('#srSplit').addEventListener('input',paintCompareZoom)
new MutationObserver(resetCompareZoom).observe($('#srPicture'),{attributes:true,attributeFilter:['src']})
new ResizeObserver(paintCompareZoom).observe(wipeStage)
function wipeLength(){return Math.max(0,Math.min((srPlayer.duration||0)-pairStart,wipeVideo.duration||0))}
function syncWipe(force=false){
 if(wipePanel.hidden||!wipeFile)return
 const t=Math.max(0,srPlayer.currentTime-pairStart),len=wipeLength()
 if(!len)return
 const drift=t-wipeVideo.currentTime
 if(!wipeVideo.seeking&&(force||Math.abs(drift)>.09)&&Math.abs(drift)>.006)wipeVideo.currentTime=Math.min(t,len)
 const rate=srPlayer.playbackRate
 wipeVideo.playbackRate=rate*(Math.abs(drift)>.018?1+Math.sign(drift)*.04:1)
 if(t>=len&&!srPlayer.paused)srPlayer.pause()
 $('#wipeSeek').value=Math.round(Math.min(1,t/len)*10000)
 range($('#wipeSeek'))
 const time=stamp(t).slice(3)+' / '+stamp(len).slice(3)
 if($('#wipeTime').textContent!==time)$('#wipeTime').textContent=time
}
function playWipe(){
 if(wipePanel.hidden||srPlayer.paused||!wipeFile||srPlayer.readyState<2)return
 syncWipe(true)
 wipeVideo.play().catch(e=>{if(e.name!=='AbortError'&&!wipePanel.hidden)srPlayer.pause()})
 cancelAnimationFrame(wipeTick)
 function tick(){
  if(wipePanel.hidden||srPlayer.paused)return
  syncWipe()
  wipeTick=requestAnimationFrame(tick)
 }
 wipeTick=requestAnimationFrame(tick)
}
function wipeControls(){
 $('#wipePlay').innerHTML=icon(srPlayer.paused?'play':'pause')
 syncVolumeControls()
}
function closeWipe(){
 $('#compareFiles').hidden=true
 if(wipePanel.hidden)return
 wipePanel.hidden=true
 cancelAnimationFrame(wipeTick)
 wipeVideo.pause();wipeVideo.removeAttribute('src');wipeVideo.load()
 if(document.fullscreenElement===wipeStage)document.exitFullscreen().catch(()=>{})
 for(const prop of ['clip-path','inset','left','top','width','height'])srPlayer.style.removeProperty(prop)
 srPlayer.controls=true
 wipeStage.classList.remove('comparing')
 resetCompareZoom()
 $('#srCompare').classList.remove('on')
 $('#srCompare').setAttribute('aria-pressed','false')
}
function loadWipe(file,main=false){
 if(!file||!item(file))return
 if(file!==wipeFile)resetCompareZoom()
 wipeFile=file
 $('#wipeSelect').value=file
 if(!main&&srActive!==srSource)showSuper(srSource,srPlayer.currentTime,!srPlayer.paused)
 srPlayer.controls=false
 wipeStage.classList.add('comparing')
 wipePanel.hidden=false
 $('#compareFiles').hidden=main
 updateExport()
 $('#srOriginal').classList.remove('on')
 $('#srResult').classList.remove('on')
 $('#srCompare').classList.add('on')
 $('#srCompare').setAttribute('aria-pressed','true')
 wipeVideo.src=url(item(file))
 positionWipe(wipePos);sizeWipe();wipeControls()
}
function refreshWipe(clips,result){
 const others=clips.filter(m=>m.file!==srSource)
 const enabled=!!srSource&&others.length>0
 $('#srSwitch').hidden=!enabled&&!result
 $('#srCompare').hidden=!enabled
 const key=JSON.stringify([srVersion,srOutput,enabled])
 if(key===wipeOptions)return
 wipeOptions=key
 if(wipeSource!==srSource||!others.some(m=>m.file===wipeFile)){
  wipeFile='';wipeSource=srSource
  closeWipe()
  $('#srOriginal').classList.toggle('on',!!srSource&&srActive===srSource)
 }
 const related=historyJobs().find(j=>j.status==='done'&&j.params?.source===srSource&&isUpscale(j.params)&&others.some(m=>m.file===resultFile(j)))
 const preferred=srOutput||(related&&resultFile(related))||''
 if(wipePanel.hidden)wipeFile=preferred||wipeFile
 opts('#wipeSelect',[['','选择对比视频',true],...others.map(m=>[m.file,m.name])],wipeFile)
 if(!enabled)$('#compareFiles').hidden=true
}
$('#srCompare').onclick=()=>{
 if(srIsImage()){
  const enable=$('#srSplit').hidden
  showSuper(srSource)
  if(enable&&srOutput)pictureCompare(true)
  return
 }
 if(!wipePanel.hidden)return
 if(wipeFile)return loadWipe(wipeFile)
 $('#compareFiles').hidden=false
 const choice=$('#wipeSelect')
 choice.focus()
 try{choice.showPicker()}catch{}
}
$('#wipeSelect').onchange=e=>loadWipe(e.target.value)
wipeVideo.onloadedmetadata=()=>{syncWipe(true);playWipe()}
wipeVideo.onerror=()=>{
 if(wipePanel.hidden)return
 if(pairActive)return closePair(),say(uiText('无法播放对比视频'))
 closeWipe();$('#srOriginal').classList.add('on');say('无法播放对比视频')
}
srPlayer.addEventListener('loadedmetadata',()=>{sizeWipe();syncWipe(true)})
srPlayer.addEventListener('seeked',()=>syncWipe(true))
srPlayer.addEventListener('playing',playWipe)
srPlayer.addEventListener('waiting',()=>{cancelAnimationFrame(wipeTick);wipeVideo.pause()})
srPlayer.addEventListener('pause',()=>{wipeVideo.pause();syncWipe(true)})
for(const ev of ['play','pause','volumechange'])srPlayer.addEventListener(ev,wipeControls)
$('#wipeFull').innerHTML=icon('expand')
$('#wipeFull').onclick=()=>document.fullscreenElement?document.exitFullscreen():wipeStage.requestFullscreen()
$('#wipePlay').onclick=()=>{
 if(!srPlayer.paused)return srPlayer.pause()
 if(srPlayer.currentTime-pairStart>=wipeLength()-.001)srPlayer.currentTime=pairStart
 srPlayer.play().catch(()=>{})
}
$('#wipeSeek').oninput=e=>{srPlayer.currentTime=pairStart+wipeLength()*e.target.value/10000;syncWipe(true)}
function dragWipe(e){
 const rect=wipeArea.getBoundingClientRect()
 if(rect.width)positionWipe(100*(e.clientX-rect.left)/rect.width)
}
wipeArea.onpointerdown=e=>{
 if(e.button!==0)return
 wipeArea.setPointerCapture(e.pointerId);wipeLine.focus({preventScroll:true});dragWipe(e)
}
wipeArea.onpointermove=e=>{if(wipeArea.hasPointerCapture(e.pointerId))dragWipe(e)}
wipeLine.onkeydown=e=>{
 const next={ArrowLeft:wipePos-2,ArrowRight:wipePos+2,Home:0,End:100}[e.key]
 if(next===undefined)return
 e.preventDefault();e.stopPropagation();positionWipe(next)
}

// Both monitors share the same decoder pair, transport and layout.
const pairHome=wipeStage.parentNode,mainMonitor=$('.monitor')
let pairActive=false,pairProject='',pairStart=0,exporting=false
function pairMatch(file){
 const task=historyJobs().find(j=>resultFile(j)===file)
 const id=task?.assembly||task?.segment?.group
 const group=id&&[live.project.segments,...(live.project.segmentArchive||[])].find(g=>g?.id===id)
 const params=task?.params
 const original=group?.source||(['dub','extend'].includes(params?.mode)?params.source:params?.refs?.find(r=>r.type==='video')?.file)
 return {task,original,start:(group?.parts?.[task?.segment?.index]?.start||0)/(timelineRate(group?.options?.timelineFps))}
}
function pairClips(){
 return [...mediaIndex.values()].filter(m=>m.type==='video')
}
/* exported syncPair */
function syncPair(){
 if(!live)return
 const disabled=item(showing)?.type!=='video'||usesSamplingMonitor(live.running)||pairClips().length<2
 $('#videoCompare').disabled=disabled||!!(window.segmentsUI?.active()&&!window.segmentsUI.previewing())
 window.segmentsUI?.syncButtons()
 if(pairActive&&(disabled||live.pid!==pairProject||!item(wipeFile)||!item($('#pairOriginal').value)))closePair()
}
function closePair(){
 if(!pairActive)return
 pairActive=false;pairStart=0
 closeWipe()
 srPlayer.pause();srPlayer.removeAttribute('src');srPlayer.load()
 wipeFile=wipeSource=wipeOptions=''
 pairHome.append(wipeStage)
 mainMonitor.classList.remove('pairing')
 $('#videoPair').hidden=true
 $('#videoCompare').setAttribute('aria-pressed','false')
 window.segmentsUI?.syncButtons()
}
function setPair(original,output){
 const choices=pairClips().map(m=>[m.file,m.name])
 opts('#pairOriginal',choices,original)
 opts('#pairOutput',choices.filter(([file])=>file!==original),output)
 const match=pairMatch(output)
 pairStart=match.original===original?match.start:0
 srPlayer.onloadedmetadata=null
 srPlayer.hidden=false;$('#srBrowse').hidden=true
 srPlayer.pause();wipeVideo.pause()
 srPlayer.src=url(item(original))
 if(pairStart)srPlayer.currentTime=pairStart
 loadWipe(output,true)
}
$('#videoCompare').onclick=()=>{
 if(pairActive)return closePair()
 const clips=pairClips().map(m=>m.file)
 const other=f=>clips.includes(f)&&f!==showing
 if(!clips.includes(showing)||clips.length<2)return
 const match=pairMatch(showing)
 if(other(match.original))return openPair(match.original,showing)
 if(match.task){
  const file=showing,pid=live.pid
  modal(englishUI?'Choose a video to compare':'选择对比视频','<select id="compareWith" style="width:100%"></select>',true)
  opts('#compareWith',[['',englishUI?'Select a video':'请选择视频',true],...clips.filter(other).map(f=>[f,item(f).name])],'')
  $('#compareWith').onchange=e=>{
   closeDlg()
   if(pid===live.pid&&file===showing&&item(e.target.value)&&!$('#videoCompare').disabled)openPair(e.target.value,file)
  }
  return
 }
 const output=clips.find(f=>other(f)&&!pairMatch(f).task?.segment&&pairMatch(f).original===showing)
 openPair(showing,output||clips.find(other))
}
function openPair(original,output){
 moving()?.pause()
 pairActive=true;pairProject=live.pid
 mainMonitor.classList.add('pairing')
 $('#videoPair').hidden=false
 $('#videoCompare').setAttribute('aria-pressed','true')
 window.segmentsUI?.syncButtons()
 mainMonitor.append(wipeStage)
 setPair(original,output)
}
$('#pairOriginal').onchange=e=>{
 const f=e.target.value
 setPair(f,f===wipeFile?pairClips().find(m=>m.file!==f).file:wipeFile)
}
$('#pairOutput').onchange=e=>setPair($('#pairOriginal').value,e.target.value)
function updateExport(){
 const b=$('#pairExport')
 b.disabled=exporting
 b.textContent=uiText(exporting?'导出中':'导出')
}
$('#pairLayout').onchange=()=>{resetCompareZoom();updateExport()}
let pairEncoding={codec:'libx264',preset:'veryfast',crf:17,pixel:'yuv420p',fps:'source'}
$('#pairEncoding').onclick=()=>{
 const tr=(zh,en)=>englishUI?en:zh
 const select=(name,label,items)=>'<label class="opPath">'+label+'<select name="'+name+'">'+items.map(v=>'<option'+(pairEncoding[name]===v?' selected':'')+'>'+v+'</option>').join('')+'</select></label>'
 modal(tr('导出设置','Export settings'),'<form id="compareOptions">'+
  select('codec',tr('编码器','Encoder'),['libx264','libx265'])+
  select('preset',tr('编码预设','Preset'),['ultrafast','veryfast','fast','medium','slow','veryslow'])+
  select('pixel',tr('像素格式','Pixel format'),['yuv420p','yuv444p'])+
  '<label class="opPath">CRF<input type="number" name="crf" min="0" max="51" value="'+pairEncoding.crf+'" required></label>'+
  '<label class="opPath">'+tr('帧率','FPS')+'<input type="number" name="fps" min="0.001" max="1000" step="any" placeholder="'+tr('沿用结果帧率','Match output')+'" value="'+(pairEncoding.fps==='source'?'':pairEncoding.fps)+'"></label>'+
  '<div class="opFooter"><button class="linebtn" type="submit">'+tr('应用','Apply')+'</button></div></form>',true)
 $('#compareOptions').onsubmit=e=>{
  e.preventDefault()
  const v=Object.fromEntries(new FormData(e.target))
  pairEncoding={...v,fps:v.fps||'source',crf:Number(v.crf)}
  closeDlg()
 }
}
$('#pairExport').onclick=safe(async()=>{
 const layout=$('#pairLayout').value
 if(exporting||wipePanel.hidden)return
 const body=JSON.stringify({pid:live.pid,original:pairActive?$('#pairOriginal').value:srSource,output:wipeFile,layout,wipePos,start:pairStart,encoding:pairEncoding})
 const suggestedName=(englishUI?'Comparison-':'对比-')+$('#pairLayout').selectedOptions[0].text+'.mp4'
 exporting=true;updateExport()
 try{
  const handle=await window.showSaveFilePicker?.({suggestedName,types:[{description:'MP4',accept:{'video/mp4':['.mp4']}}]})
  const response=await fetch('/api/compare-export',{method:'POST',headers:{'X-Local-UI':key,'Content-Type':'application/json'},body})
  if(response.status===404)throw Error(englishUI?'Restart the workspace service to enable export':'请重启工作台服务以启用对比导出')
  if(response.status===403)throw Error(uiText('服务已重启，请刷新工作台'))
  if(!response.ok)throw Error((await response.json()).error)
  if(handle)await response.body.pipeTo(await handle.createWritable())
  else{
   const a=document.createElement('a')
   a.href=URL.createObjectURL(await response.blob());a.download=suggestedName;a.click()
   setTimeout(()=>URL.revokeObjectURL(a.href),60000)
  }
  say(englishUI?'Comparison exported':'对比视频已导出')
 }catch(e){if(e.name!=='AbortError')throw e}
 finally{exporting=false;updateExport()}
})
