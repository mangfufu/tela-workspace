'use strict'
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)], key=$('meta[name=tela-local-ui]').content
const icons={
 priority:'M5 4h14M12 20V8m-5 5 5-5 5 5',
 strip:'M2 5h5v14H2zM10 5h4v14h-4zM17 5h5v14h-5z',
 bell:'M18 8a6 6 0 0 0-12 0c0 6-3 7-3 9h18c0-2-3-3-3-9M10 21a2.5 2.5 0 0 0 4 0',
 bellOff:'M3 3l18 18M6.3 6.3A6 6 0 0 0 6 8c0 6-3 7-3 9h14M9.5 2.55A6 6 0 0 1 18 8c0 2.6.56 4.3 1.2 5.5M10 21a2.5 2.5 0 0 0 4 0',
clearList:'M3 5h18M3 12h9M3 19h7M15 14l6 6m0-6-6 6',
diagonal:'M4 14v6h6M4 20l6-6M14 4h6v6M20 4l-6 6',
diagonalIn:'M4 14h6v6M10 14l-6 6M14 4v6h6M14 10l6-6',
contract:'M3 9h6V3m6 0v6h6m0 6h-6v6m-6 0v-6H3',
upscale:'M3 10V4h6m6 0h6v6M3 14v6h6m6 0h6v-6M8 16l8-8m-6 0h6v6',
film:'M3 4h18v16H3zM7 4v16M17 4v16M3 9h4m-4 6h4M17 9h4m-4 6h4M7 12h10',
left:'M15 5l-7 7 7 7',right:'M9 5l7 7-7 7',
swapSize:'M4 8h16l-4-4M20 16H4l4 4',
pencil:'M3 21l1-5L17 3l4 4L8 20zM14 6l4 4',
leftPanel:'M3 4h18v16H3zM9 4v16',rightPanel:'M3 4h18v16H3zM15 4v16',
folderIn:'M20 11V7h-9l-2-2H3v14h8m6-9v11m-4-4 4 4 4-4',
newBin:'M20 11V7h-9l-2-2H3v14h8m6-7v9m-4.5-4.5h9',
cube:'M12 2l9 5v10l-9 5-9-5V7zM3 7l9 5 9-5m-9 5v10M7 5l9 5',
modelIn:'M12 2v10m-4-4 4 4 4-4M3 10v9h18v-9M7 16h10M7 19v3m5-3v3m5-3v3',
history:'M3 5v5h5M3 10a9 9 0 1 1 2 8M12 7v6l3 2',
fit:'M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0Zm-2 5 6 6M7 10h6m-3-3v6',
toRef:'M4 5h11v6m-5 8H4V5M3 16l4-5 4 4m6-2v9m-4-5h9',
all:'M3 3h7v7H3zm11 0h7v7h-7zM3 14h7v7H3zm11 0h7v7h-7z',
ref:'M7 3h14v14H7zM3 7v14h14M8 14l5-5 3 3 2-2 3 3M17 7h.1',
text:'M4 7V4h16v3M12 4v16m-4 0h8',
frames:'M2 5h7v14H2zM15 5h7v14h-7zM9 12h6',
extend:'M3 4h13v16H3zM7 8l5 4-5 4zm13 0v8m-3-4h6',
dub:'M3 10v4m4-8v12m5-15v18m5-14v10m4-7v4',
check:'M4 12l5 5L20 6',chip:'M5 5h14v14H5zM9 9h6v6H9zM9 2v3m6-3v3m-6 14v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3',
focus:'M2 4h20v16H2ZM7 4v16M17 4v16',tone:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0ZM12 3v18m3-16v14m3-12v10',
folder:'M3 6V4h7l2 3h9v13H3Z M3 10h18',down:'m6 9 6 6 6-6',up:'m6 15 6-6 6 6',settings:'M10 3h4l1 3 3-1 2 3-2 3 3 2-1 4-4 1-1 3H9l-1-3-4-1-1-4 3-2-2-3 2-3 3 1Z M15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
layers:'M2 7l10-5 10 5-10 5Z M2 12l10 5 10-5 M2 17l10 5 10-5',import:'M12 16V3m-5 5 5-5 5 5M3 14v6h18v-6',search:'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0m-2 5 6 6',
list:'M4 6h1m4 0h12M4 12h1m4 0h12M4 18h1m4 0h12',sort:'M3 6h12M3 11h8M3 16h5m10-9v13m-4-4 4 4 4-4',monitor:'M2 4h20v13H2ZM12 17v4m-5 0h10',grid:'M3 3h18v18H3ZM9 3v18m6 0V3M3 9h18m0 6H3',expand:'M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6',back:'M5 5v14m13-14L8 12l10 7Z',next:'M19 5v14M6 5l10 7-10 7Z',play:'M6 4v16l14-8Z',pause:'M6 4h3v16H6zm9 0h3v16h-3Z',loop:'M4 11V6h15l-3-3m3 3-3 3m4 4v5H5l3 3m-3-3 3-3',
audio:'M3 9h4l5-5v16l-5-5H3Zm13-1q4 4 0 8m3-11q7 7 0 14',silent:'M3 9h4l5-5v16l-5-5H3Zm13-1 6 8m0-8-6 8',plus:'M5 12h14M12 5v14',download:'M12 3v12m-5-5 5 5 5-5M3 16v5h18v-5',
trash:'M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7',sliders:'M3 6h7m4 0h7M3 12h12m4 0h2M3 18h3m4 0h11M10 4h4v4h-4ZM15 10h4v4h-4ZM6 16h4v4H6Z',reset:'M4 11a8 8 0 1 1 2 7M4 4v7h7',dice:'M4 4h16v16H4Zm4 4h.5M12 12h.5M16 16h.5M8 16h.5M16 8h.5',
memory:'M2 6h20v11H2zM6 10v3m4-3v3m4-3v3m4-3v3M4 20h6m4 0h6',terminal:'M4 5l7 7-7 7m9-1h8',run:'M4 5l10 7-10 7Zm14 1v12',activity:'M2 12h5l3-8 4 16 3-8h5',stack:'M3 5h18v6H3ZM3 15h18m-18 4h18',x:'M5 5l14 14M5 19 19 5',
image:'M3 4h18v16H3ZM3 17l5-5 5 5 3-3 5 5M16 9a1.5 1.5 0 1 1-3 0 1.5 1.5 0 1 1 3 0',video:'M3 5h13v14H3Zm13 5 5-3v10l-5-3',sync:'M3 10a9 9 0 0 1 16-4l2 3m0-6v6h-6m6 5a9 9 0 0 1-16 4l-2-3m0 6v-6h6',hand:'M8 12V5a1.5 1.5 0 0 1 3 0v6-8a1.5 1.5 0 0 1 3 0v8-6a1.5 1.5 0 0 1 3 0v7-4a1.5 1.5 0 0 1 3 0v7a7 7 0 0 1-12 5l-5-7q-1-3 2-2l3 3'}
const icon=id=>'<i><svg viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" fill="none"><path d="'+icons[id]+'"/></svg></i>'
$$('[data-i]').forEach(el=>el.outerHTML=icon(el.dataset.i))
$$('[title]').forEach(b=>b.setAttribute('aria-label',b.title))
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const modenames={ref:'全能参考',text:'文生视频',frames:'首尾帧',extend:'视频续写',dub:'视频配音'},kinds={all:'全部',image:'图片',video:'视频',audio:'音频'}
const stat={running:'渲染中',queued:'等待',cancelled:'已取消',error:'失败',done:'已完成',missing:'文件缺失',interrupted:'已中断'}
let cfg,live,d={},jobs=[],pool=[],mediaIndex=new Map(),showing='',filter='all',sortNew=localStorage.twSortNew!=='0',tab='queue',tick=0,pending={},writing=false,delay,notification,conflict=false,uploadSlot='',lastFinish='',listMode=localStorage.twList!=='0',targetSeq=0
let following=localStorage.twFollow!=='0', lastEvent=0, jobStamp='', mediaStamp='', logKey='', logText=''
const api=async(path,p,file)=>{
 const r=await fetch(path,{method:p?'POST':'GET',headers:{'X-Local-UI':key,...(file?{'X-Project':live.pid,'X-Name':encodeURIComponent(file.name),'X-Folder':encodeURIComponent(p.folder||''),'X-Reference-Only':p.referenceOnly?'1':'0'}:{'Content-Type':'application/json'})},body:file||(p?JSON.stringify(p):undefined)})
 if(r.status===403)throw Error('服务已重启，请刷新工作台')
 let data=await r.json()
 if(!r.ok)throw Error(data.error||'请求失败')
 if(data.manual&&['/api/project-open','/api/browse-output','/api/browse-weight'].includes(path)){
  const chosen=window.prompt(uiText(data.title)+'\n'+uiText('请输入服务器上的完整路径'))?.trim()
  if(!chosen)return {cancelled:true,path:''}
  if(path==='/api/project-open')return api(path,{...p,path:chosen})
  return {path:chosen}
 }
 if(path==='/api/folder'&&data.path)window.prompt(uiText('服务器目录'),data.path)
 return data
}
function say(v){let t=$('#toast');t.textContent=v;t.hidden=false;clearTimeout(notification);notification=setTimeout(()=>t.hidden=true,3500)}
function safe(fn){return async(...args)=>{try{return await fn(...args)}catch(e){say(e.message)}}}
const bind=(id,f)=>{$('#'+id).onclick=safe(f)}
const opts=(id,arr,v)=>{let e=$(id);e.innerHTML=arr.map(a=>{let [k,t,off]=Array.isArray(a)?a:[a,a];return '<option value="'+esc(k)+'" '+(off?'disabled':'')+'>'+esc(t)+'</option>'}).join('');e.value=v}
const url=a=>a.file.startsWith('H3_')?'/clip/'+a.file:'/input/'+a.file
const item=file=>mediaIndex.get(file)
const pad=n=>String(n).padStart(2,'0')
function stamp(t){let f=Math.floor((t||0)*24);return [Math.floor(f/86400),Math.floor(f/1440)%60,Math.floor(f/24)%60,f%24].map(pad).join(':')}
function elapsed(t){let n=Math.max(0,Math.floor(t));return pad(Math.floor(n/60))+':'+pad(n%60)}
function range(e){e.style.setProperty('--pc',(e.value-e.min)/(e.max-e.min)*100+'%')}
function syncCfgRange(el,value){
 // The slider covers common values. A typed value or preset may exceed them.
 if(!el.matches(':active'))el.max=Math.max(10,Math.ceil(value))
 el.value=value
 range(el)
}
const legacySlots=new Map()
function promptMode(draft){
 const pro=draft.pro||{}
 if(!imageTool(pro.tool))return 'video:'+draft.mode
 return 'image:'+(Object.hasOwn(pro,'canvas')?'mask':draft.mode==='ref'?'ref':'text')
}
function switchPrompt(p){
 const from=promptMode(d),to=promptMode({...d,...p})
 if(from===to)return
 // Capture the live text before the debounced save, including rapid tab changes.
 const slots={...(d.promptSlots??legacySlots.get(live.pid))}
 slots[from]={prompt:d.prompt,negative:d.pro.negative||''}
 const saved=slots[to]
 delete slots[to]
 if(d.promptSlots)p.promptSlots=slots
 else legacySlots.set(live.pid,slots)
 const restore=!Object.hasOwn(p,'prompt')
 if(restore)p.prompt=saved?.prompt||''
 p.pro={...(p.pro??d.pro)}
 if(restore){
  delete p.pro.negative
  if(saved?.negative)p.pro.negative=saved.negative
 }
}
function set(p,redraw=false){
 if('mode' in p||p.pro)switchPrompt(p)
 // Until an older server restarts, keep inactive text out of its strict CFG validator.
 if(cfg?.studio?.imageNegativeSupported===undefined&&isImagePage()&&('cfg' in p||p.pro)){
  const key='twNegative-'+live.pid,pro=p.pro||d.pro
  if(pro.tool==='ideogram'||(p.cfg??d.cfg)<=1){
   if(pro.negative){
    sessionStorage.setItem(key,pro.negative)
    p.pro={...pro};delete p.pro.negative
   }
  }else if(!pro.negative&&sessionStorage.getItem(key)){
   p.pro={...pro,negative:sessionStorage.getItem(key)}
   sessionStorage.removeItem(key)
  }
 }
// Keep user choices when switching models. Only explicit plans apply sampling presets.
 Object.assign(d,p);Object.assign(pending,p);clearTimeout(delay)
 $('#saved').textContent='正在保存…';if(redraw)paint()
 delay=setTimeout(safe(flush),260)
}
async function flush(){
 clearTimeout(delay);delay=0
 if(conflict)throw Error('请先选择要保留的草稿')
 if(writing){await writing;return flush()}
 let keys=Object.keys(pending)
 if(!keys.length)return
 ++tick
 const changes=pending;pending={}
 const base=Object.fromEntries(keys.map(k=>[k,live.project.draft[k]]))
 writing=api('/api/edit',{pid:live.pid,rev:live.project.rev,promptMode:promptMode(live.project.draft),base,changes,compact:true}).then(a=>{
   if(a.edited)a={...live,seq:a.seq,project:{...live.project,rev:a.rev,draft:{...live.project.draft,...a.edited}}}
   let merged=Object.keys(a.project.draft).some(k=>!(k in changes)&&JSON.stringify(a.project.draft[k])!==JSON.stringify(live.project.draft[k]));live=a;d={...a.project.draft,...pending};$('#saved').innerHTML=icon('check');$('#saved').title='草稿已同步';syncBar()
   if(!Object.keys(pending).length&&(merged||!(keys.length===1&&keys[0]==='prompt'&&d.prompt===$('#prompt').value)))paint()
 }).catch(e=>{
   pending={...changes,...pending};$('#saved').textContent='未保存'
   if(/同一项|项目已切换/.test(e.message)){conflict=true;resolveConflict()}
   else if(!delay)delay=setTimeout(safe(flush),2000)
   throw e
 }).finally(()=>{writing=false})
 await writing
 if(deferredState&&!Object.keys(pending).length&&!conflict){
  const latest=deferredState;deferredState=null
  if(latest.seq>=live.seq)await apply(latest,false)
 }
}
async function resolveConflict(){
 const a=await api('/api/live')
 modal('草稿发生冲突','<p>其他窗口修改了同一项。当前输入仍保留在此窗口。</p><div class="row"><button id="theirs">载入共享草稿</button>'+(a.pid===live.pid?'<button id="mine">保留我的更改</button>':'')+'<button id="copytext">复制我的提示词</button></div>',true)
 bind('copytext',async()=>{await navigator.clipboard.writeText(d.prompt);say('已复制')})
 bind('theirs',async()=>{conflict=false;pending={};closeDlg();await sync(true)})
 if($('#mine'))bind('mine',async()=>{live=a;conflict=false;closeDlg();await flush();await sync(true)})
}
async function act(path,values={}){
 await flush()
 const a=await api('/api/'+path,{pid:live.pid,...values})
 await apply(a,true)
 return a
}
function showFailure(j){
 const reason=diagnostics.errorMessage(j.error)
 say(reason&&reason.length<=72&&!reason.includes('\n')?uiText('渲染失败')+(englishUI?'. ':'，')+reason:uiText('渲染失败，请查看日志'))
}
const completionTone=(()=>{
 const enabled=()=>localStorage.twCompletionTone!=='0'
 let audio,chime
 async function unlock(){
  audio??=new AudioContext({latencyHint:'playback'})
  if(audio.state!=='running')await audio.resume()
 }
 // Unlock on a gesture, without playing a sound or queuing missed notifications.
 const arm=()=>{if(enabled())unlock().catch(()=>{})}
 for(const event of ['pointerup','keydown'])document.addEventListener(event,arm,{capture:true,once:true})
 function sync(){
  const on=enabled(),button=$('#toneToggle')
  button.innerHTML=icon(on?'bell':'bellOff')
  button.title=uiText(on?'关闭生成完成提示音':'开启生成完成提示音')
  button.setAttribute('aria-pressed',String(on))
  const setting=$('#completionTone')
  if(setting)setting.checked=on
 }
 function setEnabled(on){
  localStorage.twCompletionTone=Number(on)
  sync()
  arm()
 }
 bind('toneToggle',()=>setEnabled(!enabled()))
 window.addEventListener('storage',e=>{if(e.key==='twCompletionTone'||e.key===null)sync()})
 sync()
 function makeChime(){
  const rate=audio.sampleRate,buffer=audio.createBuffer(1,Math.ceil(rate*1.4),rate)
  const samples=buffer.getChannelData(0)
  // The higher partials fade first, leaving a soft, rounded tail.
  function strike(delay,hz,level,decay){
   const start=Math.round(delay*rate)
   for(let i=start;i<samples.length;i++){
    const t=(i-start)/rate,phase=2*Math.PI*hz*t
    const envelope=(1-Math.exp(-t/.003))*Math.exp(-t/decay)
    const bell=Math.sin(phase)+.16*Math.exp(-t/.11)*Math.sin(2.003*phase)+.06*Math.exp(-t/.045)*Math.sin(2.76*phase)
    samples[i]+=level*envelope*bell*Math.min(1,(samples.length-1-i)/(.025*rate))
   }
  }
  strike(0,659.25,.095,.145)
  strike(.32,523.25,.105,.19)
  return buffer
 }
 function play(){
  chime??=makeChime()
  const source=audio.createBufferSource()
  source.buffer=chime
  source.connect(audio.destination)
  source.start()
 }
 async function notify(end){
  if(!enabled()||audio?.state!=='running')return
  // All workspace tabs receive the same task updates.
  const once=()=>{
   if(Number(localStorage.twLastTone)>=end||!enabled())return
   play()
   localStorage.twLastTone=end
  }
  if(navigator.locks)await navigator.locks.request('tw-completion-tone',once)
  else once()
 }
 return {enabled,setEnabled,notify,preview:async()=>{await unlock();play()}}
})()
// Count each new result once, even when one update spans several jobs.
const notifyFinished=(()=>{
 const title=document.title,seen=new Set()
 let since=null,unread=0,sequence=null
 const focused=()=>!document.hidden&&document.hasFocus()
 function acknowledge(){
  if(unread&&focused()){unread=0;document.title=title}
 }
 window.addEventListener('focus',acknowledge)
 document.addEventListener('visibilitychange',acknowledge)
 return (tasks,now,group)=>{
  const initial=since===null
  if(initial)since=now
  const before=unread
  let end=0
  if(sequence&&sequence.id!==group?.id)sequence=null
  for(const job of tasks){
   if(!['done','error'].includes(job.status)||!(job.end>=since)||seen.has(job.id))continue
   if(job.status==='error'&&!initial&&!job.cleared&&(job.pid||'local')===live?.pid)showFailure(job)
   seen.add(job.id)
   if(job.status!=='done'||initial||job.cleared)continue
   if(!focused())unread++
   if(group?.id&&(job.segment?.group===group.id||job.assembly===group.id)){
    sequence={id:group.id,end:Math.max(sequence?.end||0,job.end)}
   }else end=Math.max(end,job.end)
  }
  if(sequence&&!['preparing','rendering','merging'].includes(group.status)){
   if(['done','paused'].includes(group.status))end=Math.max(end,sequence.end)
   sequence=null
  }
  if(end)completionTone.notify(end).catch(()=>{})
  if(unread!==before)document.title=(englishUI?'('+unread+') ':'（'+unread+'）')+title
 }
})()
let taskCursor
async function apply(a,force){
 const changed=force||!live||live.pid!==a.pid||live.project.rev!==a.project.rev
 const done=live?.running&&a.running?.id!==live.running.id?live.running.id:''
 const stamp=JSON.stringify([a.pid,a.taskRev,a.historyRev,a.running?.id,a.queue.map(j=>j.id),a.events.find(e=>e.job)?.at])
 const mStamp=JSON.stringify([a.pid,a.project.folders,a.project.hidden,a.project.locations,a.project.media.map(m=>[m.file,m.name,m.folder,m.diskPath])])
 const update=changed||stamp!==jobStamp||mStamp!==mediaStamp||a.seq!==live.seq
 const cursor=taskCursor?.pid===a.pid?taskCursor.rev:null
 const refreshTasks=a.taskRev==null?(force||stamp!==jobStamp):cursor==null||cursor!==a.taskRev
 const page=refreshTasks?await api(a.taskRev==null?'/api/tasks':
  '/api/tasks?pid='+encodeURIComponent(a.pid)+(cursor==null?'':'&since='+cursor)):null
 if(update&&done)cfg=await api('/api/state')
 if(writing||Object.keys(pending).length||conflict||a.seq<(live?.seq||0))return
 if(a.seq<targetSeq&&!force)return
 let incomingJobs=jobs,notices=[]
 if(Array.isArray(page)){
  incomingJobs=notices=page;taskCursor=null
 }else if(page){
  if(!page.reset&&taskCursor?.pid!==a.pid)return
  if(taskCursor?.pid===a.pid&&taskCursor.rev>page.rev&&live?.sessionStarted===a.sessionStarted)return
  if(page.reset)incomingJobs=page.items
  else if(page.items.length||page.removed.length){
   const merged=new Map(jobs.map(j=>[j.id,j]))
   for(const key of page.removed)merged.delete(key)
   for(const job of page.items)merged.set(job.id,job)
   incomingJobs=[...merged.values()].sort((a,b)=>a.id===b.id?0:a.id>b.id?-1:1)
  }
  notices=page.items.concat(page.notices)
  taskCursor={pid:a.pid,rev:page.rev}
 }
 notifyFinished(notices,a.clock,a.project.segments)
 if(incomingJobs!==jobs)restoreAssemblyTimes(incomingJobs)
 jobs=incomingJobs;jobStamp=stamp;mediaStamp=mStamp
 const incoming=live?a.events.filter(e=>e.at>lastEvent&&isAgent(e.who)):[]
 lastEvent=Math.max(lastEvent,a.events[0]?.at||0)
 targetSeq=a.seq
 // A page switch and its event notification can finish fetching tasks together.
 // Compare with the currently applied draft so only the first response changes the monitor.
 const switched=!live||live.pid!==a.pid
 const viewChanged=switched||a.project.draft.view!==d.view
 live=a
 let completed=false
 if(changed)d={...a.project.draft}
 if(update){
  const assets=new Set(a.project.media.map(m=>m.file))
  const all=[...a.project.media,...jobs.filter(j=>(j.pid||'local')===a.pid&&j.status==='done'&&resultType(j)&&!assets.has(resultFile(j))).map(j=>({type:resultType(j),name:j.label||j.id.replace(/^H3_\d{4}(\d\d)(\d\d)_(\d\d)(\d\d)(\d\d)_.*/, '$1/$2  $3:$4:$5'),file:resultFile(j),time:j.end}))].sort((a,b)=>(b.time||0)-(a.time||0))
  mediaIndex=new Map(all.map(a=>[a.file,a]))
  const hidden=new Set(a.project.hidden||[])
  pool=all.filter(a=>assets.has(a.file)&&!hidden.has(a.file))
  const removedCount=removedMedia().length
  $('#removed').disabled=!removedCount
  $('#removed .count').textContent=removedCount
  $('#removed').title=uiText('回收站')+' ('+removedCount+')'
  if(dlg.open&&$('#removedList')&&$('#removedList').dataset.pid!==a.pid)closeDlg()
  completed=syncResult(switched,viewChanged)
  if(changed||(showing&&!item(showing))||(hidden.has(showing)&&!d.view)){$('#saved').innerHTML=icon('check');$('#saved').title='草稿已同步';paint()}
  else if(completed)preview(lastFinish)
  else grid()
  if(completed&&srPage.hidden){
   if(!body.classList.contains('expand'))revealResult()
   say('渲染完成')
  }
 }
 window.segmentsUI?.sync(completed)
 window.syncPair?.()
 syncBar()
 if(!srPage.hidden&&live.pid===srProject&&changed&&srSource!==d.upscaleSource)openSuper(d.upscaleSource)
 else updateSuperPage()
 if(incoming.length&&following)followActions(incoming)
}
let eventLimit=100
async function sync(force=false){
 if(writing||Object.keys(pending).length||conflict)return
 const n=++tick,a=await api('/api/live?recent='+(tab==='events'?eventLimit:100))
 if(n===tick)await apply(a,force)
}
// Keep the transport baseline independent of local drafts and action replies.
// Never interpret a model, folder or asset name as a prototype property.
function mergeDelta(base,changes){
 for(const [path,...args] of changes){
  let parent=base
  for(const k of path.slice(0,-1)){
   if(!Object.hasOwn(parent,k))throw Error('Missing state')
   parent=parent[k]
  }
  const k=path.at(-1)
  if(!args.length)delete parent[k]
  else if(args.length===1)Object.defineProperty(parent,k,{value:args[0],writable:true,enumerable:true,configurable:true})
  else{
   const [at,count,items]=args,list=parent[k]
   if(!Array.isArray(list)||!Object.hasOwn(parent,k))throw Error('Missing list')
   parent[k]=list.slice(0,at).concat(items,list.slice(at+count))
  }
 }
}
let connection,reconnect,deferredState,failures=0
const eventInfo=()=>({tab:window.workspaceAgent.tab,visible:!document.hidden,focus:document.hasFocus(),recent:eventLimit})
function announce(){
 if(connection)api('/api/ui',{op:'presence',...eventInfo()}).catch(()=>{})
}
for(const name of ['focus','blur'])window.addEventListener(name,announce)
document.addEventListener('visibilitychange',announce)
window.addEventListener('pagehide',()=>{
 clearTimeout(reconnect)
 connection?.abort();connection=null
})
window.addEventListener('pageshow',e=>{if(e.persisted&&cfg)watch()})
async function watch(){
 clearTimeout(reconnect)
 connection?.abort()
 const ctrl=connection=new AbortController()
 let reader,base,buffer=''
 try{
  const res=await fetch('/api/events',{method:'POST',headers:{'X-Local-UI':key,'Content-Type':'application/json'},
   body:JSON.stringify(eventInfo()),signal:ctrl.signal,cache:'no-store'})
  if(res.status===403)throw Error('服务已重启，请刷新')
  if(!res.ok)throw Error('连接中断')
  reader=res.body.pipeThrough(new TextDecoderStream()).getReader()
  while(connection===ctrl){
   const {done,value}=await reader.read()
   if(done)break
   buffer+=value
   let end
   while((end=buffer.indexOf('\n'))>=0&&connection===ctrl){
    const msg=JSON.parse(buffer.slice(0,end))
    buffer=buffer.slice(end+1)
    if(msg.command){
     window.workspaceAgent.execute(msg.command).catch(e=>say(e.message))
     continue
    }
    if(msg.snapshot)base=msg.snapshot
    else mergeDelta(base,msg.delta)
    base.clock=msg.clock
    failures=0
    if(conflict||writing||Object.keys(pending).length){
     deferredState=structuredClone(base)
     continue
    }
    deferredState=null
    if(live&&base.seq<live.seq)continue
    const first=!live
    await apply(structuredClone(base),!!msg.snapshot)
    if(first){
     if(location.hash==='#upscale')openSuper(d.upscaleSource,true)
     checkStartupUpdates()
    }
   }
  }
 }catch(e){
  if(ctrl.signal.aborted)return
  if(e.message.includes('重启')){
   $('#online').className='off';$('#online').textContent='服务已重启，请刷新'
   connection=null
   return
  }
 }finally{
  ctrl.abort()
  if(connection===ctrl){
   connection=null
   $('#online').className='off';$('#online').textContent='连接中断'
   reconnect=setTimeout(watch,Math.min(8000,400*2**Math.min(failures++,5)))
  }
 }
}
let releasingMemory=false,requestingLoad=false
async function releaseMemory(){
 if(releasingMemory||requestingLoad||live.loadingModel||live.running)return
 releasingMemory=true
 syncBar()
 try{
  const result=await studioAction('release')
  say(uiText(result.memoryCleared?'显存已释放':result.resident?'模型未卸载':'模型未装载'))
 }finally{
  releasingMemory=false
  syncBar()
 }
}
async function loadModel(){
 if($('#loadModel').disabled)return
 requestingLoad=true;syncBar()
 try{
  await flush()
  await api('/api/studio',{act:'load',pid:live.pid,rev:live.project.rev})
 }finally{
  requestingLoad=false
  syncBar()
  await sync()
 }
}
bind('loadModel',loadModel)
bind('freeMemory',releaseMemory)
function syncModelState(a){
 const loading=requestingLoad||a.loadingModel
 const text=loading?'正在装载模型':releasingMemory?'正在释放显存':a.running?'任务运行中':a.resident?'模型已装载':'模型未装载'
 const busy=!!(loading||releasingMemory||a.running)
 const label=uiText(loading?'装载中…':'装载模型')
 let hint=''
 if(!loading){
  if(cfg.studio.manualLoad===undefined)hint='后台版本较旧，请重启工作台并刷新'
  else if(!cfg.studio.manualLoad)hint='当前引擎不支持手动加载'
  else if(a.resident)hint='模型已装载'
  else if(a.engine?.resident!=='serve')hint='请在服务设置中选择保留模型'
  else if(a.running||a.queue?.length)hint='请在队列空闲时装载模型'
  else if(d.pro?.tool==='ideogram'&&!cfg.studio.serveImagePreview)hint='当前模式不支持手动加载'
  else if(['image','still'].includes(d.pro?.tool)&&cfg.studio.imagePreviewSupported&&a.engine?.['preview-image']!=='off'&&(!cfg.studio.serveImagePreview||a.engine?.previewPath))hint='当前模式不支持手动加载'
  else if(!srPage.hidden||!['','still','image','ideogram'].includes(d.pro?.tool||'')||d.pro?.latentOutput==='safetensors')hint='当前模式不支持手动加载'
 }
 for(const button of [$('#loadModel'),$('#opLoad')]){
  if(!button)continue
  button.disabled=busy||!!hint
  button.title=hint?uiText(hint):label
  button.setAttribute('aria-label',label)
  const span=button.querySelector('span')
  if(span.textContent!==label)span.textContent=label
 }
 $('#freeMemory').disabled=busy
 if($('#opFree')){
  $('#opFree').disabled=busy||!a.resident
  $('#modelState').textContent=uiText(text)
 }
 return text
}
function syncBar(){
 syncTaskFocus()
 drawSampling(live.running)
 monitorProgress(live.running)
 const a=live,r=a.running,g=a.gpu
 const run=$('#run'),label=uiText(r?'加入队列':'生成')
 if(run.title!==label){
  run.title=label
  run.querySelector('span').textContent=label
 }
 $('#online').className=''
 const modelState=syncModelState(a)
 $('#online').textContent=r?r.stage+'  '+elapsed(a.clock-r.start):a.paused?'队列已暂停':uiText(modelState)
 if(!r&&isImagePage()&&cfg.studio.imagePreviewSupported===undefined){
  $('#online').className='off'
  $('#online').textContent=uiText('后台版本较旧，请重启工作台并刷新')
 }
 document.body.classList.toggle('generalMode',a.pid==='general')
 $('#binProject span').textContent=a.pid==='general'?uiText('项目'):a.project.name
 $('#binProject').classList.toggle('projectWarning',!!a.projectWarning)
 $('#binProject').title=a.projectWarning||uiText('切换项目')
 const agent=a.events.find(e=>isAgent(e.who))
 const active=r&&isAgent(r.who)?r.who:agent&&a.clock-agent.at<25?agent.who:''
 const agentLabel=active||'Agent'
 if($('#ownership').textContent!==agentLabel)$('#ownership').innerHTML=icon('sync')+'<span class="cut">'+esc(agentLabel)+'</span>'
 $('#ownership').classList.toggle('connected',!!active)
 const evt=a.events[0]
 $('#latest').innerHTML=r?'<em>'+esc(r.stage)+'</em><time>'+elapsed(a.clock-r.start)+'</time><span>'+esc(r.label)+'</span>':evt?'<time>'+new Date(evt.at*1000).toTimeString().slice(0,8)+'</time><em>'+esc(evt.who)+'</em><span>'+esc(evt.what==='操作'?evt.detail:evt.what+'  '+evt.detail)+'</span>':''
 $('#qcount').textContent=a.queue.length+Number(!!r)
 $('#pause').innerHTML=icon(a.paused?'play':'pause');$('#pause').title=a.paused?'恢复队列':'暂停队列';$('#pause').setAttribute('aria-label',$('#pause').title)
 diagnostics.sample(a)
 $('#usage').textContent=g.load!=null?'GPU '+g.load+'%':''
 $('#gpuTemp').textContent=g.temp!=null?g.temp+'°C':''
 $('#meter').hidden=!g.total||g.used==null
 $('#meter').value=g.used/g.total*100||0
 $('#memory').textContent=g.total&&g.used!=null?uiText('显存')+' '+(g.used/1024).toFixed(1)+' / '+(g.total/1024).toFixed(1)+' GiB':''
 drawFeed()
}
function isAgent(who){return who&&!['手动','系统','Tela'].includes(who)}
function mark(el){
 if(!el)return
 clearTimeout(el.pulse)
 el.classList.add('touched')
 el.pulse=setTimeout(()=>el.classList.remove('touched'),2100)
}
function followActions(events){
 const busy=dlg.open||document.activeElement?.matches('input,textarea,select,[contenteditable]')||!!getSelection()?.toString()
 const fields=new Set(events.flatMap(e=>e.fields||[]))
 if(!busy&&([...fields].some(k=>k.startsWith('upscale')))&&d.upscaleSource&&srPage.hidden)openSuper(d.upscaleSource)
 const change=events.find(e=>e.file||e.folder)
 if(!busy&&!$('#search').value){
   if(['refs','first','last','source','mode'].some(k=>fields.has(k))&&activeAssets().length)selectBin('/refs')
   else if(change?.file&&pool.includes(item(change.file)))selectBin(binFor(item(change.file)))
   else if(change?.folder&&paths.includes(change.folder))selectBin(change.folder)
   if(change?.file){
     const tile=$$('.tile').find(e=>e.dataset.file===change.file)
     tile?.scrollIntoView({block:'nearest'});mark(tile?.querySelector('.thumb'))
   }
 }
 let focus
 for(const k of fields){
   const field=$$('[data-key]').find(el=>el.dataset.key===k)
   const el=field?.closest('label,.name-group')||$(({pro:'#shotTab',prompt:'#prompt',view:'#stage',mode:'#modes',size:'#resolution'})[k]||'#refs')
   if(el?.closest('.scroll'))focus=el
   mark(el)
 }
 if(!busy){
   focus?.scrollIntoView({block:'nearest'})
   if(tab==='events')$('#feed').scrollTop=0
 }
 mark($('#ownership'))
}
function setFollowing(value){
 following=value;localStorage.twFollow=Number(following)
}
bind('ownership',()=>{
 const address=location.origin+'/mcp'
 const recent=[...new Set(live.events.map(e=>e.who).filter(isAgent))]
 modal('Agent 协作','<div class="row"><span>最近操作</span><div class="grow">'+esc(recent.join(', ')||'暂无')+'</div><button id="openFeed">操作记录</button></div>'+
  '<div class="row"><label for="agentFormat">MCP</label><select id="agentFormat">'+
  ['url','serverUrl','httpUrl'].map(field=>'<option value="'+field+'">Streamable HTTP ('+field+')</option>').join('')+
  '<option value="stdio">stdio</option></select></div>'+
  '<pre id="agentConfig" aria-live="polite"></pre>'+
  '<div class="row"><button id="copyAgent">复制地址</button><button id="copyConfig">复制配置</button><button id="copyGuide">复制接入说明</button><button id="retryConfig" hidden>重试</button></div>',true)
 const format=$('#agentFormat'),preview=$('#agentConfig'),copy=$('#copyConfig'),guide=$('#copyGuide'),retry=$('#retryConfig')
 let localConfig
 async function showConfig(){
  const field=format.value,stdio=field==='stdio'
  $('#copyAgent').hidden=stdio
  retry.hidden=true
  let config={[field]:address}
  if(stdio){
   copy.disabled=guide.disabled=true
   preview.textContent=uiText('正在读取配置…')
   try{
    localConfig??=api('/api/agent-config')
    config=await localConfig
   }
   catch{
    localConfig=null
    if(format.value===field){
     preview.textContent=uiText('无法读取配置')
     retry.hidden=false
    }
    return
   }
   if(format.value!==field)return
  }
  preview.textContent=JSON.stringify({mcpServers:{'tela-workspace':config}},null,2)
  copy.disabled=guide.disabled=false
 }
 format.onchange=showConfig
 bind('retryConfig',showConfig)
 showConfig()
 bind('openFeed',()=>{closeDlg();openTab('events')})
 bind('copyAgent',async()=>{await navigator.clipboard.writeText(address);say('已复制')})
 bind('copyConfig',async()=>{await navigator.clipboard.writeText(preview.textContent);say('已复制')})
 bind('copyGuide',async()=>{
  const help=englishUI?'Call tela_status to check the project and queue. Use tela_wait with the job id or segment group. For help, call tela_read with resource=guide and path=en.start.':'直接调用 tela_status 查看项目和队列。用 tela_wait 等待任务 id 或分段组 group。需要帮助时用 tela_read 查询 resource=guide、path=zh.start。'
  await navigator.clipboard.writeText('MCP ('+(format.value==='stdio'?'stdio':'Streamable HTTP')+')\n'+preview.textContent+'\n'+help)
  say('已复制')
 })
})
function renderLog(id,text){
 const feed=$('#feed')
 if(feed.dataset.log===id&&feed.textContent===text)return
 const atEnd=feed.dataset.log!==id||feed.scrollHeight-feed.clientHeight-feed.scrollTop<35
 const top=feed.scrollTop
 feed.dataset.log=id
 const pre=document.createElement('pre')
 pre.textContent=['正在读取日志…','暂无日志输出','当前项目暂无日志'].includes(text)?uiText(text):text
 feed.replaceChildren(pre)
 feed.scrollTop=localStorage.twLogTail!=='0'&&atEnd?feed.scrollHeight:top
}
let rawLog=false
function showSummary(job,active,text){
 const feed=$('#feed'),html=diagnostics.summary(job,active,text)
 if(feed.dataset.log!==job.id||feed.rendered!==html||!feed.querySelector('.logSummary')){
  const top=feed.dataset.log===job.id&&feed.querySelector('.logSummary')?feed.scrollTop:0
  feed.dataset.log=job.id;feed.rendered=html
  feed.innerHTML=html;feed.scrollTop=top
 }
}
function drawLog(r,feed){
 const current=r&&(r.pid||'local')===live.pid?r:null
 const choice=$('#logChoice')
 if(choice.jobs!==jobs||choice.project!==live.pid||choice.active!==current?.id){
  const logs=historyJobs().filter(j=>j.status!=='queued').sort((x,y)=>(y.end||y.start)-(x.end||x.start))
  if(current&&!logs.some(j=>j.id===current.id))logs.unshift(current)
  const items=[['',uiText('实时 / 最近任务')],...logs.map(j=>[j.id,[localStamp(j.end||j.start).slice(5),j.label||j.id].filter(Boolean).join('  ')])]
  opts('#logChoice',items,choice.project===live.pid&&logs.some(j=>j.id===choice.value)?choice.value:'')
  choice.jobs=jobs;choice.project=live.pid;choice.active=current?.id;choice.latest=logs[0]?.id
 }
 const id=choice.value||current?.id||choice.latest||''
 const active=current?.id===id?current:null
 const job=jobs.find(j=>j.id===id)||active
 $('#logMode').disabled=$('#logCopy').disabled=!job
 if(!job){logKey='';logText='';feed.lastRead=null;renderLog('','当前项目暂无日志');return}
 if(logKey!==id){logKey=id;logText='';feed.lastRead=feed.complete=null}
 if(!body.classList.contains('more'))return
 // The event stream already carries the active job's tail. Fetch the full
 // file only on demand, or once when the final timings have been flushed.
 if(active&&!rawLog){
  feed.lastRead=feed.complete=null
  showSummary(job,active,active.log||'')
  return
 }
 const stamp=[live.pid,id,active?'active':job.status,job.end,active?.log].join('|')
 if(feed.lastRead===stamp)return
 feed.lastRead=stamp
 if(!active&&feed.complete===stamp){
  if(rawLog)renderLog(id,logText||'暂无日志输出')
  else showSummary(job,null,logText)
  return
 }
 if(feed.dataset.log!==id||!feed.querySelector('pre'))renderLog(id,'正在读取日志…')
 const request=feed.request={}
 api('/api/log/'+id).then(data=>{
  if(tab!=='log'||feed.request!==request||feed.lastRead!==stamp)return
  logText=data.log||''
  feed.complete=active?null:stamp
  if(rawLog)renderLog(id,logText||'暂无日志输出')
  else showSummary(job,active,logText)
 }).catch(e=>{
  if(feed.request===request&&feed.lastRead===stamp)renderLog(id,e.message)
 })
}
function drawFeed(){
 const a=live,r=a.running,feed=$('#feed')
 const side=monitorPage()==='video',panel=$('.resultPanel')
 const parent=side?$('#librarySidebar'):body
 if(panel.parentElement!==parent){
  if(side)parent.append(panel)
  else $('main').before(panel)
 }
 drawQueue($('#queueList'),a,r?[r,...a.queue]:a.queue)
 const hasHistory=srPage.hidden
 if(!hasHistory&&!reel.hidden)stopHistoryPreview()
 if(tab==='queue')tab='history'
 const currentTab=!hasHistory&&tab==='history'?'events':tab
 $('#tools [data-tab="history"]').hidden=!hasHistory
 $('#historyTools').hidden=currentTab!=='history'
 reel.hidden=currentTab!=='history'
 $('#performance').hidden=tab!=='performance'
 $('#performanceQuick').setAttribute('aria-expanded',String(tab==='performance'&&body.classList.contains('more')))
 feed.hidden=!reel.hidden||tab==='performance'
 $$('#tools button').forEach(b=>b.classList.toggle('on',b.dataset.tab===currentTab))
 $('#logMode').hidden=$('#logCopy').hidden=tab!=='log'
 $('#logChoice').hidden=tab!=='log'
 drawReel()
 if(tab==='log')return drawLog(r,feed)
 delete feed.dataset.log;feed.lastRead=null
 if(tab==='performance'){
  if(body.classList.contains('more'))diagnostics.draw(a)
  return
 }
 if(currentTab==='history')return
 const row=(time,who,what,detail,job)=>'<div class="event'+(isAgent(who)?' agent':'')+'"><time>'+esc(time)+'</time><span class="who">'+esc(who)+'</span><span class="what">'+esc(what)+'</span><span class="change">'+esc(detail)+'</span>'+(job?'<button data-inspect="'+esc(job)+'" title="查看任务参数">'+icon('sliders')+'</button>':'')+'</div>'
 const banner=r&&currentTab==='events'?row(elapsed(a.clock-r.start),r.who,r.stage,r.label,r.id):''
 const html=banner+a.events.map(e=>row(new Date(e.at*1000).toTimeString().slice(0,8),e.who,e.what,e.detail,e.job)).join('')+
  (a.moreEvents?'<button id="moreEvents" class="linebtn">'+(englishUI?'Show earlier activity':'查看更早记录')+'</button>':'')
 if(feed.rendered!==html||feed.querySelector('pre')){feed.rendered=html;feed.innerHTML=html
  if(a.moreEvents)bind('moreEvents',()=>{eventLimit+=100;announce()})
 }
}
// A server still running the previous version has only the startup event.
let legacySessionStart
function drawQueue(feed,a,active){
 if(!feed.querySelector('.activeJobs')){
  feed.rendered=null
  feed.innerHTML='<div class="activeJobs"></div><div class="completedJobs"></div><div class="emptymsg">队列为空</div>'
 }
 const [current,completed,empty]=feed.children
 function taskRow(j,i,done){
  const id=esc(j.id),pid=j.pid||'local',local=pid===a.pid
  const running=!done&&!!j.start,waiting=!done&&!running
  const failed=j.status==='error',reason=failed?j.error||uiText('请查看运行日志'):''
  const name=reason||j.label||j.outputName||j.id
  const label=!local&&feed.id==='queueList'?(a.projects[pid]||pid)+' / '+name:name
  const origin=[j.who,local?'':a.projects[pid]].filter(Boolean).join('  ')
  const control=(attr,label,svg,disabled=false)=>'<button data-'+attr+'="'+id+'" title="'+uiText(label)+'" aria-label="'+uiText(label)+'"'+(disabled?' disabled':'')+'>'+icon(svg)+'</button>'
  const first=a.queue[0]?.id===j.id,last=a.queue.at(-1)?.id===j.id
  const order=waiting&&local?
   (cfg.studio.queueNext?control('priority','下一条渲染','priority',first):'')+
   control('up','上移','up',first)+control('down','下移','down',last):''
  const cancel=done||j.mergeSlot&&running?'':j.cancelling?'<button disabled>'+uiText('取消中')+'</button>':control('cancel','取消','x')
  const detail=failed?control('failure','运行日志','terminal'):j.mergeSlot?'':control('inspect','查看任务参数','sliders')
  const state=done?uiText(stat[j.status]):uiText(j.stage||'等待')
  const number=failed?'!':done?icon('check'):pad(i+1)
  const canView=local&&!j.mergeSlot
  return '<div class="qitem" data-job="'+id+'">'+
   '<button class="qMain" data-task="'+id+'" title="'+esc(name)+'"'+(canView?'':' disabled')+'>'+
   '<span class="mono">'+number+'</span><span class="cut">'+esc(label)+'</span><span class="cut">'+esc(origin)+'</span>'+
   '<span class="qState cut">'+esc(state)+'</span><time>'+(done?renderTime(j):'')+'</time></button>'+
   '<div class="qControls">'+order+detail+cancel+'</div></div>'
 }
 const html=active.map((j,i)=>taskRow(j,i,false)).join('')
 if(current.rendered!==html){current.rendered=html;current.innerHTML=html}
 if(active[0]?.start)current.querySelector('time').textContent=elapsed(a.clock-active[0].start)
 for(const row of current.children)row.classList.toggle('current',row.dataset.job===taskFocus?.id)
 // Keep finished rows intact while the running timer ticks.
 const started=a.sessionStarted??(legacySessionStart??=a.events.find(e=>e.who==='系统'&&e.what==='工作台已连接')?.at??a.clock)
 const key=JSON.stringify([started,a.pid,a.projects[a.pid],active.map(j=>j.id)])
 if(completed.jobs!==jobs||completed.key!==key){
  const ids=new Set(active.map(j=>j.id))
  completed.innerHTML=historyJobs().filter(j=>['done','error'].includes(j.status)&&j.end>=started&&!ids.has(j.id))
    .sort((x,y)=>y.end-x.end).map((j,i)=>taskRow(j,i,true)).join('')
  completed.jobs=jobs
  completed.key=key
 }
 empty.hidden=!!(active.length||completed.childElementCount)
}
function thumb(a){return a.type==='latent'?icon('stack'):a.type==='video'?'<video preload="metadata" muted src="'+url(a)+'#t=0.2"></video>':a.type==='image'?'<img loading="lazy" alt="" src="'+url(a)+'">':icon('audio')}
const projectCategories=['角色','场景']
function binLabel(path){
 const root=path.split('/')[0]
 return projectCategories.includes(root)?uiText(root)+path.slice(root.length):path
}
const defaultBins={'/refs':'当前参考','/root':'未归档'}
function activeAssets(){
 const files=d.mode==='ref'?d.refs.map(r=>r.file):d.mode==='frames'?[d.first,d.last]:d.mode==='text'?[]:[d.source]
 return [...new Set(files)].map(item).filter(Boolean)
}
const binFor=a=>(live.project.locations?.[a.file]??a.folder)||'/root'
let selectedBin='',binProject='',folded=new Set(),paths=[]
function selectBin(key){
 selectedBin=key
 localStorage.setItem('twBin-'+live.pid,key)
 if(!key.startsWith('/'))for(let p=key;p;p=p.slice(0,Math.max(0,p.lastIndexOf('/'))))folded.delete(p)
 filter='all';$('#search').value='';grid()
 $('#tree .chosen')?.scrollIntoView({block:'nearest'})
}
function tree(){
 const counts=new Map(),branch=new Set()
 function include(path,n){
   let p=''
   for(const v of path.split('/')){
     if(p)branch.add(p)
     p=p?p+'/'+v:v
     counts.set(p,(counts.get(p)||0)+n)
   }
 }
 for(const p of live.project.folders||[])include(p,0)
 for(const a of pool){
   const k=binFor(a)
   if(k.startsWith('/'))counts.set(k,(counts.get(k)||0)+1)
   else include(k,1)
 }
 paths=[...counts.keys()].filter(k=>!k.startsWith('/')).sort((a,b)=>a.localeCompare(b,'zh-CN',{numeric:true}))
 const used=activeAssets()
 if(used.length)counts.set('/refs',used.length)
 const keys=[...(used.length?['/refs']:[]),...paths,...(counts.has('/root')?['/root']:[])]
 if(binProject!==live.pid){
   binProject=live.pid;selectedBin=used.length?'/refs':localStorage.getItem('twBin-'+live.pid);folded.clear()
   filter='all';$('#search').value=''
 }
 if(!counts.has(selectedBin))selectedBin=keys[0]||''
 const markup=keys.map(k=>{
   const custom=!k.startsWith('/'),depth=custom?k.split('/').length-1:0
   if(custom&&[...folded].some(parent=>k.startsWith(parent+'/')))return ''
   const name=custom?binLabel(k).split('/').pop():defaultBins[k]
   return '<button class="binrow '+(selectedBin===k?'chosen':'')+'" data-bin="'+esc(k)+'" title="'+esc(custom?binLabel(k):name)+'" style="--depth:'+Math.min(5,depth)+'" aria-pressed="'+(selectedBin===k)+'">'+
    '<span class="twist '+(folded.has(k)?'folded':'')+'">'+(branch.has(k)?icon('down'):'')+'</span>'+icon(k==='/refs'?'ref':'folder')+'<span class="cut">'+esc(name)+'</span><small>'+counts.get(k)+'</small></button>'
 }).join('')
 if($('#tree').dataset.markup!==markup){$('#tree').innerHTML=markup;$('#tree').dataset.markup=markup}
}
$('#tree').onclick=e=>{
 const b=e.target.closest('[data-bin]');if(!b)return
 const k=b.dataset.bin
 if(e.target.closest('.twist')&&b.querySelector('.twist i')){
   if(folded.has(k))folded.delete(k)
   else {folded.add(k);if(selectedBin.startsWith(k+'/'))selectedBin=k}
   grid()
 }else selectBin(k)
}
$('#search').onkeydown=e=>{if(e.key==='Escape'){$('#search').value='';grid()}}
function pathChoices(selected=''){
 return '<select id="parentBin" aria-label="目标目录"><option value="">项目根目录</option>'+paths.map(k=>'<option '+(selected===k?'selected':'')+' value="'+esc(k)+'">'+esc(binLabel(k))+'</option>').join('')+'</select>'
}
function openNewBin(){
 modal('新建文件夹','<div class="row">'+pathChoices(selectedBin)+'</div><div class="row"><input id="binName" maxlength="96" placeholder="文件夹名称"><button class="primary" id="createBin">创建</button></div>',true)
 bind('createBin',async()=>{
   const s=$('#binName').value.trim(),parent=$('#parentBin').value
   if(!s||/[\\/]/.test(s)||s==='.'||s==='..')return $('#binName').focus()
   const folder=(parent?parent+'/':'')+s
   await act('bins',{folder});closeDlg();selectBin(folder)
 })
 $('#binName').focus();$('#binName').onkeydown=e=>{if(e.key==='Enter')$('#createBin').click()}
}
function openFolderImport(){$('#directory').value='';$('#directory').click()}
function removedMedia(){
 const media=new Map(live.project.media.map(m=>[m.file,m]))
 return (live.project.hidden||[]).map(f=>media.get(f)).filter(m=>m&&!m.referenceOnly)
}
async function removeTile(file){
 if(!pool.some(m=>m.file===file))return
 await act('library',{act:'remove',file})
 say('已移出素材库')
}
bind('removed',()=>{
 const pid=live.pid,rows=removedMedia()
 if(!rows.length)return
 moving()?.pause()
 modal('回收站','<div id="removedPreview"></div><div id="removedList" data-pid="'+esc(pid)+'">'+rows.map((m,i)=>
  '<div class="removedRow"><button data-removed-preview="'+i+'" title="预览 '+esc(m.name)+'"><span class="thumb">'+thumb(m)+(m.type==='video'?'<span class="tag">'+icon('video')+'</span>':'')+'</span><span class="cut">'+esc(m.name)+'</span></button>'+
  '<button data-bring="'+esc(m.file)+'">'+icon('reset')+'恢复</button></div>').join('')+'</div>')
 const viewer=$('#removedPreview')
 function inspect(button){
  const m=rows[button.dataset.removedPreview]
  const node=document.createElement(m.type==='image'?'img':m.type)
  node.alt=m.name;node.controls=true
  node.onerror=()=>{if(viewer.contains(node))viewer.textContent='无法预览该文件'}
  viewer.replaceChildren(node);node.src=url(m)
  $$('[data-removed-preview]').forEach(b=>b.setAttribute('aria-pressed',String(b===button)))
 }
 $$('[data-removed-preview]').forEach(b=>b.onclick=()=>inspect(b))
 inspect($('[data-removed-preview]'))
 $$('[data-bring]').forEach(b=>b.onclick=safe(async()=>{
  const file=b.dataset.bring
  if(live.pid!==pid)return
  b.disabled=true
  try{
   await act('library',{pid,act:'restore',file})
   if(live.pid!==pid||!item(file))return
   if(viewer.isConnected)closeDlg()
   selectBin(binFor(item(file)));say('已加入素材库')
  }finally{b.disabled=false}
 }))
})
$('#grid').oncontextmenu=e=>{
 const key=e.target.closest('.tile')?.dataset.file;if(!key||!pool.some(a=>a.file===key))return
 e.preventDefault()
 modal('素材操作','<div class="row"><input id="displayName" aria-label="素材名称" maxlength="180" value="'+esc(item(key).name)+'"><button id="removeAsset">'+icon('x')+'移出素材库</button></div><div class="row">'+pathChoices(binFor(item(key)))+'<button id="moveBin" class="primary">移动</button></div>',true)
 if(canUpscale(item(key))){
  $('#modal').insertAdjacentHTML('beforeend','<div class="row"><button id="sendSuper">'+icon('upscale')+'发送到超清</button></div>')
  bind('sendSuper',()=>{closeDlg();return sendSuper(key)})
 }
 bind('removeAsset',async()=>{closeDlg();await removeTile(key)})
 bind('moveBin',async()=>{const folder=$('#parentBin').value;await act('bins',{folder,file:key,displayName:$('#displayName').value});closeDlg();selectBin(binFor(item(key)))})
}
$('#directory').onchange=safe(e=>upload([...e.target.files],'',''))
async function droppedFiles(entries){
 const result=[]
 async function read(entry){
   if(entry.isFile){
     const file=await new Promise((ok,no)=>entry.file(ok,no));file.binPath=entry.fullPath.slice(1);result.push(file);return
   }
   const reader=entry.createReader()
   while(true){
     const batch=await new Promise((ok,no)=>reader.readEntries(ok,no))
     if(!batch.length)break
     for(const child of batch)await read(child)
   }
 }
 for(const e of entries)await read(e)
 return result
}
function grid(){
 tree()
 const q=$('#search').value.trim().toLowerCase()
 const matches=q?pool.filter(a=>(a.name+' '+(defaultBins[binFor(a)]||binLabel(binFor(a)))).toLowerCase().includes(q)):
   selectedBin==='/refs'?activeAssets():pool.filter(a=>binFor(a)===selectedBin||binFor(a).startsWith(selectedBin+'/'))
 const types=new Set(matches.map(a=>a.type))
 $('#filters').hidden=types.size<2
 if(!types.has(filter))filter='all'
 const arr=matches.filter(a=>filter==='all'||filter===a.type)
 $('#total').textContent=matches.length
 if(!$('#filters').children.length)$('#filters').innerHTML=Object.entries(kinds).map(([k,v])=>'<button title="'+v+'" aria-label="'+v+'" data-filter="'+k+'" class="'+(filter===k?'on':'')+'">'+icon(k==='audio'?'dub':k)+'</button>').join('')
 $$('#filters button').forEach(b=>{b.hidden=b.dataset.filter!=='all'&&!types.has(b.dataset.filter);b.classList.toggle('on',b.dataset.filter===filter);b.setAttribute('aria-pressed',String(b.dataset.filter===filter))})
 let box=$('#grid');box.classList.toggle('list',listMode)
 $('#layout').title=listMode?'切换网格视图':'切换列表视图'
 $('#layout').setAttribute('aria-label',$('#layout').title)
 if($('#layout').dataset.icon!==String(listMode)){$('#layout').innerHTML=icon(listMode?'all':'list');$('#layout').dataset.icon=String(listMode)}
 $('#sort').title=sortNew?'最新在前':'最早在前'
 $('#sort').setAttribute('aria-label',$('#sort').title)
 $('#sort').classList.toggle('ascending',!sortNew)
 const hash=JSON.stringify([selectedBin,arr.map(a=>[a.file,a.name,pool.includes(a)]),sortNew])
 if(box.dataset.hash!==hash){box.scrollTop=0;
 box.dataset.hash=hash
 box.innerHTML=(sortNew?arr:arr.reverse()).map(a=>
  '<article draggable="true" class="tile" data-file="'+esc(a.file)+'">'+
   '<button class="assetView" title="'+esc(a.name)+'" aria-label="预览 '+esc(a.name)+'"><span class="thumb">'+thumb(a)+'<span class="tag">'+icon(a.type)+'</span></span><span class="name cut">'+esc(a.name)+'</span></button>'+
   '<div class="mediaActions"><button class="add" title="加入参考" aria-label="加入参考">'+icon('plus')+'</button>'+
   (pool.includes(a)?'<button class="remove-tile" title="移出素材库" aria-label="移出素材库">'+icon('x')+'</button>':'')+'</div></article>'
 ).join('')||'<div class="emptymsg">'+(pool.length?(q||filter!=='all'?'没有匹配的素材':'<button id="browse">'+icon('plus')+'导入素材</button>'):'<button id="browse">'+icon('plus')+'导入素材</button>')+'</div>'
 }
 $$('.tile').forEach(el=>el.classList.toggle('chosen',el.dataset.file===showing))
}
// Browser preferences only. Never change clip audio or shared generation settings.
const storedVolume=Number(localStorage.twVolume)
const playback={
 volume:storedVolume>=0&&storedVolume<=1?storedVolume:1,
 muted:localStorage.twMuted==='1',loop:localStorage.twLoop==='1'
}
function applyPlayback(node){
 if(!node)return
 node.volume=playback.volume
 node.muted=playback.muted
 node.loop=playback.loop
}
function syncVolumeControls(){
 const level=Math.round(playback.volume*100),silent=playback.muted||!level
 for(const ctrl of $$('.volumeCtrl')){
  const slider=ctrl.querySelector('input'),button=ctrl.querySelector('button')
  slider.value=level
  range(slider)
  ctrl.querySelector('output').value=level+'%'
  slider.setAttribute('aria-valuetext',level+'%')
  button.title=uiText(silent?'取消静音':'静音')
  button.setAttribute('aria-label',button.title)
  button.setAttribute('aria-pressed',String(silent))
  button.innerHTML=icon(silent?'silent':'audio')
 }
}
function toggleMute(){
 if(!playback.volume){
  const prior=Number(localStorage.twAudibleVolume)
  setPlayback({volume:prior>0&&prior<=1?prior:1,muted:false})
 }else setPlayback({muted:!playback.muted})
}
function setPlayback(changes){
 Object.assign(playback,changes)
 if(playback.volume>0)localStorage.twAudibleVolume=playback.volume
 localStorage.twVolume=playback.volume
 localStorage.twMuted=Number(playback.muted)
 localStorage.twLoop=Number(playback.loop)
 applyPlayback(moving())
 applyPlayback(srPlayer)
 syncVolumeControls()
 player()
}
function player(){
 const v=$('#media video,#media audio')
 for(let b of ['back','next','play','mute','loop','seek'])$('#'+b).disabled=!v
 $('#play').innerHTML=icon(!v||v.paused?'play':'pause')
 $('#playerVolume').disabled=!v
 $('#loop').classList.toggle('on',!!v?.loop)
 $('#pos').textContent=stamp(v?.currentTime)
 $('#len').textContent=stamp(v?.duration)
 $('#seek').value=v?.duration?v.currentTime/v.duration*1000:0;range($('#seek'))
}
// A queue selection belongs to this monitor only. Never write the job back to the draft.
let taskFocus=null
function closeTask(){
 if(!taskFocus)return
 taskFocus=null
 $('#taskPreview').parentElement.classList.remove('reviewing')
 $('#taskHeading').hidden=$('#taskPreview').hidden=true
 $('#taskPreview').replaceChildren()
}
function syncTaskFocus(){
 if(!taskFocus)return
 const {id,pid,page}=taskFocus
 if(pid!==live.pid||page!==monitorPage())return closeTask()
 const running=live.running?.id===id?live.running:null
 if(!running&&!live.queue.some(j=>j.id===id))return closeTask()
 const status=running?uiText(running.stage||'渲染中'):uiText(live.paused?'队列已暂停':'等待')
 const label=$('#taskHeading span:nth-child(2)')
 if(label.textContent!==status)label.textContent=status
}
function inspectTask(job){
 if(taskFocus?.id===job.id)return $('#exitTask').click()
 expandPrompt(false)
 window.closePair?.()
 const monitor=srPage.hidden?$('.monitor'):$('.srMonitor')
 monitor.querySelectorAll('video,audio').forEach(v=>v.pause())
 monitor.querySelector('.bar').prepend($('#taskHeading'))
 monitor.querySelector('.bar').after($('#taskPreview'))
 resetInspection()
 taskFocus={id:job.id,pid:live.pid,page:monitorPage()}
 $('#taskHeading span').textContent=job.label||job.outputName||job.id
 $('#taskHeading').hidden=$('#taskPreview').hidden=false
 monitor.classList.add('reviewing')
 drawTaskPreview(job)
 syncBar()
}
bind('exitTask',()=>{closeTask();syncBar();window.syncPair?.()})
// Follow completed outputs locally. A render must not edit the shared draft or its undo stack.
let newestResult='',resultState,monitorKey=''
// Only an explicit selection or a new completion can populate a fresh document.
const monitors=new Map(),initialResults=new Map()
function monitorFile(){
 if(resultState?.cleared)return ''
 if(lastFinish)return lastFinish
 return item(d.view)&&(!isImagePage()||item(d.view).type==='image')?d.view:''
}
function syncResult(switched,viewChanged){
 if(!initialResults.has(live.pid))initialResults.set(live.pid,new Set(historyJobs().filter(j=>j.status==='done').map(j=>j.id)))
 const key=(isImagePage()?'twPictureMonitor-':'twMonitor-')+live.pid
 switched=switched||key!==monitorKey
 monitorKey=key
 const latest=pageJobs().filter(j=>jobPage(j)!=='upscale'&&!j.segment&&j.status==='done'&&resultType(j))
   .sort((x,y)=>(y.end||y.start)-(x.end||x.start))[0]
 newestResult=latest?resultFile(latest):''
 if(switched){
  $('#batchCount').value='1'
  resultState=monitors.get(key)
  lastFinish=resultState?.view===d.view?resultState?.auto||'':''
 }else if(viewChanged)lastFinish=''
 const completed=!!latest&&!initialResults.get(live.pid).has(latest.id)&&
  (!resultState||latest.id!==resultState.id&&(latest.end||latest.start)>resultState.time)
 if(completed)lastFinish=newestResult
 const removed=!!lastFinish&&lastFinish!==newestResult
 if(removed)lastFinish=''
 const cleared=!completed&&(removed||!resultState||resultState.cleared&&(switched?resultState.view===d.view:!viewChanged))
 resultState={cleared,id:latest?.id||'',time:Math.max(resultState?.time||0,latest?(latest.end||latest.start):0)}
 rememberMonitor()
 return completed
}
function rememberMonitor(){
 if(resultState)monitors.set(monitorKey,{...resultState,view:d.view,auto:lastFinish})
}
function revealResult(){
 const card=[...reel.children].find(el=>el.classList.contains('current'))
 if(!card)return
 const bounds=reel.getBoundingClientRect(),rect=card.getBoundingClientRect()
 if(reel.classList.contains('filmstrip')){
  if(rect.left<bounds.left)reel.scrollLeft+=rect.left-bounds.left
  else if(rect.right>bounds.right)reel.scrollLeft+=rect.right-bounds.right
 }else if(rect.top<bounds.top)reel.scrollTop+=rect.top-bounds.top
 else if(rect.bottom>bounds.bottom)reel.scrollTop+=rect.bottom-bounds.bottom
}
function viewMedia(file){
 if(latentUI.isFile(file))return safe(()=>latentUI.open(file))()
 if(!item(file))return
 if(taskFocus)$('#exitTask').click()
 if(window.segmentsUI?.active()&&!usesSamplingMonitor(live.running))window.segmentsUI.browse()
 if(usesSamplingMonitor(live.running))return openMediaViewer(file)
 if(!srPage.hidden)leaveSuper()
 expandPrompt(false)
 preview(file,true)
}
function openMediaViewer(file,inlineVideo=null){
 if(latentUI.isFile(file))return safe(()=>latentUI.open(file))()
 const asset=item(file)
 if(!asset)return
 const viewer=$('#mediaViewer'),surface=$('#viewerMedia')
 const media=inlineVideo||document.createElement(asset.type==='image'?'img':asset.type)
 if(inlineVideo){
  // Reuse the decoder and keep the video's time, volume and speed in the template.
  const slot=media.parentElement
  media.controls=true
  function fit(){
   if(media.videoHeight)media.style.width='min(92vw, calc((92dvh - 40px) * '+media.videoWidth/media.videoHeight+'))'
  }
  fit()
  media.addEventListener('loadedmetadata',fit)
  viewer.addEventListener('close',()=>{
   media.pause()
   media.removeEventListener('loadedmetadata',fit)
   media.style.removeProperty('width')
   slot.prepend(media)
   media.controls=false
  },{once:true})
 }else if(asset.type==='image')media.alt=asset.name
 else{
  media.controls=true
  media.preload='metadata'
  media.playsInline=true
  applyPlayback(media)
  media.loop=false
 }
 if(!inlineVideo)media.src=url(asset)
 media.onerror=()=>{if(media.isConnected)say('无法预览该文件')}
 surface.replaceChildren(media)
 $('#viewerName').textContent=asset.name
 const save=$('#viewerSave'),result=jobs.find(job=>resultFile(job)===file)
 save.href=url(asset)
 save.download=result?.outputName||asset.name||file
 if(!viewer.open)viewer.showModal()
 if(inlineVideo)media.play().catch(()=>{}) // Native controls remain available if autoplay is blocked.
}
const mediaViewer=$('#mediaViewer')
let viewerDownOutside=false
mediaViewer.onpointerdown=e=>{viewerDownOutside=e.target===mediaViewer}
mediaViewer.onclick=e=>{if(e.target===mediaViewer&&viewerDownOutside)mediaViewer.close()}
mediaViewer.onclose=()=>{
 if(mediaViewer.open)return
 const surface=$('#viewerMedia')
 surface.querySelector('video,audio')?.pause()
 surface.replaceChildren()
}
bind('viewerClose',()=>mediaViewer.close())
bind('clearPicture',async()=>{preview('',true);await flush()})
function preview(f,share=false){
 if(share&&taskFocus)$('#exitTask').click()
 if(latentUI.isFile(f)){if(share)safe(()=>latentUI.open(f))();return}
 if(isImagePage()&&f&&item(f)?.type!=='image'){
  if(share)say('请选择图片')
  return
 }
 if(share||f!==showing)window.closePair?.()
 if(share||f!==showing)window.segmentsUI?.monitorChanged(share?'':f)
 const a=item(f)
 const displayName=jobs.find(j=>resultFile(j)===a?.file)?.outputName||a?.name||(isImagePage()?'':'未选择素材')
 showing=a?.file||''
 window.syncPair?.()
 drawReel()
 $('#clearPicture').disabled=!a
 $('#paintCurrent').disabled=!a
 if(share){
  if(resultState)resultState.cleared=!a
  lastFinish=''
  if(d.view!==showing)set({view:showing})
 }
 rememberMonitor()
 grid()
 if($('#media').dataset.current===showing&&!$('#media').dataset.failed&&(showing||$('#media').dataset.emptyPage===String(isImagePage()))){$('#mediaName').textContent=displayName;return}
 moving()?.pause()
 resetInspection()
 delete $('#media').dataset.failed
 $('#media').dataset.current=showing
 $('#mediaName').textContent=displayName
 $('#dims').textContent=''
 $('#download').hidden=!a;$('#use').disabled=!a
 $('#upscale').hidden=!canUpscale(a)
 if(!a){
  const media=$('#media')
  media.dataset.emptyPage=String(isImagePage())
  media.replaceChildren()
  if(!isImagePage())media.innerHTML='<div class="emptymsg">'+icon('monitor')+'<button id="browse">'+uiText('选择文件或拖入素材')+'</button></div>'
  player();return
 }
 const download=$('#download')
 const job=jobs.find(j=>resultFile(j)===a.file)
 download.href=url(a)
 download.download=job?.outputName||a.file
 const node=document.createElement(a.type==='image'?'img':a.type)
 if(a.type!=='image')applyPlayback(node)
 $('#media').replaceChildren(node)
 if(a.type==='audio'){$('#media').insertAdjacentHTML('beforeend','<div class="emptymsg">'+icon('audio')+esc(a.name)+'</div>')}
 node.onload=node.onloadedmetadata=()=>{if(!node.isConnected)return;let w=node.naturalWidth||node.videoWidth,h=node.naturalHeight||node.videoHeight
 $('#dims').textContent=w?w+' × '+h:'音频';player()}
 node.onplay=node.onpause=node.ontimeupdate=node.onvolumechange=player
 node.onerror=()=>{if(!node.isConnected)return;$('#media').dataset.failed='1';$('#dims').textContent=uiText('无法预览')}
 node.src=url(a);player()
}
const moving=()=>$('#media video,#media audio')
function play(){if(!$('#sampleFrame').hidden)return;let v=moving();if(v)return v.paused?v.play():v.pause()}
function refs(){
 let html=''
 function chip(slot,file,tip,isSource=false){
 let a=item(file)
 if(!a&&file)a=latentUI.isFile(file)?{file,name:latentUI.label(file),type:'latent'}:{file,name:file,type:slot==='source'?'video':'image'}
 const mention=typeof slot==='number'&&d.mode==='ref'?window.h3PromptUI?.refCorner(slot)||'':''
 return a?'<div class="ref" draggable="true" '+(isSource?'data-source="'+esc(file)+'" ':'')+'data-slot="'+slot+'" data-file="'+file+'" title="'+esc(a.name)+'">'+thumb(a)+'<span>'+tip+'</span><button title="移除参考">'+icon('x')+'</button>'+mention+'</div>':
 '<button class="ref empty" title="'+tip+'" data-slot="'+slot+'">'+icon('plus')+(slot==='refs'?'':tip)+'</button>'
 }
 if(d.mode==='ref'){
  const source=window.segmentsUI?.source()
  const media=source&&item(source)
  const parts=[]
  let video=false
  const automatic=()=>'<button class="ref sgSource" data-source="'+esc(source)+'" title="'+esc(media.name)+'">'+thumb(media)+'<span>'+(englishUI?'Clip source':'分段源')+'</span></button>'
  d.refs.forEach((r,i)=>{
   if(media&&!video&&r.type==='video'&&!d.refs.some(v=>v.file===source)){
    video=true
    parts.push(automatic())
   }
   const bound=media&&!video&&r.file===source
   if(bound)video=true
   parts.push(chip(i,r.file,pad(parts.length+1),!!bound))
  })
  if(media&&!video)parts.push(automatic())
  html=parts.join('')+chip('refs','','添加参考')
 }
 if(d.mode==='frames')html=chip('first',d.first,'首帧')+chip('last',d.last,'尾帧')
 if(['dub','extend'].includes(d.mode))html=chip('source',d.source,latentUI.isFile(d.source)?(englishUI?'Latent':'潜空间'):'源视频')
 if(d.mode==='extend'&&cfg.studio?.latentChain)html+='<button class="ref empty" id="avSource">'+icon('stack')+(englishUI?'Latents':'潜空间')+'</button>'
 if($('#refs').dataset.html!==html){$('#refs').innerHTML=html;$('#refs').dataset.html=html}
 window.segmentsUI?.refreshCards()
}
function add(a,slot=''){
 if(!a)return
 if(a.type==='latent'){
  if(!isImagePage()&&d.mode==='extend')return set({source:a.file},true)
  return say(englishUI?'Select video continuation or decode latents':'请使用视频续写或潜空间解码')
 }
 if(window.segmentsUI?.addImage(a))return
 if(isImagePage()){
  if(a.type!=='image')return say('请选择图片')
  if(d.mode==='text')set(imageModeChanges('ref',{...d.pro}))
 }
 if(d.mode==='ref'){
   let refs=d.refs.slice(),idx=refs.findIndex(r=>r.file===a.file)
   const move=slot!==''&&slot!=='refs'
   const entry=idx<0?{file:a.file,type:a.type}:move?refs.splice(idx,1)[0]:{file:a.file,type:a.type,slotId:crypto.randomUUID()}
   refs.splice(move?+slot:refs.length,0,entry)
   set({refs},true)
 }else if(d.mode==='frames'){
    if(a.type!=='image')return say('首尾帧需要图片')
    set({[slot||(!d.first?'first':'last')]:a.file},true)
 }else if(d.mode==='text')say('请切换到全能参考或首尾帧')
 else if(a.type==='video')set({source:a.file},true)
 else say('请选择视频')
}
const mediaAccept=$('#files').accept,imageAccept='.png,.jpg,.jpeg,.webp'
let uploadTarget=null
function acceptedMedia(slot){
 if(slot&&(isImagePage()||d.mode==='frames'))return imageAccept
 return mediaAccept+(cfg.studio?.latentChain&&(!slot||d.mode==='extend')?',.safetensors':'')
}
function browse(slot='',target=null){
 uploadSlot=slot;uploadTarget=target
 const picker=$('#files')
 picker.accept=acceptedMedia(slot)
 picker.value='';picker.click()
}
async function upload(files,slot,target=selectedBin,imagesOnly=false){
 if(slot||target.startsWith('/'))target=''
 const types=(imagesOnly?imageAccept:acceptedMedia(slot)).split(',')
 const valid=files.filter(f=>types.includes('.'+f.name.split('.').pop().toLowerCase())&&f.size>0)
 if(d.mode==='frames'&&slot&&valid.length>(slot==='first'?2:1))return say('请按首尾帧顺序选择图片')
 if(!valid.length&&d.mode==='frames'&&slot)return say('首尾帧需要图片')
 if(!valid.length&&imagesOnly&&!files.some(f=>types.includes('.'+f.name.split('.').pop().toLowerCase())))return say('请选择图片')
 if(!valid.length)return say('没有可导入的文件')
 await flush()
 const pid=live.pid
 let added=[]
 for(const f of valid){
   const relative=(f.webkitRelativePath||f.binPath||'').split('/').slice(0,-1).join('/')
   const folder=slot?'':[target,relative].filter(Boolean).join('/')
   if(live.pid!==pid)throw Error('项目已切换')
   await latentUI.validate(f)
   say(uiText('正在导入')+(valid.length>1?' '+(added.length+1)+'/'+valid.length:'…'))
   added.push(await api('/upload/'+f.name.split('.').pop().toLowerCase(),{folder,referenceOnly:!!slot},f))
 }
 filter='all';$('#search').value='';await sync(true)
 if(!added.length||pid!==live.pid)return
 if(!slot)selectBin(binFor(added[0]))
 if(!isImagePage()&&added[0].type!=='latent')preview(added[0].file,true)
 if(slot)for(let a of added) {
  add(a,slot)
  if(d.mode==='frames'&&slot==='first'&&added.length>1){slot='last';continue}
  if(d.mode!=='ref')break
 }
 const skipped=files.length-valid.length
 const result=slot?(englishUI?'References added':'已添加参考素材'):uiText('已导入')+' '+added.length+(englishUI?'':' 项')
 say(result+(skipped?(englishUI?', skipped '+skipped:'，跳过 '+skipped+' 项'):''))
}
function choosePlan(p,mode){
 const m=mode||(cfg.files[p.dit].mode==='fl'?'text':'ref')
 const pro={...d.pro}
 delete pro.loraGate
 if(pro.extraLoras){
  pro.extraLoras=pro.extraLoras.filter(r=>r.id!==p.lora)
  if(!pro.extraLoras.length)delete pro.extraLoras
 }
 set({pro,mode:m,dit:p.dit,lora:p.lora,steps:p.steps,cfg:p.cfg,sampler:p.sampler,shift:p.lora&&p.lora!=='pikaturbo'?'6/3':'12/3',strength:1,schedule:p.lora!=='pikaturbo'},true)
}
function modeFamilies(mode){
 // Pre-matrix servers still validate a single video family.
 return cfg.h3Modes?.[mode]||(['ref','dub'].includes(mode)?['ref']:['fl'])
}
function matchingModels(mode){
 const families=modeFamilies(mode)
 return Object.values(cfg.files).filter(f=>['dit','extra'].includes(f.kind)&&f.installed)
  .sort((a,b)=>Number(families.includes(b.mode))-Number(families.includes(a.mode)))
}
function changeMode(mode){
 if(mode===d.mode)return
 const models=matchingModels(mode)
 if(!models.length)return say($('#modes [data-mode='+mode+']').title)
 const patch={mode}
 if(mode==='dub'&&latentUI.isFile(d.source))patch.source=''
 if(mode==='frames'&&d.mode==='ref'){
  for(const key of ['first','last'])if(!d[key]&&d.pro[key])patch[key]=d.pro[key]
 }
 if(models.some(f=>f.id===d.dit)){
  return set(patch,true)
 }
 const prefer=modeFamilies(mode)[0]==='fl'?'base':cfg.defaultRef||'pika'
 const plan=cfg.plans.find(p=>p.id===prefer)
 if(isReady(plan))return choosePlan(plan,mode)
 const available=models[0]
 const fallback=cfg.plans.find(p=>p.id===(available.mode==='ref'?'baseref':'base'))
 choosePlan({...fallback,dit:available.id},mode)
}
const isReady=p=>cfg.files[p.dit]?.installed&&(!p.lora||cfg.files[p.lora]?.installed)
const visiblePlans=()=>cfg.plans.filter(p=>!['pikaturbo','lr','l4','l8'].includes(p.lora)||cfg.files[p.lora]?.installed)
const axes=['width','height'].map(id=>({slider:$('#'+id+'Range'),value:$('#'+id+'Value')}))
function snapPixels(n,step=cfg.sizeStep||32){
 if(!Number.isFinite(n)||n<=0||n>2147483647-step)return null
 return Math.max(step,Math.round(n/step)*step)
}
function snapSize(raw){
 const match=String(raw).trim().match(/^(\d+)\s*[xX×]\s*(\d+)$/)
 if(!match)return null
 const sides=match.slice(1).map(v=>snapPixels(+v))
 return sides.every(Boolean)?sides.join('x'):null
}
function showSize(){
 const sides=d.size.split('x').map(Number),step=cfg.sizeStep||32
 const gcd=(x,y)=>y?gcd(y,x%y):x
 const ratio=sides.map(n=>n/gcd(...sides)).join(':')
 const sizes=isImagePage()?['1024x1024','1536x864','864x1536','1280x960','960x1280','2048x1152','1152x2048','2048x2048']:cfg.sizes
 const presets=sizes.filter(x=>snapSize(x)===x).map(x=>[x,x.replace('x',' × ')])
 if(!sizes.includes(d.size))presets.unshift([d.size,'自定义 '+ratio,true])
 opts('#sizePreset',presets,d.size)
 $('#sizePreset').title=ratio
 axes.forEach(({slider,value},i)=>{
   slider.min=value.min=slider.step=value.step=step
   slider.max=Math.max(2048,sides[i])
   slider.value=sides[i];range(slider)
   if(document.activeElement!==value||!value.dataset.editing)value.value=sides[i]
 })
}
function changeSize(raw){
 const size=snapSize(raw)
 if(size&&size!==d.size)set({size})
 showSize()
}
$('#sizePreset').onchange=e=>changeSize(e.target.value)
bind('swapSize',()=>changeSize(d.size.split('x').reverse().join('x')))
axes.forEach(({slider,value},i)=>{
 function commit(n){
   const sides=d.size.split('x')
   sides[i]=n
   changeSize(sides.join('x'))
 }
 slider.oninput=()=>{range(slider);value.value=slider.value}
 slider.onchange=()=>commit(slider.value)
 value.oninput=()=>value.dataset.editing='1'
 value.onkeydown=e=>{
   if(e.key==='Escape'){delete value.dataset.editing;value.value=d.size.split('x')[i];value.blur()}
   if(e.key==='Enter'&&!e.ctrlKey){e.preventDefault();value.blur()}
 }
 value.onblur=()=>{
   if(!value.dataset.editing)return
   delete value.dataset.editing
   const raw=value.valueAsNumber,step=+slider.step
   const aligned=snapPixels(raw,step)
   if(!aligned)return showSize()
   if(raw!==aligned)say(uiText(i?'高度已调整为':'宽度已调整为')+' '+aligned+' px')
   commit(aligned)
 }
})
function canFold(id=d.dit){
 const q=cfg.files[id]?.quant
 return !['w4a4','w4a8','int4','nvfp4','nvfp4a8'].includes(q)
}
function h3Family(dit=d.dit){
 const families=modeFamilies(d.mode),family=cfg.files[dit]?.mode
 if(d.pro?.tool==='still'&&d.mode==='text'&&family==='ref')return 'ref'
 return families.includes(family)?family:families[0]
}
function stillModels(mode){
 return matchingModels(mode)
}
function stillSelection(mode){
 const files=stillModels(mode)
 if(!files.length||files.some(f=>f.id===d.dit))return {}
 const pick=files.find(f=>f.id==='sing')||files[0]
 return {dit:pick.id,lora:'',loraMode:canFold(pick.id)?'fold':'branch'}
}
function fillControls(){
 const family=h3Family()
 const plans=visiblePlans().filter(p=>modeFamilies(d.mode).includes(cfg.files[p.dit].mode)&&(p.lora!=='flowfl'||d.mode==='text'))
 let selected=plans.find(p=>p.dit===d.dit&&p.lora===d.lora&&p.steps===d.steps&&p.sampler===d.sampler&&p.cfg===d.cfg)
 opts('#plan',[['','自定义',true],...plans.map(p=>[p.id,p.title+(isReady(p)?'':' (未安装)'),!isReady(p)])],selected?.id||'')
 for(let k of ['dit','text','video','audio','lora']){
  const models=k==='dit'?matchingModels(d.mode):Object.values(cfg.files).filter(o=>o.installed&&(o.kind===k||(['video','audio'].includes(k)&&['video','audio'].includes(o.kind))))
  let choices=models.sort((a,b)=>Number(b.kind===k)-Number(a.kind===k)).map(o=>[o.id,o.title+' '+o.code])
  if(['text','audio','video'].includes(k))choices.unshift(['','自动'])
 if(k==='lora'){
  choices=choices.filter(([id])=>id===d.lora||!d.pro?.extraLoras?.some(r=>r.id===id))
  choices.unshift(['',d.lora?'无':'选择 LoRA'])
 }
 if(!choices.some(x=>x[0]===d[k]))choices.unshift([d[k],'未安装',true])
 opts('[data-key='+k+']',choices,d[k])
 }
 showSize()
 opts('[data-key=sampler]',cfg.samplers,d.sampler)
 opts('[data-key=shift]',['6/3','12/3','3/3'],d.shift)
}
function showFrameCount(){
 const field=$('#duration input')
 $('#frameCount').textContent=field.validity.valid?toFrames(field.value)+' '+uiText('帧'):'—'
}
$('#frameRate').textContent=h3Fps+' fps'
function inputValue(el){
 const value=d[el.dataset.key]
 if(el.dataset.key==='vram'&&value==='auto')return ''
 return el.hasAttribute('data-seconds')?toSeconds(value):value
}
const imageTool=tool=>['ideogram','image','still'].includes(tool)
function isImagePage(){return imageTool(d.pro?.tool)}
function imageMode(){
 return Object.hasOwn(d.pro||{},'canvas')?'mask':d.mode==='ref'?'ref':'text'
}
function checkpointFamily(n){
 return cfg.studio.checkpointFamilies?.[n]??(/ideogram/i.test(n)?'ideogram':/h3[-_ ]?image/i.test(n)?'image':'')
}
function imageWeights(tool){
 return Object.keys(cfg.studio.weights.extra).sort((a,b)=>Number(checkpointFamily(b)===tool)-Number(checkpointFamily(a)===tool)||Number(/int8/i.test(b))-Number(/int8/i.test(a))||a.localeCompare(b))
}
async function changePage(page){
 if(!srPage.hidden)leaveSuper()
 if((page==='image')===isImagePage())return
 await flush()
 await studioAction('page',{page})
}
bind('videoPage',()=>changePage('video'))
bind('imagePage',()=>changePage('image'))
function pictureTool(tool){
 const pro={tool}
 if(d.pro.negative)pro.negative=d.pro.negative
 if(tool!=='still')pro.checkpoint=imageWeights(tool).find(n=>checkpointFamily(n)===tool)||''
 const refs=(d.refs||[]).filter(r=>r.type==='image')
 const mode=refs.length?'ref':'text'
 set({pro,mode,refs,...(tool==='still'?stillSelection(mode):{}),lora:'',steps:tool==='ideogram'?12:20,sampler:'euler',cfg:1},true)
}
$('#pictureFamily').onchange=e=>pictureTool(e.target.value)
$('#pictureArea').onchange=e=>{if(e.target.reportValidity())pictureField('area',e.target.value)}
function pictureField(key,value){
 const pro={...d.pro,[key]:value}
 if(key==='pictureLoad')assignGate(pro,'pictureGate',gateForLoad({gate:pro.pictureGate},value))
 if(key==='canvas'&&value!==d.pro.canvas)delete pro.mask
 set({pro},true)
}
for(const [id,key] of Object.entries({pictureCheckpoint:'checkpoint',pictureCanvas:'canvas',pictureMatte:'mask',pictureDenoise:'denoise',pictureFeather:'feather',pictureGrow:'grow',pictureDiff:'diff-diffusion'}))
 $('#'+id).onchange=e=>pictureField(key,e.target.value)
