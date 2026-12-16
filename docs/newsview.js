let eventLimit=6,reportLimit=35
const newsAliases={'WIRED':'连线','MIT Technology Review':'麻省理工科技评论','Reuters':'路透社','Associated Press':'美联社','The New York Times':'纽约时报','Fox News':'福克斯新闻','ABC News':'美国广播公司','BBC':'英国广播公司','The Guardian':'卫报','DW':'德国之声','Al Jazeera':'半岛电视台'}
function mediaLabel(s){return newsAliases[s]?newsAliases[s]+' · '+s:s}
function optionsFor(values,selected,caption,display=x=>x){
 return (caption?'<option value="">'+caption+'</option>':'')+values.map(x=>'<option value="'+safe(x)+'" '+(x===selected?'selected':'')+'>'+safe(display(x))+'</option>').join('')
}
function newsFilter(field,value){
 if(field==='month')newsMonth=value
 if(field==='category'){
  const f=selections.press
  f.topics=!value?[]:f.topics.includes(value)?f.topics.filter(t=>t!==value):[...f.topics,value]
 }
 eventLimit=6;reportLimit=35;hotPage()
}
function storyLink(r){
 return '<button class="paper newsPaper" onclick="openRecord(records['+r.id+'])"><small>'+cover(r.source)+safe(r.source+' · '+r.date.slice(5))+'</small><strong>'+titleMarkup(r)+'</strong><span aria-hidden="true">↗</span></button>'
}
function buildNews(){
 const allNews=news.filter(r=>r.month===newsMonth)
 const f=selections.press
 const group=allNews.filter(r=>!f.sources.length||f.sources.includes(r.source))
 const topics=feeds.categories||[...new Set(group.flatMap(r=>r.tags[0]))]
 const counts=new Map(topics.map(t=>[t,group.filter(r=>r.tags[0].includes(t)).length]))
 const focus=['前沿科技治理','军事议题']
 const misc='其他报道'
 const relevant=group.filter(r=>r.tags[0].length)
 counts.set(misc,group.length-relevant.length)
 const rows=f.topics.length?group.filter(r=>facetMatch(r,f)):relevant
 const urls=new Map(rows.map(r=>[r.url,r]))
 const events=(feeds.events||[]).filter(e=>e.month===newsMonth).map(e=>({...e,refs:e.urls.map(u=>urls.get(u)).filter(Boolean)})).filter(e=>e.refs.length)
 const stories=events.slice(0,eventLimit).map(e=>{
  const outlets=[...new Set(e.refs.map(r=>r.source))]
  return '<div class="newsStory"><div class="newsMeta"><span>'+safe(e.topics.join(' · '))+'</span><time>'+safe(e.date.slice(5))+'</time></div><h3>'+safe(e.name)+'</h3><p>'+safe(e.summary)+'</p><details><summary>'+outlets.slice(0,3).map(s=>cover(s)).join('')+'<span>'+outlets.length+' 家媒体 · '+e.refs.length+' 条报道</span></summary>'+e.refs.map(storyLink).join('')+'</details></div>'
 }).join('')
 const pick=(t,i)=>'<button class="newsPick" aria-pressed="'+(t?f.topics.includes(t):!f.topics.length)+'" onclick="newsFilter(\'category\',this.getAttribute(\'data-value\'))" data-value="'+safe(t)+'">'+safe(t||'全部议题')+' <small>'+(t?counts.get(t):relevant.length)+'</small></button>'
 const other=topics.filter(t=>!focus.includes(t)).sort((x,y)=>counts.get(y)-counts.get(x))
 return '<div id="newsDesk"><div class="deskTools"><select aria-label="新闻月份" onchange="newsFilter(\'month\',this.value)">'+optionsFor(months,newsMonth)+'</select>'+trigger('press','sources')+'<small>每 12 小时更新 · 北京时间 '+safe(feeds.newsTime||'')+'</small></div>'+
 chips('press')+'<div class="newsPicks">'+['',...focus,...other,misc].map(pick).join('')+'</div>'+
 (stories?'<div class="deskHeading"><h3>热点事件</h3><small>DeepSeek 根据完整事件归纳 · 展开查看筛选后的报道</small></div><div class="eventGrid">'+stories+'</div>'+(events.length>eventLimit?'<button class="moreNews" onclick="eventLimit+=6;hotPage()">更多事件 ↓</button>':''):'')+
 '<div class="deskHeading"><h3>媒体报道</h3><small>'+rows.length+' 条 · 同一报道可归入多个议题</small></div>'+rows.slice(0,reportLimit).map(storyLink).join('')+(rows.length>reportLimit?'<button class="moreNews" onclick="reportLimit+=35;hotPage()">更多报道 ↓</button>':'')+(rows.length?'':'<p class="method">本月该分类暂无报道。</p>')+'</div>'
}
