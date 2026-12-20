from collect import *
import time
en,cn=json.loads(P('scripts/journals.json').read_text(encoding='utf8'))
rows=load('year-data',[])
seen={r['url'].lower():r for r in rows}
def norm(j,t):return (j,re.sub(r'\W','',t.lower()))
known={norm(r['source'],r['title']) for r in rows}
status={}
checks={}
new_text={}
def remember(url,a):
 if a:new_text[url]=a
oxford_online={'0020-8833','1749-5679','1743-8586','2057-3170','2634-3797'}
annual_codes=oxford_online|{'0162-2889','0020-8183','1750-8916','1521-9488','0129-797X'}
def valid_abstract(a):
 return a if len(re.sub(r'\W','',a))>=20 else ''
def pacific(j):
 home='https://shisu.dps.qikan.cn/pc/maga/detail?id=5b6af7a9-22d1-4784-b732-f8b0a3682e3d'
 doc=B(get(home),'html.parser')
 label=re.search(r'太平洋学报》\s*(20\d\d)年(\d{1,2})期',doc.title.get_text(strip=True))
 if not label:return 0
 year,n=label[1],int(label[2])
 ref=f'{home}&year={year}&issue={n}'
 count=0
 for a in doc.select('.categoryTableol a[title]'):
  url=urljoin(home,a.get('href',''))
  if not url.startswith('https://shisu.dps.qikan.cn/pc/maga/text-read?id=d8d0'+year+f'{n:02d}'):continue
  count+=1
  current=seen.get(url.lower())
  if current and current['author']!='作者待核' or not current and norm(j,a['title']) in known:continue
  time.sleep(.7)
  author='作者待核'
  try:
   detail=B(get(url),'html.parser')
   by=detail.find('span',string=re.compile('作者：'))
   if by:author=by.text.split('作者：')[-1].strip()
  except requests.RequestException:pass
  if current:current['author']=author
  else:insert(j,url,a['title'],author,year+f'-{n:02d}','上外电子阅览室 · 期号推算',issue=n,estimated=True,ref=ref)
 if count:checks[j]=f'上外电子阅览室 · {year} 年第 {n} 期'
 return count
