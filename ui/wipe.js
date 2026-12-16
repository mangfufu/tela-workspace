// The source owns playback and audio. Clip the muted output to the picture, excluding letterboxing.
const wipePanel=$('#wipe'), wipeStage=$('#srStage'), wipeVideo=$('#wipeVideo'), wipeArea=$('#wipeArea'), wipeLine=$('#wipeLine')
let wipePos=50,wipeFile='',wipeOptions='',wipeSource='',wipeTick=0
function positionWipe(x){
 wipePos=Math.max(0,Math.min(x,100))
 wipeLine.style.left=wipePos+'%'
 wipeLine.setAttribute('aria-valuenow',Math.round(wipePos))
 wipeVideo.style.clipPath='inset(0 0 0 '+wipePos+'%)'
}
function sizeWipe(){
 if(wipePanel.hidden||!srPlayer.videoWidth)return
 const ratio=Math.min(srPlayer.clientWidth/srPlayer.videoWidth,srPlayer.clientHeight/srPlayer.videoHeight)
 for(const el of [wipeArea,wipeVideo]){
  el.style.width=srPlayer.videoWidth*ratio+'px'
  el.style.height=srPlayer.videoHeight*ratio+'px'
 }
}
new ResizeObserver(sizeWipe).observe(wipeStage)
function wipeLength(){return Math.min(srPlayer.duration||0,wipeVideo.duration||0)}
function syncWipe(force=false){
 if(wipePanel.hidden||!wipeFile)return
 const t=srPlayer.currentTime,len=wipeLength()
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
 $('#wipeMute').innerHTML=icon(srPlayer.muted?'silent':'audio')
}
function closeWipe(){
 $('#compareFiles').hidden=true
 if(wipePanel.hidden)return
 wipePanel.hidden=true
 cancelAnimationFrame(wipeTick)
 wipeVideo.pause();wipeVideo.removeAttribute('src');wipeVideo.load()
 if(document.fullscreenElement===wipeStage)document.exitFullscreen().catch(()=>{})
 srPlayer.controls=true
 wipeStage.classList.remove('comparing')
 $('#srCompare').classList.remove('on')
 $('#srCompare').setAttribute('aria-pressed','false')
}
function loadWipe(file){
 if(!file||!item(file))return
 wipeFile=file
 $('#wipeSelect').value=file
 if(srActive!==srSource)showSuper(srSource,srPlayer.currentTime,!srPlayer.paused)
 srPlayer.controls=false
 wipeStage.classList.add('comparing')
 wipePanel.hidden=$('#compareFiles').hidden=false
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
$('#wipeMute').onclick=()=>{srPlayer.muted=!srPlayer.muted}
$('#wipePlay').onclick=()=>{
 if(!srPlayer.paused)return srPlayer.pause()
 if(srPlayer.currentTime>=wipeLength())srPlayer.currentTime=0
 srPlayer.play().catch(()=>{})
}
$('#wipeSeek').oninput=e=>{srPlayer.currentTime=wipeLength()*e.target.value/10000;syncWipe(true)}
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
