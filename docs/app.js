const $=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)]
function safe(v){const e=document.createElement('span');e.textContent=v??'';return e.innerHTML.replaceAll('"','&quot;')}
function modal(t){$('#detail').innerHTML=t;$('dialog').showModal()}
function link(u){return /^https?:\/\//i.test(u)?safe(u):'#'}
const saved=new Set(JSON.parse(localStorage.getItem('ir-saved')||'[]'))
const news=feeds.items.filter(r=>r.kind==='news'),months=[...new Set(news.map(r=>r.month))].sort().reverse()
let dimension=0,tab=0,lang=Number(localStorage.getItem("ir-lang"))||0,mode=Number(localStorage.getItem('ir-mode')||0),limit=36,scope='',page='weekly',newsMonth=months[0],newsView=false
function cover(name){return sourceCovers[name]||''}
function titleMarkup(r){
 const part=(text,code)=>'<span lang="'+code+'">'+safe(text)+'</span>'
 if(lang===2&&r.zhTitle&&r.enTitle)return part(r.zhTitle,'zh-CN')+part(r.enTitle,'en')
 if(lang===1&&r.enTitle)return part(r.enTitle,'en')
 if(lang===0&&r.zhTitle)return part(r.zhTitle,'zh-CN')
 return safe(r.title)+' <small>译名待补</small>'
}
function originalUrl(r){
 if(r.directUnavailable)return ''
 const url=r.directUrl||r.url
 try{
  const {protocol,hostname,pathname}=new URL(url)
  if(!['http:','https:'].includes(protocol)||hostname==='signal.sciencespo-lyon.fr'||url===r.ref)return ''
  if(hostname==='doi.org'&&!/^\/10\.\d{4,9}\/\S+$/i.test(pathname))return ''
  if(!r.kind&&!r.cn&&hostname!=='doi.org'&&!r.directUrl)return ''
  return url
 }catch{return ''}
}
function readOriginal(r){
 const url=originalUrl(r)
 if(!url&&r.articleEntry&&/^https:\/\/bookshop\.iseas\.edu\.sg\/publication\/\d+#:~:text=/.test(r.articleEntry))
  return '<a target="_blank" rel="noopener" href="'+link(r.articleEntry)+'">在出版社目录中定位本文 ↗</a><p class="method">点击对应题名旁的 see abstract 查看摘要。全文可能需要订阅。</p>'
 if(!url)
  return '<p class="method" role="status">无法直接链接到原文，请手动搜索</p>'
 return '<a target="_blank" rel="noopener" href="'+link(url)+'">'+(url.startsWith('https://news.google.com/')?'通过新闻索引访问':'阅读原文')+' ↗</a>'
}
function studyInfo(r){
 if(!r.study)return '<p>'+safe(r.labels.join(' · '))+'</p>'
 const labels=r.study.dims.map((xs,i)=>xs.length?'<div><small>'+studyTabs[i]+'</small>'+safe(xs.join(' · '))+'</div>':'').join('')
 const evidence=r.study.abstract?'依据原题及摘要':r.study.sourceHost?'依据原题及同题检索片段 · '+safe(r.study.sourceHost):'仅依据原题'
 return '<div class="studyInfo"><small>'+safe(r.study.provider||'DeepSeek')+' · '+evidence+(r.study.kind===1?' · 疑似非研究条目':'')+'</small>'+labels+'</div>'
}
const records=[...library,...feeds.items]
for(const r of feeds.items){
 if(r.aliases?.some(url=>saved.has(url))){
  for(const url of r.aliases)saved.delete(url)
  saved.add(r.url)
 }
}
for(const [i,r] of records.entries()){
 r.id=i;r.ai=language[r.url]||{}
 const originalChinese=/[一-龥]/.test(r.title)
 const other=window.alternateTitles[r.url]||r.ai.title||''
 r.zhTitle=originalChinese?r.title:other
 r.enTitle=originalChinese?other:r.title
 r.labels=r.study?[...new Set(r.study.dims.flat())]:r.kind==="news"?r.tags[0]:[...new Set([...r.tags[0],...(r.ai.topics||[]),...(r.ai.regions||[])])]
 const d=r.basis.match(/(\d{4})-(\d{1,2})-(\d{1,2})/)
 r.when=r.date||(d?d[1]+'-'+d[2].padStart(2,'0')+'-'+d[3].padStart(2,'0'):r.seen||r.month)
 if(r.estimated&&r.month&&r.seen&&r.month<r.seen.slice(0,7))r.when=r.month
 r.dateLabel=r.cn&&r.issue?r.month.slice(0,4)+' 年第 '+r.issue+' 期':r.when
}
const cutoff=new Date(health.day+'T00:00:00Z')
cutoff.setUTCDate(cutoff.getUTCDate()-6)
const week=cutoff.toISOString().slice(0,10)
const sorted=records.slice().sort((a,b)=>b.when.localeCompare(a.when))
function toggle(i){const u=records[i].url;saved.has(u)?saved.delete(u):saved.add(u);localStorage.setItem('ir-saved',JSON.stringify([...saved]));render()}
async function verifiedOriginal(r,text){
 if(!text||!r.abstractDigest)return ''
 const bytes=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(text))
 return Array.from(new Uint8Array(bytes),b=>b.toString(16).padStart(2,'0')).join('')===r.abstractDigest?text:''
}
async function nationalAbstract(r){
 const url=new URL(r.abstractUrl||r.url),code=url.searchParams.get('id')
 if(url.hostname!=='ncpssd.org'||!code||!/^[A-Za-z0-9_-]{6,64}$/.test(code))return ''
 const res=await fetch('https://ncpssd.org/articleinfoHandler/getjournalarticletable',{
  method:'POST',credentials:'omit',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(9500),
  headers:{'Content-Type':'application/json'},body:JSON.stringify({lngid:code,type:'中文期刊文章',pageType:1})})
 const {data}=await res.json()
 return data?.lngid===code?verifiedOriginal(r,data.remarkc?.trim()):''
}
async function openRecord(r){
 const v=r.ai
 modal('<div class="detailSource">'+cover(r.source)+'<small>'+safe((r.kind==='news'?mediaLabel(r.source):r.source)+' · '+r.dateLabel+' · '+r.basis)+'</small></div><h2>'+titleMarkup(r)+'</h2><div class="by">'+safe(r.author)+'</div><div class="summary">'+(v.zh?'<strong>作者摘要 · '+(v.supplement?'中文补译（Codex）':'中文翻译')+'</strong><p>'+safe(v.zh)+'</p>':'')+(!v.zh&&!v.original&&v.summary?'<strong>AI 概述 · 依据公开正文节选</strong><p>'+safe(v.summary)+'</p>':'')+'<div id="original"></div></div>'+studyInfo(r)+readOriginal(r)+(r.ref?'　<a target="_blank" rel="noopener" href="'+link(r.ref)+'">期刊目录 ↗</a>':''))
 const el=$('#original')
 if(v.license)el.insertAdjacentHTML('afterend','<p><a href="'+link(v.license)+'" target="_blank" rel="noopener">原作许可 · '+(v.license.includes('/by-nc/')?'CC BY-NC':'CC BY')+' 4.0 ↗</a>'+(v.zh?'　中文由 '+safe(v.translator||'Qwen')+' 翻译':'')+'</p>')
 let original=v.original
 if(!original&&r.cn&&r.abstractSource==='国家哲学社会科学文献中心'){
  el.textContent='正在核对文献中心原摘要…'
  try{original=await nationalAbstract(r)}catch{}
  if(!original){
   el.innerHTML='<p>暂时无法在此核实摘要。<a target="_blank" rel="noopener" href="'+link(r.abstractUrl||r.url)+'">前往文献中心查阅 ↗</a></p>'
   return
  }
 }
 if(!original&&r.url.startsWith('https://doi.org/')){
  el.textContent='正在查询原始摘要…'
  const doi=r.url.slice(16)
  if(!r.abstractDigest)try{
   const x=await (await fetch('https://api.crossref.org/works/'+encodeURI(doi),{signal:AbortSignal.timeout(6000)})).json()
   if(x.message.DOI?.toLowerCase()===doi.toLowerCase())original=x.message.abstract?.replace(/<[^>]+>/g,' ').trim()
   if(original?.length<60||/^an abstract is not available/i.test(original))original=''
  }catch{}
  if(!original&&r.abstractSource==='OpenAlex')try{
   const x=await (await fetch('https://api.openalex.org/works/https://doi.org/'+encodeURI(doi),{signal:AbortSignal.timeout(5000)})).json()
   let words=[]
   for(const [word,positions] of Object.entries(x.abstract_inverted_index||{}))for(const k of positions)if(k<10000)words[k]=word
   if(x.doi?.toLowerCase()===r.url.toLowerCase())original=await verifiedOriginal(r,words.join(' ').trim())
  }catch{}
 }
 el.innerHTML=original?'<strong>作者摘要 · '+safe(r.abstractSource||'原文')+'</strong><p>'+safe(original)+'</p>':r.kind==='news'?'':v.reportStatus==='hasAbstract'&&originalUrl(r)?'<p>作者摘要请见原文链接。</p>':v.summary?'':originalUrl(r)?'<p>暂未取得可展示的摘要，请查看原文。</p>':''
}
const tabs=['全部','中文期刊','外文期刊','智库']
function buttons(arr,k,fn){return arr.map((s,i)=>'<button class="'+(i===k?'on':'')+'" onclick="'+fn+'('+i+')">'+safe(s)+'</button>').join('')}
function choose(i){
 if(feedContext==='direct'&&i&&i!==sourceType(selections.direct.sources[0])){
  feedContext='weekly';history.replaceState(null,'','#weekly')
 }
 tab=i;limit=36;render()
}
function searchKey(value){
 return value.normalize('NFKC').toLowerCase().replace(/[\s\p{P}]+/gu,'')
}
function feedBase(type){
 const q=searchKey($('input').value.trim().replace(/^doi\s*:\s*/i,''))
 return sorted.filter(r=>(r.kind!=='news'||q||page==='saved'||scope===r.source)&&(page!=='saved'||saved.has(r.url))&&(!scope||(scope==='近七天'&&(q||r.when>=week))||[r.month,r.source,...r.labels].includes(scope))&&(!q||[r.zhTitle,r.enTitle,r.author,r.source,r.url,r.directUrl,...r.labels].some(v=>v&&searchKey(String(v)).includes(q)))&&(!type||type===(r.kind?3:r.cn?1:2)&&r.kind!=='news'))
}
function render(){
 const q=$('input').value.trim()
 const f=selections[feedContext]
 const rows=feedBase(tab).filter(r=>facetMatch(r,f))
 const selectedSource=feedContext==='direct'?f.sources[0]:''
 $('#feedPicks').innerHTML=trigger(feedContext,'sources','bySource')+trigger(feedContext,'topics','byTopic')
 $('#activeFacets').innerHTML=chips(feedContext)
 $('#clearSource').hidden=!selectedSource
 $('#clearSource').textContent='返回最新收录'
 $('#browseSources').classList.toggle('current',!!selectedSource)
 $('nav button').classList.toggle('current',page==='weekly'&&!selectedSource)
 $('.hero h1').textContent=selectedSource||(q?'搜索结果':scope)||(page==='saved'?'我的收藏':'国际关系研究周报')
 $('.hero .row').textContent=rows.length+' 条　·　'+health.day+' 核查'
 $('#week').textContent=scope==='近七天'?'查看全部收录':'近七天'
 $('#week').hidden=!!q||page==='saved'||!!scope&&scope!=='近七天'
 $('.filters .tabs').innerHTML=buttons(tabs,tab,'choose')
 for(const [sel,val] of [['#lang',lang],['#mode',mode]])all(sel+' button').forEach((b,i)=>b.classList.toggle('on',i===val))
 $('section').className=mode?'list':''
 $('section').innerHTML=rows.slice(0,limit).map(r=>{
 const i=r.id
 return '<article onclick="openRecord(records['+i+'])"><div class="meta"><button class="sourceName" onclick="event.stopPropagation();fromCard('+i+')" title="查看该来源全部文章">'+cover(r.source)+'<span>'+safe(r.source)+'</span></button><button aria-label="收藏" class="save '+(saved.has(r.url)?'on':'')+'" onclick="event.stopPropagation();toggle('+i+')">'+$('#fav svg').outerHTML+'</button></div><div><h2><a href="'+link(r.url)+'" onclick="event.preventDefault()">'+titleMarkup(r)+'</a></h2><div class="by">'+safe([r.dateLabel,r.author].filter(Boolean).join(' · '))+'</div></div>'+(r.ai.zh||r.ai.summary||(r.cn&&r.ai.original)?'<p>'+safe((lang===1?r.ai.original:r.ai.zh)||r.ai.summary||r.ai.original)+'</p>':'')+'<footer><span>'+safe(r.basis==='新闻索引'?'索引':r.kind==='news'?'新闻':r.kind?'智库':'期刊')+'</span>'+safe(f.topics.find(t=>r.labels.includes(t))||(r.labels.includes(scope)&&scope)||r.labels[0]||'')+'<button class="right">详情　›</button></footer></article>'
 }).join('')||'<p>暂无匹配条目</p>'
 $('#more').hidden=rows.length<=limit
 $('#savedBooks')?.remove()
 if(page==='saved'&&savedBookCount())$('.hero').insertAdjacentHTML('afterend','<button id="savedBooks" onclick="shelf.pending=false;shelf.saved=true;shelf.subject=shelf.publisher=shelf.year=\'\';go(\'books\')">收藏的学术书籍 · '+savedBookCount()+' 本　›</button>')
}
function go(p,s='',keep=false,ctx=p==='saved'?'saved':'weekly'){
 feedContext=ctx;page=p;scope=s;tab=0;limit=36
 if(!keep)$('input').value=''
 all('nav button').forEach((b,i)=>b.classList.toggle('current',['weekly','hot','topics','books','directory','sources','archive','saved'][i]===p))
 const main=p==='weekly'||p==='saved'
 $('main').hidden=!main;$('#sub').hidden=main;$('#reader').scrollTop=0;window.scrollTo(0,0)
 if(!keep)history.replaceState(null,'','#'+p)
 $('header input').placeholder=p==='books'?'书名、作者、出版社、ISBN':'搜索标题、作者或来源'
 $('header input').setAttribute('aria-label',$('header input').placeholder)
 if(main)render()
 else if(p==='books')booksPage()
 else if(p==='hot')hotPage()
 else groups(p)
}
function sources(){go('sources')}function archive(){go('archive')}function favorites(){go('saved')}
function intro(t){return '<div class="intro"><div class="kicker">IR WEEKLY</div><h1>'+t+'</h1></div>'}
function groups(p){
 const src=p==='sources',ar=p==='archive'
 const sets=ar?['按月归档']:src?['中文期刊','外文期刊','智库与媒体']:['主要议题','研究区域','国别与地区']
 const rows=records.filter(r=>r.kind!=='news'&&(src||facetMatch(r,selections[p])))
 let keys=[]
 $('#sub').innerHTML=intro(src?'监控来源':ar?'往期归档':'主题')+(src?'<input class="countryFind sourceFind" type="search" placeholder="查找监控来源" aria-label="查找监控来源" oninput="findSource(this)">':filterBar(p))+'<p class="method">'+(src?'数字为累计收录。当前监控 50 本外文期刊、21 本中文期刊和 12 家智库。最近检出含重复及非论文条目，零结果标待查。新闻索引可能含活动与人物页。':ar?'按发表月或估算月归档。智库缺少发布日期时按首次收录月归档。':'AI 已处理 '+rows.filter(r=>r.study).length+' / '+rows.length+' 条期刊与智库题录。点击标签查看相关文章。')+'</p><div class="groups">'+sets.map((name,i)=>{
 const map=new Map()
 if(src&&i===2)for(const s in feeds.status)map.set(s,0)
 for(const r of src?records:rows){
 const labels=src?((r.kind?2:r.cn?0:1)===i?[r.source]:[]):ar?[r.month]:r.study?.dims[[0,3,4][i]]||[]
 for(const k of labels)map.set(k,(map.get(k)||0)+1)
 }
 return '<div class="group"><h3>'+name+'</h3>'+(!src&&!ar&&i===2?'<input class="countryFind" aria-label="查找国别或地区" placeholder="查找国别或地区" oninput="findCountry(this)">':'')+[...map].sort((a,b)=>ar?b[0].localeCompare(a[0]):b[1]-a[1]).map(([k,n])=>{
 const count=health.counts[k]??feeds.status[k]?.[1]
 return '<button data-key="'+(keys.push(k)-1)+'">'+(src?cover(k):'')+'<span>'+safe(k)+(src?(count>0?' · '+safe(health.checks?.[k]||'最近检出')+' · '+count+' 条':' · 待查'):'')+'</span><small>'+n+'</small></button>'
 }).join('')+'</div>'
 }).join('')+'</div>'
 if(!src&&!rows.length)$('#sub .groups').innerHTML='<p class="method">暂无匹配记录，请调整筛选条件。</p>'
 all('[data-key]').forEach(b=>b.onclick=()=>{
  const key=keys[b.dataset.key]
  if(sourceMap.has(key))return byName(key)
  if(src)selections.direct=blankFilters()
  go('weekly',key,false,src?'direct':p)
 })
}
function findSource(input){
 const q=input.value.trim().toLowerCase()
 for(const b of all('#sub [data-key]')){
  const t=b.querySelector('span').textContent.split(' · ')[0]
  b.hidden=!t.toLowerCase().includes(q)&&!sourceAliasMatches(t,q)
 }
}
function findCountry(input){
 for(const button of input.parentElement.querySelectorAll('button'))button.hidden=!button.querySelector('span').textContent.includes(input.value.trim())
}
function selectHot(i){newsView=i===1;history.replaceState(null,'',newsView?'#news':'#hot');hotPage()}
function hotPage(){
 const years=[...new Set(library.map(r=>r.month.slice(0,4)))].sort().reverse()
 let html=intro('热点')+'<div class="tabs">'+buttons(['学术热点','新闻热点'],+newsView,'selectHot')+'</div>'
 if(!newsView)html+='<select aria-label="年份" onchange="year=+this.value;hotPage()">'+years.map(y=>'<option '+(year==y?'selected':'')+'>'+y+'</option>').join('')+'</select>'+compare()
 else html+=buildNews()
 $('#sub').innerHTML=html
}
$('section').insertAdjacentHTML('afterend','<button id="more" style="margin:24px auto" onclick="limit+=36;render()">加载更多 ↓</button>')
$('.hero .kicker').insertAdjacentHTML('beforeend','　<button id="week" style="color:var(--link)"></button>')
$('#week').onclick=()=>{
 if(scope&&scope!=='近七天'){go('weekly','近七天');return}
 scope=scope?'':'近七天';limit=36;render()
}
all('#mode button').forEach((b,i)=>b.onclick=()=>{mode=i;localStorage.setItem('ir-mode',i);render()})
all('#lang button').forEach((b,i)=>b.onclick=()=>{lang=i;localStorage.setItem('ir-lang',i);render()})
$('input').oninput=()=>{if(page==='books'){shelf.limit=30;bookResults();return}if($('main').hidden)go('weekly','',true);else{limit=36;render()}}
document.onkeydown=e=>{if(!$('dialog').open&&e.key==='/'&&e.target!==$('input')){e.preventDefault();$('input').focus()}}
function route(){const p=location.hash.slice(1);if(p==='news'){newsView=true;go('hot','',true);return}if(p.startsWith('source=')){const key=new URLSearchParams(p).get('source');if(sourceMap.has(key))return byName(key,true)}if(p==='translated'){selections.direct={...blankFilters(),translated:true};go('weekly','',true,'direct');return}period=Number(p.match(/Q([1-4])/)?.[1]||0);newsView=false;go(p==='annual'||p.startsWith('compare')?'hot':['hot','topics','books','sources','archive','saved'].includes(p)?p:'weekly','',true)}

const sourceMap=new Map()
for(const r of records){
 if(r.kind==='news')continue
 if(!sourceMap.has(r.source))sourceMap.set(r.source,{type:r.kind?3:r.cn?1:2,count:0})
 sourceMap.get(r.source).count++
}
const sourceNames=[...sourceMap.keys()].sort((a,b)=>sourceType(a)-sourceType(b)||a.localeCompare(b,'zh'))
function sourceType(name){return sourceMap.get(name)?.type}
function byName(name,fromHash=false){
 if($('dialog').open)$('dialog').close()
 if(!name){go('weekly');return}
 selections.direct={...blankFilters(),sources:[name]}
 $('input').value=''
 if(!fromHash){
  const hash='#source='+encodeURIComponent(name)
  if(location.hash!==hash)history.pushState(null,'',hash)
 }
 go('weekly','',true,'direct')
}
function fromCard(i){
 const s=records[i].source
 if(sourceMap.has(s))byName(s)
 else {selections.direct=blankFilters();go('weekly',s,false,'direct')}
}
$('#clearSource').onclick=()=>go('weekly')
initFilters()
window.onhashchange=route;route()
