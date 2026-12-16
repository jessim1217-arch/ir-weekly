const shelf={pending:false,subject:'',publisher:'',year:'',saved:false,limit:30}
function shelfItems(){return shelf.pending?bookCandidates:bookCatalog.items}
function savedBookCount(){return bookCatalog.items.filter(b=>saved.has('book:'+b.doi)).length}
function bookLabel(b){return bookCatalog.publishers[b.source]||b.source}
function coverCandidates(b){
 const all=[...new Set([...(b.url.match(/97[89]\d{10}/g)||[]),...b.isbn].filter(n=>/^97[89]\d{10}$/.test(n)))]
 if(b.source==='Cambridge University Press'&&all.length>1)all.push(all.shift())
 const results=[]
 for(const n of all){
  if(b.source==='Cambridge University Press')results.push('https://assets.cambridge.org/'+n.slice(0,8)+'/'+n.slice(8)+'/large_cover/'+n+'i.jpg')
  if(b.source==='Routledge')results.push('https://images.routledge.com/common/jackets/crclarge/'+n.slice(0,9)+'/'+n+'.jpg')
  if(b.source==='Columbia University Press')results.push('https://columbiaunipress-new-us.imgix.net/covers/'+n+'.jpg?auto=format&w=300')
 }
 const dist=all.map(n=>'https://images-us.bookshop.org/ingram/'+n+'.jpg?height=500')
 const retail=all.filter(n=>n.startsWith('978')).map(n=>{
  const body=n.slice(3,12)
  const code=body+'0123456789X'[[...body].reduce((s,v,i)=>s+Number(v)*(i+1),0)%11]
  return 'https://images-na.ssl-images-amazon.com/images/P/'+code+'.01.L.jpg'
 })
 results.push(...(b.source==='Oxford University Press'?[...retail,...dist]:[...dist,...retail]))
 results.push(...all.map(n=>'https://books.google.com/books/content?vid=ISBN'+n+'&printsec=frontcover&img=1&zoom=1'))
 return results
}
const bookByDoi=new Map([...bookCatalog.items,...bookCandidates].map(r=>[r.doi,r]))
const goodCovers=new Map()
function loadJacket(img,ok){
 if(!img.isConnected)return
 const frame=img.parentElement,b=bookByDoi.get(frame.dataset.doi)
 const w=img.naturalWidth,h=img.naturalHeight
 if(ok&&w>=105&&h>=150&&w/h>.47&&w/h<.89&&!(w===128&&h===184)&&!(w===297&&h===449)){
  goodCovers.set(b.doi,img.src)
  frame.classList.add('hasJacket')
  return
 }
 const urls=coverCandidates(b),next=Number(img.dataset.next||0)
 if(next<urls.length){
  img.dataset.next=next+1
  img.src=urls[next]
 }else{
  frame.classList.add('noJacket')
  frame.title='暂未取得原书封面，显示本站自制书封'
 }
}
function bookFace(b){
 const cached=goodCovers.get(b.doi)
 const src=cached||coverCandidates(b)[0]
 return '<div class="bookFace" data-doi="'+safe(b.doi)+'"><img alt="'+safe(b.title)+' 原书封面" loading="lazy" decoding="async" referrerpolicy="no-referrer" data-next="'+(cached?0:1)+'" onload="loadJacket(this,true)" onerror="loadJacket(this,false)" src="'+safe(src)+'">'+fallbackJacket(b)+'</div>'
}
function fallbackJacket(b){
 const palettes=[['#e0d9bf','#222b2c','#ba4836'],['#22435c','#f5ebd6','#8ab6c9'],['#922f28','#fff1d4','#efaa67'],['#273d38','#fce8ba','#85b49e'],['#e4b566','#2f2728','#954731'],['#42537c','#f9f2e5','#adbde1'],['#dad7cf','#1c2e41','#477899'],['#422f43','#fce5ba','#d48073']]
 const seed=Array.from(b.doi).reduce((n,c)=>(n*31+c.charCodeAt(0))>>>0,0)
 const [paper,ink,accent]=palettes[seed%palettes.length]
 const art=[
 '<circle cx="65" cy="65" r="42" fill="currentColor"/><path d="M4 71L99 18M4 79L99 26M4 87L99 34M4 95L99 42" stroke="var(--paper)" stroke-width="3"/>',
 Array.from({length:11},(_,i)=>'<ellipse rx="'+(6+i*3.7)+'" ry="46" cx="54" cy="65" transform="rotate('+(i*8-42)+' 54 65)" />').join(''),
 '<path fill="currentColor" d="M-5 85L30 22 45 46 72 6 122 87Z"/><path d="M0 65H110M0 70H110M0 75H110M0 80H110" stroke="var(--paper)" stroke-width="2"/>',
 Array.from({length:15},(_,i)=>'<path d="M-1 '+(42+4*i)+' Q30 '+(i*8-42)+' 52 '+(i*3+43)+' T108 '+(i*6+17)+'"/>').join(''),
 Array.from({length:9},(_,i)=>'<rect x="'+(8+i*10)+'" y="'+(64-Math.abs(5-i)*9)+'" width="6" height="67" transform="skewY(-9)" fill="currentColor"/>').join('')
 ]
 const short=b.title.split(':')[0],size=short.length>36?9.4:short.length>24?10.7:13.2
 return '<div class="jacket" aria-hidden="true" style="--paper:'+paper+';--inkBook:'+ink+';--accent:'+accent+'"><small>'+safe(b.source.replace(' University Press','').replace('The MIT Press','MIT Press'))+'</small><b style="font-size:'+size+'px">'+safe(short)+'</b><svg viewBox="0 0 104 88" stroke="currentColor" stroke-width="1.1" fill="none">'+art[(seed>>>4)%art.length]+'</svg><em>自制封面</em></div>'
}
function bookTitle(b,detail=false){
 const zh=b.translation?'<span lang="zh-CN">'+safe(b.translation)+'</span>':''
 const en='<span lang="en">'+safe(b.title)+'</span>'
 return detail||lang===2?(lang===1?en+zh:zh+en):lang===0&&zh?zh:en
}
function bookLink(b){
 if(!b.url)return '<a target="_blank" rel="noopener noreferrer" href="https://doi.org/'+safe(encodeURI(b.doi))+'">出版平台 ↗</a>'
 return '<a target="_blank" rel="noopener noreferrer" href="'+link(b.url)+'">出版社书页 <span aria-hidden="true">↗</span></a>'
}
function bookToggle(i){
 const b=shelfItems()[i],key='book:'+b.doi
 saved.has(key)?saved.delete(key):saved.add(key)
 localStorage.setItem('ir-saved',JSON.stringify([...saved]))
 bookResults()
}
function bookDetail(i){
 const b=shelfItems()[i]
 modal('<div class="bookDetail"><div class="bookPress">'+safe(bookLabel(b))+'</div><div class="bookHead">'+bookFace(b)+'<div><h2>'+bookTitle(b,true)+'</h2><div class="by">'+safe(b.author)+(b.edited?' 编':'')+'</div></div></div>'+
 '<div class="bookFacts">'+safe(b.subjects.join(' · '))+'<br>'+safe(b.edition||'书目登记')+'　'+safe(b.date)+(b.printDate?'<br>纸质出版　'+safe(b.printDate):'')+'<br>ISBN　'+safe(b.isbn.join(' · '))+'</div>'+
 (b.summary?'<div class="summary"><strong>AI 概述</strong><small>'+safe(b.provider)+' · 依据'+safe(b.basis)+'</small><p>'+safe(b.summary)+'</p></div>':'<p class="method">出版信息和相关性待核实，暂未生成概述。</p>')+bookLink(b)+'</div>')
 $('dialog').scrollTop=0
}
function bookResults(){
 const q=$('header input').value.toLowerCase().trim(),items=shelfItems()
 const rows=items.map((b,i)=>({b,i})).filter(({b})=>
  (!shelf.subject||b.subjects.includes(shelf.subject))&&(!shelf.publisher||shelf.publisher===b.source)&&
  (!shelf.year||b.date.startsWith(shelf.year))&&(!shelf.saved||saved.has('book:'+b.doi))&&
  (!q||[b.source,bookLabel(b),b.title,b.translation,b.author,b.doi,...b.subjects].join(' ').toLowerCase().includes(q)||(/^[-\d\s]+$/.test(q)&&b.isbn.some(n=>n.includes(q.replace(/[-\s]/g,''))))))
 $('#bookTotal').textContent=rows.length+(shelf.pending?' 条':' 本')+'　·　'+bookCatalog.checked+' 核查'
 $('#bookSaved').hidden=shelf.pending
 $('.bookTools .switch').hidden=shelf.pending
 $('#bookSaved').textContent='已收藏 '+savedBookCount()
 $('#bookSaved').setAttribute('aria-pressed',shelf.saved)
 $('#bookGrid').innerHTML=rows.slice(0,shelf.limit).map(({b,i})=>{
  const on=saved.has('book:'+b.doi)
  return '<div class="bookCard"><button class="bookOpen" onclick="bookDetail('+i+')">'+bookFace(b)+
  '<span class="bookText"><span class="bookPress">'+safe(!shelf.pending&&lang===1?b.source:bookLabel(b))+'</span><strong>'+bookTitle(b)+'</strong><span class="bookAuthor">'+safe(b.author)+'</span><span class="bookDate">'+safe(b.date)+(b.edition==='在线出版'?' · 在线出版':'')+'</span></span></button>'+
  (shelf.pending?'':'<button class="bookMark save '+(on?'on':'')+'" aria-pressed="'+on+'" aria-label="'+(on?'取消收藏':'收藏')+safe(b.title)+'" onclick="bookToggle('+i+')">'+$('#fav svg').outerHTML+'</button>')+
  '<div class="bookFoot"><button onclick="bookFilter(\'subject\',shelfItems()['+i+'].subjects[0])">'+safe(b.subjects[0])+'</button><button onclick="bookDetail('+i+')">'+(shelf.pending?'书目详情':'AI 概述')+'</button>'+bookLink(b)+'</div></div>'
 }).join('')||'<div class="shelfEmpty">没有符合条件的书籍。<button onclick="resetBooks()">清除筛选</button>'+(!shelf.pending?'<button onclick="bookScope(1)">查找待核书目</button>':'')+'</div>'
 $('#bookMore').hidden=rows.length<=shelf.limit
 $('#bookReset').hidden=!(shelf.subject||shelf.publisher||shelf.year||shelf.saved||q)
}
function bookScope(i){shelf.pending=i===1;shelf.saved=false;shelf.limit=30;booksPage()}
function bookFilter(k,v){shelf[k]=v;shelf.limit=30;booksPage()}
function resetBooks(){Object.assign(shelf,{subject:'',publisher:'',year:'',saved:false,limit:30});$('header input').value='';booksPage()}
function bookLang(i){lang=i;localStorage.setItem('ir-lang',i);booksPage()}
function booksPage(){
 const db=bookCatalog
 const select=(k,title,values,labels={})=>'<select aria-label="'+title+'" onchange="bookFilter(\''+k+'\',this.value)"><option value="">'+title+'</option>'+values.map(x=>'<option value="'+safe(x)+'" '+(shelf[k]===x?'selected':'')+'>'+safe(labels[x]||x)+'</option>').join('')+'</select>'
 const years=[...new Set([...db.items,...bookCandidates].map(b=>b.date.slice(0,4)))].sort().reverse()
 $('#sub').innerHTML='<div class="intro bookIntro"><div class="kicker">IR WEEKLY　 /　 BOOKS</div><h1>学术书籍</h1><span class="row" id="bookTotal" aria-live="polite"></span></div>'+
 '<div id="bookScopes" class="tabs">'+buttons(['已核实 · '+db.items.length,'待核书目 · '+bookCandidates.length],Number(shelf.pending),'bookScope')+'</div>'+
 '<div class="bookTools">'+select('publisher','全部出版社',Object.keys(db.publishers),db.publishers)+select('subject','全部领域',db.subjects)+select('year','出版年份',years)+
 '<button id="bookSaved" onclick="bookFilter(\'saved\',!shelf.saved)"></button><button id="bookReset" onclick="resetBooks()">清除筛选 ×</button><div class="switch">'+buttons(['中文','EN','双语'],lang,'bookLang')+'</div></div>'+
 (shelf.pending?'<p id="bookNotice">以下为 Crossref 登记的候选书目，按原题展示。登记日期可能与实际发行日不同。</p>':'')+
 '<div id="bookGrid"></div><button id="bookMore" onclick="shelf.limit+=30;bookResults()">加载更多 ↓</button>'+
 '<div class="note">每月 1 日核查 '+Object.keys(db.publishers).length+' 家出版社 · 缺图时显示标注的自制封面 · 中文书名为参考译名</div>'
 bookResults()
}
