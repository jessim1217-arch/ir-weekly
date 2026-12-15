from collect import *
import time
en,cn=json.loads(P('scripts/journals.json').read_text(encoding='utf8'))
rows=load('year-data',[])
seen={r['url'].lower():r for r in rows}
def norm(j,t):return (j,re.sub(r'\W','',t.lower()))
known={norm(r['source'],r['title']) for r in rows}
status={}
def insert(j,url,t,by,month,basis,a='',issue='',estimated=False,ref=''):
 t=' '.join(t.split())
 abstract=a
 if not by or (j=='International Affairs' and not abstract) or re.search(r'^(books in brief|guest editor|introduction to the .*special issue|issue information|abstracts$|books reviewed|thank you to reviewers|editors and publishers|referees|book notes|from the editors|survey of literature|the last page|correction$)|注释体例|匿名审稿专家|稿件格式|会议纪要|征文启事|论坛综述|述评：新书',t,re.I):return
 if re.search(r'cover and (front|back)|^front matter|^back matter|erratum|corrigendum|^correction[: ]|^editorial\b|^editors?.{0,3}(note|introduction|foreword)|^summaries$|^reviewers|^in memoriam|bernard brodie prize|^retract|^review of |^book review|^books received|^recent books|^acknowledg|^contents$|^contributors|^index to|^call for |^table of contents|^about the authors|^preface$|^letter to the editor|^卷首语|^编者按|^征稿|总目录|选题参考|选题方向|投稿须知|英文摘要|征订启事|^新书|^书评|^本刊|^目录$|^会议综述|^招聘',t,re.I) or t==j:return
 if not t or not url.startswith(('http://','https://')) or month>day[:7] or len(t)<4:return
 if url.lower() in seen:
  if a:seen[url.lower()]['hasAbstract']=True
  return
 if norm(j,t) in known or re.search('征稿|投稿须知|编委会|^目录$|^Editorial Board',t):return
 r=dict(source=j,url=url,title=t,author=by,month=month,basis=basis,cn=j in cn,tags=tags(t,a),issue=str(issue),estimated=estimated,ref=ref,hasAbstract=bool(a),seen=day)
 known.add(norm(j,t));seen[url.lower()]=r;rows.append(r)
def foreign(j,c):
 if j=='Foreign Affairs':
  home='https://signal.sciencespo-lyon.fr/revue/202'
  links=list(dict.fromkeys(urljoin(home,x['href']) for x in B(get(home),'html.parser').select('a[href*="/numero/"]')))
  count=0
  for link in links[:3]:
   page=B(get(link),'html.parser')
   label=' '.join(page.stripped_strings)[:500]
   m=re.search(r'(20\d\d)/([1-6])\b',label)
   if not m:continue
   for x in page.select('a.article'):
    h=x.find_previous('h4')
    if h and re.search('Review|Response|Books',h.text,re.I):continue
    by=x.find_parent('li').select_one('.auteur')
    insert(j,urljoin(link,x['href']),x.text,by.text if by else '',m[1]+'-%02d'%(2*int(m[2])-1),'Sign@l 双月刊起始月',issue=m[2],estimated=True,ref=link)
    count+=1
  return count
 start=str(today-dt.timedelta(days=90))
 url=f'https://api.crossref.org/journals/{c}/works?filter=from-pub-date:{start},until-pub-date:{day},type:journal-article&rows=1000&select=DOI,title,author,published-online,published-print,published,abstract,issue'
 data=json.loads(get(url))['message']
 if len(data['items'])!=data['total-results']:raise ValueError()
 for x in data['items']:
  d=next(x[f]['date-parts'][0] for f in ['published-online','published-print','published'] if x.get(f))
  if len(d)<2 or d>list(today.timetuple()[:3]) or d[0]<2026 or not x.get('title'):continue
  by=', '.join((i.get('given','')+' '+i.get('family',i.get('name',''))).strip() for i in x.get('author',[]))
  insert(j,'https://doi.org/'+x['DOI'],B(x['title'][0],'html.parser').get_text(),by,'%04d-%02d'%tuple(d[:2]),'Crossref · '+'-'.join(map(str,d)),B(x.get('abstract',''),'html.parser').get_text(),x.get('issue',''))
 return len(data['items'])
def china(j,c):
 i=list(cn).index(j)+1
 if c=='DBYL':
  u='https://dbyl.cbpt.cnki.net/portal/journal/portal/client/paper_list/type_benqi'
  doc=B(get(u),'html.parser')
  m=re.search(r'(20\d\d)\s*年?\s*(\d{1,2})\s*期',doc.get_text(' ',strip=True))
  if not m:return 0
  hits=doc.select('.paperBox')
  for a in hits:
   if a.h3 and a.h3.a and a.span and a.p:insert(j,urljoin(u,a.h3.a['href']),a.h3.text,a.span.text,m[1]+'-%02d'%(int(m[2])*2),'刊期估算',a.p.get_text(strip=True),m[2],True,u)
  return len(hits)
 step=1 if i in [6,10,16,18] else 3 if i in [8,20] else 2
 count=0
 for offset in range(4):
  y,m=divmod(today.year*12+today.month-1-offset*step,12)
  if y<2026:continue
  n=m//step+1
  u=f'https://ncpssd.org/journal/details?gch={c}&num={n}&years={y}'
  time.sleep(1)
  import urllib.request
  try:doc=B(urllib.request.urlopen(u,timeout=12).read(),'html.parser')
  except OSError:continue
  if not doc.h1 or j.split('(')[0] not in doc.h1.text or not doc.select_one('.feiyouxian') or f'{y}年第{n}期' not in doc.select_one('.feiyouxian').get_text(strip=True):continue
  for a in doc.select('.ct-detail .caption a'):
   code=re.search(r'articleinfo\?id=([\w-]+)',a.get('onclick',''))
   if not code:continue
   by=a.find_parent('p').select_one('.writer')
   insert(j,'https://ncpssd.org/Literature/articleinfo?id='+code[1]+'&type=journalArticle&nav=1&langType=1',a.get_text(strip=True),by.get_text(strip=True) if by else '',f'{y}-{n*step:02}','文献中心 · 刊期估算',issue=n,estimated=True,ref=u)
   count+=1
 return count
def update(group,fn):
 for j,c in group.items():
  try:status[j]=fn(j,c)
  except Exception as e:status[j]=-1;print(j,type(e).__name__)
  time.sleep(1)
if __name__=='__main__':
 with ThreadPoolExecutor(2) as pool:
  for task in [pool.submit(update,en,foreign),pool.submit(update,cn,china)]:task.result()
 save('year-data','yearData',sorted(rows,key=lambda r:r['month'],reverse=True))
 save('health','health',dict(day=day,counts=status))
 print('Sources with results',sum(n>0 for n in status.values()),'total',len(rows))
