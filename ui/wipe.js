// The source owns playback and audio. Clip the muted output to the picture, excluding letterboxing.
const wipePanel=$('#wipe'), wipeStage=$('#srStage'), wipeVideo=$('#wipeVideo'), wipeArea=$('#wipeArea'), wipeLine=$('#wipeLine')
let wipePos=50,wipeFile='',wipeOptions='',wipeSource='',wipeTick=0
function positionWipe(x){
 wipePos=Math.max(0,Math.min(x,100))
 wipeLine.style.left=wipePos+'%'
 wipeLine.setAttribute('aria-valuenow',Math.round(wipePos))
 wipeVideo.style.clipPath=$('#pairLayout').value==='wipe'?'inset(0 0 0 '+wipePos+'%)':'none'
}
function sizeWipe(){
 if(wipePanel.hidden||!srPlayer.videoWidth)return
 wipeStage.classList.toggle('narrow',wipeStage.clientWidth<=425)
 const mode=$('#pairLayout').value,split=mode!=='wipe'
 wipeArea.hidden=split
 positionWipe(wipePos)
 const w=$('#wipeView').clientWidth,h=$('#wipeView').clientHeight
 const ratio=Math.min(w/srPlayer.videoWidth/(mode==='horizontal'?2:1),h/srPlayer.videoHeight/(mode==='vertical'?2:1))
 const width=srPlayer.videoWidth*ratio,height=srPlayer.videoHeight*ratio
 const x=mode==='horizontal'?width/2:0,y=mode==='vertical'?height/2:0
 Object.assign(srPlayer.style,{inset:'auto',width:width+'px',height:height+'px',left:((w-width)/2-x)+'px',top:((h-height)/2-y)+'px'})
 wipeVideo.style.transform='translate('+x+'px,'+y+'px)'
 for(const el of [wipeArea,wipeVideo]){
  el.style.width=srPlayer.videoWidth*ratio+'px'
  el.style.height=srPlayer.videoHeight*ratio+'px'
 }
}
new ResizeObserver(sizeWipe).observe(wipeStage)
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
 for(const prop of ['inset','left','top','width','height'])srPlayer.style.removeProperty(prop)
 srPlayer.controls=true
 wipeStage.classList.remove('comparing')
 $('#srCompare').classList.remove('on')
 $('#srCompare').setAttribute('aria-pressed','false')
}
function loadWipe(file,main=false){
 if(!file||!item(file))return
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
 const original=group?.source||params?.refs?.find(r=>r.type==='video')?.file||params?.source
 return {original,start:(group?.parts?.[task?.segment?.index]?.start||0)/24}
}
function pairClips(){
 return [...mediaIndex.values()].filter(isMp4)
}
/* exported syncPair */
function syncPair(){
 if(!live)return
 const disabled=!isMp4(item(showing))||usesSamplingMonitor(live.running)||pairClips().length<2
 $('#videoCompare').hidden=disabled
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
 const output=clips.find(f=>other(f)&&pairMatch(f).original===showing)
 const ref=d.refs.find(r=>r.type==='video'&&other(r.file))?.file
 const original=other(match.original)?match.original:output?showing:ref||showing
 moving()?.pause()
 pairActive=true;pairProject=live.pid
 mainMonitor.classList.add('pairing')
 $('#videoPair').hidden=false
 $('#videoCompare').setAttribute('aria-pressed','true')
 mainMonitor.append(wipeStage)
 setPair(original,original===showing?output||clips.find(other):showing)
}
$('#pairOriginal').onchange=e=>{
 const f=e.target.value
 setPair(f,f===wipeFile?pairClips().find(m=>m.file!==f).file:wipeFile)
}
$('#pairOutput').onchange=e=>setPair($('#pairOriginal').value,e.target.value)
function updateExport(){
 const b=$('#pairExport'),wipe=$('#pairLayout').value==='wipe'
 b.disabled=exporting||wipe
 b.title=wipe?(englishUI?'Choose side by side or stacked to export':'选择并排或竖排后导出'):''
 b.textContent=uiText(exporting?'导出中':'导出')
}
$('#pairLayout').onchange=()=>{sizeWipe();updateExport()}
$('#pairExport').onclick=safe(async()=>{
 const layout=$('#pairLayout').value
 if(exporting||layout==='wipe'||wipePanel.hidden)return
 const body=JSON.stringify({pid:live.pid,original:pairActive?$('#pairOriginal').value:srSource,output:wipeFile,layout,start:pairStart})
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
