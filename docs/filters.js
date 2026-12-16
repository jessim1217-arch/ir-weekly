// Multi-select facets. Only homepage preferences persist across visits.
const blankFilters=()=>({sources:[],topics:[],translated:false})
const selections=Object.fromEntries(['weekly','saved','direct','topics','archive','academic','press'].map(k=>[k,blankFilters()]))
let feedContext='weekly',picker=null
const filterKey='ir-weekly-filters-v1'
const chevron='<svg viewBox="0 0 20 20" stroke="currentColor" fill="none" stroke-width="1.6" aria-hidden="true"><path d="m6 8 4 4 4-4"/></svg>'
const dimensionIndex=new Map()
function sourceAliasMatches(name,query){
 const alias={'Journal of Global Security Studies':'JoGSS','Global Studies Quarterly':'ISAGSQ'}
 return [(name.match(/[A-Z]/g)||[]).join(''),alias[name]||''].some(a=>a.toLowerCase().includes(query))
}
function initFilters(){
 for(const r of records)if(r.study)r.study.dims.forEach((terms,i)=>terms.forEach(t=>dimensionIndex.set(t,i)))
 try{
  const raw=JSON.parse(localStorage.getItem(filterKey))
  if(!raw)return
  selections.weekly={
   sources:[...new Set(raw.sources.filter(s=>sourceMap.has(s)))],
   topics:[...new Set(raw.topics.filter(t=>dimensionIndex.has(t)))],
   translated:raw.translated===true
  }
 }catch{}
}
function storeSelection(ctx,v){
 selections[ctx]=v
 if(ctx==='weekly')try{localStorage.setItem(filterKey,JSON.stringify(v))}catch{}
}
const compiledTopics=new WeakMap()
function criteria(f){
 const existing=compiledTopics.get(f)
 if(existing?.values===f.topics)return existing.tests
 const sets=new Map()
 for(const t of f.topics){
  const i=dimensionIndex.get(t)??0
  if(!sets.has(i))sets.set(i,new Set())
  sets.get(i).add(t)
 }
 const tests=[...sets]
 compiledTopics.set(f,{values:f.topics,tests})
 return tests
}
function facetMatch(r,f){
 if(f.sources.length&&!f.sources.includes(r.source))return false
 if(f.translated&&!r.ai.zh)return false
 if(!f.topics.length)return true
 if(r.kind==='news')return f.topics.some(t=>t==='其他报道'?!r.tags[0].length:r.tags[0].includes(t))
 const dims=r.study?.dims||[r.labels]
 return criteria(f).every(([i,set])=>dims[i]?.some(x=>set.has(x)))
}
function sourceCaption(ctx){
 return ctx==='press'?'媒体':ctx==='academic'?'期刊':'期刊与智库'
}
function caption(ctx,f,k){
 const xs=f[k],src=k==='sources'
 const count=xs.length+(!src&&f.translated?1:0)
 if(!count)return '全部'+(src?sourceCaption(ctx):'主题')
 if(count===1)return xs.length?(ctx==='press'&&src?mediaLabel(xs[0]):xs[0]):'已译摘要'
 return (src?'已选来源':'已选主题')+' · '+count
}
function trigger(ctx,k,id=''){
 const f=selections[ctx],src=k==='sources',active=f[k].length||(!src&&f.translated)
 return '<button '+(id?'id="'+id+'"':'')+' class="facetButton'+(active?' active':'')+'" data-pick="'+k+'" aria-haspopup="dialog" onclick="openPicker(\''+ctx+'\',\''+k+'\')"><span>'+safe(caption(ctx,f,k))+'</span>'+chevron+'</button>'
}
function chips(ctx){
 const f=selections[ctx]
 const list=[...f.sources.map((v,i)=>['sources',i,v]),...f.topics.map((v,i)=>['topics',i,v])]
 if(f.translated)list.push(['translated',0,'已译摘要'])
 if(!list.length)return ''
 const tags=list.slice(0,6).map(([k,i,v])=>'<button class="facetChip" title="'+safe(v)+'" aria-label="移除 '+safe(v)+'" onclick="dropFacet(\''+ctx+'\',\''+k+'\','+i+')"><span>'+safe(v)+'</span> ×</button>').join('')
 const extra=list.length>6?'<button onclick="openPicker(\''+ctx+'\',\''+list[6][0]+'\',true)">另 '+(list.length-6)+' 项</button>':''
 return '<div class="facetChips">'+tags+extra+'<button class="facetClear" onclick="dropFacet(\''+ctx+'\')">清空筛选</button></div>'
}
function filterBar(ctx){
 return '<div class="facetBar">'+trigger(ctx,'sources')+trigger(ctx,'topics')+'</div>'+chips(ctx)
}
function dropFacet(ctx,k,i){
 const f=selections[ctx]
 if(k==='translated')f.translated=false
 else if(k)f[k]=f[k].filter((_,n)=>n!==i)
 commitFilters(ctx,k?f:blankFilters())
}
function commitFilters(ctx,f){
 if(ctx==='direct'){
  if(!f.sources.length&&!f.topics.length&&!f.translated){go('weekly');return}
  if(f.sources.length!==1){ctx='weekly';feedContext=ctx;history.replaceState(null,'','#weekly')}
  else history.replaceState(null,'','#source='+encodeURIComponent(f.sources[0]))
 }
 storeSelection(ctx,f)
 if(ctx==='press'||ctx==='academic'){eventLimit=6;reportLimit=35;hotPage();return}
 if(ctx===page&&['topics','archive'].includes(page)){groups(page);return}
 if(ctx!==feedContext||$('main').hidden){go('weekly');return}
 limit=36;render()
}
function poolFor(ctx){
 if(ctx==='press')return news.filter(r=>r.month===newsMonth)
 if(ctx==='academic')return library.filter(r=>academicBase(r)&&(!period||r.q===period)&&r.study&&(includeOther||r.study.kind!==1))
 if((ctx===page&&['topics','archive'].includes(page))||$('main').hidden)return records.filter(r=>!r.kind||r.kind==='think')
 return feedBase(picker.resetTab?0:tab)
}
function pickSource(){openPicker($('main').hidden?'weekly':feedContext,'sources')}
function openPicker(ctx,k,selected=false){
 const f=selections[ctx]
 picker={ctx,k,group:0,selected,resetTab:false,f:{sources:[...f.sources],topics:[...f.topics],translated:f.translated}}
 modal('<div class="facetPicker"><h2 class="directoryTitle">筛选更新</h2><div id="pickMode" class="tabs"></div><input id="sourceSearch" type="search" autocomplete="off"><div class="tabs" id="sourceTabs"></div><div class="pickActions"><button id="pickedOnly" onclick="onlyPicked()"></button><button id="pickAll" onclick="toggleMatches()"></button><button onclick="clearGroup()">清除此项</button></div><div id="sourceList"></div><div class="pickFoot"><div><small id="pickSummary"></small><small id="pickHelp"></small></div><button id="applyPick" onclick="applyPicker()"></button></div></div>')
 $('#sourceSearch').oninput=()=>drawPicker(true)
 $('#sourceSearch').onkeydown=e=>{
  if(e.key==='Enter'&&!e.isComposing){
   e.preventDefault()
   $('#sourceList button')?.click()
  }
 }
 drawPicker(true)
 $('#sourceSearch').focus()
}
function pickerPage(k,group=0){
 picker.k=k;picker.group=group;picker.selected=false
 $('#sourceSearch').value=''
 drawPicker(true)
}
function onlyPicked(){picker.selected=!picker.selected;$('#sourceSearch').value='';picker.group=0;drawPicker(true)}
function clearGroup(){
 picker.f[picker.k]=[]
 if(picker.k==='topics')picker.f.translated=false
 else picker.resetTab=true
 picker.selected=false
 drawPicker(true)
}
function toggleMatches(){
 const {f,k,visible}=picker
 const set=new Set(f[k]),remove=visible.every(t=>set.has(t))
 for(const t of visible)remove?set.delete(t):set.add(t)
 f[k]=[...set]
 if(k==='sources')picker.resetTab=true
 drawPicker(false)
}
function toggleFacet(v){
 const {f,k}=picker
 if(v==='已译摘要')f.translated=!f.translated
 else if(f[k].includes(v))f[k]=f[k].filter(t=>t!==v)
 else f[k]=[...f[k],v]
 if(k==='sources')picker.resetTab=true
 drawPicker(false)
}
function applyPicker(){
 const {ctx,f,resetTab}=picker
 $('dialog').close()
 if(resetTab)tab=0
 commitFilters(ctx,f)
}
function drawPicker(reset){
 const {ctx,k,group,selected,f}=picker
 const src=k==='sources',press=ctx==='press',academic=ctx==='academic'
 const search=$('#sourceSearch'),list=$('#sourceList'),top=list.scrollTop
 const focused=document.activeElement?.dataset?.option
 const names=src?(press?['全部','中文媒体','外文媒体']:academic?tabs.slice(0,3):tabs):press?['全部']:['全部',...studyTabs]
 search.placeholder=src?(press?'搜索媒体名称':'输入刊名、智库名称或英文缩写'):'搜索议题、区域、国别、理论或方法'
 if(press&&!src)search.placeholder='搜索新闻议题'
 search.setAttribute('aria-label',src?'查找来源':'查找主题')
 const n=f.topics.length+Number(f.translated)
 $('#pickMode').innerHTML=[sourceCaption(ctx),'主题'].map((v,i)=>'<button class="'+(i===Number(!src)?'on':'')+'" onclick="pickerPage(\''+(i?'topics':'sources')+'\')">'+v+' · '+(i?n:f.sources.length)+'</button>').join('')
 $('#sourceTabs').hidden=names.length===1
 $('#sourceTabs').innerHTML=names.map((t,i)=>'<button class="'+(i===group?'on':'')+'" onclick="pickerPage(\''+k+'\','+i+')">'+t+'</button>').join('')
 const selectedCount=src?f.sources.length:n
 $('#pickedOnly').textContent=selected?'显示全部':'只看已选 · '+selectedCount
 $('#pickedOnly').setAttribute('aria-pressed',selected)
 const q=search.value.trim().toLowerCase()
 const pool=poolFor(ctx)
 const base=src&&ctx===feedContext&&!$('main').hidden?feedBase(0):pool
 const counts=new Map(),universe=press?news:academic?library:records.filter(r=>r.kind!=='news')
 const count=t=>counts.set(t,(counts.get(t)||0)+1)
 const other={...f,[k]:[],translated:src&&f.translated}
 for(const r of base){
  if(!facetMatch(r,other))continue
  if(src)count(r.source)
  else{
   for(const t of r.labels){
    if(!press&&criteria(f).some(([i,set])=>i!==dimensionIndex.get(t)&&!r.study?.dims[i]?.some(x=>set.has(x))))continue
    count(t)
   }
   if(press&&!r.labels.length)count('其他报道')
   if(r.ai.zh&&facetMatch(r,f))count('已译摘要')
  }
 }
 const chinese=s=>/[一-龥]/.test(s)
 const media=[...new Set([...(feeds.newsMedia||[]),...news.map(r=>r.source)])]
 const labels=press?[...(feeds.categories||[]),'其他报道']:[...new Set(universe.flatMap(r=>r.study?.dims.flat()||[]))]
 const values=src?(press?media:sourceNames.filter(s=>!academic||sourceType(s)!==3)):labels.sort((a,b)=>(counts.get(b)||0)-(counts.get(a)||0)||a.localeCompare(b,'zh'))
 if(!src&&!academic&&!press)values.unshift('已译摘要')
 const display=t=>src&&press?mediaLabel(t):t
 const typeText=t=>!src&&!press&&!group&&dimensionIndex.has(t)?'<small class="topicGroup">'+studyTabs[dimensionIndex.get(t)]+'</small>':''
 const has=t=>t==='已译摘要'?f.translated:f[k].includes(t)
 const matches=values.filter(t=>{
  const type=src?(press?(chinese(t)?1:2):sourceType(t)):1+dimensionIndex.get(t)
  return (!group||group===type)&&(!selected||has(t))&&(!q||display(t).toLowerCase().includes(q)||src&&sourceAliasMatches(t,q))
 })
 picker.visible=matches.filter(t=>t!=='已译摘要')
 $('#pickAll').hidden=!src&&!group&&!q&&!selected&&!press
 $('#pickAll').disabled=!picker.visible.length
 $('#pickAll').textContent=picker.visible.length&&picker.visible.every(has)?'取消全选':'全选当前结果'
 list.innerHTML=matches.map((t,i)=>'<button data-option="'+i+'" '+(src?'data-source="'+safe(t)+'"':'')+' aria-pressed="'+has(t)+'"><i aria-hidden="true">'+(has(t)?'✓':'')+'</i>'+(src?cover(t):'')+'<span>'+safe(display(t))+'</span>'+typeText(t)+'<small>'+(counts.get(t)||0)+' 篇</small></button>').join('')||'<p class="method">'+(selected?'暂无已选项':'没有匹配的结果')+'</p>'
 list.onclick=e=>{const b=e.target.closest('[data-option]');if(b)toggleFacet(matches[b.dataset.option])}
 if(!reset&&focused!=null)list.querySelector('[data-option="'+focused+'"]')?.focus({preventScroll:true})
 list.scrollTop=reset?0:top
 $('#pickSummary').textContent='已选 '+f.sources.length+' 个来源 · '+n+' 项主题'
 $('#pickHelp').textContent=press?'媒体和主题同时满足':ctx==='weekly'?'同类任选，跨类同时满足 · 自动保存':'同类任选，跨类同时满足'
 const result=pool.filter(r=>facetMatch(r,f)&&(!press||f.topics.length||r.tags[0].length)).length
 $('#applyPick').textContent='应用 · '+result+' 条'
}