def forum(j):
 from forum import read_issue
 for back in range(3):
  year,n=divmod(today.year*6+(today.month-1)//2-back,6)
  if year<2026:break
  n+=1
  try:hits=read_issue(year,n)
  except Exception:continue
  for u,t,by,a,ref in hits:
   insert(j,u,t,by,f'{year}-{2*n:02d}','国际论坛官网 · 期号推算',a,issue=n,estimated=True,ref=ref)
  if hits:
   checks[j]=f'期刊官网 · {year} 年第 {n} 期'
   return len(hits)
 return 0
def insert(j,url,t,by,month,basis,a='',issue='',estimated=False,ref=''):
 t=' '.join(t.split())
 a=valid_abstract(a)
 abstract=a
 if not by or (j=='International Affairs' and not abstract) or re.search(r'^(books in brief|guest editor|introduction to the .*special issue|issue information|abstracts$|books reviewed|thank you to reviewers|editors and publishers|referees|book notes|from the editors|survey of literature|the last page|correction$)|注释体例|匿名审稿专家|稿件格式|会议纪要|征文启事|论坛综述|述评：新书',t,re.I):return
 if re.search(r'cover and (front|back)|^front matter|^back matter|erratum|corrigendum|^correction[: ]|^editorial\b|^editors?.{0,3}(note|introduction|foreword)|^summaries$|^reviewers|^in memoriam|bernard brodie prize|^retract|^review of |^book review|^books received|^recent books|^acknowledg|^contents$|^contributors|^index to|^call for |^table of contents|^about the authors|^preface$|^letter to the editor|^卷首语|^编者按|^征稿|总目录|选题参考|选题方向|投稿须知|英文摘要|征订启事|^新书|^书评|^本刊|^目录$|^会议综述|^招聘',t,re.I) or t==j:return
 if not t or not url.startswith(('http://','https://')) or month>day[:7] or len(t)<4:return
 if url.lower() in seen:
  if a:
   seen[url.lower()]['hasAbstract']=True
   remember(seen[url.lower()]['url'],a)
  return
 if norm(j,t) in known or re.search('征稿|投稿须知|编委会|^目录$|^Editorial Board',t):return
 r=dict(source=j,url=url,title=t,author=by,month=month,basis=basis,cn=j in cn,tags=tags(t,a),issue=str(issue),estimated=estimated,ref=ref,hasAbstract=bool(a),seen=day)
 remember(url,a)
 known.add(norm(j,t));seen[url.lower()]=r;rows.append(r)
def foreign(j,c):
 if j=='Foreign Affairs':
  home='https://signal.sciencespo-lyon.fr/revue/202'
  links={urljoin(home,x['href']):x.get_text(' ',strip=True) for x in B(get(home),'html.parser').select('a[href*="/numero/"]') if re.search(r'/numero/\d+$',x['href'])}
  count=0
  for link,label in list(links.items())[:3]:
   page=B(get(link),'html.parser')
   m=re.search(r'(20\d\d),\s*volume\s+\d+,\s*number\s+([1-6])\b',label,re.I)
   if not m:continue
   checks.setdefault(j,'Sign@l · '+m[1]+' 年第 '+m[2]+' 期起回查三期')
   for x in page.select('a.article'):
    h=x.find_previous('h4')
    if h and re.search('Review|Response|Books',h.text,re.I):continue
    by=x.find_parent('li').select_one('.auteur')
    insert(j,urljoin(link,x['href']),x.text,by.text if by else '',m[1]+'-%02d'%(2*int(m[2])-1),'Sign@l 双月刊起始月',issue=m[2],estimated=True,ref=link)
    count+=1
  return count
 start=str(today-dt.timedelta(days=90))
 if c in annual_codes:
  start=str(max(2026,today.year-(today.month<=3)))+'-01-01'
  checks[j]='Crossref · 自 '+start+' 回查，按在线日期和期号核验'
 field='online-pub-date' if c in oxford_online else 'pub-date'
 url=f'https://api.crossref.org/journals/{c}/works?filter=from-{field}:{start},until-{field}:{day},type:journal-article&rows=1000&select=DOI,title,author,published-online,published-print,published,abstract,issue,license'
 for attempt in range(3):
  try:
   data=json.loads(get(url))['message']
   break
  except (requests.RequestException,ValueError):
   if attempt==2:raise
   time.sleep(6*(attempt+1))
 return ingest_crossref(j,c,data)
def ingest_crossref(j,c,data):
 if len(data['items'])!=data['total-results']:raise ValueError('Incomplete Crossref response')
 for x in data['items']:
  d=next(x[f]['date-parts'][0] for f in ['published-online','published-print','published'] if x.get(f))
  inferred=c=='0129-797X' and len(d)==1 and x.get('issue') in ('1','2','3')
  if inferred:d=[d[0],4*int(x['issue'])]
  if len(d)<2 or d>list(today.timetuple()[:3]) or d[0]<2026 or not x.get('title'):continue
  by=', '.join((i.get('given','')+' '+i.get('family',i.get('name',''))).strip() for i in x.get('author',[]))
  insert(j,'https://doi.org/'+x['DOI'],B(x['title'][0],'html.parser').get_text(),by,'%04d-%02d'%tuple(d[:2]),'ISEAS · 按期号推算' if inferred else 'Crossref · '+'-'.join(map(str,d)),B(x.get('abstract',''),'html.parser').get_text(),x.get('issue',''),inferred)
  entry=seen.get(('https://doi.org/'+x['DOI']).lower())
  if entry and not entry.get('study'):
   for license in x.get('license',[]):
    u=license.get('URL','')
    start=license.get('start',{}).get('date-time','')[:10]
    if re.fullmatch(r'https?://creativecommons\.org/licenses/by(-nc)?/4.0/?',u) and license.get('content-version') in ('vor','unspecified') and start and start<=day:
     entry['openLicense']=u.replace('http:','https:')
     break
 return len(data['items'])
def china(j,c):
 i=list(cn).index(j)+1
 if c=='91406X':
  try:
   n=forum(j)
   if n:return n
  except ImportError:pass
 if c=='90397X':
  try:
   n=pacific(j)
   if n:return n
  except (requests.RequestException,AttributeError):pass
 if c=='DBYL':
  u='https://dbyl.cbpt.cnki.net/portal/journal/portal/client/paper_list/type_benqi'
  count=0
  visited=set()
  for _ in range(7):
   if u in visited:break
   visited.add(u)
   try:doc=B(get(u),'html.parser')
   except requests.RequestException:
    if not count:raise
    break
   m=re.search(r'(20\d\d)\s*年\s*(\d{1,2})\s*期',doc.get_text(' ',strip=True))
   if not m or int(m[1])<max(2026,today.year-int(today.month<=3)) or not 1<=int(m[2])<=6:break
   for a in doc.select('.paperBox'):
    link=a.select_one('h3 a[href]')
    if not link or not a.span or not a.span.text.strip() or not a.h3.text.strip() or a.h3.text.strip()==j:continue
    target=urljoin(u,link['href'])
    if not target.startswith('https://dbyl.cbpt.cnki.net/portal/journal/portal/client/paper/'):continue
    insert(j,target,a.h3.text.strip(),a.span.text.strip(),m[1]+'-%02d'%(int(m[2])*2),'刊期估算',a.p.get_text(strip=True) if a.p else '',str(int(m[2])),True,u)
    count+=1
   prev=doc.select_one('a[href*="/listPrePaperOrNextPaper/last?"]')
   if not prev or (int(m[2])==1 and (today.month>3 or int(m[1])==2026)):break
   u=urljoin(u,prev['href'])
   if urlsplit(u).hostname!='dbyl.cbpt.cnki.net' or urlsplit(u).scheme!='https':break
   time.sleep(.6)
  return count
 step=1 if i in [6,10,16,18] else 3 if i in [8,20] else 2
 count=0
 for offset in range(6 if c=='82131X' else 4):
  y,m=divmod(today.year*12+today.month-1-offset*step,12)
  if y<2026:continue
  n=m//step+1
  u=f'https://ncpssd.org/journal/details?gch={c}&num={n}&years={y}'
  time.sleep(1)
  import urllib.request
  try:doc=B(urllib.request.urlopen(u,timeout=12).read(),'html.parser')
  except OSError:continue
  count+=ingest_issue(j,y,n,step,u,doc)
 return count
def ingest_issue(j,y,n,step,u,doc):
 if not doc.h1 or j.split('(')[0] not in doc.h1.text or not doc.select_one('.feiyouxian') or f'{y}年第{n}期' not in doc.select_one('.feiyouxian').get_text(strip=True):return 0
 ids=set()
 for a in doc.select('.ct-detail .caption a'):
  parent=a.find_parent('p')
  if not parent:continue
  marker=parent.select_one('[data-id]')
  code=re.fullmatch(r'([\w-]+)',marker['data-id']) if marker else re.search(r'articleinfo\?id=([\w-]+)',a.get('onclick',''))
  if not code or code[1] in ids:continue
  title=a.get_text(strip=True)
  if j=='政治学研究' and re.search(r'(年会|会议|研讨会|座谈会)综述$|——评三卷本',title):continue
  by=a.find_parent('p').select_one('.writer')
  author=re.sub(r'\[\d+\]','',by.get_text(strip=True)).strip(';').replace(';','、') if by else ''
  insert(j,'https://ncpssd.org/Literature/articleinfo?id='+code[1]+'&type=journalArticle&nav=1&langType=1',title,author,f'{y}-{n*step:02}','文献中心 · 刊期估算',issue=n,estimated=True,ref=u)
  ids.add(code[1])
 return len(ids)
def update(group,fn):
 for j,c in group.items():
  try:status[j]=fn(j,c)
  except Exception as e:status[j]=-1;print(j,type(e).__name__)
  time.sleep(1)
if __name__=='__main__':
 with ThreadPoolExecutor(2) as pool:
  for task in [pool.submit(update,en,foreign),pool.submit(update,cn,china)]:task.result()
 from article_links import refresh_issues,refresh_dois,is_issue_page,issue_abstracts
 refresh_issues(rows,get)
 refresh_dois(rows,today)
 for link in {r['ref'] for r in rows if (not r.get('hasAbstract') or r.get('directUnavailable')) and is_issue_page(r.get('ref') or '')}:
  try:new_text.update(issue_abstracts(rows,link,get(link)))
  except requests.RequestException:pass
 if os.getenv('IR_ARCHIVE_KEY'):
  from archive_ir import pack,unpack
  original=unpack('scripts/source.bin')
  pending={k:v for k,v in new_text.items() if k not in original}
  from abstract_sources import fill
  original.update(pending)
  added=fill(rows,original)
  if added or pending:
   pack('scripts/source.bin',original)
   done=unpack('scripts/translations.bin')
   targets=[r['url'] for r in rows if not r['cn'] and (r.get('hasAbstract') or r['url'] in original)]
   P('docs/progress.json').write_text(json.dumps(dict(total=len(targets),translated=sum(u in done for u in targets),updated=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))))
 save('year-data','yearData',sorted(rows,key=lambda r:r['month'],reverse=True))
 save('health','health',dict(day=day,counts=status,checks=checks))
 print('Sources with results',sum(n>0 for n in status.values()),'total',len(rows))