for(const key of ['pictureText','pictureVae','pictureQuant','pictureLoad','image-vae']){
 $('#'+key).onchange=e=>pictureField(key,e.target.value)
}
$('#snapback').onchange=e=>pictureField('snapback',e.target.checked?'on':'off')
function pictureLoraRows(){
 const p=d.pro
 return [...(p.pictureLora?[{id:p.pictureLora,strength:p.pictureStrength||'1',load:p.pictureLoad||'fold',gate:p.pictureGate}]:[]),...(p.pictureLoras||[])]
}
const pictureStackKey=(files=Object.keys(cfg.studio.weights.pictureLora||{}),rows=pictureLoraRows())=>JSON.stringify([live.pid,files,rows,cfg.studio.loraGates])
function drawPictureStack(){
 const stack=$('#pictureStack')
 stack.hidden=!['ideogram','image'].includes(d.pro?.tool)
 if(stack.hidden)return
 const files=Object.keys(cfg.studio.weights.pictureLora||{}),rows=pictureLoraRows()
 const choices=files.filter(id=>!rows.some(r=>r.id===id))
 const sig=pictureStackKey(files,rows)
 if(stack.signature===sig)return
 stack.signature=sig
 const firstLoad=$('#pictureLoad').parentElement,expanded=expandedRanges(stack)
 stack.replaceChildren()
 if(!rows.length){firstLoad.hidden=true;stack.append(firstLoad)}
 for(let i=0;i<rows.length+Number(!rows.length||choices.length>0);i++){
  const r=rows[i],label=document.createElement('label'),sel=document.createElement('select')
  sel.id=i?'pictureLora'+i:'pictureLora'
  label.append('LoRA'+(i?' '+(i+1):''),sel);stack.append(label)
  opts('#'+sel.id,[['','无'],...(r?[r.id]:[]),...choices],r?.id||'')
  sel.onchange=()=>updatePictureLora(i,sel.value,r?.strength||'1')
  if(!r)continue
  const field=document.createElement('label')
  field.innerHTML=uiText('强度')+'<input type="range" min="-2" max="2" step=".05"><input type="number" step="any" aria-label="LoRA">'
  stack.append(field)
  const slider=field.querySelector('input'),value=field.querySelector('[type=number]')
  slider.id='pictureStrength'+(i||'')
  slider.oninput=()=>{range(slider);value.value=slider.value}
  slider.value=r.strength;range(slider);value.value=r.strength
  value.onchange=()=>{
   if(!Number.isFinite(value.valueAsNumber)){value.value=r.strength;return}
   updatePictureLora(i,r.id,String(value.valueAsNumber))
  }
  slider.onchange=()=>updatePictureLora(i,r.id,slider.value)
  if(!i){
   firstLoad.hidden=false
   stack.append(firstLoad)
  }else{
   const field=firstLoad.cloneNode(true),mode=field.querySelector('select')
   field.hidden=false;mode.id='pictureLoad'+i;mode.value=r.load||d.pro.pictureLoad||'fold'
   mode.onchange=()=>updatePictureLora(i,r.id,r.strength,mode.value)
   stack.append(field)
  }
  appendLoraRange(stack,true,i,rows,expanded)
 }
}
function updatePictureLora(i,id,strength,load){
 const rows=pictureLoraRows(),current=rows[i]
 if(id){
  const mode=load||current?.load||d.pro.pictureLoad||'fold'
  rows[i]={id,strength,load:mode}
  if(current?.id===id)assignGate(rows[i],'gate',gateForLoad(current,mode))
 }else rows.splice(i,1)
 savePictureRows(rows)
}
function savePictureRows(rows,redraw=true){
 const pro={...d.pro}
 delete pro.pictureLora;delete pro.pictureStrength;delete pro.pictureLoras
 assignGate(pro,'pictureGate',rows[0]?.gate)
 if(rows.length){pro.pictureLoad=rows[0].load||pro.pictureLoad||'fold';pro.pictureLora=rows[0].id;pro.pictureStrength=rows[0].strength}
 if(rows.length>1)pro.pictureLoras=rows.slice(1)
 set({pro},redraw)
}
$('#pictureInvert').onchange=e=>pictureField('invert',e.target.checked?'on':'off')
$('#pictureDenoise').oninput=e=>{range(e.target);$('#pictureAmount').textContent=e.target.value}
$('#imageModes').onclick=e=>{
 const mode=e.target.closest('[data-still]')?.dataset.still
 if(!mode||mode===imageMode())return
 const pro={...d.pro}
 if(mode==='text')delete pro.snapback
 for(const k of ['canvas','mask','grow','invert','denoise','feather','diff-diffusion'])delete pro[k]
 if(mode==='mask')pro.canvas=(item(showing)?.type==='image'?showing:d.refs[0]?.file)||''
 const next=mode==='text'?'text':'ref'
 set(imageModeChanges(next,pro),true)
}
function imageModeChanges(mode,pro){
 const changes=pro.tool==='still'?stillSelection(mode):{}
 if(changes.dit){delete pro.extraLoras;delete pro.loraGate}
 return {mode,pro,...changes}
}
function setupMaskEditor(){
 const dialog=$('#maskEditor'),photo=$('#maskBoard img'),canvas=$('#maskBoard canvas')
 const cursor=document.createElement('span')
 cursor.className='maskCursor'
 canvas.after(cursor)
 canvas.onpointerleave=()=>{cursor.hidden=true}
 cursor.hidden=true
 const ctx=canvas.getContext('2d'),size=$('#maskSize'),apply=$('#maskApply')
 let source,pid,erase=false,strokes=[],active=null
 function tool(value){
  erase=value
  $('#maskBrush').setAttribute('aria-pressed',String(!value))
  $('#maskErase').setAttribute('aria-pressed',String(value))
 }
 function line(stroke,a,b){
  ctx.globalCompositeOperation=stroke.erase?'destination-out':'source-over'
  ctx.strokeStyle=ctx.fillStyle='#ff4058'
  ctx.lineCap='round'
  ctx.lineWidth=stroke.width
  ctx.beginPath()
  if(!b){ctx.arc(a.x,a.y,stroke.width/2,0,Math.PI*2);ctx.fill()}
  else{ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y);ctx.stroke()}
 }
 function replay(){
  ctx.clearRect(0,0,canvas.width,canvas.height)
  for(const s of strokes){
   line(s,s.points[0])
   for(let i=1;i<s.points.length;i++)line(s,s.points[i-1],s.points[i])
  }
  $('#maskUndo').disabled=!strokes.length
 }
 function point(e){
  const r=canvas.getBoundingClientRect()
  return {x:(e.clientX-r.left)*canvas.width/r.width,y:(e.clientY-r.top)*canvas.height/r.height}
 }
 canvas.onpointerdown=e=>{
  if(e.button!==0||active||apply.disabled)return
  canvas.setPointerCapture(e.pointerId)
  active={id:e.pointerId,erase,width:Number(size.value),points:[point(e)]}
  strokes.push(active)
  line(active,active.points[0])
  $('#maskUndo').disabled=false
 }
 canvas.onpointermove=e=>{
  const rect=canvas.getBoundingClientRect()
  cursor.hidden=false
  cursor.style.width=(size.value*rect.width/canvas.width)+'px'
  cursor.style.left=(e.clientX-rect.left)+'px'
  cursor.style.top=(e.clientY-rect.top)+'px'
  if(active?.id!==e.pointerId)return
  const b=point(e)
  line(active,active.points.at(-1),b)
  active.points.push(b)
 }
 canvas.onlostpointercapture=e=>{if(active?.id===e.pointerId)active=null}
 size.oninput=()=>{$('#maskEditor output').textContent=size.value+' px';range(size)}
 bind('maskErase',()=>tool(true))
 bind('maskBrush',()=>tool(false))
 bind('maskClear',()=>{active=null;strokes=[];replay()})
 bind('maskUndo',()=>{active=null;strokes.pop();replay()})
 bind('maskCancel',()=>dialog.close())
 dialog.onclose=()=>{cursor.hidden=true;active=null;strokes=[];canvas.width=canvas.height=1;photo.removeAttribute('src')}
 bind('paintMask',async()=>{
  source=$('#pictureCanvas').value
  pid=live.pid
  if(!source)return say(uiText('请先选择原始画面'))
  photo.src=url({file:source})
  await photo.decode()
  canvas.width=photo.naturalWidth
  canvas.height=photo.naturalHeight
  strokes=[];tool(false);replay();size.oninput()
  dialog.showModal()
 })
 bind('maskApply',async()=>{
  if(!strokes.length)return say(uiText('请先绘制蒙版'))
  const valid=()=>dialog.open&&live.pid===pid&&d.pro?.canvas===source
  apply.disabled=true
  try{
   const out=document.createElement('canvas')
   out.width=canvas.width;out.height=canvas.height
   const target=out.getContext('2d')
   target.drawImage(canvas,0,0)
   const pixels=target.getImageData(0,0,out.width,out.height),data=pixels.data
   let painted=false
   for(let i=0;i<data.length;i+=4){
    if(data[i+3])painted=true
    data[i]=data[i+1]=data[i+2]=data[i+3];data[i+3]=255
   }
   if(!painted)return say(uiText('请先绘制蒙版'))
   target.putImageData(pixels,0,0)
   const blob=await new Promise(resolve=>out.toBlob(resolve,'image/png'))
   if(!blob)throw Error('PNG export failed')
   await flush()
   if(!valid())return dialog.close()
   const file=new File([blob],'mask-'+Date.now()+'.png',{type:'image/png'})
   const res=await api('/upload/png',{folder:'Masks'},file)
   await sync(true)
   if(valid())pictureField('mask',res.file)
   dialog.close()
  }finally{apply.disabled=false}
 })
}
setupMaskEditor()
function imageLibrary(open){
 document.body.classList.toggle('imageLibrary',open)
 const tabs=$('#imageTabs'),bar=$(open?'.assetPanel>.bar':'.inspectorBar')
 if(tabs.parentElement!==bar)bar.prepend(tabs)
 for(const button of tabs.children){
  const selected=(button.id==='imageLibrary')===open
  button.classList.toggle('on',selected)
  button.setAttribute('aria-pressed',String(selected))
 }
}
bind('imageLibrary',()=>imageLibrary(true))
bind('backParams',()=>imageLibrary(false))
const progressBoxes={image:$('#pictureProgress')}
for(const [page,id,parent] of [['video','videoProgress','.player'],['upscale','srProgress','.srMonitor']]){
 const box=progressBoxes.image.cloneNode(true)
 box.id=id
 $(parent).append(box)
 progressBoxes[page]=box
}
let progressPulse
function monitorProgress(r){
 const page=monitorPage()
 const box=monitorOwns(r)?progressBoxes[page]:null
 const video=progressBoxes.video
 const slot=window.segmentsUI?.active()&&$('#segmentsView footer .fill')
 if(slot&&slot.nextElementSibling!==video)slot.after(video)
 else if(!slot&&video.parentElement!==$('.player'))$('.player').append(video)
 for(const el of Object.values(progressBoxes))el.hidden=el!==box
 clearInterval(progressPulse);progressPulse=null
 if(!box)return
 const stage=r.stage||''
 const step=stage.match(/(\d+)\s*\/\s*(\d+)/),pct=stage.match(/(\d+(?:\.\d+)?)%/)
 const completed=['解码','导出'].includes(stage)&&r.log?.match(/(?:^|\n)step (\d+)\/\1(?=\s|$)/)
 const value=completed?100:pct?Number(pct[1]):step&&+step[2]?100*step[1]/step[2]:null
 const bar=box.querySelector('code')
 const count=Math.max(8,Math.min(64,Math.floor((box.clientWidth-215)/10)))
 if(bar.childElementCount!==count)bar.innerHTML='<b></b>'.repeat(count)
 const label=step?(englishUI?'step ':'采样 ')+step[1]+'/'+step[2]:uiText(stage)+(completed?' '+completed[1]+'/'+completed[1]:'')
 box.querySelector('span').textContent=label
 box.setAttribute('aria-label',label)
 box.querySelector('time').textContent=r.start?Math.max(0,live.clock-r.start).toFixed(1)+' s':''
 function render(fraction){
  const pulse=fraction==null
  const width=bar.childElementCount,span=width-1
  const center=pulse?span-Math.abs(performance.now()/100%(span*2)-span):width*fraction
  for(let i=0;i<width;i++){
   const level=pulse?4-Math.floor(Math.abs(i-center)):fraction>=1?4:fraction<=0?0:Math.ceil(center-i+1)
   const glyph=['','░','▒','▓','█'][Math.min(4,Math.max(0,level))]
   if(bar.children[i].textContent!==glyph)bar.children[i].textContent=glyph
  }
 }
 if(value==null){
  box.removeAttribute('aria-valuenow')
  render(null);progressPulse=setInterval(()=>render(null),100)
 }else{
  box.setAttribute('aria-valuenow',Math.round(value))
  render(value/100)
 }
}
function drawNegativePrompt(){
 const toggle=$('#negativeToggle'),field=$('#negativePrompt')
 const visible=['still','image'].includes(d.pro?.tool)&&cfg.studio.imageNegativeSupported!==false
 toggle.hidden=!visible
 field.hidden=!visible||toggle.getAttribute('aria-expanded')!=='true'
 if(!visible)return
 const saved=cfg.studio.imageNegativeSupported===undefined&&d.cfg<=1?sessionStorage.getItem('twNegative-'+live.pid):''
 const text=d.pro.negative||saved||''
 if(field.value!==text)field.value=text
 field.disabled=d.cfg<=1
 $('#negativeHint').textContent=field.disabled?uiText('CFG 大于 1 时生效'):text.trim()?String(text.length):''
}
bind('negativeToggle',()=>{
 const open=$('#negativePrompt').hidden
 $('#negativeToggle').setAttribute('aria-expanded',String(open))
 drawNegativePrompt()
 if(open&&!$('#negativePrompt').disabled)$('#negativePrompt').focus()
})
$('#negativePrompt').oninput=e=>{
 const pro={...d.pro,negative:e.target.value}
 if(!pro.negative)delete pro.negative
 set({pro})
 drawNegativePrompt()
}
function drawPicturePage(){
 const on=isImagePage(),body=document.body
 if(on!==body.classList.contains('imagePage')){
  $('#batchCount').value='1'
  body.classList.toggle('imagePage',on)
  imageLibrary(false)
  const submitBar=$('.submit')
  expandPrompt(false)
  body.classList.remove('focus')
  $('#focus').classList.remove('on')
  const name=$('.name-group'),status=$('#promptFooter')
  if(on)$('#imageActions').append(name,status,submitBar)
  else{
   $('#entry').append(status)
   $('.pictureColumn').prepend(name)
   $('#parameterSidebar').append(submitBar)
  }
  $('#label').placeholder=uiText(on?'图片名称':'镜头名称')
  $('#label').setAttribute('aria-label',$('#label').placeholder)
  resetInspection()
  $('#stage').classList.remove('inspecting')
  $('#fit').classList.remove('on')
  $('#fit').setAttribute('aria-pressed','false')
  requestAnimationFrame(pictureSizing)
  window.segmentsUI?.leave()
  showInspector('genTab')
 }
 updateUpscaleNavigation(!srPage.hidden)
 drawNegativePrompt()
 $('#imageModes').hidden=!on
 $('#modes').hidden=on
 drawPreviewParams()
 drawPictureStack()
 $('#pictureOptions').hidden=!on||d.pro.tool!=='ideogram'
 $('#pictureModels').hidden=!on
 $('#pictureNative').hidden=!on
 if(on){
  const pro=d.pro
  const vae=$('#image-vae')
  vae.parentElement.hidden=pro.tool==='ideogram'||!cfg.studio.groups['图片参数'].some(r=>r[0]==='image-vae')
  opts('#image-vae',[['','自动'],['off','关闭'],...Object.keys(cfg.studio.weights.pictureVae||{})],pro['image-vae']||'')
  $('#pictureLoad').parentElement.hidden=pro.tool==='still'||!pro.pictureLora
  $('#pictureLoad').value=pro.pictureLoad||'fold'
  $('#pictureArea').value=pro.area||''
 }
 $('#pictureMask').hidden=!on||imageMode()!=='mask'
 $('#paintMask').disabled=!d.pro?.canvas
 $('#paintCurrent').hidden=!on||(d.pro.tool==='ideogram'&&!cfg.studio.ideogramMask)
 for(const id of ['shotTab','toolsTab','referenceTab'])$('#'+id).hidden=on
 body.classList.toggle('dedicatedImage',on&&d.pro.tool!=='still')
 if(!on)return
 const x=d.pro,mode=imageMode()
 for(const b of $$('#imageModes button')){
  b.classList.toggle('on',mode===b.dataset.still)
  b.setAttribute('aria-pressed',String(mode===b.dataset.still))
  b.hidden=b.dataset.still==='mask'&&x.tool==='ideogram'&&!cfg.studio.ideogramMask
 }
 $('#pictureFamily').value=x.tool
 $('#pictureCheckpoint').parentElement.hidden=x.tool==='still'
 if(x.tool==='ideogram'){
  for(const key of ['pictureText','pictureVae']){
   const files=Object.keys(cfg.studio.weights[key]||{})
   opts('#'+key,[['','自动'],...files],x[key]||'')
  }
  $('#snapback').parentElement.hidden=mode==='text'
  $('#snapback').checked=x.snapback!=='off'
  $('#pictureQuant').value=x.pictureQuant||''

 }
 const files=imageWeights(x.tool)
 opts('#pictureCheckpoint',[['','请选择模型',true],...files],files.includes(x.checkpoint)?x.checkpoint:'')
 if(mode==='mask'){
  const imgs=mediaChoices('image')
  opts('#pictureCanvas',[['','请选择图片'],...imgs],x.canvas||'')
  opts('#pictureMatte',[['','请选择图片'],...imgs.filter(([f])=>/\.png$/i.test(f))],x.mask||'')
  $('#pictureDenoise').value=$('#pictureAmount').textContent=x.denoise||'1'
  range($('#pictureDenoise'))
  $('#pictureInvert').checked=x.invert==='on'
  $('#pictureFeather').value=x.feather||0
  $('#pictureGrow').value=x.grow||0
  $('#pictureDiff').value=x['diff-diffusion']||'auto'
 }
}
function paint(){
 // An imported preset or a shared draft can switch modes outside the sidebar.
 if(d.pro?.['window-frames']&&window.segmentsUI?.active())window.segmentsUI.leave()
 drawPicturePage()
 $('#modes').innerHTML=Object.entries(modenames).map(([k,v])=>'<button title="'+v+'" aria-label="'+v+'" data-mode="'+k+'" aria-pressed="'+(k===d.mode)+'" class="'+(k===d.mode?'on':'')+'">'+icon(k)+(k===d.mode?'<span>'+v+'</span>':'')+'</button>').join('')
 for(const el of $$('#modes [data-mode]')){
  if(!matchingModels(el.dataset.mode).length){
   const names=modeFamilies(el.dataset.mode).map(k=>k==='fl'?'FL2VA':'Ref2VA')
   el.title=uiText('缺少')+' '+names.join(' / ')+' '+uiText('底模')
   el.setAttribute('aria-disabled','true')
   el.style.opacity='.55'
  }
 }
 $('#refs').hidden=d.mode==='text'
 $('#anchorRow').hidden=$('#audioRow').hidden=d.mode!=='extend'
 $('#resolution').hidden=['dub','extend'].includes(d.mode)
 $('#soundRow').hidden=d.mode==='dub'
 const hasTrack=!!d.pro.audioFile
 $('#soundRow input').disabled=hasTrack||d.mode==='ref'&&d.forceAudio
 $('#forcedRow input').disabled=hasTrack
 for(const id of ['#forcedRow','#soundRow'])$(id).title=hasTrack?uiText('指定音轨')+' · '+(item(d.pro.audioFile)?.name||d.pro.audioFile):''
 $('[data-key=spark]').closest('label').hidden=cfg.studio.sparkSupported===false
 const spectral=$('[data-key=spectral]')
 spectral.closest('label').hidden=cfg.studio.spectralSupported===false
 const fast=spectral.querySelector('[value=speed]')
 fast.hidden=fast.disabled=!cfg.studio.spectralSpeed
 spectral.options[0].textContent=englishUI?'Off':'关闭'
 const spec=(d.pro?.spectral||'').toLowerCase()
 spectral.disabled=!!d.pro?.['window-frames']||['dub','extend'].includes(d.mode)||['remake','wav'].includes(d.pro?.tool)
 spectral.title=spectral.disabled?(englishUI?'Spectral is unavailable in this mode':'当前模式不支持 Spectral'):''
 const hint=$('#spectralHint'),xSpec=d.pro||{}
 const conflicts=[
  [xSpec.guidance&&!['off','linear'].includes(xSpec.guidance),'引导策略','guidance'],
  [xSpec.slg&&xSpec.slg!=='off','跳层引导','SLG'],[xSpec['diff-diffusion']==='on','差分扩散','differential diffusion'],
  [xSpec.canvas||xSpec.mask,'重绘','inpainting'],[xSpec.facefix==='on','面部修复','face fix'],[xSpec.controlnet,'ControlNet','ControlNet'],
  [xSpec.latent,'潜空间放大','latent upscaling'],[+xSpec['keyframe-until']>0,'约束结束比例','keyframe limit'],
  [xSpec.denoise&&+xSpec.denoise<1,'部分去噪','partial denoise']
 ].filter(a=>a[0]).map(a=>a[englishUI?2:1])
 const specOn=spec?spec!=='off':d.spectral
 hint.textContent=xSpec['window-frames']?(d.spectral||specOn?(englishUI?'Windowing disables Spectral':'分窗融合停用 Spectral'):''):spectral.disabled?(englishUI?'Spectral is off in this mode':'当前模式停用 Spectral'):
  specOn&&conflicts.length?(englishUI?'Spectral conflicts with '+conflicts.join(', '):'Spectral 与'+conflicts.join('、')+'互斥'):''
 hint.hidden=!hint.textContent||cfg.studio.spectralSupported===false||['ideogram','image'].includes(xSpec.tool)
 spectral.value=spectral.disabled||spec==='off'?'off':cfg.studio.spectralSpeed&&spec.startsWith('speed')?'speed':spec||d.spectral?'on':'off'
 $('#loraLoad').hidden=$('#strengthrow').hidden=!d.lora
 $('[data-key=loraMode] option[value=fold]').disabled=!canFold()&&d.loraMode!=='fold'
 $('[data-key=loraMode]').value=d.loraMode
 $('#forcedRow').hidden=d.mode!=='ref'
 fillControls()
 for(const el of $$('input[data-key]')){
   if(el.type==='range'&&el.dataset.key==='cfg'){syncCfgRange(el,d.cfg);continue}
   if(document.activeElement===el&&(el.dataset.key==='vram'||el.type==='number'&&el.dataset.editing))continue
   if(el.type==='checkbox')el.checked=d[el.dataset.key]
   else el.value=inputValue(el)
   if(el.type==='range')range(el)
 }
 $('#seedMode').value=seedMode()
 showFrameCount()
 if($('#prompt').value!==d.prompt)$('#prompt').value=d.prompt
 syncMainPrompt()
 window.h3PromptUI?.refresh()
 refreshShotPanel();drawLoras()
 refs();preview(monitorFile())
}
const dlg=$('#workspaceDialog')
function modal(title,html,small=false){
 $('#title').textContent=title
 dlg.classList.toggle('small',small)
 $('#modal').innerHTML=html
 $('#binProject').setAttribute('aria-expanded',String(!!$('#projectList')))
 if(!dlg.open)dlg.showModal()
 dlg.scrollTop=0
}
function closeDlg(){dlg.close()}
bind('close',closeDlg)
dlg.onclose=()=>{$('#binProject').setAttribute('aria-expanded','false');$('#removedPreview')?.replaceChildren();if(conflict)setTimeout(resolveConflict,0)}
function positionProjects(){
 const anchor=$('#binProject').getBoundingClientRect()
 dlg.style.setProperty('--projectTop',anchor.bottom+5+'px')
 dlg.style.setProperty('--projectRight',Math.max(8,Math.min(innerWidth-anchor.right,innerWidth-368))+'px')
}
window.addEventListener('resize',()=>{if(dlg.open&&$('#projectList'))positionProjects()})
dlg.addEventListener('click',e=>{
 if(e.target!==dlg||!$('#projectList'))return
 const b=dlg.getBoundingClientRect()
 if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)closeDlg()
})
bind('binProject',()=>showProjects())
function showProjects(deleted=false){
 const pid=live.pid,trash=live.deletedProjects||{},deletedTimes=live.deletedTimes||{}
 const list=deleted?trash:Object.fromEntries(Object.entries(live.projects).filter(([id])=>id!=='general'))
 const toolbar=deleted?'<button id="projectBack">'+icon('left')+'项目列表</button>':
  '<button id="new">'+icon('plus')+'新建项目</button><button id="openProject">'+icon('folderIn')+'打开已有项目</button><div class="fill"></div>'+
  '<button id="projectFiles" title="项目文件" aria-label="项目文件">'+icon('layers')+'</button>'+
  (pid==='general'?'':'<button id="exitProject">退出项目</button>')+
  (Object.keys(trash).length?'<button id="projectTrash">'+icon('trash')+'已删除</button>':'')
 const rows=Object.entries(list).map(([id,name])=>{
  const label=esc(name),target=esc(id)
  const folder='<button data-project-folder="'+target+'" title="打开项目文件夹" aria-label="'+esc(uiText('打开项目文件夹'))+' '+label+'">'+icon('folder')+'</button>'
  if(deleted)return '<div class="projectRow">'+folder+'<span class="cut" title="'+label+'">'+label+'</span><button data-restore-project="'+target+'">恢复</button><button class="purgeProject" data-purge-project="'+target+'">彻底删除</button></div>'
  const selected=id===pid
  const archived=live.archived?.includes(id)
  return '<div class="projectRow'+(selected?' currentProject':'')+'">'+
    '<button class="projectName" data-pid="'+target+'" '+(selected?'aria-current="true"':'')+' title="'+label+'">'+
    '<span class="projectTick">'+(selected?icon('check'):'')+'</span><span class="cut">'+label+'</span>'+
    (archived?'<span class="currentMark">已归档</span>':'')+'</button>'+
    folder+
    '<button data-rename="'+target+'" title="重命名" aria-label="'+esc(uiText('重命名'))+' '+label+'">'+icon('pencil')+'</button>'+
    '<button class="deleteProject" title="移除项目" aria-label="'+esc(uiText('移除项目'))+' '+label+'" data-delete-project="'+target+'">'+icon('x')+'</button></div>'
 }).join('')
 positionProjects()
 modal(deleted?'已删除的项目':'项目','<div id="projectList">'+rows+'</div>'+
  (!deleted&&live.projectWarning?'<div class="projectNotice" role="alert">'+esc(live.projectWarning)+'</div>':'')+
  '<div id="projectError" role="alert" hidden></div><div class="projectTools">'+toolbar+'</div>',true)
 const listBox=$('#projectList'),error=$('#projectError')
 dlg.setAttribute('aria-labelledby','title')
 ;(listBox.querySelector('[aria-current]')||listBox.querySelector('button')||$('#projectBack'))?.focus()
 let saving=false,edit=null
 async function change(values,onSuccess){
  if(saving)return
  saving=true
  error.hidden=true
  try{
   if(values.act==='new'||values.act==='switch'){
    filter='all';$('#search').value='';lastFinish=''
   }
   if(values.act==='open'){
    await flush()
    const snapshot=await api('/api/project-open',{pid})
    if(snapshot.cancelled)return
    filter='all';$('#search').value='';lastFinish=''
    await apply(snapshot,true)
   }else await act('project',{pid,...values})
   if(dlg.open&&listBox.isConnected)onSuccess()
  }catch(e){
   error.hidden=false;error.textContent=e.message
   if(!dlg.open||!listBox.isConnected)say(e.message)
  }finally{saving=false}
 }
 function startEdit(id){
  if(saving)return
  if(edit)edit.cancel()
  const isNew=!id,old=isNew?'':list[id]
  const row=isNew?document.createElement('div'):$('#projectList [data-rename="'+id+'"]').parentElement
  if(isNew){row.className='projectRow';listBox.prepend(row)}
  const previous=[...row.childNodes]
  row.innerHTML=icon('folder')+'<input id="pname" autocomplete="off" placeholder="项目名称" aria-label="'+(isNew?'新项目名称':'修改项目名称')+'">'+
    '<button data-save-name title="保存" aria-label="保存">'+icon('check')+'</button><button data-cancel-name title="取消" aria-label="取消">'+icon('x')+'</button>'
  const input=row.querySelector('input')
  input.value=old
  error.hidden=true
  function cancel(){
   if(saving||edit?.cancel!==cancel)return
   edit=null;error.hidden=true
   if(isNew)row.remove()
   else row.replaceChildren(...previous)
  }
  function save(){
   if(saving||edit?.cancel!==cancel)return
   const name=input.value.trim()
   if(!name){error.textContent='请输入项目名称';error.hidden=false;input.focus();return}
   if(!isNew&&name===old)return cancel()
   change(isNew?{act:'new',name}:{act:'rename',target:id,expectedName:old,name},isNew?closeDlg:()=>showProjects())
  }
  edit={cancel}
  row.querySelector('[data-cancel-name]').onclick=cancel
  row.querySelector('[data-save-name]').onclick=save
  input.onkeydown=e=>{
   if(e.isComposing||e.keyCode===229)return
   if(e.key==='Escape'){e.preventDefault();e.stopPropagation();cancel()}
   if(e.key==='Enter'){e.preventDefault();save()}
  }
  input.focus();input.select()
 }
 async function askDelete(target,permanent=false){
  const name=list[target]
  const pending=live.queue.some(j=>j.pid===target)||live.running?.pid===target
  if(pending){error.hidden=false;error.textContent='请先完成或取消此项目的渲染任务。';return}
  const next=target!==pid?'':Object.keys(list).length===1?'将自动创建一个空白项目。':'将自动切换到其他项目。'
  const title=permanent?'彻底删除':'移除项目'
  let keep='仅清除工作台索引，保留本地项目，可再次打开。'
  let details='',summary
  if(permanent){
   saving=true
   error.hidden=true
   listBox.setAttribute('aria-busy','true')
   try{
    summary=await api('/api/project-info',{pid,target})
   }catch(e){
    error.textContent=e.message;error.hidden=false;return
   }finally{saving=false;listBox.removeAttribute('aria-busy')}
   if(!dlg.open||!listBox.isConnected)return
   if(summary.counted===false)keep='仅清除工作台索引，不删除本地文件。'
   const rows=[['项目素材',summary.assets],['项目成片',summary.outputs],['其他文件',summary.other]].map(([label,{count,bytes}])=>{
    if(summary.counted===false)return '<tr><th scope="row">'+label+'</th><td>—</td><td>—</td></tr>'
    const unit=Math.min(4,Math.floor(Math.log2(Math.max(1,bytes))/10))
    const size=Number((bytes/1024**unit).toFixed(2))+' '+['B','KB','MB','GB','TB'][unit]
    return '<tr><th scope="row">'+label+'</th><td>'+count+'</td><td>'+size+'</td></tr>'
   }).join('')
   details='<div class="projectPath" data-raw>'+esc(summary.path||'—')+'</div>'+
    '<table class="projectFiles"><thead><tr><th>类型</th><th>文件数</th><th>文件大小</th></tr></thead><tbody>'+rows+'</tbody></table>'+
    '<label class="projectRecycle"><input type="checkbox" id="recycleFolder" '+(summary.canRecycle?'':'disabled')+'>同时将项目文件夹移至系统回收站</label>'+
    (!summary.canRecycle&&summary.reason?'<div class="projectNotice">'+esc(summary.reason)+'</div>':'')
  }
  const info=permanent?keep:uiText('文件将保留，可从「已删除」恢复。')+(next?' '+uiText(next):'')
  modal(title,'<div class="clearNote" data-raw>'+esc(name)+'</div>'+details+'<p id="clearInfo" aria-live="polite">'+info+'</p>'+
   '<div class="projectNotice" id="deleteError" role="alert" hidden></div>'+
   '<div class="row"><div class="fill"></div><button id="cancelProjectDelete">取消</button><button id="confirmProjectDelete" class="danger">'+title+'</button></div>',true)
  const recycle=$('#recycleFolder'),confirm=$('#confirmProjectDelete'),cancel=$('#cancelProjectDelete')
  if(recycle)recycle.onchange=()=>{$('#clearInfo').textContent=recycle.checked?'文件夹内的所有文件都将移至回收站。':keep}
  cancel.focus()
  bind('cancelProjectDelete',()=>showProjects(permanent))
  bind('confirmProjectDelete',async()=>{
   confirm.disabled=cancel.disabled=true
   if(recycle)recycle.disabled=true
   try{
    if(target===pid){filter='all';$('#search').value='';lastFinish=''}
    const action=permanent?{act:'purge',confirm:true,deletedAt:deletedTimes[target],recycleFolder:recycle.checked,token:summary.token}:{act:'delete'}
    await act('project',{pid,...action,target,expectedName:name})
    if(permanent){
    monitors.delete('twMonitor-'+target)
    monitors.delete('twPictureMonitor-'+target)
    initialResults.delete(target)
    legacySlots.delete(target)
     srViews.delete(target)
     localStorage.removeItem('twSeedMode-'+target)
    }
    if(confirm.isConnected&&dlg.open)showProjects(permanent&&Object.keys(live.deletedProjects||{}).length>0)
   }catch(e){
    if(confirm.isConnected&&dlg.open){
     $('#deleteError').textContent=e.message
     $('#deleteError').hidden=false
     confirm.disabled=cancel.disabled=false
     if(recycle)recycle.disabled=!summary.canRecycle
    }else say(e.message)
   }
  })
 }
 if(deleted)bind('projectBack',()=>showProjects())
 else{
  if($('#exitProject'))bind('exitProject',()=>change({act:'switch',target:'general'},closeDlg))
  bind('new',()=>startEdit())
  bind('projectFiles',()=>{closeDlg();return openPanel('项目文件')})
  bind('openProject',()=>change({act:'open'},closeDlg))
  if($('#projectTrash'))bind('projectTrash',()=>showProjects(true))
 }
 listBox.onclick=e=>{
  const b=e.target.closest('button')
  if(!b||saving)return
  const {rename,pid:target,deleteProject,restoreProject,purgeProject,projectFolder}=b.dataset
  if(projectFolder){
   saving=true
   error.hidden=true
   api('/api/folder',{id:'project',pid:projectFolder}).then(()=>{
    if(dlg.open&&listBox.isConnected&&!edit)closeDlg()
   }).catch(e=>{error.textContent=e.message;error.hidden=false}).finally(()=>{saving=false})
   return
  }
  if(rename)startEdit(rename)
  if(target===pid)return closeDlg()
  if(target)change({act:'switch',target},closeDlg)
  if(deleteProject)askDelete(deleteProject)
  if(purgeProject)askDelete(purgeProject,true)
  if(restoreProject)change({act:'restore',target:restoreProject},()=>showProjects())
 }
}
const modelGroups=[
 {id:'dit',title:'主模型',folder:'diffusion_models',match:f=>f.kind==='dit'},
 {id:'extra',title:'专用底模',folder:'diffusion_models',match:f=>f.kind==='extra'},
 {id:'lora',title:'LoRA',folder:'loras',match:f=>f.kind==='lora'},
 {id:'text',title:'文本编码器',folder:'text_encoders',match:f=>f.kind==='text'},
 {id:'vae',title:'VAE',folder:'vae',match:f=>f.kind==='video'||f.kind==='audio'}
]
let pullBusy=false
function pullLibrary(){
 const recipes=cfg.studio.pullRecipes,root=cfg.studio.root
 const t=(zh,en)=>englishUI?en:zh
 modal(t('官方模型配方','Official model recipes'),'<div class="row"><select id="pullName">'+Object.keys(recipes).map(n=>'<option>'+esc(n)+'</option>').join('')+'</select><select id="pullGpu"><option value="off">'+t('默认权重','Default weights')+'</option><option value="auto">'+t('按显卡选择','Match GPU')+'</option></select></div><p id="pullDesc"></p><p>'+esc(root)+'</p><div class="row"><button id="verifyPack">'+t('离线校验','Verify offline')+'</button><button id="getPack">'+t('下载并校验','Download and verify')+'</button><button id="backLibrary">'+t('返回','Back')+'</button></div><pre id="pullReport" style="white-space:pre-wrap;overflow-wrap:anywhere"></pre>')
 const name=$('#pullName'),gpu=$('#pullGpu'),report=$('#pullReport'),controls=[name,gpu,$('#getPack'),$('#verifyPack')]
 function describe(){
  const r=recipes[name.value]
  $('#pullDesc').textContent=[r.description,r.license?.name,r.license?.url].filter(Boolean).join(' ')
 }
 name.onchange=describe;describe()
 bind('backLibrary',()=>library('all'))
 async function run(mode){
  if(pullBusy)return say(t('正在处理模型配方','Recipe already running'))
  if(mode==='download'&&!askUI(t('确认按上方许可下载整套权重？可能需要数十 GB。','Download the complete model pack under the listed license? This can take tens of GB.')))return
  pullBusy=true
  controls.forEach(c=>c.disabled=true)
  report.textContent=t('正在处理，关闭窗口后仍会继续','Working. Closing this dialog will not stop the task.')
  try{
   const r=await api('/api/pull',{recipe:name.value,mode,gpu:gpu.value,root,confirmed:mode==='download'})
   const msg=r.ok?t('校验通过','Verified'):t('未完成，请检查文件和网络','Incomplete. Check files and connectivity.')
   report.textContent=msg+'\n'+r.log
   if(!dlg.open||!report.isConnected)say(msg)
   if(r.ok&&mode==='download'){cfg=await api('/api/state?rescan=1');syncSuperModels();paint()}
  }catch(e){report.textContent=e.message;if(!dlg.open||!report.isConnected)say(e.message)}
  finally{pullBusy=false;controls.forEach(c=>c.disabled=false)}
 }
 bind('verifyPack',()=>run('verify'));bind('getPack',()=>run('download'))
}
function library(scope='plans'){
 const closed=new Set()
 modal('模型库','<div class="row"><button id="plans">生成方案</button><button id="local">本地模型</button><button id="all">推荐模型</button><input placeholder="搜索模型" id="query"><button id="rescan">'+icon('reset')+'刷新</button></div><div id="models"></div>')
 if(Object.keys(cfg.studio?.pullRecipes||{}).length){
  const b=document.createElement('button')
  b.textContent=englishUI?'Recipes':'官方配方';b.onclick=pullLibrary
  $('#all').after(b)
 }
 function draw(){
  let q=$('#query').value.toLowerCase()
  let arr=scope==='plans'?visiblePlans():Object.values(cfg.files).filter(f=>scope==='all'?f.url:f.installed)
  const items=arr.filter(f=>JSON.stringify(f).toLowerCase().includes(q))
  const local=scope==='local',p=scope==='plans'
  const renderRow=f=>{
    const ok=p?isReady(f):f.installed
    const name=p?f.title:f.title+'  '+f.code
    const mirror=!local&&!p&&f.download?.startsWith('https://huggingface.co/')?
     '<a rel="noreferrer" href="'+esc(f.download.replace('https://huggingface.co/','https://hf-mirror.com/'))+'" target="_blank" title="hf-mirror.com">'+uiText('镜像下载')+' ↗</a>':''
    const detail=p?f.desc+'  '+f.steps+' 步':(local?f.relative||f.name:f.name)+' ('+f.gb+' GB)'
    return '<div class="row"><div class="grow"><b>'+esc(name)+'</b><div class="note">'+esc(detail)+'</div></div>'+
    (p?'<button data-plan="'+f.id+'">'+(ok?'使用':'查看缺项')+'</button>':(ok?'<button data-folder="'+f.id+'">所在目录</button>':'<span class="note">未安装</span>')+(!local&&f.url?'<a rel="noreferrer" href="'+esc(f.download||f.url)+'" target="_blank">下载 ↗</a>'+mirror:''))+'</div>'
  }
  if(local){
   const byPath=(a,b)=>(a.relative||a.name).localeCompare(b.relative||b.name)
   const sections=[]
   const grouped=new Set()
   for(const g of modelGroups){
    const list=items.filter(g.match).sort(byPath)
    if(!list.length)continue
    for(const f of list)grouped.add(f)
    const open=q||!closed.has(g.id)
    sections.push('<details class="modelGroup" data-group="'+g.id+'"'+(open?' open':'')+'><summary><span class="modelGroupHead"><strong>'+esc(g.title)+'</strong><span class="note">'+esc(g.folder)+'</span><span class="count">'+list.length+'</span></span>'+icon('down')+'</summary><div class="modelGroupBody">'+list.map(renderRow).join('')+'</div></details>')
   }
   const rest=items.filter(f=>!grouped.has(f)).sort(byPath)
   if(rest.length)sections.push('<details class="modelGroup" data-group="other"'+(q||!closed.has('other')?' open':'')+'><summary><span class="modelGroupHead"><strong>其他模型</strong><span class="count">'+rest.length+'</span></span>'+icon('down')+'</summary><div class="modelGroupBody">'+rest.map(renderRow).join('')+'</div></details>')
   $('#models').innerHTML=sections.join('')||'<p>没有匹配项</p>'
   $$('#models details.modelGroup').forEach(el=>el.ontoggle=()=>{if(q)return;if(el.open)closed.delete(el.dataset.group);else closed.add(el.dataset.group)})
  }else{
   $('#models').innerHTML=items.map(renderRow).join('')||'<p>没有匹配项</p>'
  }
  $$('[data-plan]').forEach(b=>b.onclick=()=>{let p=cfg.plans.find(p=>p.id===b.dataset.plan)
    if(!isReady(p)){library('all');$('#query').value=cfg.files[p.lora&&!cfg.files[p.lora].installed?p.lora:p.dit].name;$('#query').oninput();return}
    choosePlan(p);closeDlg()
  })
  $$('[data-folder]').forEach(b=>b.onclick=safe(()=>api('/api/folder',{id:b.dataset.folder})))
 }
 for(let id of ['local','all','plans']){bind(id,()=>library(id));$('#'+id).classList.toggle('on',scope===id)}
 bind('rescan',async()=>{cfg=await api('/api/state?rescan=1');syncSuperModels();paint();if($('#models'))draw()})
 $('#query').oninput=draw;draw()
}
const reel=$('#reel')
function historyLayout(list){
 const button=$('#historyLayout')
 reel.classList.toggle('filmstrip',!list)
 button.innerHTML=icon(list?'strip':'list')
 button.title=uiText(list?'切换为横排':'切换为竖列')
 button.setAttribute('aria-label',button.title)
}
historyLayout(localStorage.twHistoryLayout==='list')
bind('historyLayout',()=>{
 const list=reel.classList.contains('filmstrip')
 historyLayout(list)
 localStorage.twHistoryLayout=list?'list':'strip'
 revealResult()
})
reel.addEventListener('wheel',e=>{
 if(!reel.classList.contains('filmstrip')||!e.deltaY||e.deltaX||e.ctrlKey||e.shiftKey||reel.scrollWidth<=reel.clientWidth)return
 e.preventDefault()
 reel.scrollLeft+=e.deltaY*(e.deltaMode===1?16:1)
},{passive:false})
// Only the hovered clip plays. Other cards keep their single-frame posters.
let hoverTimer,hoverVideo
function stopHistoryPreview(){
 clearTimeout(hoverTimer)
 if(!hoverVideo)return
 hoverVideo.pause()
 hoverVideo.removeAttribute('src')
 hoverVideo.load()
 hoverVideo.remove()
 hoverVideo=null
}
reel.addEventListener('pointerover',e=>{
 const target=e.target.closest('.takeView[data-show]')
 if(!target||target.contains(e.relatedTarget)||e.pointerType==='touch'||!target.querySelector('canvas'))return
 stopHistoryPreview()
 hoverTimer=setTimeout(()=>{
  if(!target.isConnected||!target.matches(':hover')||!target.offsetWidth)return
  const v=hoverVideo=document.createElement('video')
  v.muted=true;v.playsInline=true;v.loop=true
  target.querySelector('.takePicture').append(v)
  v.src='/clip/'+target.dataset.show+'.mp4'
  v.play().catch(()=>{if(v===hoverVideo)stopHistoryPreview()})
 },400)
})
reel.addEventListener('pointerout',e=>{
 const target=e.target.closest('.takeView')
 if(target&&!target.contains(e.relatedTarget))stopHistoryPreview()
})
function openResult(job){
 const file=resultFile(job)
 if(!resultType(job)){
  const a=document.createElement('a');a.href='/clip/'+file;a.download=cleanLabel(job.outputName||file);a.click();return
 }
 if(!srPage.hidden||isImagePage()&&resultType(job)!=='image')return openMediaViewer(file)
 return viewMedia(file)
}
const finished=j=>!['running','queued'].includes(j.status)
const historyJobs=()=>jobs.filter(j=>(j.pid||'local')===live.pid&&!j.cleared)
// Decode a single frame for visible clips. Keep the filmstrip light even for long projects.
const pendingPosters=new Set()
let decoding=0
function pumpPosters(){
 while(decoding<3&&pendingPosters.size){
  const canvas=pendingPosters.values().next().value
  pendingPosters.delete(canvas)
  if(!canvas.isConnected)continue
  const video=document.createElement('video')
  decoding++
  video.muted=true;video.preload='metadata'
  function release(){
   clearTimeout(timeout)
   video.onloadedmetadata=video.onseeked=video.onloadeddata=video.onerror=null
   video.removeAttribute('src');video.load()
   decoding--;pumpPosters()
  }
  function failed(){
   canvas.replaceWith(Object.assign(document.createElement('span'),{className:'takeStatus',textContent:'暂无预览'}))
   release()
  }
  function capture(){
   if(!canvas.isConnected)return release()
   if(video.seeking||video.readyState<2)return
   const scale=Math.min(1,512/Math.max(video.videoWidth,video.videoHeight))
   canvas.width=Math.max(1,Math.round(video.videoWidth*scale))
   canvas.height=Math.max(1,Math.round(video.videoHeight*scale))
   canvas.getContext('2d').drawImage(video,0,0,canvas.width,canvas.height)
   posters.unobserve(canvas)
   release()
  }
  const timeout=setTimeout(failed,15000)
  video.onloadedmetadata=()=>{
   if(!canvas.isConnected)return release()
   // Storyboards can expand each shot to a codec frame boundary.
   // Use the finished file's playback length, including for older jobs.
   const badge=canvas.parentElement.querySelector('.takeDuration')
   if(badge&&Number.isFinite(video.duration)&&video.duration>0){
    badge.textContent=video.duration.toFixed(1)+'s'
    badge.hidden=false
   }
   video.currentTime=Number.isFinite(video.duration)?Math.min(.2,video.duration/2):0
  }
  video.onseeked=video.onloadeddata=capture
  video.onerror=failed
  video.src=canvas.dataset.src
  delete canvas.dataset.src
 }
}
const posters=new IntersectionObserver(entries=>{
 for(const entry of entries){
  const canvas=entry.target
  if(entry.isIntersecting&&canvas.isConnected){
   if(!canvas.dataset.src)continue
   pendingPosters.add(canvas)
   posters.unobserve(canvas)
  }
 }
 pumpPosters()
},{root:reel,rootMargin:'180px 0px'})
// Older merges recorded only the current run. Recover unambiguous takes
// without guessing which retries or optional repairs the user selected.
function restoreAssemblyTimes(records){
 const groups=new Map()
 for(const j of records){
  if(!j.segment||!['done','missing'].includes(j.status))continue
  const key=(j.pid||'local')+'/'+j.segment.group
  if(!groups.has(key))groups.set(key,[])
  groups.get(key).push(j)
 }
 for(const j of records){
  if(!j.assembly||Number.isFinite(j.workSeconds)||!j.end)continue
  const takes=groups.get((j.pid||'local')+'/'+j.assembly)?.filter(t=>t.end<=j.end)
  if(!takes?.length||takes.some(t=>t.segment.repair||t.segment.version!==1||!(t.start>0&&t.end>=t.start)))continue
  const indices=new Set(takes.map(t=>t.segment.index))
  if(indices.size!==takes.length||!takes.every((_,i)=>indices.has(i)))continue
  j.workSeconds=j.end-j.start+ takes.reduce((sum,t)=>sum+(t.end<=j.start?t.end-t.start:0),0)
 }
}
function renderTime(j){
 if(j.status==='queued')return uiText('等待')
 const end=j.status==='running'?live.clock:j.end
 if(!j.start||!end||j.started===false||end<j.start)return '—'
 const seconds=Math.floor(j.assembly&&Number.isFinite(j.workSeconds)?j.workSeconds:end-j.start),hours=Math.floor(seconds/3600)
 return uiText('耗时')+' '+(hours?hours+':':'')+elapsed(seconds%3600)
}
function localStamp(seconds){
 if(!(seconds>0))return ''
 const d=new Date(seconds*1000)
 return Number.isFinite(+d)?d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate())+' '+d.toTimeString().slice(0,8):''
}
function taskTiming(j){
 const start=j.started!==false&&localStamp(j.start),end=localStamp(j.end)
 return [start&&uiText('开始时间')+' '+start,end&&uiText(j.status==='done'?'完成时间':'结束时间')+' '+end,
         renderTime(j)].filter(x=>x&&x!=='—').join('    ')
}
function timeLine(j){
 const stamp=localStamp(j.end||j.start)
 const when=stamp?stamp.slice(5,16).replace('-','/'):'—'
 return '<span class="takeTime" title="'+esc(taskTiming(j))+'"><time>'+when+'</time> <span>'+renderTime(j)+'</span></span>'
}
function reelCard(j,kept){
 const id=esc(j.id),done=j.status==='done',p=j.params||{}
 const name=esc(j.segment?(englishUI?'Clip ':'片段 ')+pad(j.segment.index+1)+'  V'+j.segment.version:j.label||j.outputName||j.id),info=name
 const clip=done&&resultExt(j)==='.png'?'<img loading="lazy" alt="" src="/clip/'+id+'.png">':done&&resultExt(j)!=='.mp4'?'<span class="takeStatus">'+(resultType(j)==='audio'?'WAV':p.mode==='decode'||latentOutput(p)||p.pro?.tool==='request'?'Latent':'RefMod')+'</span>':done?'<canvas aria-hidden="true" data-src="/clip/'+id+'.mp4"></canvas>':
   '<span class="takeStatus">'+icon(finished(j)?'video':'activity')+esc(stat[j.status]||j.status)+'</span>'
 const action=(key,label,i)=>'<button data-'+key+'="'+id+'" aria-label="'+label+'" title="'+label+'">'+icon(i)+'</button>'
 const length=done&&resultExt(j)==='.mp4'?'<span class="takeDuration" hidden></span>':''
 const drag=done&&resultType(j)==='image'?' draggable="true" data-file="'+esc(resultFile(j))+'"':''
 return '<article class="take" data-id="'+id+'">'+
   '<button class="takeView"'+drag+' data-'+(done?'show':'detail')+'="'+id+'" title="'+info+'" aria-label="'+(done?'预览':'详情')+' '+name+'">'+
   '<span class="takePicture">'+clip+length+'</span><span class="takeLabel cut">'+name+'</span>'+timeLine(j)+'</button>'+
   '<div class="mediaActions">'+(done&&resultType(j)&&!kept?action('keep','加入素材库','plus'):'')+action('detail','任务详情','sliders')+
   (j.assembly||j.segment?action('sequence','分段','stack'):isUpscale(p)?'':action('load','复用参数和参考','reset'))+(finished(j)?action('dismiss','删除这条记录','x'):'')+'</div></article>'
}
const historyFilters=new Map()
function historyDate(j){
 const when=localStamp(j.end||j.start)
 if(when)return when.slice(0,10)
 const stamp=j.id.match(/^H3_(\d{4})(\d{2})(\d{2})_/)
 return stamp?stamp.slice(1).join('-'):''
}
function historyModel(j){
 const p=j.params||{}
 return p.pro?.checkpoint||((isUpscale(p)||j.assembly)?(j.assembly?'分段合成':p.mode):cfg.files[p.dit]?.name||p.dit||p.pro?.tool||'')
}
const historyScope=()=>live.pid+(isImagePage()?'/image':'/video')
const pageJobs=()=>historyJobs().filter(j=>finished(j)&&(resultExt(j)==='.png')===isImagePage())
function filteredHistory(){
 const f=historyFilters.get(historyScope())||{}
 $('#historyFilter').classList.toggle('on',!!(f.date||f.model))
 return pageJobs().filter(j=>(!f.date||historyDate(j)===f.date)&&(!f.model||historyModel(j)===f.model))
}
function filterHistory(){
 const pid=historyScope(),all=pageJobs(),f=historyFilters.get(pid)||{}
 modal('筛选生成记录','<div id="historyOptions"><select id="dateFilter" aria-label="日期"></select><select id="modelFilter" aria-label="模型"></select></div><div class="row"><div class="fill"></div><button id="filterReset">重置</button><button id="filterApply">应用</button></div>',true)
 opts('#dateFilter',[['','全部日期'],...[...new Set(all.map(historyDate).filter(Boolean))].sort().reverse()],f.date||'')
 opts('#modelFilter',[['','全部模型'],...[...new Set(all.map(historyModel).filter(Boolean))].sort()],f.model||'')
 bind('filterReset',()=>{historyFilters.delete(pid);closeDlg();drawReel()})
 bind('filterApply',()=>{historyFilters.set(pid,{date:$('#dateFilter').value,model:$('#modelFilter').value});closeDlg();drawReel()})
}
bind('historyFilter',filterHistory)
function drawReel(){
 const visible=filteredHistory().sort((x,y)=>(y.end||y.start)-(x.end||x.start))
 $('#recordCount').textContent=visible.length
 $('#clearHistory').disabled=!visible.some(finished)
 const kept=new Set(pool.map(m=>m.file))
 const cardKey=j=>[j.status,j.start,j.end,j.workSeconds,j.label,kept.has(resultFile(j))].join(':')
 const scope=historyScope(),signature=JSON.stringify([scope,...visible.map(j=>[j.id,cardKey(j)])])
 if(reel.signature!==signature){
  stopHistoryPreview()
  const scroll=reel.scope===scope?[reel.scrollLeft,reel.scrollTop]:[0,0]
  reel.scope=scope;reel.signature=signature
  const previous=new Map([...reel.children].map(el=>[el.dataset.id,el]))
  const cards=visible.map(j=>{
   const existing=previous.get(j.id),saved=kept.has(resultFile(j))
   const key=cardKey(j)
   if(existing?.dataset.key===key)return existing
   const template=document.createElement('template')
   template.innerHTML=reelCard(j,saved)
   const card=template.content.firstElementChild
   card.dataset.key=key
   return card
  })
  if(cards.length)reel.replaceChildren(...cards)
  else reel.innerHTML='<div class="emptymsg">'+icon('film')+'当前项目暂无生成记录</div>'
  for(const old of previous.values()){
   if(old.isConnected)continue
   const canvas=old.querySelector('canvas')
   if(canvas){pendingPosters.delete(canvas);posters.unobserve(canvas)}
  }
  reel.scrollTo(...scroll)
  for(const v of reel.querySelectorAll('canvas[data-src]'))posters.observe(v)
 }
 for(const take of reel.children){
  take.classList.toggle('current',!!take.dataset.id&&showing.startsWith(take.dataset.id+'.'))
 }
}
reel.onkeydown=e=>{
 const keys=reel.classList.contains('filmstrip')?['ArrowLeft','ArrowRight']:['ArrowUp','ArrowDown']
 if(!keys.includes(e.key))return
 const card=e.target.closest('.take')
 if(!card)return
 e.preventDefault();e.stopPropagation()
 const next=e.key===keys[0]?card.previousElementSibling:card.nextElementSibling
 next?.querySelector('.takeView').focus()
}
reel.onclick=safe(async e=>{
 const b=e.target.closest('button')
 if(!b)return
 const j=historyJobs().find(x=>x.id===b.closest('.take').dataset.id)
 if(!j)return
 const file=resultFile(j)
 if(b.dataset.dismiss&&finished(j))return confirmHistoryClear(j)
 if(b.dataset.sequence)return window.segmentsUI.open(j.assembly||j.segment.group,j.segment?.index)
 if(b.dataset.show){stopHistoryPreview();return openResult(j)}
 if(b.dataset.keep){
  await act('library',{act:'restore',file})
  selectBin(binFor(item(file)));preview(file,true)
 }else if(b.dataset.load){
  if(j.params.mode==='decode')return latentUI.open('',false,j.params)
  if(!srPage.hidden)leaveSuper()
  if(!d.prompt||askUI('用这条记录替换当前草稿？')){
   lastFinish=''
   if(resultState)resultState.cleared=false
   set({pro:{},forceAudio:false,spectral:false,loraMode:'branch',...Object.fromEntries(Object.entries(j.params).filter(([k])=>Object.hasOwn(d,k))),view:j.status==='done'&&resultType(j)?file:''},true)
  }
 }else if(b.dataset.detail){
  const res=await api('/api/log/'+j.id)
  modal('任务详情',(finished(j)&&!j.assembly&&!j.segment?'<button class="linebtn" id="retryJob">重新加入队列</button>':'')+'<strong>'+esc(j.label||j.id)+'</strong>'+diagnostics.summary(j,null,res.log||'')+'<pre>'+esc(j.params.prompt)+'</pre><details><summary>完整参数</summary><pre>'+esc(j.cmd||JSON.stringify(j.params,null,2))+'</pre></details><details><summary>原始日志</summary><pre>'+esc(res.log)+'</pre></details>')
  opBind('retryJob',async()=>{await studioAction('retry',{id:j.id});closeDlg();openTab('queue')})
 }
})
const clearStatuses=['done','missing','error','cancelled','interrupted']
async function chooseHistoryClear(){
 const scope=historyScope(),filter=historyFilters.get(scope)
 const visible=new Set(filteredHistory().filter(finished).map(j=>j.id))
 // The user may have moved outputs since the last render event.
 const current=await api('/api/history?pid='+encodeURIComponent(live.pid))
 if(dlg.open||scope!==historyScope()||filter!==historyFilters.get(scope))return
 const entries=current.filter(j=>(j.pid||'local')===live.pid&&visible.has(j.id)&&clearStatuses.includes(j.status))
 if(!entries.length)return say('没有可清除的记录')
 confirmHistoryClear(null,entries)
}
bind('clearHistory',chooseHistoryClear)
function historyGroupOptions(entries){
 const row=(key,label,count)=>'<label><input type="checkbox" value="'+key+'" '+(count?'':'disabled')+'>'+uiText(label)+'<span class="count">'+count+'</span></label>'
 const filter=historyFilters.get(historyScope())
 const scope=filter?.date||filter?.model?'当前筛选结果':isImagePage()?'图片':'视频'
 return '<span data-raw>'+esc(live.project.name)+'</span> / '+uiText(scope)+
  '<div id="historyGroups">'+row('all','全选',entries.length)+clearStatuses.map(key=>
   row(key,key==='missing'?'失效（文件缺失）':stat[key],entries.filter(j=>j.status===key).length)).join('')+'</div>'
}
function confirmHistoryClear(job,entries=[job]){
 const pid=live.pid,scope=historyScope()
 const title=job?'删除这条生成记录':'清除生成记录'
 const question=job?'删除「'+esc(job.label||job.id)+'」的记录？':historyGroupOptions(entries)
 modal(title,'<div class="clearNote">'+question+'</div>'+
  '<label class="recycleOption" hidden><input id="recycleVideos" type="checkbox" aria-describedby="clearInfo">同时回收本地输出文件<span id="recycleCount"></span></label><p id="clearInfo"></p>'+
  '<div class="row"><div class="fill"></div><button id="keepHistory">取消</button><button id="doClear"></button></div>',true)
 const check=$('#recycleVideos'),button=$('#doClear')
 const all=$('#historyGroups input[value="all"]'),groups=$$('#historyGroups input:enabled:not([value="all"])')
 let selected=[],clips=[]
 function update(event){
  if(all){
   if(event?.target===all)for(const box of groups)box.checked=all.checked
   const statuses=new Set(groups.filter(box=>box.checked).map(box=>box.value))
   all.checked=statuses.size===groups.length
   all.indeterminate=!!statuses.size&&!all.checked
   selected=entries.filter(j=>statuses.has(j.status))
   if(event?.target!==check)check.checked=false
  }else selected=entries
  clips=selected.filter(j=>!j.segment&&j.status==='done').map(j=>j.id)
  check.parentElement.hidden=!clips.length
  $('#recycleCount').textContent=job?'':'('+clips.length+')'
  const recycle=check.checked
  button.disabled=!selected.length
  button.classList.toggle('danger',recycle)
  button.textContent=uiText(recycle?'删除记录并回收文件':job?'仅删除这条记录':'仅清除记录')+(job?'':' ('+selected.length+')')
  $('#clearInfo').textContent=recycle?'输出文件将移入回收站，并从素材库移除。草稿或队列正在引用的文件及其记录会保留。':
   '只移除记录，保留本地文件。'
 }
 if(all)$('#historyGroups').onchange=update
 check.onchange=update
 update()
 const focusTarget=all||$('#keepHistory')
 focusTarget.focus()
 bind('keepHistory',closeDlg)
 bind('doClear',async()=>{
  const ids=selected.map(j=>j.id),recycleIds=check.checked?clips:[]
  closeDlg()
  // A restored file must not be silently cleared as missing.
  if(selected.some(j=>j.status==='missing')){
   const missing=new Set((await api('/api/history?pid='+encodeURIComponent(live.pid))).filter(j=>j.status==='missing').map(j=>j.id))
   if(selected.some(j=>j.status==='missing'&&!missing.has(j.id))){
     // Files restored externally do not produce a task transition.
     taskCursor=null
    await sync(true)
    return say('记录已变更，请重新选择')
   }
  }
  if(live.pid!==pid||historyScope()!==scope)return say('项目已切换，未清除记录')
  const {clearResult:result}=await act('clear-history',{pid,ids,recycleIds})
  if(!recycleIds.length)return say(job?'记录已删除':'记录已清除')
  if(!result)return say('请刷新页面后检查文件状态')
  const parts=[]
  if(result.cleared)parts.push('已清除 '+result.cleared+' 条记录')
  if(result.recycled)parts.push('已回收 '+result.recycled+' 个文件')
  if(result.protected)parts.push(result.protected+' 个文件仍在使用，已跳过')
  if(result.failed)parts.push(result.failed+' 个文件回收失败')
  say(parts.join('  '))
 })
}
bind('catalog',()=>library())
function applySize(size=localStorage.twSize){
 const root=document.documentElement
 if(/^(1[2-8])px$/.test(size))root.style.setProperty('--f',size)
 else root.style.removeProperty('--f')
 const slider=$('#fontSize')
 if(!slider)return
 slider.value=Math.round(parseFloat(getComputedStyle(root).fontSize))
 range(slider)
 $('#fontValue').value=slider.value+' px'
}
bind('recipes',()=>openPanel('生成预设'))
bind('batchOptions',()=>openPanel('批量生成'))
function drawPreviewParams(){
 const tool=d.pro?.tool,engine=live.engine||{},spec=cfg.studio
 const image=spec.imagePreviewSupported&&(['image','still'].includes(tool)||
  (tool==='ideogram'&&spec.serveImagePreview&&engine.resident==='serve'&&!engine.previewPath&&!d.pro?.area))
 const video=!isImagePage()&&tool!=='wav'&&spec.previewSupported
 $('#previewParams').hidden=!image&&!video
 $('#picturePreviewToggle').hidden=!image
 $('#videoPreviewToggle').hidden=!video
 $('#picturePreview').checked=engine['preview-image']!=='off'
 $('#videoPreview').value=engine.preview||''
 const nestedShots=d.pro?.shots?.length&&[d.dit,d.text,d.video,d.audio].some(id=>/[\\/]/.test((cfg.files[id]?.relative||'').replace(/^(diffusion_models|vae|text_encoders)[\\/]/,'')))
 const enabled=image?$('#picturePreview').checked:video&&!!engine.preview&&engine.preview!=='off'
 $('#previewNotice').hidden=!(enabled&&spec.residentSupported&&engine.resident==='serve'&&((image?!spec.serveImagePreview:!spec.servePreview)||nestedShots||engine.previewPath||d.pro?.latentCanvas||d.pro?.preset||d.pro?.['plato-key']||d.pro?.['dwd-adapter']))
}
function previewControl(selector,key){
 const input=$(selector)
 input.onchange=safe(async()=>{
  const value=input.type==='checkbox'?(input.checked?'on':'off'):input.value
  input.disabled=true
  try{
   await flush()
   const base=live.engine||{},options={...base}
   if(value)options[key]=value
   else delete options[key]
   await studioAction('engine',{base,options})
  }finally{input.disabled=false;drawPreviewParams()}
  if(!$('#previewNotice').hidden)$('#previewParams').scrollIntoView({block:'nearest'})
 })
}
previewControl('#picturePreview','preview-image')
previewControl('#videoPreview','preview')
initInspector()
bind('settings',workspaceSettings)

