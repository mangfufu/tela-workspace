// Plain-text prompt editing, shared by the main composer and the active clip.
window.h3PromptUI=(()=>{
 const T=(zh,en)=>englishUI?en:zh
 const main=$('#prompt'),clip=$('#sgPrompt')
 const context=el=>el===clip?segmentsUI.promptContext():null
 const supported=()=>!isImagePage()&&['ref','text','frames'].includes(d.mode)&&!d.pro?.shots?.length&&!d.pro?.tool
 const local=T('H3 模板','H3 template'),ai=T('AI 优化','AI rewrite')
 const popup=document.createElement('div')
 popup.id='h3Picker';popup.hidden=true
 popup.setAttribute('data-raw','')
 document.body.append(popup)
 const bars=new Map(),undo=new WeakMap()
 let picker
 function close(){
  if(picker)picker.el.removeAttribute('aria-controls')
  picker=null;popup.hidden=true;popup.replaceChildren()
 }
 function replace(el,value,pos=value.length){
  el.value=value
  el.setSelectionRange(pos,pos)
  el.dispatchEvent(new Event('input',{bubbles:true}))
  el.focus()
  refresh()
 }
 function targetRefs(el){
  const c=context(el)
  if(!c)return d.mode==='ref'?d.refs:[]
  const refs=c.files.map(file=>d.refs.find(r=>r.file===file&&r.type==='image')||{file,type:'image'})
  if(c.video){
   const extra=d.refs.filter(r=>r.type!=='image')
   if(!extra.some(r=>r.file===c.video))extra.unshift({type:'video',file:c.video})
   refs.push(...extra)
  }
  return refs
 }
 function refKey(r){return [r.file,r.slotId||''].join('/')}
 function nameOf(a){return (a.name||a.file).replace(/\.[a-z0-9]{2,6}$/i,'').replace(/[「」\r\n]/g,' ').trim()||T('素材','Asset')}
 function roleOf(a){
  const bin=binFor(a)
  if(/角色|人物|character|actor/i.test(bin))return 'character'
  if(/场景|环境|scene|setting/i.test(bin))return 'scene'
  if(/道具|物品|prop|object/i.test(bin))return 'object'
  return 'visual'
 }
 function list(){
  const {el,query}=picker,active=targetRefs(el)
  const assets=active.map(r=>({a:item(r.file)||r,r}))
  const files=new Set(active.map(r=>r.file))
  for(const a of pool)if(!files.has(a.file)&&(!context(el)||a.type==='image'))assets.push({a})
  picker.results=assets.filter(({a})=>(nameOf(a)+' '+binFor(a)).toLowerCase().includes(query.toLowerCase()))
  picker.index=0
  const box=popup.querySelector('[role=listbox]')
  box.replaceChildren()
  let rendered=0
  function more(){
   for(const {a,r} of picker.results.slice(rendered,rendered+24)){
    const b=document.createElement('button')
    b.dataset.index=rendered++
    b.setAttribute('role','option')
    const bin=binFor(a),folder=bin.startsWith('/')?'':bin
    b.innerHTML=(a.type==='video'?icon('video'):thumb(a))+'<span class="cut">'+esc(nameOf(a))+'</span><small class="cut">'+esc(folder||uiText(kinds[a.type]))+'</small>'+(r?icon('check'):'')
    box.append(b)
   }
  }
  picker.more=more
  more()
  box.onscroll=()=>{if(picker&&box.scrollTop+box.clientHeight>=box.scrollHeight-50)more()}
  if(!rendered)box.textContent=T('没有匹配的素材','No matching assets')
  highlight()
 }
 function highlight(){
  const box=popup.querySelector('[role=listbox]')
  if(picker.index>=box.childElementCount)picker.more()
  for(const b of box.children)b.setAttribute('aria-selected',String(+b.dataset.index===picker.index))
  box.children[picker.index]?.scrollIntoView({block:'nearest'})
 }
 function select(index){
  if(!picker)return
  const {el,start,end,pid,value,results,row}=picker,chosen=results[index]
  if(!chosen)return
  const role=popup.querySelector('select').value
  close()
  if(pid!==live.pid||el.value!==value||el.disabled||row!==context(el)?.row)return
  insertAsset(el,chosen,start,end,role)
 }
 const mentionMatch=el=>el.value.slice(0,el.selectionStart).match(/(?:^|[^\w@])[@＠]([^@＠「」\s]*)$/u)
 function insertAsset(el,{a,r},start,end,role=''){
  const value=el.value
  const ref=r||{file:a.file,type:a.type}
  const c=context(el)
  const aliases={...d.pro.mentions}
  let name=Object.keys(aliases).find(k=>refKey(aliases[k])===refKey(ref))
  if(!name){
   const base=nameOf(a)
   name=base
   for(let n=2;Object.hasOwn(aliases,name);n++)name=base+' '+n
  }
  const binding={file:a.file,role:role||(Object.hasOwn(aliases,name)&&aliases[name].role)||roleOf(a)}
  if(ref.slotId)binding.slotId=ref.slotId
  Object.defineProperty(aliases,name,{value:binding,enumerable:true,configurable:true})
  const text=value.slice(0,start)+'@「'+name+'」'+value.slice(end)
  const patch={pro:{...d.pro,mentions:aliases}}
  if(c){
   if(!r&&!segmentsUI.addImage(a))return
   set(patch)
   replace(el,text,start+name.length+3)
  }else{
   if(d.mode==='text'){
    const old=(d.promptSlots??legacySlots.get(live.pid))?.['video:ref']?.prompt
    const clean=value.slice(0,start)+value.slice(end)
    if(old?.trim()&&old!==clean){
     replace(el,clean,start)
     say(T('全能参考已有草稿，请切换后添加素材','There is an existing reference draft. Switch to it to add assets.'))
     return
    }
    set({prompt:clean})
    patch.mode='ref'
    const negative=d.promptSlots?.['video:ref']?.negative
    if(negative)patch.pro.negative=negative
    else delete patch.pro.negative
   }
   patch.refs=d.refs.some(v=>refKey(v)===refKey(ref))?d.refs:[...d.refs,ref]
   patch.prompt=text
   set(patch,true)
   el.focus();el.setSelectionRange(start+name.length+3,start+name.length+3)
  }
 }
 function open(el,start,end,query,button=false){
  if(!supported()||el.disabled||(!context(el)&&d.mode==='frames'))return
  close()
  picker={el,start,end,query,pid:live.pid,row:context(el)?.row,value:el.value}
  popup.innerHTML='<div class="h3Search"><input aria-label="'+T('搜索素材','Find assets')+'" placeholder="'+T('搜索素材','Find assets')+'"><select aria-label="'+T('图片用途','Image role')+'">'+
    [['',T('自动','Auto')],['character',T('角色','Character')],['scene',T('场景','Scene')],['object',T('物品','Object')],['style',T('风格','Style')]].map(([key,text])=>'<option value="'+key+'">'+text+'</option>').join('')+'</select></div><div role="listbox"></div>'
  const search=popup.querySelector('input')
  search.value=query
  search.oninput=()=>{picker.query=search.value;list()}
  search.onkeydown=keys
  popup.hidden=false
  el.setAttribute('aria-controls',popup.id)
  const rect=el.getBoundingClientRect()
  popup.style.left=Math.max(6,Math.min(rect.left,innerWidth-popup.offsetWidth-6))+'px'
  popup.style.top=Math.max(6,Math.min(rect.bottom-4,innerHeight-popup.offsetHeight-8))+'px'
  if(rect.top>popup.offsetHeight+6)popup.style.top=(rect.top-popup.offsetHeight-3)+'px'
  list()
  if(button)search.focus()
 }
 function keys(e){
  if(!picker||e.isComposing||e.ctrlKey||e.metaKey||e.altKey)return
  if(!['ArrowDown','ArrowUp','Escape','Enter'].includes(e.key))return
  e.preventDefault();e.stopPropagation()
  if(e.key==='Escape'){const el=picker.el;close();el.focus();return}
  if(e.key==='Enter')return select(picker.index)
  picker.index=Math.max(0,Math.min(picker.results.length-1,picker.index+(e.key==='ArrowUp'?-1:1)))
  highlight()
 }
 popup.onclick=e=>{
  const b=e.target.closest('[data-index]')
  if(b)select(+b.dataset.index)
 }
 document.addEventListener('pointerdown',e=>{if(!popup.contains(e.target))close()},true)
 window.addEventListener('resize',close)
 function refresh(){
  for(const [el,bar] of bars){
   bar.hidden=!supported()
   const corner=el.parentElement.querySelector('[data-mention]')
   corner.hidden=bar.hidden||el===main&&d.mode==='frames'
   corner.disabled=el.disabled
   const previous=undo.get(context(el)?.row||el)
   bar.querySelector('[data-revert]').hidden=!previous||previous.pid!==live?.pid||previous.result!==el.value
   for(const b of bar.children)b.disabled=el.disabled
  }
  if(picker&&(picker.el.value!==picker.value||picker.pid!==live.pid||picker.row!==context(picker.el)?.row))close()
 }
 function timeline(c){
  if(c)return {kind:'clip',fps:c.fps,frames:c.row.end-c.row.at,min:5,write:c.resize}
  const long=!!d.pro.longFrames
  return {kind:long?'window':'video',fps:h3Fps,frames:Number(d.pro.longFrames||d.frames),
   min:long||d.mode==='frames'?5:2,
   write:n=>set(long?{pro:{...d.pro,longFrames:String(n)}}:{frames:n},true)}
 }
 function setup(el,parent){
  const bar=document.createElement('span')
  bar.className='h3Tools';bar.hidden=true;bar.setAttribute('data-raw','')
  bar.innerHTML='<button data-template>'+local+'</button><button data-revert hidden>'+T('撤销','Undo')+'</button>'
  parent.insertBefore(bar,parent.querySelector('.fill'))
  bars.set(el,bar)
  const wrap=document.createElement('div'),corner=document.createElement('button')
  wrap.className='h3Input'
  corner.dataset.mention='';corner.hidden=true;corner.textContent='@'
  corner.setAttribute('aria-label',T('引用素材','Mention asset'))
  el.before(wrap);wrap.append(el,corner)
  corner.onclick=()=>{
   const m=mentionMatch(el)
   open(el,el.selectionStart-(m?m[1].length+1:0),el.selectionEnd,m?.[1]||'',true)
  }
  bar.querySelector('[data-template]').onclick=()=>edit(el)
  bar.querySelector('[data-revert]').onclick=()=>{
   const key=context(el)?.row||el,previous=undo.get(key)
   if(previous?.pid===live.pid&&previous.result===el.value){
    const t=timeline(context(el))
    undo.delete(key);replace(el,previous.text)
    if(t.kind===previous.kind&&t.fps===previous.fps&&t.frames===previous.applied&&t.frames!==previous.frames)t.write?.(previous.frames)
   }
  }
  function detect(){
   refresh()
   const end=el.selectionStart
   const match=mentionMatch(el)
   if(match)open(el,end-match[1].length-1,end,match[1])
   else close()
  }
  el.addEventListener('input',e=>{if(!e.isComposing)detect()})
  el.addEventListener('compositionend',detect)
  el.addEventListener('keydown',keys)
 }
 function refMention(index,segment=false){
  const el=segment?clip:main
  if(!supported()||!el||el.disabled)return
  const r=targetRefs(el)[index]
  if(!r)return
  const m=mentionMatch(el)
  close()
  insertAsset(el,{a:item(r.file)||r,r},el.selectionStart-(m?m[1].length+1:0),el.selectionEnd)
 }
 function refCorner(index){
  return supported()?'<button class="h3At" aria-label="'+T('引用素材 ','Mention asset ')+(index+1)+'">@</button>':''
 }
 // Split only known H3 fields. Unrecognized content remains editable as text.
 function unpack(source){
  const matches=[...source.matchAll(/^(integrated_multimodal_description|subject_definitions|summary|retention_analysis|detailed_description|overall_soundscape|non_diegetic_music):[ \t]*/gm)]
  const data={}
  for(const [i,m] of matches.entries())data[m[1]]=source.slice(m.index+m[0].length,matches[i+1]?.index).trim()
  const full=data.subject_definitions!==undefined&&data.detailed_description!==undefined
  const base=data.integrated_multimodal_description!==undefined
  const text=full?data.detailed_description:base?data.integrated_multimodal_description:source
  const list=[...text.matchAll(/^\[Shot (\d+)\]\s*(?:At (\d+):(\d{2})\.(\d{3}),\s*)?/gm)]
  const shots=[]
  if(list.length&&list.every((x,i)=>+x[1]===i+1&&(!i||x[2]))){
   for(const [i,m] of list.entries()){
    const start=i?+m[2]*60+(+m[3])+(+m[4])/1000:null
    shots.push([start,text.slice(m.index+m[0].length,list[i+1]?.index).trim()])
   }
   data.style=text.slice(0,list[0].index).trim()
  }else{
   const parts=text.split(/^\s*\[(\d+(?:\.\d{1,3})?)s\]\s*/m)
   shots.push([null,parts[0].trim()])
   for(let i=1;i<parts.length;i+=2)shots.push([+parts[i],parts[i+1].trim()])
  }
  return {data,shots,full,base}
 }
 const picturePresets=[
  [T('人物设定','Character sheet'),T('同一人物的面部特写、正面全身和背面全身。三个视图展示同一套造型，成片中只出现一个人。','Face close-up, full front and full back views of the same person in one outfit. Show a single person in the shot.')],
  [T('面部特写','Portrait'),T('以图中人物的脸型、五官比例、发际线和肤色为准。表情随动作自然变化。','Match the face shape, facial proportions, hairline and skin tone. Let the expression change naturally with the action.')],
  [T('服装','Outfit'),T('参考服装的剪裁、面料、配色和配饰。衣料随身体动作自然起伏。','Match the cut, fabric, colors and accessories. Let the fabric move naturally with the body.')],
  [T('场景','Setting'),T('以图中空间布局为准，保持前景、背景和主要物体的相对位置，运镜时透视自然变化。','Keep the spatial layout and relative positions of foreground, background and key objects. Perspective changes naturally as the camera moves.')],
  [T('道具','Prop'),T('保持物体的轮廓、材质、颜色和细节，拿取时大小比例不变。','Keep the object’s silhouette, materials, colors and details consistent, including its scale when handled.')],
  [T('构图','Framing'),T('参考画面景别、机位高度、主体位置和四周留白。','Match the shot size, camera height, subject placement and negative space.')],
  [T('光影','Lighting'),T('参考主光方向、阴影软硬、明暗反差和色温。','Match the key light direction, shadow softness, contrast and color temperature.')],
  [T('画风','Style'),T('只参考画面的色彩、线条和表面质感，人物和场景按分镜描述。','Use the palette, linework and surface textures. Follow the shot descriptions for characters and setting.')]
 ]
 // Chinese text stays editable. Only untouched preset phrases use their H3 English wording in preview.
 const shotEnglish=new Map(),shotChoices=new WeakMap()
 function shotValue(field){
  const choice=shotChoices.get(field)
  return choice?.result===field.value?choice.prompt:field.value.trim()
 }
 function phrase(zh,en){
  const text=T(zh,en)
  shotEnglish.set(text,en)
  return text
 }
 const shotPresets=[
  [T('构图','Composition'),[
   [T('居中','Centered'),phrase('主体位于画面中心，两侧留白均衡。','Center the subject with balanced negative space on both sides.')],
   [T('左三分','Left third'),phrase('主体落在左侧三分线上，右侧留白。','Frame the subject on the left third with open space on the right.')],
   [T('右三分','Right third'),phrase('主体落在右侧三分线上，左侧留白。','Frame the subject on the right third with open space on the left.')],
   [T('对称','Symmetry'),phrase('中轴对称构图，消失点位于画面正中。','Compose symmetrically around a central vanishing point.')],
   [T('框中框','Frame within frame'),phrase('透过前景的自然边框取景，主体位于内框之中。','Frame the subject through a natural opening in the foreground.')],
   [T('对角线','Diagonal'),phrase('沿画面对角线安排主体与视觉重心。','Arrange the subject and visual weight along a diagonal across the frame.')]]],
  [T('景别','Framing'),[
   [T('远景','Wide'),phrase('远景，环境占据画面主体，主体轮廓清晰。','Use a wide shot dominated by the surroundings, with a distinct subject silhouette.')],
   [T('全景','Full'),phrase('全景，主体完整入画，上下留少量空间。','Frame the entire subject in a full shot with slight space above and below.')],
   [T('中景','Medium'),phrase('中景，主体上半部分入画，保留两侧空间。','Frame the upper half of the subject in a medium shot with room on both sides.')],
   [T('近景','Medium close-up'),phrase('近景，主体占据画面大部，仅保留少量背景。','Frame a medium close-up with the subject filling most of the frame and little background visible.')],
   [T('特写','Close-up'),phrase('特写，紧贴主体轮廓取景，突出局部细节。','Frame a tight close-up along the subject’s contours to emphasize fine details.')],
   [T('大特写','Extreme close-up'),phrase('大特写，单一局部细节充满画面。','Isolate a single detail in a frame-filling extreme close-up.')]]],
  [T('机位','Angle'),[
   [T('平视','Eye level'),phrase('机位与主体等高，镜头水平。','Position the camera level with the subject and keep the lens horizontal.')],
   [T('仰拍','Low'),phrase('低机位斜向上拍摄，地平线压低。','Shoot upward from a low angle with the horizon low in frame.')],
   [T('俯拍','High'),phrase('高机位斜向下拍摄，突出纵深。','Angle the camera downward from above to emphasize depth.')],
   [T('顶拍','Overhead'),phrase('机位在主体正上方，镜头垂直向下。','Shoot straight down from directly above the subject.')],
   [T('侧面','Profile'),phrase('正侧面取景，镜头与主体朝向垂直。','Shoot in profile with the lens perpendicular to the subject’s orientation.')],
   [T('第一人称','POV'),phrase('第一人称视角，镜头沿视线方向取景。','Frame the scene from a first-person point of view along the line of sight.')]]],
  [T('运镜','Camera'),[
   [T('固定','Locked off'),phrase('固定机位，焦距和取景范围保持不变。','The camera holds a static shot with a constant focal length and framing.')],
   [T('缓慢推进','Push in'),phrase('镜头沿光轴小幅缓慢推进，逐渐收紧取景。','The camera pushes in slowly over a short distance, gradually tightening the frame.')],
   [T('拉远','Pull back'),phrase('镜头平稳后撤，逐渐扩大取景范围。','The camera pulls back smoothly to widen the field of view.')],
   [T('跟拍','Tracking'),phrase('镜头与主体同速跟移，保持拍摄距离。','The camera tracks at the subject’s pace, maintaining a constant distance.')],
   [T('环绕','Orbit'),phrase('镜头以主体为中心匀速环绕四分之一圈。','The camera arcs a quarter turn around the subject at a steady speed.')],
   [T('左移','Truck left'),phrase('镜头水平向左平移，镜头朝向不变。','The camera trucks left without panning.')],
   [T('右移','Truck right'),phrase('镜头水平向右平移，镜头朝向不变。','The camera trucks right without panning.')],
   [T('手持','Handheld'),phrase('手持拍摄，画面保留小幅自然晃动。','Use a handheld camera with a slight natural sway.')]]],
  [T('焦点','Focus'),[
   [T('主体锁焦','Subject lock'),phrase('焦点持续锁定主体，背景柔和虚化。','Keep the subject in sharp focus against a softly blurred background.')],
   [T('由近及远','Near to far'),phrase('焦点从前景平滑移向远景，前景逐渐虚化。','Rack focus smoothly from the foreground to the distance, letting the foreground soften.')],
   [T('由远及近','Far to near'),phrase('焦点从远景平滑移向前景，背景逐渐虚化。','Rack focus smoothly from the distance to the foreground, letting the background soften.')],
   [T('深景深','Deep focus'),phrase('深景深，前景至远景均清晰可见。','Use deep focus to keep foreground and background sharp.')]]],
  [T('切镜','Cut'),[
   [T('硬切','Hard cut'),phrase('直接切入当前镜头，无过渡效果。','The shot cuts directly to the new angle without a transition effect.')],
   [T('动作衔接','Match action'),phrase('在动作中途切换机位，延续上一镜的运动方向和速度。','The camera cuts mid-action to a new angle, matching the direction and speed of the preceding movement.')],
   [T('反打','Reverse'),phrase('切至反向机位，保持视线匹配和轴线方向。','The camera cuts to the reverse angle, matching eyelines and respecting the axis of action.')],
   [T('遮挡转场','Wipe'),phrase('在前景完全遮挡镜头时切入，延续原遮挡方向。','Cut under full foreground occlusion and continue the wipe in the same direction.')]]]
 ]
 function presetPanel(field,shot=false){
  const storageKey=shot?'twH3ShotPresets':'twH3PicturePresets',panel=document.createElement('div')
  const details=document.createElement('details')
  details.className='h3PresetFold'
  details.setAttribute('name',storageKey)
  details.innerHTML='<summary class="h3PresetToggle">'+T('预设','Presets')+icon('down')+'</summary>'
  field.after(details)
  details.append(panel)
  panel.className='h3Presets'
  // Editing a saved preset does not change the prompt until the preset is used.
  panel.oninput=e=>e.stopPropagation()
  let previous,refreshChoices
  function selections(){
   return previous?.result===field.value?previous:{base:field.value.trim(),parts:new Map()}
  }
  function use(text,group){
   const state=selections()
   if(shot&&state.parts.get(group)===text)state.parts.delete(group)
   else state.parts.set(group,text)
   const parts=[state.base,state.parts.get(undefined),...shotPresets.map(([key])=>state.parts.get(key))]
   const content=[...new Set(parts.filter(Boolean))]
   state.result=content.join(' ')
   if(shot){
    state.prompt=content.map(v=>v===state.base||v===state.parts.get(undefined)?v:shotEnglish.get(v)||v).join(' ')
    shotChoices.set(field,state)
   }
   previous=state
   if(field.value!==state.result){
    field.value=state.result
    field.dispatchEvent(new Event('input',{bubbles:true}))
   }
   if(shot&&group!==undefined)return
   details.open=false;field.focus();field.setSelectionRange(field.value.length,field.value.length)
  }
  function load(){
   const items=JSON.parse(localStorage.getItem(storageKey)||'[]')
   if(!Array.isArray(items)||!items.every(p=>typeof p?.name==='string'&&typeof p.text==='string'))throw Error()
   return items
  }
  function update(old,next){
   try{
    const items=load(),i=old?items.findIndex(p=>p.name===old.name&&p.text===old.text):items.length
    if(i<0)return warn(T('预设已变更，请重新打开','Presets changed. Reopen the list.'))
    if(next&&items.some((p,j)=>j!==i&&p.name===next.name))return warn(T('预设名称已存在','This name is already in use'))
    if(next)items[i]=next
    else items.splice(i,1)
    localStorage.setItem(storageKey,JSON.stringify(items))
   }catch{return warn(T('无法保存到当前浏览器','Could not save in this browser'))}
   list()
  }
  function warn(message){panel.querySelector('[role=status]').textContent=message}
  function edit(old){
   panel.innerHTML='<input aria-label="'+T('预设名称','Preset name')+'" placeholder="'+T('预设名称','Preset name')+'">'+
    '<textarea rows="3" aria-label="'+T('预设内容','Preset text')+'" placeholder="'+(shot?T('镜头内容','Shot description'):T('图片描述','Image description'))+'"></textarea>'+
    '<div class="h3Line"><span class="fill" role="status"></span><button>'+T('取消','Cancel')+'</button><button>'+T('保存','Save')+'</button></div>'
   const name=panel.querySelector('input'),body=panel.querySelector('textarea'),[cancel,save]=panel.querySelectorAll('button')
   name.value=old?.name||'';body.value=old?.text??field.value.trim()
   cancel.onclick=list
   save.onclick=()=>{
    if(!name.value.trim())return name.focus()
    if(!body.value.trim())return body.focus()
    update(old,{name:name.value.trim(),text:body.value.trim()})
   }
   name.focus()
  }
  function list(){
   panel.innerHTML='<div class="h3Defaults"></div><div class="h3Line"><b>'+T('我的预设','My presets')+'</b><span class="fill"></span><button></button></div><div role="status"></div>'
   const saveButton=panel.querySelector('button'),buttons=[]
   saveButton.onclick=()=>edit()
   refreshChoices=()=>{
    const selected=selections().parts
    for(const [button,group,text] of buttons)button.setAttribute('aria-pressed',String(selected.get(group)===text))
    saveButton.innerHTML=icon('plus')+(field.value.trim()?T('保存为预设','Save as preset'):T('新建预设','New preset'))
   }
   function choice(parent,name,text,group){
    const btn=document.createElement('button')
    btn.textContent=name;btn.onclick=()=>use(text,group)
    if(group!==undefined)buttons.push([btn,group,text])
    parent.append(btn)
   }
   if(shot){
    for(const [group,items] of shotPresets){
     const line=document.createElement('div')
     line.className='h3Choices'
     const label=document.createElement('span');label.textContent=group;line.append(label)
     for(const [name,text] of items)choice(line,name,text,group)
     panel.firstElementChild.append(line)
    }
   }else for(const [name,text] of picturePresets)choice(panel.firstElementChild,name,text)
   refreshChoices()
   let items
   try{items=load()}catch{return warn(T('无法读取本地预设','Could not read local presets'))}
   for(const p of items){
    const line=document.createElement('div')
    line.className='h3Custom'
    choice(line,p.name,p.text)
    for(const [id,label,fn] of [['pencil',T('编辑','Edit'),()=>edit(p)],['trash',T('删除','Delete'),()=>{
     if(askUI(T('删除预设「'+p.name+'」？','Delete preset “'+p.name+'”?')))update(p,null)
    }]]){
     const btn=document.createElement('button')
     btn.innerHTML=icon(id);btn.setAttribute('aria-label',label+' '+p.name);btn.onclick=fn;line.append(btn)
    }
    panel.append(line)
   }
  }
  details.ontoggle=()=>{
   if(details.open)list()
   else {panel.replaceChildren();refreshChoices=null}
  }
  field.addEventListener('input',()=>refreshChoices?.())
 }
 function referenceEditor(pane,refs,parsed,reset,overrides){
  const pics=refs.filter(r=>r.type==='image'),left=pane.querySelector('#h3Sources'),middle=pane.querySelector('#h3People')
  const videos=refs.filter(r=>r.type==='video'),audio=refs.filter(r=>r.type==='audio')
  let audioOffset=videos.length&&audio.length?null:0
  const labels=pics.map((r,i)=>'<Picture '+(i+1)+'>')
  const roleNames={character:T('人物','Person'),scene:T('场景','Scene'),object:T('物品','Object'),outfit:T('服装','Outfit'),style:T('风格','Style'),visual:T('其他','Other')}
  const keepNames={fully_preserved:T('完整保留','Keep all'),partially_preserved:T('部分保留','Keep part'),attribute_transfer:T('特征迁移','Transfer attributes'),weak_reference:T('只作参考','Loose reference')}
  const aliases=pics.map(r=>Object.entries(d.pro.mentions||{}).find(([,a])=>refKey(a)===refKey(r)))
  const picLabel=i=>T('图 ','Image ')+(i+1)
  const fields=parsed.data
  const normalize=text=>text.replace(/@「([^「」\n]+)」/g,(token,name)=>{
   const a=d.pro.mentions?.[name]
   if(!a)return token
   const index=list=>list.findIndex(r=>refKey(r)===refKey(a))
   if(index(videos)>=0)return '<Video '+(index(videos)+1)+'>'
   if(index(audio)>=0&&audioOffset!==null)return '<Audio '+(index(audio)+audioOffset+1)+'>'
   return labels[index(pics)]||token
  })
  const existing=normalize(fields.subject_definitions||'')
  const retained=normalize(fields.retention_analysis||'')
  const definitions=[],preserved=[],known=new Map(),descriptions=[]
  for(const line of existing.split('\n')){
   const own=line.match(/^<Subject (\d+)> is the (character|setting|object|outfit|visual style|visual subject) in ((?:<Picture \d+>)(?:, <Picture \d+>)*)(?: called “(.*?)”)?\.(?: Features: (.*?))?(?: Source details: (.*))?$/)
   const anchor=line.match(/^<Picture (\d+)> is a composition reference\.(?: (.*))?$/)
   if(anchor&&pics[anchor[1]-1]){descriptions[anchor[1]-1]=anchor[2]||'';continue}
   if(own&&[...own[3].matchAll(/\d+/g)].every(n=>pics[+n[0]-1])){
    const sources=[...own[3].matchAll(/\d+/g)].map(n=>+n[0])
    const role=({setting:'scene','visual style':'style','visual subject':'visual'})[own[2]]||own[2]
    known.set(+own[1],{sources,role,name:own[4],description:own[5]})
    for(const m of (own[6]||'').matchAll(/<Picture (\d+)> (.*?)(?= \| <Picture \d+> |$)/g))descriptions[m[1]-1]=m[2]
   }else if(line.trim())definitions.push(line)
  }
  for(const line of retained.split('\n')){
   const m=line.match(/^<Subject (\d+)>.*?: (fully_preserved|partially_preserved|attribute_transfer|weak_reference) - (.*)$/)
   if(m&&known.has(+m[1]))Object.assign(known.get(+m[1]),{keep:m[2],detail:/^Follow the (?:appearance and clothing|layout and lighting|cut, fabric and colors|shape and materials|palette and texture|visible features) from <Picture \d+>(, <Picture \d+>)*\.$/.test(m[3])?'':m[3]})
   else if(line.trim()&&!/^<Picture \d+> \(composition\): weak_reference - Follow the composition\.$/.test(line))preserved.push(line)
  }
  // Rebuild default media clauses with the current references, but keep imported prose.
  const generatedMedia=definitions.every(line=>/^(?:<Video \d+> provides the motion and camera reference|<Audio \d+> is the (?:soundtrack of <Video \d+>|audio reference))\.$/.test(line))&&
   preserved.every(line=>/^(?:<Video \d+>: weak_reference - Follow its motion and timing|<Audio \d+>: (?:fully_copy - Keep the original audio track|reference - Follow its rhythm and sound))\.$/.test(line))
  const summary=normalize(fields.summary||'')
  const generated=generatedMedia&&/^\[reference generation(?: \+ audio (?:reuse|reference))?\](?: (?:Use <Subject \d+> as the (?:character|setting|object|outfit|visual style|visual subject)|Follow the composition of <Picture \d+>|Follow the movement in <Video \d+>|Reuse <Audio \d+> unchanged|Use <Audio \d+> as an audio reference)\.)+$/.test(summary)
  const rebuildMedia=generated&&(videos.length>0||audio.length>0)
  if(rebuildMedia){definitions.length=0;preserved.length=0}
  // Free-form retention replaces the entire block, including any omitted subject defaults.
  if(!generatedMedia&&preserved.length)overrides.retention_analysis=retained
  const numbers=[...existing.matchAll(/<Subject (\d+)>/g)].map(m=>+m[1])
  let next=Math.max(0,...numbers)+1
  const options=obj=>Object.entries(obj).map(([k,v])=>'<option value="'+k+'">'+v+'</option>').join('')
  const subjects=[],board=pane.querySelector('#h3Insert')
  let focused
  const rows=pane.querySelector('#h3Rows')
  rows.addEventListener('focusin',e=>{if(e.target.matches('.h3Shot>textarea'))focused=e.target})
  const menu=document.createElement('div')
  menu.className='h3Mentions';menu.setAttribute('role','listbox')
  let active=0
  function insertTag(tag){
   const field=focused?.isConnected?focused:rows.querySelector('textarea')
   const match=mentionMatch(field)
   field.setRangeText(tag,field.selectionStart-(match?match[1].length+1:0),field.selectionEnd,'end')
   menu.remove();field.focus();field.dispatchEvent(new Event('input',{bubbles:true}))
  }
  function highlightTag(){
   for(const [i,b] of [...menu.children].entries())b.setAttribute('aria-selected',String(i===active))
  }
  function showTags(e){
   if(e.isComposing||!e.target.matches('.h3Shot>textarea'))return
   menu.remove()
   const match=mentionMatch(e.target)
   if(!match)return
   focused=e.target
   menu.replaceChildren();active=0
   const query=match[1].toLowerCase()
   for(const chip of board.children){
    if(!(chip.textContent+' '+chip.dataset.tag+' '+chip.dataset.name).toLowerCase().includes(query))continue
    const b=document.createElement('button')
    b.textContent=chip.textContent;b.setAttribute('role','option')
    b.onclick=()=>insertTag(chip.dataset.tag)
    menu.append(b)
   }
   if(menu.childElementCount){focused.after(menu);highlightTag()}
  }
  rows.addEventListener('input',showTags)
  rows.addEventListener('compositionend',showTags)
  rows.addEventListener('keydown',e=>{
   if(!menu.isConnected||e.target!==focused||e.isComposing||!['Enter','Escape','ArrowDown','ArrowUp'].includes(e.key))return
   e.preventDefault();e.stopPropagation()
   if(e.key==='Escape')return menu.remove()
   if(e.key==='Enter')return menu.children[active].click()
   active=(active+(e.key==='ArrowDown'?1:-1)+menu.childElementCount)%menu.childElementCount
   highlightTag()
  })
  pane.addEventListener('pointerdown',e=>{if(!menu.contains(e.target))menu.remove()})
  function refresh(){
   board.replaceChildren()
   function chip(tag,title,ref){
    const b=document.createElement('button')
    b.textContent=title
    b.dataset.tag=tag;b.dataset.name=ref?nameOf(item(ref.file)||ref):''
    b.onclick=()=>insertTag(tag)
    board.append(b)
   }
   for(const sub of subjects)chip('<Subject '+sub.n+'>',sub.name.value.trim()||T('主体 ','Subject ')+sub.n)
   for(const n of new Set(definitions.join('\n').match(/<Subject \d+>/g)))chip(n,n.slice(1,-1))
   labels.forEach((label,i)=>chip(label,picLabel(i),pics[i]))
   videos.forEach((r,i)=>chip('<Video '+(i+1)+'>',T('视频 ','Video ')+(i+1),r))
   if(audioOffset!==null)audio.forEach((r,i)=>chip('<Audio '+(i+1+audioOffset)+'>',T('音频 ','Audio ')+(i+1+audioOffset),r))
   board.hidden=!board.childElementCount
  }
  function addSubject(i,preset={},n=next++){
   const card=document.createElement('section')
   card.className='h3Subject'
   card.innerHTML='<div class="h3Line"><b>Subject '+n+'</b><input class="h3Name" aria-label="'+T('主体名称','Subject name')+'" placeholder="'+T('主体名称','Subject name')+'"><button aria-label="'+T('移除主体','Remove subject')+'">'+icon('x')+'</button></div>'+
    '<div class="h3Line h3From">'+T('来源','From')+pics.map((p,j)=>'<label><input type="checkbox" value="'+(j+1)+'">'+picLabel(j)+'</label>').join('')+'</div>'+
    '<div class="h3Line"><select aria-label="'+T('主体类型','Subject type')+'">'+options(roleNames)+'</select><select aria-label="'+T('保留方式','Retention')+'">'+options(keepNames)+'</select></div>'+
    '<label>'+T('主体描述','Subject description')+'<textarea rows="2" placeholder="'+T('外观特征、位置和状态','Appearance, position and state')+'"></textarea></label>'+
    '<input class="h3Detail" aria-label="'+T('细节要求','Detail preferences')+'" placeholder="'+T('需保留或调整的细节（可选）','Details to keep or adjust (optional)')+'">'
   const [role,keep]=card.querySelectorAll('select'),name=card.querySelector('.h3Name'),description=card.querySelector('textarea'),detail=card.querySelector('.h3Detail')
   for(const box of card.querySelectorAll('[type=checkbox]'))box.checked=(preset.sources||[i+1]).includes(+box.value)
   const asset=item(pics[i].file)||pics[i]
   role.value=preset.role||aliases[i]?.[1].role||roleOf(asset)
   keep.value=preset.keep||(role.value==='style'?'weak_reference':'fully_preserved')
   name.value=preset.name||'';description.value=preset.description||'';detail.value=preset.detail||''
   const subject={n,card,name,description,role,keep,detail}
   subjects.push(subject)
   name.oninput=refresh
   card.querySelector('button').onclick=()=>{
    const tag='<Subject '+n+'>'
    if([...rows.querySelectorAll('.h3Shot>textarea')].some(t=>t.value.includes(tag))){
     $('#h3Alert').textContent=T('请先移除镜头中的','Remove the shot reference to ')+tag;return
    }
    subjects.splice(subjects.indexOf(subject),1);card.remove();refresh();reset()
   }
   middle.querySelector('.h3Subjects').append(card)
   refresh()
   if(!preset.sources){reset();name.focus();card.scrollIntoView({block:'nearest'})}
  }
  left.innerHTML='<b>'+T('参考素材','References')+'</b><div class="h3Pics"></div>'
  middle.innerHTML='<b>'+T('主体','Subjects')+'</b><div class="h3Subjects"></div>'
  if(!definitions.some(line=>/^<Subject /.test(line)))middle.insertAdjacentHTML('beforeend','<div class="h3Empty">'+T('暂无主体','No subjects')+'</div>')
  function referenceThumb(r,tag){
   const slot=document.createElement('div')
   slot.className='h3Thumb'
   const label=tag.slice(1,-1)
   slot.innerHTML='<button class="h3Zoom" aria-label="'+T('放大预览 ','Enlarge ')+label+'">'+thumb(r)+'</button>'+
    '<button class="h3At" aria-label="'+T('引用 ','Mention ')+label+'">@</button>'
   const player=slot.querySelector('video')
   if(player){
    player.playsInline=true
    applyPlayback(player);player.loop=false
   }
   slot.querySelector('.h3Zoom').onclick=()=>{
    if(player)for(const audio of left.querySelectorAll('audio'))audio.pause()
    openMediaViewer(r.file,player)
   }
   slot.querySelector('.h3At').onclick=()=>insertTag(tag)
   return slot
  }
  const picInputs=pics.map((r,i)=>{
   const block=document.createElement('section')
   block.className='h3Ref h3Picture'
   block.innerHTML='<div><div class="h3Line"><b>Picture '+(i+1)+'</b><span class="fill"></span>'+
    '<button class="h3CreateSubject">'+icon('plus')+T('创建主体','Create subject')+'</button></div>'+
    '<textarea rows="2" aria-label="'+T('图片描述','Image description')+'" placeholder="'+T('图片内容、构图和光线','Image content, composition and lighting')+'"></textarea></div>'
   block.querySelector('.h3CreateSubject').onclick=()=>addSubject(i)
   block.prepend(referenceThumb(r,labels[i]))
   left.querySelector('.h3Pics').append(block)
   const field=block.querySelector('textarea')
   presetPanel(field)
   field.value=descriptions[i]||''
   return field
  })
  videos.forEach((r,i)=>{
   const card=document.createElement('section')
   card.className='h3Ref h3Video'
   card.innerHTML='<div><div class="h3Line"><b>Video '+(i+1)+'</b></div><div class="cut"></div></div>'
   card.querySelector('.cut').textContent=item(r.file)?.name||r.file
   card.prepend(referenceThumb(r,'<Video '+(i+1)+'>'))
   left.querySelector('.h3Pics').append(card)
  })
  const audioTitles=audio.map((r,i)=>{
   const card=document.createElement('section')
   card.className='h3Media'
   card.innerHTML='<div class="h3Line"><b></b><span class="cut"></span></div>'
   const title=card.querySelector('b')
   title.textContent=audioOffset===null?'Audio':'Audio '+(i+1+audioOffset)
   card.querySelector('span').textContent=item(r.file)?.name||r.file
   const player=document.createElement('audio')
   player.controls=true;player.preload='metadata';player.src=url(r)
   card.append(player);left.append(card)
   return title
  })
  if(videos.length||audio.length)dlg.addEventListener('close',()=>{
   for(const player of left.querySelectorAll('audio,video'))player.pause()
  },{once:true})
  // Tela numbers the soundtracks of video references before standalone audio.
  if(audioOffset===null){
   Promise.all(videos.map(r=>api('/api/segments',{act:'probe',source:r.file,pid:live.pid,rev:live.project.rev}))).then(info=>{
    if(!pane.isConnected||!dlg.open)return
    audioOffset=info.filter(v=>v.audio).length
    audioTitles.forEach((title,i)=>title.textContent='Audio '+(i+1+audioOffset))
    refresh()
   }).catch(()=>{if(pane.isConnected)$('#h3Alert').textContent=T('无法确认音频编号','Audio numbering unavailable')})
  }
  for(const [n,preset] of known)addSubject(preset.sources[0]-1,preset,n)
  function extra(label,value,parent=middle){
   const block=document.createElement('label')
   block.textContent=label
   const field=document.createElement('textarea')
   field.rows=3;field.value=value
   block.append(field);parent.append(block)
   return field
  }
  const oldDefs=definitions.map(line=>extra(T('已有定义','Existing definition')+' '+(line.match(/^<([^>]+)>/)?.[1]||''),line,/^<(Picture|Audio|Video) /.test(line)?left:middle))
  refresh()
  return ()=>{
   const records=subjects.map(s=>({
    n:s.n,sources:[...s.card.querySelectorAll('input:checked')].map(b=>+b.value),name:s.name.value.trim(),description:s.description.value.trim(),role:s.role.value,keep:s.keep.value,detail:s.detail.value.trim()
   }))
   const missing=records.find(a=>!a.sources.length)
   if(missing)throw Error('Subject '+missing.n+T(' 需要选择来源图片',' needs a source image'))
   for(const r of records)r.description=r.description.replace(/[\r\n]+/g,' ')
   return {pictures:picInputs.map(t=>t.value.trim().replace(/[\r\n]+/g,' ')),subjects:records,existing:parsed.full&&!rebuildMedia,
    definitions:oldDefs.map(t=>normalize(t.value)).join('\n'),retention:normalize(preserved.join('\n')),summary:generated?'':normalize(summary)}
  }
 }
 function edit(el){
  if(el.disabled)return
  const c=context(el),pid=live.pid,original=el.value,mode=d.mode,refs=targetRefs(el)
  const source=original.trim()||c&&d.prompt||''
  const snapshot=()=>{
   const clip=context(el)
   return JSON.stringify([live.pid,d.mode,d.frames,d.pro,d.first,d.last,d.forceAudio,d.sound,d.prompt,targetRefs(el),clip?.seconds,clip?.fps,!!clip?.resize])
  }
  const before=snapshot()
  const fields=['style','sound','music']
  const labels=[T('画面风格','Style'),T('环境音','Ambience'),T('配乐','Music')]
  const parsed=unpack(source)
  const full=parsed.full||refs.length>0
  const clock=timeline(c)
  const seconds=n=>+(n/clock.fps).toFixed(4)
  const durationLabel=c?T('本段时长','Clip duration'):T('视频总时长','Video duration')
  const sections=full?[['summary',T('内容概述','Summary')],['retention_analysis',T('保留要求','Retention')]]:[]
  modal(local,'<section id="h3Edit" data-raw>'+
   '<div class="h3Work">'+(full?'<section id="h3Sources"></section><section id="h3People"></section>':'')+'<div class="h3Script">'+
   '<div class="h3Meta"><b>'+T('分镜','Shots')+'</b><span class="fill"></span><label>'+durationLabel+
   ' <input id="h3Duration" type="number" step="any" required min="'+seconds(clock.min)+'" max="'+seconds(2147483629)+'" value="'+seconds(clock.frames)+'"'+(clock.write?'':' readonly')+'> s</label></div>'+
   '<div id="h3Insert" hidden></div><div id="h3Rows"></div><button id="h3Shot">'+icon('plus')+T('添加镜头','Add shot')+'</button>'+
   '<div class="h3Fields">'+fields.map((f,i)=>'<label>'+labels[i]+'<textarea rows="1" id="h3-'+f+'"></textarea></label>').join('')+'</div></div></div>'+
   (full?'<div id="h3Split" role="separator" tabindex="0" aria-orientation="horizontal" aria-controls="h3Output" aria-label="'+T('调整预览高度','Resize preview')+'"></div>':'')+
   '<section class="h3Preview"><div class="h3Line"><label for="h3Output"><b>'+T('提示词预览','Prompt preview')+'</b></label><span class="fill"></span><button id="h3Restore" hidden></button></div>'+
   '<div class="h3PreviewBody">'+(full?'<div id="h3Review">'+sections.map(([key,title])=>
    '<div><div class="h3Line"><label for="h3-'+key+'">'+title+'</label><span class="fill"></span><button hidden title="'+T('还原','Reset')+'" aria-label="'+T('还原','Reset ')+title+'">'+icon('reset')+'</button></div>'+
    '<textarea id="h3-'+key+'" data-section="'+key+'" spellcheck="false" readonly></textarea></div>').join('')+'</div>':'')+
   '<textarea id="h3Output" readonly spellcheck="false" placeholder="'+T('填写镜头内容后自动预览','Enter a shot description to preview the prompt')+'"></textarea></div></section>'+
   '<div class="h3Foot"><span id="h3Alert" role="status"></span><span id="h3Agent" role="status"></span><button id="h3Share" hidden>'+T('复制请求','Copy request')+'</button>'+
   '<span class="fill"></span><button id="h3Optimize" data-optimize>'+ai+'</button><button id="h3Apply" class="primary" disabled>'+T('应用','Apply')+'</button></div></section>')
  const pane=$('#h3Edit'),output=$('#h3Output'),apply=$('#h3Apply'),restore=$('#h3Restore'),alert=$('#h3Alert'),rows=$('#h3Rows')
  const total=$('#h3Duration'),frameCount=()=>Math.round(total.valueAsNumber*clock.fps)
  let revision=0,bindings={},request=null,manualFrames=clock.frames
  const status=pane.querySelector('#h3Agent'),share=pane.querySelector('#h3Share'),optimize=$('#h3Optimize')
  const endpoint='/api/h3-prompt'
  const split=$('#h3Split')
  if(split){
   const work=pane.querySelector('.h3Work')
   function resize(percent){
    const position=Math.round(Math.max(30,Math.min(78,percent)))
    split.setAttribute('aria-valuenow',position)
    pane.style.setProperty('--h3-work',position+'%')
   }
   split.setAttribute('aria-valuemin',30)
   split.setAttribute('aria-valuemax',78)
   resize(62)
   split.ondblclick=()=>resize(62)
   split.onkeydown=e=>{
    if(!['ArrowUp','ArrowDown','Home','End'].includes(e.key))return
    e.preventDefault()
    resize(e.key==='Home'?30:e.key==='End'?78:+split.getAttribute('aria-valuenow')+(e.key==='ArrowUp'?-3:3))
   }
   split.onpointerdown=e=>{
    if(e.button!==0||!e.isPrimary)return
    e.preventDefault()
    const start=work.getBoundingClientRect().height
    split.setPointerCapture(e.pointerId)
    split.onpointermove=ev=>resize(100*(start+ev.clientY-e.clientY)/pane.clientHeight)
    split.onlostpointercapture=()=>{split.onpointermove=null}
   }
  }
  let timer,edited='',saved=null,valid=false
  const review=$('#h3Review')
  const sectionInputs=[...pane.querySelectorAll('[data-section]')]
  let defaults={}
  const overrides={}
  // Both editors operate on the same two blocks. Keep the formatter's original
  // text for reset, and carry only explicit edits across shot changes.
  function withEdits(text){
   return text.replace(/^(summary|retention_analysis):[ \t]*[\s\S]*?(?=^(?:retention_analysis|detailed_description):)/gm,
    (block,key)=>key in overrides?key+':\n'+overrides[key]+'\n\n':block)
  }
  function syncReview(){
   if(!review||!output.value)return
   const data=unpack(output.value).data
   for(const field of sectionInputs){
    const key=field.dataset.section
    if(field.value!==(data[key]??''))field.value=data[key]??''
    field.readOnly=output.readOnly||data[key]===undefined
    if(data[key]!==undefined&&data[key]!==defaults[key])overrides[key]=data[key]
    else delete overrides[key]
    field.parentElement.querySelector('button').hidden=!(key in overrides)
   }
  }
  function writeSection(field){
   const key=field.dataset.section,top=output.scrollTop
   overrides[key]=field.value.trim()
   output.value=withEdits(output.value)
   output.scrollTop=top
   if(overrides[key]===defaults[key])delete overrides[key]
   field.parentElement.querySelector('button').hidden=!(key in overrides)
   apply.disabled=!valid||!output.value.trim()
  }
  for(const field of sectionInputs){
   field.parentElement.querySelector('button').onclick=()=>{
    field.value=defaults[field.dataset.section]||''
    writeSection(field)
   }
  }
  function cancel(){
   if(request)api(endpoint,{...request,act:'cancel'}).catch(()=>{})
   request=null
   status.textContent='';share.hidden=true
  }
  dlg.addEventListener('close',()=>{revision++;clearTimeout(timer);cancel()},{once:true})
  share.onclick=safe(async()=>{
    if(!request)return
    const current=request
    const data=await api(endpoint,{...current,act:'share'})
    if(current!==request)return
    const command='tela_prompt(action="take", id="'+data.id+'")'
    await navigator.clipboard.writeText(T('请优化工作台提示词并通过原请求回填。','Rewrite the Workspace prompt and reply to the request. ')+command)
    say(T('已复制，发给当前 Agent','Copied. Paste into your current chat.'))
  })
  function ready(){
   optimize.disabled=false;optimize.textContent=ai
   output.readOnly=!valid
   if(review)review.inert=false
   syncReview()
   restore.disabled=!valid
   apply.disabled=!valid||!output.value.trim()
  }
  function remember(){
   if(!edited||!output.value.trim())return
   saved={text:output.value,bindings,edited}
   restore.textContent=edited==='ai'?T('恢复 AI 结果','Restore AI result'):T('恢复手动编辑','Restore edits')
   restore.hidden=false
   edited=''
  }
  restore.onclick=()=>{
   const previous=saved
   restore.hidden=true;saved=null
   remember()
   output.value=previous.text;bindings=previous.bindings;edited=previous.edited
   shown=section='';output.scrollTop=0;ready()
  }
  function reset(delay=300){
   revision++;clearTimeout(timer);cancel()
   valid=false;ready();alert.textContent=''
   timer=setTimeout(()=>format(false),delay)
  }
  function timing(extend=false){
   const all=[...rows.children]
   const cuts=all.slice(1).map(line=>line.querySelector('input[type=number]').valueAsNumber).filter(Number.isFinite)
   const latest=Math.max(0,...cuts)
   if(extend&&clock.write&&Number.isFinite(manualFrames)&&manualFrames>=clock.min){
    // Only extend a cut that would leave the last shot with no screen time.
    const n=latest>=manualFrames/clock.fps?Math.round((latest+1)*clock.fps):manualFrames
    total.value=seconds(n)
   }
   const end=frameCount()/clock.fps
   const conflict=latest>0&&latest>=end
   total.setAttribute('aria-invalid',String(conflict))
   if(conflict)alert.textContent=durationLabel+T('须大于 ',' must exceed ')+latest+' s'
   all.forEach((line,i)=>{
    const next=all[i+1]?.querySelector('input[type=number]')
    line.querySelector('b').textContent=T('镜头 ','Shot ')+(i+1)
    const from=i?line.querySelector('input[type=number]').value:'0'
    const to=next?next.value:end
    const len=+(to-from).toFixed(3)
    line.querySelector('.h3Span').textContent=from!==''&&to!==''&&len>0&&to<=end&&all.length>1?T('时长 ','Duration ')+len+' s':''
   })
  }
  function row(time,text){
   const line=document.createElement('div')
   line.className='h3Shot'
   line.innerHTML='<div class="h3Line"><b></b><span>'+T('开始','Start')+'</span>'+
    (time===null?'<span>0 s</span>':'<label><input type="number" required min="0.001" step="0.001" placeholder="'+T('秒','sec')+'" aria-label="'+T('起始秒数','Start time in seconds')+'"> s</label>')+
    '<span class="h3Span"></span><span class="fill"></span>'+(time===null?'':'<button aria-label="'+T('移除镜头','Remove shot')+'">'+icon('x')+'</button>')+'</div>'+
    '<textarea aria-label="'+T('镜头内容','Shot description')+'" placeholder="'+T('主体动作、景别和运镜','Action, framing and camera movement')+'" rows="3"></textarea>'
   const start=line.querySelector('input')
   if(start){
    start.value=time
    line.querySelector('button').onclick=()=>{line.remove();reset();timing(true)}
   }
   line.querySelector('textarea').value=text
   presetPanel(line.querySelector('textarea'),true)
   rows.append(line)
   return start
  }
  for(const [time,body] of parsed.shots)row(time,body)
  timing(true)
  $('#h3-style').value=parsed.data.style||''
  $('#h3-sound').value=parsed.data.overall_soundscape||''
  $('#h3-music').value=parsed.data.non_diegetic_music||''
  const collect=full?referenceEditor(pane,refs,parsed,reset,overrides):null
  function previewOrder(prompt){
   if(!parsed.full)return prompt
   // The formatter emits imported video definitions before rebuilt picture entries.
   // Retain the original order when the lines themselves are unchanged.
   const canonical=text=>text.split('\n').sort().join('\n')
   return prompt.replace(/^(subject_definitions|retention_analysis):\n([\s\S]*?)(?=\n\n(?:summary|detailed_description):)/gm,(block,key,lines)=>{
    const old=parsed.data[key]?.replace(/@「[^「」\n]+」/g,tag=>Object.keys(bindings).find(k=>bindings[k]===tag)||tag)
    return old&&canonical(old)===canonical(lines)?key+':\n'+old:block
   })
  }
  // Measure wrapped lines without moving the user's focus or changing the selection.
  let section='',shown=''
  function follow(){
   if(section===shown||!output.value)return
   // Retention notes can mention the same shot numbers before the actual script.
   const start=section.startsWith('[Shot ')?output.value.indexOf(full?'detailed_description:':'integrated_multimodal_description:'):0
   const at=section?output.value.indexOf(section,start):0
   if(at<0)return
   shown=section
   if(!at){output.scrollTop=0;return}
   const measure=output.cloneNode(false)
   measure.removeAttribute('id')
   measure.style.cssText='position:absolute;visibility:hidden;min-height:0;height:0;overflow:hidden;scrollbar-gutter:stable;width:'+output.offsetWidth+'px'
   measure.value=output.value.slice(0,at)
   pane.append(measure)
   const y=measure.scrollHeight
   measure.remove()
   output.scrollTop=y-parseFloat(getComputedStyle(output).lineHeight)*2
  }
  function track(field){
   const shot=field.closest('.h3Shot')
   if(field.dataset.section)section=field.dataset.section+':'
   else if(shot)section='[Shot '+([...rows.children].indexOf(shot)+1)+']'
   else if(field.closest('#h3Sources,#h3People'))section=''
   else if(field.closest('.h3Fields'))section=({'h3-style':full?'detailed_description:':'','h3-sound':'overall_soundscape:','h3-music':'non_diegetic_music:'})[field.id]||''
   else return
   if(valid)follow()
  }
  pane.addEventListener('focusin',e=>track(e.target))
  $('#h3Shot').onclick=()=>{row('','').focus();reset();timing()}
  total.onchange=()=>{if(total.validity.valid)total.value=seconds(frameCount())}
  pane.oninput=e=>{
   if(e.target===output){edited='manual';apply.disabled=!output.value.trim();syncReview();return}
   if(e.target.dataset.section){writeSection(e.target);return}
   if(e.target.closest('.h3Presets'))return
   track(e.target)
   reset()
   if(e.target===total)manualFrames=frameCount()
   timing(rows.contains(e.target)&&e.target.type==='number')
  }
  reset(0)
  optimize.onclick=()=>format(true)
  async function format(agent){
   if(!dlg.open||!pane.isConnected)return
   if(request){revision++;cancel();ready();if(!valid)reset(0);return}
   if(!total.validity.valid){if(agent)total.reportValidity();return}
   const count=frameCount(),duration=count/clock.fps
   const renderFrames=c?toFrames(duration):count
   if(!Number.isSafeInteger(count)||count<clock.min||count>2147483629||renderFrames<2){
    alert.textContent=T('请检查时长','Check the duration');if(agent)total.focus();return
   }
   let text='',previous=0,incomplete=false
   for(const line of rows.children){
    const start=line.querySelector('input[type=number]'),field=line.querySelector('textarea')
    if(start){
     if(!start.validity.valid){if(agent)start.reportValidity();return}
     const time=start.valueAsNumber
     if(time<=previous||time>=Math.min(duration,renderFrames/h3Fps)){
      alert.textContent=T('镜头开始时间要晚于上一镜，且早于视频结束','Shot must start after the preceding shot and before the end')
      if(agent)start.focus();return
     }
     previous=time
    }
    if(!field.value.trim()){
     if(agent){field.focus();return}
     if(!full&&rows.childElementCount===1){remember();output.value='';shown='';return}
     incomplete=true
    }
    text+=(start?'\n['+previous+'s] ':'')+(shotValue(field)||'…')
   }
   if(before!==snapshot()||context(el)?.row!==c?.row)return alert.textContent=T('草稿已变化，请重新预览','Draft changed. Reopen the preview.')
   const draft={mode:c?(refs.length?'ref':'text'):mode,refs,first:d.first,last:d.last,prompt:text,forceAudio:d.forceAudio,sound:d.sound,
    frames:renderFrames,pro:{mentions:d.pro.mentions,longFrames:clock.kind==='window'?String(count):undefined}}
   const options=Object.fromEntries(fields.map(k=>[k,$('#h3-'+k)?.value||'']))
   if(collect){
    try{options.layout=collect()}catch(e){alert.textContent=e.message;return}
   }
   clearTimeout(timer)
   const version=++revision
   restore.disabled=optimize.disabled=apply.disabled=output.readOnly=true;alert.textContent=''
   if(review)review.inert=true
   if(agent)optimize.textContent=T('优化中…','Rewriting…')
   try{
    // Send exactly the edited preview to the agent, retaining its asset bindings.
    let previousBindings
    if(agent&&full&&(edited||Object.keys(overrides).length)){
     if(valid){
      draft.prompt=output.value
      previousBindings=bindings
     }else{
      const current=await api(endpoint,{pid,draft,...options})
      if(revision!==version||!dlg.open||!pane.isConnected)return
      draft.prompt=withEdits(current.prompt)
      previousBindings=current.bindings
     }
    }
    let data=await api(endpoint,{pid,draft,optimize:agent,...options})
    if(agent){
     const task={id:data.id,ticket:data.ticket,pid,claimed:false}
     if(!dlg.open||!pane.isConnected||revision!==version){
      api(endpoint,{...task,act:'cancel'}).catch(()=>{})
      return
     }
     request=task
     while(request===task&&dlg.open&&pane.isConnected){
      status.textContent=task.claimed?T('正在优化','Rewriting'):T('等待接收','Waiting for pickup')
      if(data.agent)status.textContent+='  '+data.agent
      share.hidden=task.claimed
      optimize.textContent=T('取消优化','Cancel rewrite')
      optimize.disabled=false
      data=await api(endpoint,{...task,act:'poll'})
      if(request!==task)return
      if(data.prompt){request=null;status.textContent='';share.hidden=true;break}
      task.claimed=data.claimed
     }
    }
    if(!dlg.open||!pane.isConnected||revision!==version)return
    if(collect&&!agent&&!data.prompt.startsWith('subject_definitions:'))throw Error(T('请重启工作台以启用新版模板','Restart Workspace to enable the new template'))
    remember()
    bindings=previousBindings||data.bindings||{}
    const top=output.scrollTop
    const formatted=agent?data.prompt:previewOrder(data.prompt)
    if(full&&!agent)defaults=unpack(formatted).data
    output.value=agent||!full?formatted:withEdits(formatted)
    output.scrollTop=agent?0:top
    if(agent)shown=section=''
    else follow()
    valid=!incomplete
   }catch(e){if(revision===version){cancel();alert.textContent=uiText(e.message)}}
   finally{if(revision===version)ready()}
  }
  apply.onclick=()=>{
   if(el.value!==original||before!==snapshot()||context(el)?.row!==c?.row||el.disabled)return alert.textContent=T('草稿已变化，请重新预览','Draft changed. Reopen the preview.')
   // Keep asset identities in the draft. Number them again at submission.
   const result=output.value.trim().replace(/<(?:Picture|Video|Audio) \d+>/g,t=>bindings[t]||t)
   if(!result)return
   const applied=frameCount()
   undo.set(c?.row||el,{text:original,result,pid,frames:clock.frames,kind:clock.kind,fps:clock.fps,applied})
   closeDlg();replace(el,result)
   if(applied!==clock.frames)clock.write?.(applied)
  }
 }
 setup(main,$('.compose .minor'))
 if(clip)setup(clip,$('#sgEditor .bar'))
 if(live)refresh()
 return {refresh,refMention,refCorner}
})()
