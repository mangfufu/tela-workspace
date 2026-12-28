'use strict'
// H3 video latents are data, not a browser-playable movie or a checkpoint.
window.latentUI=(()=>{
 const t=(zh,en)=>englishUI?en:zh
 const isFile=f=>/\.safetensors$/i.test(f||'')
 const label=f=>item(f)?.name||jobs.find(j=>j.id+'.safetensors'===f)?.outputName?.replace(/\.mp4$/,'.safetensors')||f.replace(/^model:/,'')
 function choices(){
  const list=mediaChoices('video')
  if(!cfg.studio.latentChain)return list
  for(const m of mediaIndex.values())if(m.type==='latent')list.push([m.file,m.name])
  for(const j of jobs)if((j.pid||'local')===live.pid&&j.status==='done'&&(j.segment?.latent||latentOutput(j.params)||j.params?.decodeFormat==='safetensors'||j.params?.pro?.tool==='request')){
   const f=j.id+'.safetensors';list.push([f,label(f)])
  }
  for(const f of Object.keys(cfg.studio.weights.latentFiles||{}))list.push(['model:'+f,f])
  return list
 }
 async function validate(file){
  if(!isFile(file.name))return
  const bytes=await file.slice(0,8).arrayBuffer()
  const n=bytes.byteLength===8?Number(new DataView(bytes).getBigUint64(0,true)):0
  let data
  if(n>0&&n<=16777216&&n+8<=file.size){
   try{data=JSON.parse(await file.slice(8,8+n).text())}catch{}
  }
  if(data?.video?.shape?.length!==4||data.video.shape[0]!==24)throw Error(t('请选择 H3 潜空间文件，不能使用模型权重','Select H3 latents, not model weights'))
 }
 async function open(file='',extend=false,params=null){
  const pid=live.pid
  await flush()
  let catalog=await api('/api/latents')
  if(pid!==live.pid)return
  let rows=params?structuredClone(params.decodeInputs):[{file:file||'',overlap:'auto'}]
  const options=params?.pro?.renderOptions||{}
  let format=params?.decodeFormat||'mp4'
  const heading=extend?t('选择续写来源','Continuation source'):t('潜空间解码与拼接','Decode and stitch latents')
  const name=r=>r.name+'  ·  '+r.size+'  ·  '+r.frames+'f'+(r.audio?'  ♫':'')
  modal(heading,'<div id="avEditor"><div class="avToolbar"><button id="avImport">'+icon('plus')+t('导入文件','Import files')+'</button><input hidden type="file" accept=".safetensors" id="avPicker" '+(extend?'':'multiple')+'>'+
   (extend?'':'<button id="avAdd">'+t('添加片段','Add clip')+'</button>')+'</div><div id="avRows"></div>'+
   (extend?'':'<div class="avSettings"><label>'+t('输出格式','Format')+studioSelect([["mp4","MP4"],["png","PNG"],["safetensors","Safetensors"]],format,'id="avFormat"')+'</label>'+
    '<label>'+t('编码器','Codec')+studioSelect(['auto','libx264','h264_nvenc'].map(v=>[v,v]),options['video-codec']||live.engine?.['video-codec']||'auto','id="avCodec"')+'</label>'+
    '<label>CRF<input id="avCrf" type="number" min="0" max="51" value="'+esc(options.crf||live.engine?.crf||'16')+'"></label>'+
    '<label>'+t('像素格式','Pixel format')+studioSelect([['yuv420p','4:2:0'],['yuv444p','4:4:4']],options['pix-fmt']||live.engine?.['pix-fmt']||'yuv420p','id="avPixel"')+'</label></div>')+
    '<div class="avFooter"><span id="avError" role="alert"></span><button id="avSubmit">'+(extend?t('用于续写','Use for continuation'):t('加入队列','Queue export'))+'</button></div></div>')
  const editor=$('#avEditor'),error=$('#avError'),submit=$('#avSubmit')
  function ensure(){
   if(pid!==live.pid||!dlg.open||!editor.isConnected)throw Error(t('项目已切换','Project changed'))
  }
  function draw(){
   const files=catalog.map(r=>[r.file,name(r)])
   $('#avRows').innerHTML=rows.map((row,i)=>'<div class="avRow" data-i="'+i+'"><b>'+String(i+1).padStart(2,'0')+'</b>'+
    studioSelect(files,row.file,'data-field="file" aria-label="'+t('片段','Clip')+' '+(i+1)+'"',t('选择潜空间文件','Choose latent file'))+
    (i?'<label>'+t('重叠帧','Overlap')+'<input data-field="overlap" type="number" min="5" step="17" placeholder="'+t('自动','Auto')+'" value="'+(Number.isInteger(row.overlap)?row.overlap:'')+'"></label>':'')+
    (rows.length>1?'<div>'+['↑','↓','×'].map((v,k)=>'<button data-action="'+k+'" aria-label="'+[t('上移','Move up'),t('下移','Move down'),t('移除','Remove')][k]+'"'+(k===0&&!i||k===1&&i===rows.length-1?' disabled':'')+'>'+v+'</button>').join('')+'</div>':'')+'</div>').join('')
   if(!extend){
    const single=rows.length===1&&catalog.find(r=>r.file===rows[0].file)?.frames===1
    if(format!=='safetensors')format=single?'png':'mp4'
    $('#avFormat').value=format
    for(const opt of $('#avFormat').options)opt.disabled=opt.value==='png'?!single:opt.value==='mp4'&&!!single
    for(const el of editor.querySelectorAll('.avSettings label:not(:first-child)'))el.hidden=format!=='mp4'
    $('#avAdd').disabled=rows.length>=64
   }
   submit.disabled=rows.some(r=>!catalog.some(v=>v.file===r.file))
   error.textContent=''
  }
  draw()
  $('#avRows').onchange=e=>{
   const field=e.target.dataset.field,r=rows[+e.target.closest('.avRow').dataset.i]
   if(field==='file'){r.file=e.target.value;draw()}
   if(field==='overlap')r.overlap=e.target.value===''?'auto':e.target.valueAsNumber
  }
  $('#avRows').onclick=e=>{
   const b=e.target.closest('button[data-action]');if(!b)return
   const i=+b.closest('.avRow').dataset.i,k=+b.dataset.action
   if(k===2)rows.splice(i,1)
   else{const j=i+(k?1:-1);[rows[i],rows[j]]=[rows[j],rows[i]]}
   draw()
  }
  if(!extend){
   $('#avAdd').onclick=()=>{rows.push({file:'',overlap:'auto'});draw()}
   $('#avFormat').onchange=e=>{format=e.target.value;draw()}
  }
  $('#avImport').onclick=()=>$('#avPicker').click()
  $('#avPicker').onchange=async e=>{
   const selected=[...e.target.files];e.target.value=''
   try{
    ensure()
    if(!selected.length)return
    const current=rows.filter(r=>r.file)
    if(!extend&&current.length+selected.length>64)throw Error(t('最多 64 段','Up to 64 clips'))
    for(const f of selected)await validate(f)
    const imported=[]
    for(const f of selected){
     ensure()
     if(!isFile(f.name))throw Error(t('请选择 .safetensors 文件','Choose .safetensors files'))
     imported.push({file:(await api('/upload/safetensors',{},f)).file,overlap:'auto'})
    }
    await sync(true);ensure()
    catalog=await api('/api/latents');ensure()
    rows=extend?imported:[...current,...imported]
    draw()
   }catch(err){error.textContent=err.message}
  }
  submit.onclick=async()=>{
   try{
    ensure()
    for(const input of editor.querySelectorAll('input[type=number]'))if(!input.closest('[hidden]')&&!input.reportValidity())return
    submit.disabled=true
    if(extend){
     if(d.mode!=='extend')throw Error(t('请切换到视频续写','Select video continuation'))
     set({source:rows[0].file},true);await flush()
    }else{
     const inputs=rows.map((r,i)=>i?{file:r.file,overlap:r.overlap??'auto'}:{file:r.file})
     const settings=format==='mp4'?{'video-codec':$('#avCodec').value,crf:$('#avCrf').value,'pix-fmt':$('#avPixel').value}:{}
     await api('/api/decode',{pid,rev:live.project.rev,inputs,format,...settings})
     say(t('已加入渲染队列','Export queued'))
    }
    if(editor.isConnected)closeDlg()
    await sync(true)
   }catch(err){error.textContent=err.message;submit.disabled=false}
  }
 }
 return {open,choices,isFile,label,validate}
})()