bind('pause',()=>act('pause',{value:!live.paused}))
const grip=$('#dockGrip'),body=document.body, minDock=134
function setDock(open){
 if(!open)stopHistoryPreview()
 body.classList.toggle('more',open)
 if(!open)$('#performanceQuick').setAttribute('aria-expanded','false')
 $('#docksize').innerHTML=icon(open?'down':'up')
 $('#docksize').setAttribute('aria-expanded',String(open))
 localStorage.twDockOpen=Number(open)
 fitDock()
 if(live&&open)drawFeed()
}
function fitDock(){
 const max=Math.max(minDock,innerHeight-Math.min(340,Math.max(240,innerHeight*.33)))
 const preferred=Number(localStorage.twDockHeight)||Math.round(Math.min(205,Math.max(154,innerHeight*.185)))
 const h=Math.max(minDock,Math.min(max,preferred))
 body.style.setProperty('--dock',h+'px')
 grip.setAttribute('aria-valuemin','0');grip.setAttribute('aria-valuemax',String(max))
 grip.setAttribute('aria-valuenow',body.classList.contains('more')?h:0)
}
function resizeDock(h){
 if(h>76)localStorage.twDockHeight=Math.min(+grip.getAttribute('aria-valuemax'),Math.max(minDock,h))
 setDock(h>76)
}
function openTab(name){
 if(name!=='history')stopHistoryPreview()
 if(name==='queue'){
  if(monitorPage()==='video'&&body.matches('.noLeft,.focus'))$('#openLeftPanel').click()
  if($('#queueList').hidden)$('#queueToggle').click()
  $('#queueList').scrollTop=0
  return
 }
 tab=name;localStorage.twTab=name
 if(!body.classList.contains('more'))setDock(true)
 else drawFeed()
}
grip.onpointerdown=e=>{
 if(e.button!==0)return
 const start=$('.dock').offsetHeight
 e.preventDefault();grip.setPointerCapture(e.pointerId)
 grip.onpointermove=ev=>resizeDock(start+e.clientY-ev.clientY)
 grip.onlostpointercapture=()=>grip.onpointermove=null
}
grip.ondblclick=()=>{delete localStorage.twDockHeight;setDock(true)}
grip.onkeydown=e=>{
 if(!['ArrowUp','ArrowDown','Enter','Home','End'].includes(e.key))return
 e.preventDefault();e.stopPropagation()
 if(e.key==='Enter')return $('#docksize').click()
 resizeDock(e.key==='Home'?0:e.key==='End'?innerHeight:$('.dock').offsetHeight+(e.key==='ArrowUp'?40:-40))
}
window.addEventListener('resize',fitDock)
if(['log','events','queue','history','performance'].includes(localStorage.twTab))tab=localStorage.twTab
setDock(localStorage.twDockOpen==='1')
bind('docksize',()=>setDock(!body.classList.contains('more')))
$('#logChoice').onchange=()=>drawFeed()
bind('performanceQuick',()=>{
 if(tab==='performance'&&body.classList.contains('more'))setDock(false)
 else openTab('performance')
})
bind('logMode',()=>{
 rawLog=!rawLog
 $('#feed').lastRead=null
 const mode=$('#logMode')
 mode.setAttribute('aria-pressed',String(rawLog))
 mode.title=mode.querySelector('span').textContent=uiText(rawLog?'任务摘要':'原始日志')
 drawFeed()
})
bind('logCopy',async()=>{
 const id=logKey
 if(!id)return
 const text=$('#feed').complete&&logText?logText:(await api('/api/log/'+id)).log
 if(!text)return say('暂无日志输出')
 await navigator.clipboard.writeText(text);say('已复制')
})
$('#queueList').onclick=$('#feed').onclick=safe(async e=>{
 const next=e.target.closest('[data-priority]')?.dataset.priority
 if(next)return studioAction('order',{id:next,position:'next'})
 const failure=e.target.closest('[data-failure]')?.dataset.failure
 if(failure){openTab('log');$('#logChoice').value=failure;drawFeed();return}
 const move=e.target.closest('[data-up],[data-down]')?.dataset
 if(move)return studioAction('order',{id:move.up||move.down,delta:move.up?-1:1})
 const cancel=e.target.closest('[data-cancel]')?.dataset.cancel
 if(cancel&&askUI('取消这项渲染任务？'))return act('cancel',{id:cancel})
 const task=e.target.closest('[data-task]')?.dataset.task
 const id=task||e.target.closest('[data-inspect]')?.dataset.inspect
 if(!id)return
 const job=jobs.find(j=>j.id===id)
 if(!job)return say('任务不存在')
 if(task&&(job.pid||'local')===live.pid){
  if(job.status==='done')return openResult(job)
  if(!finished(job))return inspectTask(job)
  if(job.status==='error'){openTab('log');$('#logChoice').value=id;drawFeed();return}
 }
 const p=job.params
 if(isUpscale(p)){
  modal(job.label,'<div class="jobTiming">'+esc(taskTiming(job))+'</div><div class="row">'+esc(cfg.upscalers[p.mode].name)+' ×'+esc(String(p.scale??2))+'  '+esc(p.size)+'  '+esc(p.frames)+' 帧</div><div class="row">'+esc(item(p.source)?.name||p.source)+'</div>'+superInfo(p)+'<button id="showLog">运行日志</button>',true)
  bind('showLog',()=>{closeDlg();openTab('log');$('#logChoice').value=id;drawFeed()})
  return
 }
 const imgs=(p.refs||[]).map(v=>item(v.file)).filter(Boolean)
 modal(job.label||id,'<div class="jobTiming">'+esc(taskTiming(job))+'</div><div class="row">'+esc((resultExt(job)==='.png'?[job.who,p.size,p.pro?.checkpoint||cfg.files[p.dit]?.title,p.sampler,p.steps+' 步']:[job.who,p.size,toSeconds(p.pro?.longFrames||p.frames)+' 秒',cfg.files[p.dit]?.title,p.dit,cfg.files[p.lora]?.title,p.loraMode||'branch',p.sampler,p.steps+' 步']).join('  '))+'</div><div class="row">'+imgs.map(a=>'<span class="inspectRef" title="'+esc(a.name)+'">'+thumb(a)+'</span>').join('')+'</div><pre>'+esc(p.prompt)+'</pre><details><summary>完整参数</summary><pre>'+esc(JSON.stringify(p,null,2))+'</pre></details><button id="showLog">运行日志</button>')
 bind('showLog',()=>{closeDlg();openTab('log');$('#logChoice').value=id;drawFeed()})
})
$('#tools').onclick=e=>{
 const b=e.target.closest('[data-tab]');if(!b)return
 openTab(b.dataset.tab)
}
function closeImportMenu(){
 const m=$('#importMenu')
 if(!m||m.hidden)return
 m.hidden=true
 $('#import').setAttribute('aria-expanded','false')
}
function toggleImportMenu(){
 const m=$('#importMenu')
 if(!m.hidden)return closeImportMenu()
 const categories=[...projectCategories,...paths.filter(k=>!projectCategories.includes(k))]
 const rows=categories.map(c=>'<button type="button" role="menuitem" data-import-to="'+esc(c)+'">'+icon('plus')+'<span data-raw>'+esc(uiText('导入到')+' '+binLabel(c))+'</span></button>')
 rows.push('<button type="button" role="menuitem" data-import-to="">'+icon('import')+'<span>'+esc(uiText('导入到项目根目录'))+'</span></button>')
 rows.push('<hr>')
 rows.push('<button type="button" role="menuitem" data-import-act="folder">'+icon('folderIn')+'<span>'+esc(uiText('导入整个文件夹'))+'</span></button>')
 rows.push('<button type="button" role="menuitem" data-import-act="newbin">'+icon('newBin')+'<span>'+esc(uiText('新建分类文件夹'))+'</span></button>')
 rows.push('<hr><button type="button" role="menuitem" data-import-act="manage">'+icon('layers')+'<span>'+esc(uiText('素材管理'))+'</span></button>')
 m.innerHTML=rows.join('')
 m.hidden=false
 $('#import').setAttribute('aria-expanded','true')
}
bind('import',toggleImportMenu)
bind('openAssetsDir',()=>api('/api/folder',{id:'assets'}))
$('#importMenu').onclick=safe(async e=>{
 const b=e.target.closest('button')
 if(!b)return
 closeImportMenu()
 if('importTo' in b.dataset)return browse('',b.dataset.importTo)
 const a=b.dataset.importAct
 if(a==='manage')return openPanel('素材管理')
 if(a==='folder')return openFolderImport()
 if(a==='newbin')return openNewBin()
})
document.addEventListener('pointerdown',e=>{
 if(!$('#importMenu').hidden&&!e.target.closest('#importMenu,#import'))closeImportMenu()
})
function setBinView(list,newest){
 listMode=list;sortNew=newest
 localStorage.twList=Number(listMode);localStorage.twSortNew=Number(sortNew)
 grid()
}
bind('sort',()=>setBinView(listMode,!sortNew))
bind('layout',()=>setBinView(!listMode,sortNew))
$('#filters').onclick=e=>{let b=e.target.closest("[data-filter]");if(b){filter=b.dataset.filter;grid()}}
$('#search').oninput=grid
$('#files').onchange=safe(e=>{const target=uploadTarget;uploadTarget=null;return upload([...e.target.files],uploadSlot,target??selectedBin,e.target.accept===imageAccept)})
$('#grid').onclick=e=>{
 let a=e.target.closest('[data-file]')
 if(a){if(e.target.closest('.remove-tile'))return safe(removeTile)(a.dataset.file);if(e.target.closest('.add'))add(item(a.dataset.file));else if(e.target.closest('.assetView'))viewMedia(a.dataset.file)}
}
document.onclick=e=>{if(e.target.id==='browse')browse()}
$('#grid').onkeydown=e=>{
 const tile=e.target.closest('.tile');if(!tile)return
 if(e.key==='Delete'&&!e.repeat){e.preventDefault();safe(removeTile)(tile.dataset.file)}
 if(e.key==='ArrowUp'||e.key==='ArrowDown'){
  e.preventDefault();e.stopPropagation()
  const next=e.key==='ArrowUp'?tile.previousElementSibling:tile.nextElementSibling
  next?.querySelector('.assetView').focus()
 }
}
$('#refs').onclick=e=>{
 if(e.target.closest('#avSource'))return safe(()=>latentUI.open(latentUI.isFile(d.source)?d.source:'',true))()
 const src=e.target.closest('button.sgSource')
 if(src)return openMediaViewer(src.dataset.source)
 let t=e.target.closest('[data-slot]');if(!t)return
 let slot=t.dataset.slot
 if(t.classList.contains('empty'))return browse(slot)
 if(e.target.closest('.h3At'))return window.h3PromptUI?.refMention(+slot)
 if(e.target.closest('button')){
    if(d.mode==='ref'){
     const refs=d.refs.filter((_,i)=>i!==+slot),pro={...d.pro}
     if(pro.refs)pro.refs=pro.refs.filter(r=>refs.some(v=>v.file===r.file&&v.slotId===r.slotId))
     set({refs,pro},true)
    }
    else set({[slot]:''},true)
 }else viewMedia(t.dataset.file)
}
document.ondragstart=e=>{let el=e.target.closest('[data-file]');if(el)e.dataTransfer.setData('application/tela',el.dataset.file)}
document.ondragover=e=>{e.preventDefault();if(isImagePage()&&e.target.closest('.monitor')){e.dataTransfer.dropEffect='none';return}let el=e.target.closest('.compose,.bin,#stage');if(el)el.classList.add('drag')}
document.ondragleave=e=>{e.target.closest('.drag')?.classList.remove('drag')}
document.ondrop=safe(async e=>{
 e.preventDefault();$$('.drag').forEach(x=>x.classList.remove('drag'))
 if(!srPage.hidden){
  const clip=e.dataTransfer.getData('application/tela')
  return clip?sendSuper(clip):importSuper(e.dataTransfer.files[0])
 }
 if(isImagePage()&&e.target.closest('.monitor'))return
 let file=e.dataTransfer.getData('application/tela'),slot=e.target.closest('[data-slot]')?.dataset.slot||(e.target.closest('.compose')?{frames:'first',ref:'refs',dub:'source',extend:'source'}[d.mode]:'')
 const bin=e.target.closest('[data-bin]')?.dataset.bin
 if(file&&bin){
   if(bin==='/refs')return add(item(file))
   if(!pool.some(a=>a.file===file))return say('请先将文件添加至素材库')
   await act('bins',{folder:bin.startsWith('/')?'':bin,file});selectBin(bin);return
 }
 if(isImagePage()&&e.target.closest('.compose')&&!slot)slot='refs'
 if(file)return slot?add(item(file),slot):preview(file,true)
 const entries=[...e.dataTransfer.items].map(i=>i.webkitGetAsEntry?.()).filter(Boolean)
 const grouped=entries.some(i=>i.isDirectory),files=[...e.dataTransfer.files]
 if(bin==='/refs')slot='refs'
  const target=bin??(grouped?'':selectedBin)
 if(files.length||entries.length)await upload(grouped?await droppedFiles(entries):files,slot,target,isImagePage()&&!!e.target.closest('.compose'))
})
function expandPrompt(expanded){
 const button=$('#editor')
 body.classList.toggle('expand',expanded)
 button.setAttribute('aria-expanded',String(expanded))
 button.title=uiText(expanded?'收起提示词':'展开提示词')
 button.setAttribute('aria-label',button.title)
 button.innerHTML=icon(expanded?'diagonalIn':'diagonal')
}
function activePrompt(){return document.getElementById($('#editor').getAttribute('aria-controls'))}
bind('editor',()=>{
 expandPrompt(!body.classList.contains('expand'))
 activePrompt().focus()
})
function promptActions(input,count,clear,question){
 const sync=()=>{
  count.textContent=input.value.length+(englishUI?' chars':' 字')
  clear.disabled=input.disabled||!input.value
 }
 input.addEventListener('input',sync)
 clear.onclick=()=>{
  if(input.disabled||!input.value||!askUI(question))return
  input.value=''
  input.dispatchEvent(new Event('input',{bubbles:true}))
  input.focus()
 }
 return sync
}
const syncMainPrompt=promptActions($('#prompt'),$('#chars'),$('#clear'),'清空提示词？')
$('#prompt').oninput=e=>set({prompt:e.target.value})
$('#modes').onclick=e=>{let b=e.target.closest('[data-mode]');if(b)changeMode(b.dataset.mode)}
$('#plan').onchange=e=>choosePlan(cfg.plans.find(p=>p.id===e.target.value),d.mode)
$$('input[data-key],select[data-key]').forEach(el=>{
 const k=el.dataset.key,seconds=el.hasAttribute('data-seconds')
 if(seconds){
  el.min=toSeconds(el.min)
  el.max=toSeconds(el.max)
 }
 if(el.type==='number'){
  el.oninput=()=>{
   el.dataset.editing='yes'
   if(k==='frames')showFrameCount()
  }
  el.onblur=()=>{
   delete el.dataset.editing
   if(!seconds||el.validity.valid)el.value=inputValue(el)
  }
 }
 if(k==='vram'){
  el.onchange=()=>{
   const value=el.value.trim().toLowerCase()||'auto'
   if(!/^(auto|[1-9]\d*(?:\.\d+)?(?:gb|mb))$/.test(value)){
    el.value=inputValue(el);return say(uiText('显存预算格式无效'))
   }
   el.value=value==='auto'?'':value
   set({vram:value},true)
  }
  return
 }
 if(el.type==='text')el.oninput=()=>set({[k]:el.value})
 if(el.type==='range')el.oninput=()=>{range(el);$('[data-key='+k+'][type=number]').value=el.value}
 el.onchange=()=>{
  if(el.type==='text')return
  if(!el.checkValidity()||el.value===''&&el.type==='number'){el.reportValidity();if(!seconds)el.value=d[k];return}
  let v=el.type==='checkbox'?el.checked:['number','range'].includes(el.type)?+el.value:el.value,p={[k]:seconds?toFrames(v):v}
  if(k==='spectral'){
   const pro={...d.pro},suffix=(pro.spectral||'').split(':').slice(1).join(':')
   if(v==='off'||(v==='on'&&!suffix))delete pro.spectral
   else pro.spectral=v+(suffix?':'+suffix:'')
   return set({spectral:v!=='off',pro},true)
  }
 if(k==='dit'&&!canFold(v)){
   if(d.loraMode==='fold')p.loraMode='branch'
   if(d.pro.extraLoras?.some(r=>r.load==='fold'))p.pro={...d.pro,extraLoras:d.pro.extraLoras.map(r=>r.load==='fold'?{...r,load:'branch'}:r)}
   if((d.lora&&p.loraMode)||p.pro)say(englishUI?'LoRA switched to Branch':'LoRA 已切换为 Branch')
  }
  if(k==='loraMode'&&d.pro?.loraGate){
   p.pro={...d.pro}
   assignGate(p.pro,'loraGate',gateForLoad({gate:d.pro.loraGate},v))
  }
  if(k==='lora'){
   if(d.pro?.loraGate){p.pro={...d.pro};delete p.pro.loraGate}
   if(!v&&d.pro?.extraLoras?.length){
    const [first,...rest]=d.pro.extraLoras
    if(first.load!=='ref'){
     const pro={...d.pro}
     assignGate(pro,'loraGate',first.gate)
     if(rest.length)pro.extraLoras=rest
     else delete pro.extraLoras
     return set({pro,lora:first.id,strength:first.strength,loraMode:first.load},true)
    }
   }
  }
  set(p,true)
 }
})
bind('reset',()=>{
 if(isImagePage()){
  if(askUI('恢复默认生成参数？保留提示词和素材。'))set({size:'1536x864',sampler:'euler',steps:d.pro.tool==='ideogram'?12:20,cfg:1,seed:-1,vram:'auto'},true)
  return
 }
 if(askUI('恢复默认生成参数？保留提示词和素材。'))set({...defaults(),view:d.view,refs:d.refs,label:d.label},true)})
