// No code evaluation or arbitrary navigation. Commands operate on visible Workspace elements.
;(()=>{
 const tab=crypto.randomUUID(), refs=new WeakMap()
 let seq=0
 const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms))
 const visible=el=>el.getClientRects().length&&getComputedStyle(el).visibility!=='hidden'
 const controls='button,input,select,textarea,a,summary,[role],[tabindex],[contenteditable=true],video,audio,canvas,[draggable=true],[data-cut],.asset,.take,.split,.grip'
 const key=el=>{
  if(el.id)return '#'+CSS.escape(el.id)
  if(!refs.has(el))refs.set(el,'@'+ ++seq)
  return refs.get(el)
 }
 const name=el=>el.getAttribute('aria-label')||el.title||el.labels?.[0]?.innerText?.split('\n')[0]||el.placeholder||(el.tagName==='SELECT'?'':el.innerText)||''
 function find(selector,all=false){
  const els=selector.startsWith('@')?[...document.querySelectorAll('*')].filter(el=>refs.get(el)===selector):[...document.querySelectorAll(selector)]
  const available=els.filter(visible)
  if(all)return available
  if(available.length!==1)throw Error('Expected one visible target: '+selector+' ('+available.length+')')
  return available[0]
 }
 function describe(el,detail=false){
  const result={target:key(el),type:el.getAttribute('role')||el.type||el.localName,label:name(el).trim().slice(0,85)}
  if(el.disabled)result.disabled=true
  if(el.matches('input,textarea,select,output'))result.value=el.matches('[type=checkbox],[type=radio]')?el.checked:el.value.slice(0,detail?10000:80)
  if(el.matches('input[type=range],input[type=number]'))Object.assign(result,{min:el.min,max:el.max,step:el.step})
  if(el.matches('video,audio'))Object.assign(result,{time:el.currentTime,paused:el.paused,duration:el.duration,volume:el.volume,muted:el.muted})
  if(detail){
   if(el.options)result.options=[...el.options].map(o=>[o.value,o.text,o.disabled])
   const {x,y,width,height}=el.getBoundingClientRect()
   Object.assign(result,{x,y,width,height,text:el.innerText?.slice(0,3500),data:{...el.dataset},font:getComputedStyle(el).fontSize})
  }
  return result
 }
 function point(el,x=.5,y=.5){
  const r=el.getBoundingClientRect()
  return {clientX:r.x+x*r.width,clientY:r.y+y*r.height,bubbles:true,cancelable:true,view:window}
 }
 async function step(s){
  const op=s.op
  if(op==='wait')return wait(Math.max(0,Math.min(3000,s.ms||150)))
  if(op==='list'){
   const root=s.target?find(s.target):document.querySelector('dialog[open]')||document
   const rows=[...root.querySelectorAll(s.selector||controls)].filter(visible).map(el=>describe(el))
     .filter(v=>!s.search||(v.target+' '+v.label).toLowerCase().includes(s.search.toLowerCase()))
   return {count:rows.length,controls:rows.slice(s.offset||0,(s.offset||0)+Math.min(150,s.limit||35))}
  }
  const el=find(s.target||'body')
  if(op==='read')return describe(el,true)
  if(el.matches(':disabled'))throw Error('Disabled: '+s.target)
  if(el.closest('a[href]')&&!el.closest('a[download]'))throw Error('External navigation is unavailable')
  if(op==='click')el.click()
  else if(op==='focus')el.focus()
  else if(op==='blur')el.blur()
  else if(op==='set'){
   if(!el.matches('input:not([type=file]),select,textarea,[contenteditable=true]')||el.readOnly)throw Error('Not editable')
   el.focus()
   if(el.matches('[type=checkbox],[type=radio]')){
    if(el.checked!==Boolean(s.value))el.click()
   }else{
    if(el.isContentEditable)el.textContent=String(s.value)
    else el.value=String(s.value)
    if(el.matches('select')&&el.selectedIndex<0)throw Error('Unknown option')
    for(const event of ['input','change'])el.dispatchEvent(new Event(event,{bubbles:true}))
   }
   if(s.blur!==false)el.blur()
  }else if(op==='key'){
   el.focus()
   for(const type of ['keydown','keyup'])el.dispatchEvent(new KeyboardEvent(type,{key:s.key,code:s.code||s.key,ctrlKey:!!s.ctrl,altKey:!!s.alt,shiftKey:!!s.shift,bubbles:true,cancelable:true}))
  }else if(op==='scroll')el.scrollBy(s.dx||0,s.dy||0)
  else if(op==='wheel')el.dispatchEvent(new WheelEvent('wheel',{...point(el,s.x,s.y),deltaY:s.dy,deltaX:s.dx||0}))
  else if(['double','context','hover','point'].includes(op)){
   const evt={double:'dblclick',context:'contextmenu',hover:'mouseover',point:'click'}[op]
   el.dispatchEvent(new MouseEvent(evt,point(el,s.x,s.y)))
  }else if(op==='drop'){
   const dest=find(s.to),dataTransfer=new DataTransfer()
   for(const [target,t] of [[el,'dragstart'],[dest,'dragenter'],[dest,'dragover'],[dest,'drop'],[el,'dragend']])
    target.dispatchEvent(new DragEvent(t,{...point(target),dataTransfer}))
  }else if(op==='drag'){
   const start=point(el,s.x,s.y)
   // Synthetic pointers cannot claim native pointer capture.
   const saved=['setPointerCapture','hasPointerCapture','releasePointerCapture']
   const capture=el.closest('#sgRuler,#wipeArea,#stage')||el
   const old=saved.map(k=>Object.getOwnPropertyDescriptor(capture,k))
   try{
    for(const k of saved)capture[k]=()=>true
    for(const type of ['pointerdown','pointermove','pointerup','lostpointercapture']){
     const moved=type!=='pointerdown'
     const recipient=moved?capture:el
     recipient.dispatchEvent(new PointerEvent(type,{...start,clientX:start.clientX+(moved?s.dx||0:0),
      clientY:start.clientY+(moved?s.dy||0:0),pointerId:9876,pointerType:'mouse',buttons:type==='pointerup'?0:1,isPrimary:true}))
    }
   }finally{saved.forEach((k,i)=>{if(old[i])Object.defineProperty(capture,k,old[i]);else delete capture[k]})}
  }else if(op==='media'&&el.matches('video,audio')){
   for(const k of ['currentTime','volume','muted','playbackRate','loop'])if(k in s)el[k]=s[k]
   if(s.play===true)await el.play()
   if(s.play===false)el.pause()
  }else throw Error('Unknown operation: '+op)
  await wait(s.delay??100)
  return el.isConnected?describe(el):{target:s.target,closed:true}
 }
 async function poll(){
  const info={tab,visible:!document.hidden,focus:document.hasFocus()}
  try{
   if(!live)return
   const cmd=await api('/api/ui',{...info,op:'poll'})
   if(!cmd.id)return
   const result={tab,completed:0,values:[]}
   try{
    if(cmd.pid!==live.pid||cmd.rev!==live.project.rev||conflict)throw Error('Refresh the tab and reload status')
    for(const s of cmd.steps){
     if(live.pid!==cmd.pid)throw Error('Project changed')
     const v=await step(s)
     if(v!==undefined)result.values.push(v)
     result.completed++
    }
    if(Object.keys(pending).length)await flush()
   }catch(e){result.error=e.message}
   result.rev=live.project.rev
   await api('/api/ui',{...info,op:'ack',id:cmd.id,result})
  }catch{}
  finally{setTimeout(poll,document.hidden?1600:700)}
 }
 poll()
})()
