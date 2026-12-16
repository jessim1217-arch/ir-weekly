let period=4,year=2026
let geoFilter='',includeOther=false
let journalFilter='', precise=false, withAbstract=false
function researchSet(){
 return window.yearData.map((r,n)=>({...r,n,q:Math.ceil(Number(r.month.slice(5))/3),idx:window.publicEdition?-1:data.findIndex(a=>a[9].toLowerCase()===r.url.toLowerCase())}))
}
function placeFilter(){
 const options=[3,4].map(i=>{
  const names=new Set(library.flatMap(r=>r.study?.dims[i]||[]))
  return '<optgroup label="'+studyTabs[i]+'">'+[...names].sort((a,b)=>a.localeCompare(b,'zh')).map(k=>'<option '+(k===geoFilter?'selected':'')+'>'+safe(k)+'</option>').join('')+'</optgroup>'
 })
 return '<select aria-label="研究区域和国别" onchange="geoFilter=this.value;hotPage()"><option value="">全部区域与国别</option>'+options.join('')+'</select>'
}
function filters26(){
 return '<div class="scopeTools"><select aria-label="分析期刊" onchange="journalFilter=this.value;hotPage()"><option value="">全部期刊</option>'+[...new Set(library.map(r=>r.source))].sort((a,b)=>a.localeCompare(b,'zh')).map(t=>'<option '+(t===journalFilter?'selected':'')+'>'+safe(t)+'</option>').join('')+'</select>'+placeFilter()+'<button aria-pressed="'+precise+'" onclick="precise=!precise;hotPage()">排除估算月份</button><button aria-pressed="'+withAbstract+'" onclick="withAbstract=!withAbstract;hotPage()">仅有摘要</button><button aria-pressed="'+includeOther+'" onclick="includeOther=!includeOther;hotPage()">含疑似非研究条目</button><a href="2026-coverage.csv" download>2026 初始核查表 ↓</a></div>'
}
const library=researchSet()
const periods=['全年','第一季度','第二季度','第三季度','第四季度']
function annualControls(){
 return '<div class="periods" aria-label="学术统计时间">'+[1,2,3,4,0].map(q=>'<button aria-pressed="'+(period===q)+'" onclick="changePeriod('+q+')">'+periods[q]+'</button>').join('')+'</div>'
}
function changePeriod(q){
 period=q
 history.replaceState(null,'',q===0?'#annual':'#compare-Q'+q)
 hotPage()
}
function viewStudy(n){openRecord(library[n])}
const studyTabs=['主要议题','理论与概念','研究方法','研究区域','国别与地区']
let metricRows=[]
function setDimension(i){dimension=i;hotPage()}
function drillDown(el,n){
 if(!el.open||el.children.length>1)return
 const rows=metricRows[n]
 for(const cn of [true,false]){
  const g=rows.filter(r=>r.cn===cn)
  if(!g.length)continue
  el.insertAdjacentHTML('beforeend','<div class="splitTitle">'+(cn?'中文':'外文')+'期刊 · '+g.length+' 篇</div>'+g.map(r=>'<button class="paper" onclick="viewStudy('+r.n+')"><small>'+safe(r.source)+' · '+safe(r.month)+(r.estimated?'（估）':'')+'</small><strong>'+titleMarkup(r)+'</strong>↗</button>').join(''))
 }
}
function filterAreas(input){
 const q=input.value.trim()
 for(const el of document.querySelectorAll('#metrics details'))el.hidden=!el.querySelector('strong').textContent.includes(q)
}
function compare(){
 const all=library.filter(r=>Number(r.month.slice(0,4))===year&&(!geoFilter||r.study?.dims.slice(3).flat().includes(geoFilter))&&(!journalFilter||r.source===journalFilter)&&(!precise||!r.estimated)&&(!withAbstract||r.abstract||r.hasAbstract))
 const total=all.filter(r=>!period||r.q===period)
 const included=r=>r.study&&(includeOther||r.study.kind!==1)
 const removed=total.filter(r=>!includeOther&&r.study?.kind===1)
 const pending=total.filter(r=>!r.study)
 const sample=total.filter(included)
 const groups=[sample.filter(r=>r.cn),sample.filter(r=>!r.cn)]
 const index=new Map(),missing=new Map()
 metricRows=[]
 const add=(map,k,r)=>{if(!map.has(k))map.set(k,[]);map.get(k).push(r)}
 for(const r of sample){
  const {dims,kind,abstract}=r.study
  for(const t of dims[dimension])add(index,t,r)
  if(dims[dimension].length)continue
  let reason=abstract?'题名和摘要未明确':r.study.sourceHost?'检索材料未明确':'仅有题名，依据不足'
  if(dimension>=3&&kind===2)reason='无特定地域对象'
  if(dimension===4&&dims[3].length)reason='仅指向区域或多国整体'
  add(missing,reason,r)
 }
 const keys=[...index.keys()].sort((a,b)=>index.get(b).length-index.get(a).length||a.localeCompare(b,'zh'))
 const count=g=>new Set(g.map(r=>r.source)).size
 const coverage=sample.filter(r=>r.study.abstract).length
 let html=annualControls()+filters26()+'<div class="scope">'+year+' 年'+periods[period]+' · '+count(total)+' 本期刊 · '+total.length+' 条题录 · DeepSeek 已处理 '+(total.length-pending.length)+' 条 · 纳入对比 '+sample.length+' 篇 · 其中 '+coverage+' 篇有摘要</div>'
 if(!period)html+='<div class="quarters">'+[1,2,3,4].map(q=>{
  const a=all.filter(r=>r.q===q&&included(r)),c=a.filter(r=>r.cn).length
  return '<button onclick="changePeriod('+q+')"><small>Q'+q+'　'+(q*3-2)+'–'+q*3+' 月</small><strong>'+a.length+' 篇</strong><small>中文 '+c+'　外文 '+(a.length-c)+'</small></button>'
 }).join('')+'</div>'
 if(!total.length)return html+'<p>本期暂无收录记录。</p>'
 html+='<div class="results"><h3>中外学术热点对比</h3><div class="tabs studyTabs">'+buttons(studyTabs,dimension,'setDimension')+'</div></div>'
 const nCN=rows=>rows.reduce((n,r)=>n+Number(r.cn),0)
 const stats=keys.map(k=>{const rows=index.get(k),cn=nCN(rows);return {k,rows,counts:[cn,rows.length-cn]}})
 const pct=(n,d)=>d?(100*n/d).toFixed(1).replace(/\.0$/,'')+'%':'—'
 const leading=groups.map((g,i)=>{
  const ranked=stats.filter(t=>t.counts[i]).sort((a,b)=>b.counts[i]-a.counts[i])
  const seen=g.filter(r=>r.study.dims[dimension].length).length
  return '<div><small>'+(i?'外文':'中文')+'期刊 · '+seen+' / '+g.length+' 篇有明确标签 · '+g.filter(r=>r.study.abstract).length+' 篇有摘要</small><p>'+(ranked.slice(0,3).map(x=>safe(x.k)+' '+pct(x.counts[i],g.length)).join('　')||(g.length?'材料未明确':'暂无样本'))+'</p></div>'
 })
 html+='<div class="paired">'+leading.join('')+'</div>'
 html+='<p class="method">占比以各组纳入对比的全部文献为分母。每篇可有多个标签。'+(dimension===2&&!withAbstract?'两组摘要覆盖率不同，建议切换“仅有摘要”复核方法分布。':'展开分类可核对中外文献。')+'</p>'
 if(dimension>=3)html+='<input class="areaFilter" aria-label="搜索对比分类" placeholder="搜索'+studyTabs[dimension]+'" oninput="filterAreas(this)">'
 html+='<div class="matrix"><div>分类</div>'+groups.map((g,k)=>'<div>'+(k?'外文':'中文')+'期刊 · '+g.length+' 篇</div>').join('')+'</div>'
 function detail(k,rows,included=true){
  const cn=nCN(rows)
  const nums=[cn,rows.length-cn]
  return '<details class="metric" ontoggle="drillDown(this,'+(metricRows.push(rows)-1)+')"><summary class="matrix"><strong>'+safe(k)+'</strong>'+groups.map((g,i)=>{
   if(!included)return '<span>'+nums[i]+' 条</span>'
   if(!g.length)return '<span>暂无样本</span>'
   const value=pct(nums[i],g.length)
   return '<span>'+nums[i]+' 篇 · '+value+'<i><b style="width:'+value+'"></b></i></span>'
  }).join('')+'</summary></details>'
 }
 html+='<div id="metrics">'+stats.map(x=>detail(x.k,x.rows)).join('')+'</div>'
 if(missing.size)html+='<div class="splitTitle">本维度无明确标签</div>'+[...missing].map(([k,rows])=>detail(k,rows)).join('')
 if(removed.length||pending.length)html+='<div class="splitTitle">未纳入对比</div>'
 if(removed.length)html+=detail('疑似书评、启事等',removed,false)
 if(pending.length)html+=detail('待 DeepSeek 处理',pending,false)
 return html+'<p class="method">DeepSeek 根据原题、可用摘要或同题检索片段提取标签。理论与概念包括核心分析概念，不能据此判定作者的理论立场。题名中的明确地名也会交叉核对。区域包括国别映射，同一区域每篇只计一次。按期刊语种分组，中文期刊部分月份按刊期估算，本组共 '+sample.filter(r=>r.estimated).length+' 篇估算。最近核查 '+safe(health.day)+'。</p>'
}