function defaults(){const turbo=cfg.defaultRef==='v2turbo';return {mode:'ref',dit:'sing',lora:'pikaref',text:'awq',audio:'a32',video:'v8',cfg:1,strength:1,size:'1024x576',frames:124,steps:6,shift:'6/3',sampler:'lcm',seed:-1,vram:'auto',sound:true,schedule:true,spark:true,spectral:false,forceAudio:false,loraMode:'fold',anchor:39,keepAudio:true,...cfg.installedDefaults,...(turbo?{dit:'sing2',lora:'pikaturbo',steps:4,shift:'12/3',sampler:'euler',schedule:false,loraMode:'fold'}:{})}}
// The stepping preference belongs to this operator and project. Only the numeric seed is shared.
const seedModes=[['fixed','固定'],['inc','递增'],['dec','递减'],['random','随机']]
const seedPreference=()=> 'twSeedMode-'+live.pid
function seedMode(){
 if(d.seed===-1)return 'random'
 const pref=localStorage.getItem(seedPreference())
 return ['inc','dec'].includes(pref)?pref:'fixed'
}
function initialSeed(){
 if(d.seed>=0)return d.seed
 const prev=Number(localStorage.getItem('twLastSeed-'+live.pid)??-1)
 const last=historyJobs().find(j=>j.status==='done'&&!isUpscale(j.params)&&j.params.seed>=0)?.params.seed
 return prev>=0?prev:last??crypto.getRandomValues(new Uint32Array(1))[0]
}
function seedAt(first,mode,index){
 if(mode==='random')return -1
 return (first+(mode==='inc'?index:mode==='dec'?-index:0))>>>0
}
$('#seedMode').onchange=e=>{
 const mode=e.target.value
 if(d.seed>=0)localStorage.setItem('twLastSeed-'+live.pid,d.seed)
 localStorage.setItem(seedPreference(),mode)
 const seed=mode==='random'?-1:initialSeed()
 if(seed!==d.seed)set({seed},true)
}
const seedStep=mode=>mode==='inc'?1:mode==='dec'?-1:0
bind('focus',()=>{$('#focus').classList.toggle('on',document.body.classList.toggle('focus'))})
bind('guide',()=>$('#guide').classList.toggle('on',$('#stage').classList.toggle('guides')))
// Transform only the preview. The same video element keeps playing during every gesture.
const resetInspection=(()=>{
 const stage=$('#stage'),button=$('#fit'),reset=$('#zoomReset'),sample=$('#sampleFrame')
 let scale=1,x=0,y=0,drag=null,clickTimer,moved=false
 const direct=()=>isImagePage()&&sample.hidden&&stage.querySelector('#media img')
 const picture=()=>sample.hidden?stage.querySelector('#media video,#media img'):sample
 const clamp=(v,max)=>Math.max(-max,Math.min(max,v))
 function paint(){
  const el=picture()
  if(!el)return
  const w=stage.clientWidth,h=stage.clientHeight,iw=el.videoWidth||el.naturalWidth,ih=el.videoHeight||el.naturalHeight
  if(iw&&ih){
   const ratio=Math.min(w/iw,h/ih)*scale
   // Leave a grab area visible, including for portrait clips in a wide monitor.
   x=clamp(x,(w+iw*ratio)/2-Math.min(w/4,iw*ratio/2,80))
   y=clamp(y,(h+ih*ratio)/2-Math.min(h/4,ih*ratio/2,80))
  }
  stage.style.setProperty('--view-transform','translate('+x+'px,'+y+'px) scale('+scale+')')
  stage.classList.toggle('zoomed',scale>1)
  reset.textContent=Math.round(scale*100)+'%'
  reset.hidden=scale===1&&!x&&!y
 }
 function stop(){
  const id=drag?.id
  drag=null
  stage.classList.remove('panning')
  if(id!=null&&stage.hasPointerCapture(id))stage.releasePointerCapture(id)
 }
 function home(){
  stop();scale=1;x=y=0
  clearTimeout(clickTimer);stage.classList.remove('zoomed')
  stage.style.removeProperty('--view-transform')
  reset.hidden=true
 }
 bind('fit',()=>{
  home()
  const on=stage.classList.toggle('inspecting')
  button.classList.toggle('on',on)
  button.setAttribute('aria-pressed',String(on))
 })
 bind('zoomReset',home)
 const inspect=e=>(direct()||stage.classList.contains('inspecting'))&&!e.target.closest('button')&&picture()
 stage.addEventListener('click',e=>{
  if(!direct()||e.target.closest('button')||moved||e.detail>1)return
  const file=showing
  clearTimeout(clickTimer)
  clickTimer=setTimeout(()=>{if(file===showing&&direct())openMediaViewer(file)},260)
 })
 stage.addEventListener('wheel',e=>{
  if(!inspect(e)||!e.deltaY)return
  e.preventDefault()
  const r=stage.getBoundingClientRect()
  const delta=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?r.height:1)
  clearTimeout(clickTimer)
  const next=Math.max(direct()?1:.25,Math.min(12,scale*Math.exp(-clamp(delta,400)*.0018)))
  if(next===1)return home()
  const k=next/scale
  x=x*k+(e.clientX-r.left-r.width/2)*(1-k)
  y=y*k+(e.clientY-r.top-r.height/2)*(1-k)
  scale=next;paint()
 },{passive:false})
 stage.onpointerdown=e=>{
  moved=false
  if(!inspect(e)||e.button!==0||!e.isPrimary||(direct()&&scale<=1))return
  e.preventDefault()
  stage.setPointerCapture(e.pointerId)
  drag={id:e.pointerId,x0:e.clientX,y0:e.clientY,x:e.clientX,y:e.clientY}
  stage.classList.add('panning')
 }
 stage.onpointermove=e=>{
  if(drag?.id!==e.pointerId)return
  if(!moved&&Math.hypot(e.clientX-drag.x0,e.clientY-drag.y0)<4)return
  moved=true
  x+=e.clientX-drag.x;y+=e.clientY-drag.y
  drag.x=e.clientX;drag.y=e.clientY;paint()
 }
 stage.onpointerup=stage.onpointercancel=stage.onlostpointercapture=e=>{if(drag?.id===e.pointerId)stop()}
 stage.ondblclick=safe(e=>{
  if(e.target.closest('button'))return
  if(isImagePage()||inspect(e))home()
  else if(showing)return toggleFullscreen()
 })
 new ResizeObserver(([entry])=>{
  if(reset.hidden||!entry.contentRect.width||!entry.contentRect.height)return
  paint()
 }).observe(stage)
 let sampleHidden=sample.hidden
 new MutationObserver(()=>{
  if(sampleHidden!==sample.hidden){sampleHidden=sample.hidden;home()}
 }).observe(sample,{attributes:true,attributeFilter:['hidden']})
 return home
})()
const toggleFullscreen=()=>document.fullscreenElement?document.exitFullscreen():$('.monitor').requestFullscreen()
bind('fullscreen',toggleFullscreen)
document.addEventListener('fullscreenchange',()=>{
 const fullMonitor=document.fullscreenElement===$('.monitor')
 const anchor=fullMonitor?$('#fullscreen'):$('#focus')
 if($('#fit').nextElementSibling!==anchor)anchor.before($('#fit'))
 for(const [id,area] of [['fullscreen','.monitor'],['wipeFull','#srStage']]){
  const b=$('#'+id),full=document.fullscreenElement===$(area)
  b.title=uiText(full?'退出全屏':'全屏')
  b.setAttribute('aria-label',b.title)
  b.innerHTML=icon(full?'contract':'expand')
 }
})
// Fall back to the browser download attribute when a native save picker is unavailable.
async function saveMediaAs(e){
 if(typeof window.showSaveFilePicker!=='function')return
 e.preventDefault()
 const link=e.currentTarget,src=link.href,suggestedName=link.download
 if(!src||!suggestedName)return
 try{
  const handle=await window.showSaveFilePicker({suggestedName})
  const response=await fetch(src,{cache:'no-store'})
  if(!response.ok||!response.body)throw Error('无法读取文件')
  await response.body.pipeTo(await handle.createWritable())
 }catch(error){
  if(error.name!=='AbortError')throw error
 }
}
for(const id of ['download','srDownload','viewerSave'])bind(id,saveMediaAs)
bind('openOutput',()=>api('/api/folder',{id:'outputs'}))
bind('paintCurrent',()=>{
 if(item(showing)?.type!=='image')return
 if(imageMode()!=='mask')$('[data-still=mask]').click()
 imageLibrary(false)
 pictureField('canvas',showing)
 $('#paintMask').click()
})
bind('use',()=>add(item(showing)));bind('play',play)
$('#media').onclick=safe(async e=>{if(e.target.tagName==='VIDEO')await play()})
for(const id of ['mute','wipeMute'])bind(id,toggleMute)
for(const slider of $$('.volumeCtrl input'))slider.oninput=()=>setPlayback({volume:slider.valueAsNumber/100,muted:false})
syncVolumeControls()
bind('loop',()=>setPlayback({loop:!playback.loop}))
for(const id of ['back','next'])bind(id,()=>{let v=moving();v.pause();v.currentTime+=id==='back'?-1/24:1/24})
$('#seek').oninput=e=>{let v=moving();if(v?.duration)v.currentTime=v.duration*e.target.value/1000;range(e.target)}
// Video upscaling shares the selected preview and queue, never the H3 generation parameters.
const srPage=$('#srPage'),srPlayer=$('#srPlayer')
applyPlayback(srPlayer)
srPlayer.onvolumechange=()=>{
 if(srPlayer.volume!==playback.volume||srPlayer.muted!==playback.muted)
  setPlayback({volume:srPlayer.volume,muted:srPlayer.muted})
}
const isUpscale=p=>Object.hasOwn(cfg.upscalers,p.mode)
const srFamily=model=>cfg.upscalers[model]?.family
const canUpscale=m=>m?.type==='video'||m?.type==='image'
const srIsImage=()=>item(srSource)?.type==='image'
const videoFields=new Set(['interval','audio','pixFmt','crf','batch','overlap'])
let srProject='',srSource='',srOutput='',srBusy=false,srActive='',srVersion=''
function updateUpscaleNavigation(open){
 $('#srOpen').setAttribute('aria-pressed',String(open))
 $('#videoPage').setAttribute('aria-pressed',String(!open&&!isImagePage()))
 $('#imagePage').setAttribute('aria-pressed',String(!open&&isImagePage()))
}
function leaveSuper(){
 closeWipe()
 srPlayer.pause();srPlayer.removeAttribute('src');srPlayer.load()
 srPage.hidden=true
 document.body.classList.remove('superPage')
 updateUpscaleNavigation(false)
 srProject=srSource=srOutput=srActive=srVersion=''
 syncBar()
 if(location.hash==='#upscale')history.replaceState(null,'',location.pathname)
}
const srRemember=new Map()
const activeFields=(model=d.upscaleModel,image=srIsImage())=>cfg.upscaleFields.filter(f=>(!image||!videoFields.has(f.key))&&(!f.model||f.model===srFamily(model)))
const srId=f=>'sr'+f.field.slice(7)
const srSnapshot=()=>JSON.stringify([live.pid,srSource,d.upscaleModel,...activeFields().map(f=>d[f.field])])
const srMemory=(v)=>Number.parseFloat(v)/(/mi?b$/i.test(v)?1024:1)
const srMemoryLabel=v=>v==='auto'?'自动':Number(srMemory(v).toFixed(4))+' GB'
const memoryLimit=f=>f.key==='budget'?Math.round((live?.gpu?.total||0)/1024):cfg.ramGiB
function srValidate(){
 if(cfg.upscalers[d.upscaleModel||'relayvsr']?.installed===false)return '请在设置中选择超分模型和 VAE'
 const errors=[]
 if(srFamily(d.upscaleModel)==='seedvr2'){
  if(d.upscaleTile&&d.upscaleTileOverlap>=d.upscaleTile)errors.push('分块重叠需小于分块尺寸')
  if(!srIsImage()&&d.upscaleBatch&&d.upscaleOverlap>=(d.upscaleBatch-1)/4+1)errors.push('请减小时间重叠或增加每批帧数')
 }
 return errors[0]||''
}
function srRow(f){
 const id=srId(f),auto=f.memory||f.automatic,slider=f.slider||f.memory||f.key==='cfg'
 const hint=f.hint|| (f.memory?'手动输入以 GB 为单位，滑块随当前硬件调整':'')
 let body
 if(f.values)body='<select id="'+id+'">'+Object.entries(f.values).map(([k,t])=>'<option value="'+k+'">'+esc(t)+'</option>').join('')+'</select>'
 else{
  const attrs=f.memory?'min="0.001" step="any"':'min="'+f.min+'" step="'+f.step+'" '+(f.max!=null?'max="'+f.max+'"':'')
  body=(auto?'<button type="button" class="srAuto" id="'+id+'Auto" title="自动设置'+f.title+'" aria-label="自动设置'+f.title+'">自动</button>':'')+
       (slider?'<input type="range" id="'+id+'Range" aria-label="'+f.title+'滑块" '+(f.memory?'min="0.25" step="0.25"':attrs)+'>':'')+
       '<input type="number" id="'+id+'" '+attrs+' autocomplete="off">'+
       (f.memory||f.unit?'<span class="srUnit">'+(f.memory?'GB':f.unit)+'</span>':'')
 }
 return '<div class="srField" data-super="'+f.field+'"'+(hint?' title="'+esc(hint)+'"':'')+'><label for="'+id+'">'+f.title+'</label><div class="srValue">'+body+'</div></div>'
}
function syncSuperModels(){
 $('#srModel').replaceChildren(new Option('未找到匹配模型',''),...Object.entries(cfg.upscalers).filter(([,m])=>m.installed!==false).map(([id,m])=>new Option(m.name+(m.family==='relayvsr'?' ×'+(m.factor||2):''),id)))
 $('#srModel').options[0].disabled=true
 $('#srModel').options[0].hidden=true
}
function initSuperControls(){
 syncSuperModels()
 const groups=['模型','性能','高级','输出']
 $('#srFields').innerHTML=groups.map(group=>{
  const html=cfg.upscaleFields.filter(f=>f.group===group).map(srRow).join('')
  if(group==='模型')return '<div class="srGroup">'+
   '<div id="srFixedRow" class="srField" hidden title="模型固定倍率"><label for="srFixedScale">倍率</label><output id="srFixedScale" aria-label="模型固定倍率" aria-disabled="true"></output></div>'+html+'</div>'
  return '<details '+(group==='高级'?'':'open')+'><summary>'+group+icon('down')+'</summary><div class="srGroup">'+html+'</div></details>'
 }).join('')
 for(const f of cfg.upscaleFields){
  const id=srId(f),input=$('#'+id),slider=$('#'+id+'Range'),auto=$('#'+id+'Auto')
  function applyValue(v){
   if(f.memory&&v!=='auto')v=String(Number(v.toFixed(6)))+'gb'
   set({[f.field]:v});updateSuperPage()
  }
  if(slider){
   slider.oninput=()=>applyValue(Number(slider.value))
   slider.onchange=safe(()=>flush())
  }
  if(auto)auto.onclick=safe(async()=>{
   const memKey=live.pid+'-'+id
   const v=d[f.field],isAuto=v===(f.memory?'auto':0)
   if(!isAuto)srRemember.set(memKey,f.memory?srMemory(v):v)
   const defaultValue=f.memory?Math.max(1,(memoryLimit(f)||8)-2):(f.key==='tile'?512:17)
   applyValue(isAuto?(srRemember.get(memKey)??defaultValue):(f.memory?'auto':0))
   await flush()
  })
  input.onchange=safe(async()=>{
   if(!input.value||!input.checkValidity()||(f.memory&&Number(input.value)>1024)){
    say(f.hint||'请检查'+f.title)
    input.value=f.memory?srMemory(d[f.field]):d[f.field]
    return
   }
   applyValue(f.values?input.value:Number(input.value))
   await flush()
  })
  if(!f.values)input.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();input.blur()}}
 }
}
function drawSuperControls(model){
 const fixed=srFamily(model)==='relayvsr'
 $('#srFixedRow').hidden=!fixed
 if(fixed)$('#srFixedScale').value=superScale()+'×'
 for(const f of cfg.upscaleFields){
  const id=srId(f),el=$('#'+id),row=el.closest('.srField'),auto=$('#'+id+'Auto'),slider=$('#'+id+'Range')
  row.hidden=!!f.model&&f.model!==srFamily(model)||srIsImage()&&videoFields.has(f.key)
  if(row.hidden)continue
  const value=d[f.field]??f.default,automatic=!!auto&&value===(f.memory?'auto':0)
  if(auto){
   auto.disabled=srBusy
   auto.setAttribute('aria-pressed',String(automatic))
  }
  const max=f.memory?memoryLimit(f):f.max
  const n=automatic?'':f.memory?Number(srMemory(value).toFixed(6)):value
  if(document.activeElement!==el||el.tagName==='SELECT'||automatic)el.value=n
  el.disabled=srBusy||automatic
  el.placeholder=automatic?'—':''
  if(slider){
   if(f.memory){slider.hidden=!max;if(max)slider.max=max}
   slider.disabled=srBusy
   slider.classList.toggle('srDim',automatic)
   if(f.key==='cfg')syncCfgRange(slider,n)
   else{slider.value=automatic?(max||slider.min):n;range(slider)}
  }
 }
 for(const group of $$('#srFields details'))group.hidden=!group.querySelector('.srField:not([hidden])')
}
function superScale(){return srFamily(d.upscaleModel)==='seedvr2'?(d.upscaleScale??2):(cfg.upscalers[d.upscaleModel]?.factor||2)}
function superSize(){
 const factor=Math.fround(superScale())
 const edge=n=>srIsImage()?Math.max(1,Math.round(n*factor)):Math.max(2,Math.floor(n*factor+.5)&~1)
 const dims=$('#srIn').textContent.split(' × ').map(Number)
 if(dims.length===2)$('#srOut').textContent=dims.map(edge).join(' × ')
}
function superInfo(p){
 const rows=activeFields(p.mode,['relay','seed'].includes(p.pro?.tool)).map(f=>{
  const v=p[f.key]??f.default
  const label=f.memory?srMemoryLabel(v):f.values?.[v]??(f.automatic&&v===0?'自动':f.key==='seed'&&v===-1?'随机':String(v)+(f.unit||''))
  return '<dt>'+f.title+'</dt><dd>'+esc(label)+'</dd>'
 }).join('')
 return '<dl class="srInfo">'+rows+'</dl>'
}
bind('srReset',async()=>{
 if(srBusy)return
 set(Object.fromEntries(activeFields().map(f=>[f.field,f.default])))
 updateSuperPage()
 await flush()
})
function pictureCompare(on){
 $('#srAfter').hidden=$('#srSplit').hidden=!on
 $('#srCompare').classList.toggle('on',on)
 $('#srCompare').setAttribute('aria-pressed',String(on))
 if(on)$('#srAfter').src=url(item(srOutput))
 else $('#srAfter').removeAttribute('src')
}
$('#srSplit').oninput=e=>$('#srImages').style.setProperty('--split',e.target.value+'%')
const srViews=new Map()
function rememberSuper(){
 if(srProject&&srSource)srViews.set(srProject,{signature:srSnapshot(),active:srActive,output:srOutput})
}
function showSuper(file,at=0,playing=false,opening=false){
 closeWipe()
 const clip=item(file)
 srActive=clip?file:''
 if(!opening)rememberSuper()
 $('#srClearPreview').disabled=!clip
 $('#srName').textContent=clip?.name||''
 const image=clip?.type==='image'
 pictureCompare(false)
 $('#srImages').hidden=!image
 const pic=$('#srPicture')
 pic.onload=null;pic.removeAttribute('src')
 if(image){
  pic.onload=()=>{if(srActive===file&&file===srSource){$('#srIn').textContent=pic.naturalWidth+' × '+pic.naturalHeight;superSize()}}
  pic.src=url(clip)
 }
 srPlayer.hidden=!clip||image;$('#srBrowse').hidden=!!clip||!!srSource
 $('#srOriginal').classList.toggle('on',!!clip&&file===srSource)
 $('#srResult').classList.toggle('on',!!clip&&file===srOutput)
 srPlayer.pause()
 srPlayer.onloadedmetadata=()=>{
  if(srActive!==file)return
  if(file===srSource){
   const w=srPlayer.videoWidth,h=srPlayer.videoHeight
   $('#srIn').textContent=w+' × '+h
   superSize()
  }
  if(at)srPlayer.currentTime=Math.min(at,srPlayer.duration)
  if(playing)srPlayer.play().catch(()=>{})
 }
 if(clip&&!image)srPlayer.src=url(clip)
 else {srPlayer.removeAttribute('src');srPlayer.load()}
}
function updateSuperPage(){
 if(srPage.hidden)return
 if(!live||live.pid!==srProject){leaveSuper();return}
 const available=new Set([...pool.map(m=>m.file),...historyJobs().filter(j=>['image','video'].includes(resultType(j))).map(resultFile),srSource])
 const clips=[...mediaIndex.values()].filter(m=>canUpscale(m)&&available.has(m.file))
 if(!canUpscale(item(srSource))){
  srSource='';srOutput=''
  if(srActive)showSuper('')
  $('#srIn').textContent=$('#srOut').textContent='—'
 }
 const version=JSON.stringify([srSource,clips.map(m=>[m.file,m.name])])
 if(srVersion!==version){
  opts('#srSelect',[['','选择图片或视频',true],...clips.map(m=>[m.file,m.name])],srSource)
  srVersion=version
 }
 const model=d.upscaleModel||'relayvsr'
 $('#srModel').value=cfg.upscalers[model]?.installed===false?'':model
 $('#srModel').disabled=srBusy
 const factor=superScale()
 drawSuperControls(model)
 superSize()
 const issue=srValidate()
 const runs=historyJobs().filter(j=>j.params?.mode===model&&j.params.source===srSource&&(j.params.scale??2)===factor)
 // Older RelayVSR jobs omitted the default detail and interval from their snapshots.
 const matching=runs.filter(j=>srFamily(model)!=='relayvsr'||activeFields(model).every(f=>
  f.memory||f.key==='graph'||(j.params[f.key]??f.default)===(d[f.field]??f.default)))
 const result=matching.filter(j=>j.status==='done').sort((a,b)=>(b.end||b.start)-(a.end||a.start))[0]
 const last=srOutput
 srOutput=result?resultFile(result):''
 const saved=srViews.get(srProject)
 const same=saved?.signature===srSnapshot()
 if(wipePanel.hidden&&srSource){
  if(srOutput&&last!==srOutput&&(!same||saved.output!==srOutput)&&!initialResults.get(srProject)?.has(result.id))showSuper(srOutput)
  else if(!last&&same&&saved.active!==srActive&&[srSource,srOutput,''].includes(saved.active))showSuper(saved.active)
  else if(last&&last!==srOutput&&srActive===last)showSuper(srOutput||srSource,srPlayer.currentTime,!srPlayer.paused)
  rememberSuper()
 }
 $('#srDownload').hidden=!result
 $('#srResult').hidden=!result
 $('#srOriginal').textContent=uiText(srIsImage()?'原图':'原片')
 if(srIsImage()){
  $('#compareFiles').hidden=true
  $('#srSwitch').hidden=$('#srCompare').hidden=!result
  if(last!==srOutput)pictureCompare(false)
 }else refreshWipe(clips.filter(m=>m.type==='video'),result)
 if(srSource&&!srActive)$('#srSwitch').hidden=false
 if(result){
  $('#srDownload').href='/clip/'+srOutput
  $('#srDownload').download=cleanLabel(item(srSource).name).replace(/\.[^.]+$/i,'')+'-'+model+'-'+factor+'x'+
    (srFamily(model)==='relayvsr'?'-d'+d.upscaleDetail+(srIsImage()?'':'-i'+d.upscaleInterval):'')+resultExt(result)
 }
 const pendingRun=runs.find(j=>(j.id===live.running?.id||live.queue.some(q=>q.id===j.id))&&
   activeFields(model).every(f=>{
    const v=j.params[f.key]??f.default,w=d[f.field]??f.default
    return v===w||(f.memory&&Math.round(srMemory(v)*1024)===Math.round(srMemory(w)*1024))
   }))
 const queued=pendingRun&&pendingRun.id!==live.running?.id
 $('#srClear').hidden=!srSource
 $('#srStart').disabled=srBusy||!srSource||!!pendingRun||!!issue
 $('#srStart span').textContent=srBusy?'检查中…':pendingRun?(queued?'排队中':'超清处理中'):'开始超清'
 $('#srStatus').textContent=issue||(pendingRun?'':matching[0]?.status==='error'?'处理失败，请查看日志':'')
}
function openSuper(file,restore=false){
 window.closePair?.()
 if(!live)return
 const src=canUpscale(item(file))?file:''
 moving()?.pause()
 srProject=live.pid;srSource=src;srOutput=''
 srPage.hidden=false
 document.body.classList.add('superPage')
 updateUpscaleNavigation(true)
 if(location.hash!=='#upscale')history.replaceState(null,'','#upscale')
 $('#srIn').textContent=$('#srOut').textContent='—'
 const blank=restore&&!srViews.has(srProject)
 showSuper(blank?'':src,0,false,true);updateSuperPage();syncBar()
}
async function sendSuper(file){
 if(!canUpscale(item(file)))return say(uiText('请选择图片或视频'))
 const pid=live.pid
 if(d.upscaleSource!==file)set({upscaleSource:file})
 await flush()
 if(live.pid===pid&&d.upscaleSource===file)openSuper(file)
}
async function importSuper(file){
 if(!file)return
 if(!/\.(mp4|mov|webm|mkv|avi|m4v|png|jpe?g|webp)$/i.test(file.name)||!file.size)return say(uiText('请选择图片或视频'))
 const pid=live.pid
 await flush()
 if(pid!==live.pid)return
 const input=await api('/upload/'+file.name.split('.').pop().toLowerCase(),{referenceOnly:true},file)
 await sync(true)
 if(pid===live.pid&&!srPage.hidden)await sendSuper(input.file)
}
bind('srOpen',async()=>{if(srPage.hidden){await flush();openSuper(d.upscaleSource,true)}})
bind('srClearPreview',()=>{showSuper('');updateSuperPage()})
bind('srClear',async()=>{set({upscaleSource:''});openSuper('');await flush()})
bind('upscale',()=>sendSuper(showing))
bind('srOriginal',()=>showSuper(srSource,srPlayer.currentTime,!srPlayer.paused))
bind('srResult',()=>showSuper(srOutput,srPlayer.currentTime,!srPlayer.paused))
bind('srImport',()=>$('#srFile').click())
bind('srBrowse',()=>$('#srFile').click())
$('#srFile').onchange=safe(e=>{const f=e.target.files[0];e.target.value='';return importSuper(f)})
$('#srSelect').onchange=safe(e=>sendSuper(e.target.value))
$('#srModel').onchange=safe(async e=>{
 set({upscaleModel:e.target.value})
 updateSuperPage()
 await flush()
})
function resultActions(e){
 const card=e.target.closest('[data-id]')
 const j=card&&historyJobs().find(j=>j.id===card.dataset.id)
 if(!j||j.status!=='done'||!resultType(j))return
 const file=resultFile(j),video=canUpscale(item(file))
 const projects=Object.entries(live.projects).filter(([k])=>k!=='general')
 const copy=live.pid==='general'&&projects.length
 if(!video&&!copy)return
 e.preventDefault()
 modal('作品操作','<div class="row"><span class="cut grow">'+esc(j.outputName||j.label||file)+'</span>'+
 (video?'<button id="sendSuper">'+icon('upscale')+'发送到超清</button>':'')+'</div>'+
 (copy?'<div class="row"><select id="copyTarget" class="grow" aria-label="项目"></select><button id="copyResult">加入项目</button></div>':''),true)
 if(video)bind('sendSuper',()=>{closeDlg();return sendSuper(file)})
 if(copy){
  opts('#copyTarget',projects,projects[0][0])
  bind('copyResult',async()=>{
   const btn=$('#copyResult');btn.disabled=true
   try{await act('copy-result',{target:$('#copyTarget').value,job:j.id});closeDlg();say(uiText('已复制到项目素材库'))}
   finally{btn.disabled=false}
  })
 }
}
reel.oncontextmenu=resultActions
bind('srStart',async()=>{
 if(srBusy||!srSource||srPage.hidden)return
 if(srValidate())return say(srValidate())
 const pid=srProject,source=srSource,signature=srSnapshot()
 srBusy=true;updateSuperPage()
 try{
  if(d.upscaleSource!==source)set({upscaleSource:source})
  await flush()
  if(srPage.hidden||pid!==live.pid||source!==srSource||d.upscaleSource!==source)return
  if(signature!==srSnapshot())return
  const req={pid,rev:live.project.rev,source}
  await api('/api/upscale-check',req)
  if(srPage.hidden||pid!==live.pid||source!==srSource||d.upscaleSource!==source)return
  if(signature!==srSnapshot())return
  await api('/api/upscale',req)
  openTab('queue');await sync(true)
 }finally{srBusy=false;updateSuperPage()}
})

