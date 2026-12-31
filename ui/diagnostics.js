'use strict'
// The dock uses the existing workspace event stream. Never start a second sampler.
const diagnostics=(()=>{
 const tr=(zh,en)=>englishUI?en:zh
 const samples=[]
 const finite=Number.isFinite
 const gib=mib=>(mib/1024).toFixed(1)
 const pct=n=>finite(n)?Math.round(n)+'%':'—'
 function sample({system:s={},gpu:g={}}){
  if(!s.at||samples.at(-1)?.at===s.at)return
  if(samples.length&&(s.at-samples.at(-1).at>15||s.at<samples.at(-1).at))samples.length=0
  samples.push({at:s.at,cpu:s.cpu,gpu:g.load,vram:g.total?100*g.used/g.total:null,ram:s.total?100*(1-s.available/s.total):null})
  while(samples[0].at<s.at-60)samples.shift()
 }
 function graph(key){
  const now=samples.at(-1)?.at
  const coords=[]
  let gap=true
  for(const p of samples){
   const v=p[key]
   if(!finite(v)){gap=true;continue}
   const x=(60+p.at-now)*5,y=33-Math.max(0,Math.min(100,v))*.31
   coords.push((gap?'M':'L')+x.toFixed(1)+' '+y.toFixed(1))
   gap=false
  }
  return '<svg viewBox="0 0 300 35" preserveAspectRatio="none" aria-hidden="true"><path d="'+coords.join(' ')+'" vector-effect="non-scaling-stroke"/></svg>'
 }
 function draw(a){
  const el=$('#performance'),g=a.gpu,s=a.system||{}
  const metric=(k,title,value,extra)=>'<section class="sensor '+k+'"><div><strong>'+esc(title)+'</strong><b>'+esc(value)+'</b></div>'+
    graph(k)+'<div class="sensorNote">'+esc(extra)+'</div></section>'
  const memory=(k,label,used,total)=>metric(k,label,finite(used)&&total?gib(used)+' / '+gib(total)+' GiB':'—',
    finite(used)&&total?tr('可用 ','Available ')+gib(total-used)+' GiB':'')
  const power=finite(g.watts)?g.watts+(g.limit?' / '+g.limit:'')+' W':''
  const heat=finite(g.temp)?g.temp+' °C':''
  const html=metric('gpu',cfg.gpu||'GPU',pct(g.load),[heat,power].filter(Boolean).join('    '))+
   memory('vram',uiText('显存'),g.used,g.total)+memory('ram',tr('系统内存','System RAM'),s.total-s.available,s.total)+
   metric('cpu','CPU',pct(s.cpu),tr('最近 60 秒','Last 60 seconds'))
  if(el.rendered!==html){el.rendered=html;el.innerHTML=html}
 }
 // Only parse known engine markers. Old logs may contain nothing but progress.
 function parse(text){
  const rows=text.split(/[\r\n]+/)
  const service=rows.map(l=>l.match(/^(serve|ideogram) pid=(\d+) reuse=([01])$/)).find(Boolean)
  const timings=[],memory=[],notes=[],events=new Set()
  const sec=n=>Number(n.toFixed(2))+' s'
  const values=line=>Object.fromEntries(Array.from(line.matchAll(/(?:^|\s)(\w+)=([\d.]+)(?:GiB|s)?(?=\s|$)/g),m=>[m[1],Number(m[2])]))
  let peak=0,loads=0,cache='',ready,blocks='',stages=null,evicted=false,reloadMs
  for(const line of rows){
   if(line.startsWith('serve ready_ms='))ready=values(line).ready_ms
   if(line.startsWith('dit_load '))loads++
   if(line.startsWith('codecs dit_load_after_encode kind=reload '))reloadMs=values(line).ms
   if(line==='codecs dit_full_evict reason=encode_evict')events.add('encode_evict')
   if(line.startsWith('dit_stream '))blocks=line.match(/\bresident=(\d+\/\d+)/)?.[1]||blocks
   if(line.startsWith('cache '))cache=line.match(/\bprompt=(hit|miss)\b/)?.[1]||cache
   if(line.startsWith('stages '))stages=values(line)
   if(line.startsWith('[tela:perf] ')){
    const m=values(line)
    const event=line.match(/\bevent=(\w+)/)?.[1]
    if(event)events.add(event)
    if(m.text_evictions)evicted=true
    if(m.peak_vram>peak)peak=m.peak_vram
    if(finite(m.dit)||finite(m.vae)){
     timings.push([m.load,m.enc,m.dit,m.vae,m.total])
    }
   }
   if(line.startsWith('[tela:perf:warn] ')){
    for(const name of ['host_pin_pageable','heap_spill','weight_spill','encode_evict'])if(line.includes(name))events.add(name)
   }
  }
  if(service){
   const state=service[3]==='1'?tr('复用服务','Reused service'):tr('启动服务','Started service')
   notes.push(state+'  PID '+service[2])
   if(finite(ready))notes.push(tr('服务就绪 ','Service ready in ')+sec(ready/1000))
  }
  if(text.includes('serve switching checkpoint'))notes.push(tr('切换底模','Switched checkpoint'))
  if(text.includes('retrying once via CLI'))notes.push(tr('回退至单次渲染','Retried via CLI'))
  if(finite(reloadMs))notes.push(tr('编码后重载底模 ','DiT reloaded after encoding in ')+sec(reloadMs/1000))
  else if(loads)notes.push(tr('底模加载 ','DiT loads ')+loads+tr(' 次',''))
  if(cache)notes.push(cache==='hit'?tr('提示词缓存命中','Prompt cache hit'):tr('重新编码提示词','Prompt cache miss'))
  if(peak)memory.push(tr('峰值显存 ','Peak VRAM ')+peak+' GiB')
  if(blocks)memory.push(tr('显存常驻层 ','Resident blocks ')+blocks)
  if(evicted)memory.push(tr('已释放文本编码器','Text encoder evicted'))
  if(events.has('weight_spill')||events.has('heap_spill'))memory.push(tr('权重溢写到磁盘','Weights spilled to disk'))
  if(events.has('host_pin_pageable'))memory.push(tr('锁页内存不足','Pinned memory limited'))
  if(events.has('encode_evict'))memory.push(tr('编码时腾出模型内存','Model evicted for encoding'))
  const labels=[tr('加载','Load'),tr('编码','Encode'),tr('采样','Sample'),tr('解码','Decode'),tr('引擎总计','Engine total')]
  const times=timings.map(t=>t.map((n,i)=>finite(n)?labels[i]+' '+sec(n):'').filter(Boolean))
  if(!times.length&&stages){
   const parts=[['prompt_ms',tr('提示词','Prompt')],['sample_ms',labels[2]],['decode_ms',labels[3]]]
   times.push(parts.filter(([k])=>finite(stages[k])).map(([k,l])=>l+' '+sec(stages[k]/1000)))
  }
  return {notes,memory,times}
 }
 function errorMessage(value,detail=false){
  let error=String(value||'').trim()
  if(error.startsWith('{')){
   try{const obj=JSON.parse(error);error=String(obj.error?.message||obj.message||error)}catch{}
  }
  const reserve=error.match(/available=([\d.]+) GiB, reserve=([\d.]+) GiB/)
  if(reserve){
   if(!detail)return tr('系统内存不足','Not enough system RAM')
   return tr('系统内存不足，剩余 ','Low system RAM, available ')+reserve[1]+tr(' GiB，保留线 ',' GiB, reserve ')+reserve[2]+' GiB'
  }
  if(!detail&&/CUDA.*out of memory|out of (?:GPU|video) memory/i.test(error))return tr('显存不足','Not enough VRAM')
  if(!detail&&/decode not found:/i.test(error))return tr('未找到潜空间文件','Latent file not found')
  return error
 }
 function summary(job,running,text){
  const p=job.params||{},status=running?uiText(running.stage):uiText(stat[job.status]||job.status||'')
  const row=(label,items,kind='')=>{
   const fields=items.filter(Boolean)
   return fields.length?'<div class="logRow '+kind+'"><b>'+esc(label)+'</b><div>'+fields.map(v=>'<span>'+esc(v)+'</span>').join('')+'</div></div>':''
  }
  const {notes,memory,times}=parse(text)
  const start=job.started!==false&&localStamp(running?.start||job.start)
  const end=!running&&localStamp(job.end)
  const range=[start,end&&start&&start.slice(0,10)===end.slice(0,10)?end.slice(11):end].filter(Boolean).join(' → ')
  const elapsedLabel=running&&running.start?uiText('耗时')+' '+elapsed(live.clock-running.start):renderTime(job)
  const name=String(historyModel(job)||'').split(/[\\/]/).pop().replace(/\.safetensors$/i,'')
  const specs=[p.size,p.pro?.longFrames||p.frames?String(p.pro?.longFrames||p.frames)+' '+uiText('帧'):'',p.steps?p.steps+' '+uiText('步'):'',p.sampler,name]
  const problem=!running&&job.status==='error'
  if(finite(job.minAvailableMiB))memory.push(tr('系统可用内存最低 ','Min available RAM ')+gib(job.minAvailableMiB)+' GiB')
  let error=problem?job.error:''
  if(problem&&!error)error=text.split(/[\r\n]+/).reverse().find(l=>/error|failed|out of memory|fatal|invalid|unsupported|失败|错误/i.test(l))||uiText('请查看运行日志')
  error=errorMessage(error,true)
  return '<div class="logSummary" data-raw>'+
   row(status,[range,elapsedLabel,job.outputName||job.label||job.id],problem?'logError':running?'logRunning':'logState')+
   row(tr('错误','Error'),[error],'logError')+
   times.map(t=>row(tr('阶段耗时','Timing'),t,'logTimes')).join('')+
   row(tr('资源','Resources'),memory)+row(tr('引擎','Engine'),notes)+
   row(tr('参数','Settings'),specs)+
   (!running&&job.assembly&&finite(job.workSeconds)&&job.end>=job.start?
    row(tr('合成','Merge'),[tr('本次合成 ','This merge ')+elapsed(job.end-job.start),tr('含分段生成 ','With clips ')+renderTime(job)]):'')+
   '</div>'
 }
 return {sample,draw,summary,errorMessage}
})()
