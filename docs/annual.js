let period=4,year=2026
let journalFilter='', precise=false, withAbstract=false
function researchSet(){
 return window.yearData.map((r,n)=>({...r,n,q:Math.ceil(Number(r.month.slice(5))/3),idx:window.publicEdition?-1:data.findIndex(a=>a[9].toLowerCase()===r.url.toLowerCase())}))
}
function filters26(){
 return '<div class="scopeTools"><select aria-label="分析期刊" onchange="journalFilter=this.value;hotPage()"><option value="">全部期刊</option>'+[...new Set(library.map(r=>r.source))].sort((a,b)=>a.localeCompare(b,'zh')).map(t=>'<option '+(t===journalFilter?'selected':'')+'>'+safe(t)+'</option>').join('')+'</select><button aria-pressed="'+precise+'" onclick="precise=!precise;hotPage()">排除估算月份</button><button aria-pressed="'+withAbstract+'" onclick="withAbstract=!withAbstract;hotPage()">仅有摘要</button><a href="2026-coverage.csv" download>逐刊核查表 ↓</a></div>'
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
function viewStudy(n){
 const r=library[n]
 if(r.idx>=0)return show(r.idx)
 modal('<small>'+safe(r.source)+' · '+r.month+' · '+safe(r.basis)+'</small><h2>'+safe(r.title)+'</h2><div class="by">'+safe(r.author)+'</div><div class="summary"><strong>'+(r.abstract?'作者摘要 · '+(r.cn?'中文':'英文')+'原文':'摘要待补查')+'</strong><p>'+safe(r.abstract||(r.hasAbstract?'摘要请见来源页面。':'目前仅有题录。'))+'</p></div><a target="_blank" rel="noopener" href="'+safe(r.url)+'">查看来源 ↗</a>'+(r.ref?'　<a target="_blank" rel="noopener" href="'+safe(r.ref)+'">查看目录 ↗</a>':''))
}
function compare(){
 const all=library.filter(r=>Number(r.month.slice(0,4))===year&&(!journalFilter||r.source===journalFilter)&&(!precise||!r.estimated)&&(!withAbstract||r.abstract||r.hasAbstract))
 const sample=all.filter(r=>!period||r.q===period)
 const groups=[sample.filter(r=>r.cn),sample.filter(r=>!r.cn)]
 const labels=r=>r.tags[dimension]?.length?r.tags[dimension]:['未识别']
 const hits=(g,t)=>g.filter(r=>labels(r).includes(t))
 const keys=[...new Set(sample.flatMap(labels))].sort((a,b)=>a==='未识别'?1:b==='未识别'?-1:hits(sample,b).length-hits(sample,a).length)
 const count=g=>new Set(g.map(r=>r.source)).size
 const coverage=sample.filter(r=>r.abstract||r.hasAbstract).length
 const tabs=['主要议题','理论与概念','研究方法']
 let html=annualControls()+filters26()+'<div class="scope"><span>截至 12 月 16 日</span> '+year+' 年'+periods[period]+' · '+count(sample)+' 本期刊 · '+sample.length+' 篇文献 · '+coverage+' 篇有摘要 · '+sample.filter(r=>r.estimated).length+' 篇月份估算</div>'
 if(!period)html+='<div class="quarters">'+[1,2,3,4].map(q=>{
  const a=all.filter(r=>r.q===q),c=a.filter(r=>r.cn).length
  return '<button onclick="changePeriod('+q+')"><small>Q'+q+'　'+(q*3-2)+'–'+q*3+' 月</small><strong>'+(a.length?a.length+' 篇':'待补录')+'</strong><small>中文 '+c+'　外文 '+(a.length-c)+'</small></button>'
 }).join('')+'</div>'
 if(!sample.length)return html+'<p>本期暂无收录记录。</p>'
 html+='<div class="results"><h3>中外学术热点对比</h3><div class="tabs">'+tabs.map((t,n)=>'<button class="'+(dimension===n?'on':'')+'" onclick="dimension='+n+';hotPage()">'+t+'</button>').join('')+'</div></div>'
 const leading=groups.map((g,i)=>{
  const ranked=keys.filter(t=>t!=='未识别'&&hits(g,t).length).sort((a,b)=>hits(g,b).length-hits(g,a).length)
  const top=hits(g,ranked[0]).length
  return (i?'外文':'中文')+'样本'+(top?'中，'+ranked.filter(t=>hits(g,t).length===top).map(t=>'“'+t+'”').join('、')+'命中最多（'+top+' 篇）':'暂无已识别标签')
 })
 html+='<p class="method">'+leading.join('。')+'。按期刊语种分组，关键词可重叠。点击分类查看题录。</p><div class="matrix"><div>分类</div>'+groups.map((g,k)=>'<div>'+(k?'外文':'中文')+'期刊 · '+g.length+' 篇</div>').join('')+'</div>'
 for(const t of keys){
  html+='<details class="metric"><summary class="matrix"><strong>'+t+'</strong>'+groups.map(g=>{
   if(!g.length)return '<span>暂无样本</span>'
   const n=hits(g,t).length,pct=Math.round(100*n/g.length)
   return '<span>'+n+' 篇 · '+pct+'%<i><b style="width:'+pct+'%"></b></i></span>'
  }).join('')+'</summary>'+hits(sample,t).map(r=>'<button class="paper" onclick="viewStudy('+r.n+')"><small>'+safe(r.source)+' · '+r.month+(r.estimated?'（估）':'')+'</small><strong>'+safe(r.title)+'</strong>↗</button>').join('')+'</details>'
 }
 return html+'<p class="method">外文按在线或印刷发表时间、期刊目录归组。中文多数按期号与出版频率推算，跨季有误差。议题按题名匹配，理论及方法另查可用摘要。未识别表示规则未命中。部分期刊尚缺期次，书评等可能混入。仅供研究线索检索。</p>'
}