async function submit(dry){
 if(isImagePage()){
  if(d.pro.tool!=='still'&&!$('#pictureCheckpoint').value)return say('请选择模型')
  if(imageMode()==='ref'&&!d.refs.some(r=>r.type==='image')&&!['refmod','modules','control','latentCanvas'].some(k=>d.pro[k]))return say(uiText('请先添加参考图'))
  if(imageMode()==='mask'&&(!$('#pictureCanvas').value||!$('#pictureMatte').value))return say('请选择原图和遮罩')
 }else if(window.segmentsUI?.active())return window.segmentsUI.submit(dry)
 for(const el of $$('label:not([hidden]) input[data-seconds]'))if(!el.checkValidity()){showInspector('genTab');el.reportValidity();return}
 if(!d.prompt.trim()&&!d.pro?.shots?.length&&!['relay','seed','refmod','quantize','request'].includes(d.pro?.tool))return $('#prompt').focus(),say('请输入提示词')
 if(d.mode==='ref'&&!d.refs.length&&!['still','image','ideogram','relay','seed','quantize','request'].includes(d.pro?.tool)&&!['refmod','modules','first','last','canvas','latentCanvas','control','shots'].some(k=>d.pro?.[k]))return say('请添加参考素材')
 if(!['quantize','request'].includes(d.pro?.tool)&&d.mode==='frames'&&!d.first&&!d.last)return say('请选择首帧或尾帧')
 if(!['quantize','request'].includes(d.pro?.tool)&&['dub','extend'].includes(d.mode)&&!d.source)return say('请选择源视频')
 $('#run').disabled=true
 try{
  await flush()
  if(!dry){
   const count=$('#batchCount')
   if(!count.value||!count.reportValidity())return count.focus()
   if(+count.value>1){
    const mode=seedMode()
    await studioAction('batch',{variants:batchVariants(+count.value,mode),seedStep:seedStep(mode)})
    openTab('queue');return
   }
  }
  const j=await api(dry?'/api/check':'/api/render',{pid:live.pid,rev:live.project.rev,seedStep:seedStep(seedMode())})
  if(dry){modal('命令预览','<pre>'+esc(j.cmd)+'</pre><button class="linebtn" id="copy">复制命令</button>');bind('copy',()=>navigator.clipboard.writeText(j.cmd));return}
  openTab('queue');await sync(true)
  const task=jobs.find(v=>v.id===j.id)
  if(task?.status==='error')showFailure(task)
  else if(task?.status!=='done'&&live.paused)say(uiText('队列已暂停'))
 }finally{$('#run').disabled=false}
}
bind('cmd',()=>submit(true));bind('run',()=>submit(false))
document.onkeydown=e=>{
 if(dlg.open||mediaViewer.open||$('#maskEditor').open||runShortcut(e))return
 if(e.key==='Escape'&&taskFocus&&!document.fullscreenElement)return $('#exitTask').click()
 if(e.key==='Escape'&&srPage.hidden&&window.segmentsUI?.previewing()&&!document.fullscreenElement)return window.segmentsUI.returnToClips()
 if(!srPage.hidden){
  if(e.key==='Escape'&&!document.fullscreenElement)leaveSuper()
  return
 }
 if(e.key==='Escape'&&body.classList.contains('expand')){expandPrompt(false);return}
 if(e.target.closest('input,textarea,select,button'))return
 if(e.key==='Escape'){expandPrompt(false);document.body.classList.remove('focus');$('#focus').classList.remove('on')}
}
window.onbeforeunload=e=>{if(writing||Object.keys(pending).length){e.preventDefault();e.returnValue=''}}
bind('latest',()=>{
 const evt=live.events[0]
 if(live.running)return openTab('queue')
 if(evt?.job&&newestResult.startsWith(evt.job+'.'))return viewMedia(newestResult)
 openTab('events')
})
for(const [close,open,hiddenClass] of [
 ['leftPanel','openLeftPanel','noLeft'],
 ['rightPanel','openRightPanel','noRight']
]){
 bind(close,()=>{
  body.classList.add(hiddenClass)
  $('#'+open).focus({preventScroll:true})
 })
 bind(open,()=>{
  body.classList.remove(hiddenClass,'focus')
  $('#focus').classList.remove('on')
  $('#'+close).focus({preventScroll:true})
 })
}
const resetQueuePanel=(()=>{
 const sidebar=$('#librarySidebar'),panel=$('.resultPanel'),grip=$('#queueGrip'),toggle=$('#queueToggle')
 let fraction=Number(localStorage.twHistoryShare)||.5
 let open=localStorage.twHistoryOpen!=='0'
 function bounds(){
  const height=sidebar.clientHeight-grip.offsetHeight
  return {height,min:Math.min(94,height/2),max:height-Math.min(154,height/2)}
 }
 function fit(){
  const {height,min,max}=bounds()
  if(height<=0)return
  const size=Math.max(min,Math.min(max,height*fraction))
  panel.style.flexBasis=open?size+'px':''
  grip.setAttribute('aria-valuemax',Math.round(max*100/height))
  grip.setAttribute('aria-valuenow',open?Math.round(size*100/height):0)
 }
 function show(expanded){
  open=expanded
  sidebar.classList.toggle('historyClosed',!open)
  $('#queueList').hidden=!open
  toggle.setAttribute('aria-expanded',String(open))
  toggle.title=uiText(open?'收起任务队列':'展开任务队列')
  localStorage.twHistoryOpen=open?'1':'0'
  fit()
 }
 function change(px){
  const {height,min,max}=bounds()
  if(height<=0)return
  if(px<min/2){if(open)show(false);return}
  fraction=Math.min(max,Math.max(min,px))/height
  if(open)fit();else show(true)
 }
 function save(){localStorage.twHistoryShare=String(fraction)}
 function reset(){fraction=.5;delete localStorage.twHistoryShare;show(true)}
 toggle.onclick=()=>show(!open)
 grip.ondblclick=reset
 grip.onpointerdown=e=>{
  if(e.button!==0||!e.isPrimary)return
  const start=panel.getBoundingClientRect().height
  e.preventDefault()
  grip.setPointerCapture(e.pointerId)
  grip.classList.add('dragging')
  grip.onpointermove=ev=>change(start+e.clientY-ev.clientY)
  grip.onlostpointercapture=()=>{
   grip.onpointermove=null
   grip.classList.remove('dragging')
   save()
  }
 }
 grip.onkeydown=e=>{
  if(!['ArrowUp','ArrowDown','Home','End','Enter'].includes(e.key))return
  e.preventDefault()
  if(e.key==='Enter')return show(!open)
  if(e.key==='Home')return show(false)
  if(e.key==='ArrowUp'&&!open)return show(true)
  const h=panel.offsetHeight
  if(e.key==='ArrowDown'&&h<=bounds().min)return show(false)
  change(e.key==='End'?bounds().max:h+(e.key==='ArrowUp'?24:-24))
  save()
 }
 show(open)
 new ResizeObserver(fit).observe(sidebar)
 return reset
})()
function sizing(){
 const b=document.body
 function reset(){resetQueuePanel();delete localStorage.twDockHeight;openTab(monitorPage()==='video'?'history':'queue');expandPrompt(false);b.classList.remove('noRight','noLeft','focus');$('#focus').classList.remove('on');for(const k of ['left','right','bottom']){b.style.removeProperty('--'+k);localStorage.removeItem('tw-'+k)}}
 function fit(){
  for(let k of ['left','right','bottom']){
   let val=Number(localStorage.getItem('tw-'+k))
   if(!val)continue
   let lo=k==='bottom'?162:k==='left'?217:274
   let hi=k==='bottom'?Math.max(180,innerHeight*.48):innerWidth*(k==='right'?.292:.265)
   b.style.setProperty('--'+k,Math.max(lo,Math.min(hi,val))+'px')
  }
 }
 for(let [k,s] of [['left','.bin'],['right','.inspector'],['bottom','.compose']]){
    const box=$(s),bar=document.createElement('div')
    bar.className='split '+k;bar.title='拖动调整大小，双击还原布局';box.appendChild(bar)
    bar.ondblclick=reset
    bar.onpointerdown=e=>{
      const start=k==='bottom'?box.offsetHeight:box.offsetWidth
      e.preventDefault();bar.setPointerCapture(e.pointerId)
      bar.onpointermove=x=>{localStorage.setItem('tw-'+k,start+(k==='bottom'?e.clientY-x.clientY:k==='left'?x.clientX-e.clientX:e.clientX-x.clientX));fit()}
      bar.onlostpointercapture=()=>bar.onpointermove=null
    }
 }
 window.addEventListener('resize',fit);fit();return reset
}
const resetLayout=sizing()
const pictureSizing=(()=>{
 const main=$('main')
 const controls=[
  ['imageWidth','--image-width',true],
  ['imageHeight','--image-height',false]
 ]
 const store=key=>'tw'+key
 function fit(){
  if(!document.body.classList.contains('imagePage')||!main.clientWidth)return
  const w=main.clientWidth,h=main.clientHeight
  function dimension(index,min,max,def){
   const [id,key]=controls[index],el=$('#'+id)
   const px=Math.round(Math.max(min,Math.min(max,Number(localStorage.getItem(store(key)))||def)))
   main.style.setProperty(key,px+'px')
   for(const [attr,value] of Object.entries({min,max,now:px}))el.setAttribute('aria-value'+attr,Math.round(value))
   return px
  }
  dimension(0,Math.min(320,w*.36),Math.max(w*.43,w-485),w*.45)
  dimension(1,Math.min(178,h*.43),Math.max(180,h-200),Math.max(216,h*.32))
 }
 for(const [id,key,horizontal] of controls){
  const el=$('#'+id)
  const current=()=>Number(el.getAttribute('aria-valuenow'))
  const sign=id==='imageHeight'?1:-1
  const save=px=>{localStorage.setItem(store(key),Math.max(1,px));fit()}
  el.title=uiText('拖动调整大小，双击还原布局')
  el.ondblclick=()=>{localStorage.removeItem(store(key));fit()}
  el.onkeydown=e=>{
   const keys=horizontal?['ArrowLeft','ArrowRight']:['ArrowUp','ArrowDown']
   if(e.key==='Home')el.ondblclick()
   else if(keys.includes(e.key))save(current()+sign*(keys[0]===e.key?-1:1)*(e.shiftKey?32:8))
   else return
   e.preventDefault();e.stopPropagation()
  }
  el.onpointerdown=e=>{
   if(e.button!==0)return
   e.preventDefault()
   const pos=ev=>horizontal?ev.clientX:ev.clientY,start=pos(e),base=current()
   el.setPointerCapture(e.pointerId)
   el.onpointermove=ev=>save(base+sign*(pos(ev)-start))
   el.onlostpointercapture=()=>el.onpointermove=null
  }
 }
 new ResizeObserver(fit).observe(main)
 return fit
})()
async function boot(){

 applySize()
 cfg=await api('/api/state')
 initSuperControls()
 $('#version').textContent=cfg.version.replace('sfumato tela','Tela')
 $('#device').textContent=cfg.gpu
 watch()
}
document.addEventListener('DOMContentLoaded',safe(boot),{once:true})

function timelineRate(value){
 const [n,d=1]=String(value??24).split('/').map(Number)
 return n/d||24
}
