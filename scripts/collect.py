import os,re,json,sys,requests,datetime as dt
from email.utils import parsedate_to_datetime
from pathlib import Path as P
from urllib.parse import urljoin,urlsplit,quote
from bs4 import BeautifulSoup as B
from categories26 import rules
from concurrent.futures import ThreadPoolExecutor
os.chdir(P(__file__).resolve().parents[1])
today=dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date()
day=str(today)
def load(name,default):
 p=P('docs/'+name+'.js')
 return json.loads(p.read_text(encoding='utf8').split('=',1)[1].strip().rstrip(';')) if p.exists() else default
def save(name,key,obj):
 P('docs/'+name+'.js').write_text('window.'+key+'='+json.dumps(obj,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf8')
def get(url):
 r=requests.get(url,timeout=16);r.raise_for_status();return r.content
def tags(t,a=''):
 return [[k for k,p in g.items() if re.search(p,t if not i else t+' '+a,re.I)] for i,g in enumerate(rules)]
CTA_TITLES=frozenset(('read more','learn more','continue reading','view more','see more','阅读全文','阅读更多','了解更多'))
def is_cta(title):
 return ' '.join(str(title or '').split()).strip(' .…:›»→。！；：!?').casefold() in CTA_TITLES
def report_key(row):
 from article_links import normalized
 label=row['title']
 if row.get('basis')=='新闻索引':
  label=label.rsplit(' - ',1)[0]
 return normalized(label)

def merge_entry(records,url,row):
 if not row.get('title') or is_cta(row['title']):return
 old=records.get(url)
 if old is None and row.get('kind')=='think':
  host=urlsplit(sources.get(row['source'],[''])[0]).hostname
  if host and urlsplit(url).hostname==host and row.get('basis')!='新闻索引':
   key=report_key(row)
   matches=[item for item in records.values() if item.get('source')==row['source'] and
            item.get('basis')=='新闻索引' and (item.get('directUrl')==url or
            (not item.get('directUrl') and len(key)>=20 and report_key(item)==key))]
   if len(matches)==1:
    matches[0]['directUrl']=url
    return
  elif row.get('basis')=='新闻索引' and any(x.get('source')==row['source'] and
      x.get('basis')!='新闻索引' and len(report_key(row))>=20 and report_key(x)==report_key(row)
      for x in records.values()):return
 if old is None:records[url]=dict(row,seen=day)
 elif is_cta(old.get('title')):
  seen=old.get('seen') or (old.get('date') if old.get('basis')=='收录日期' else None) or day
  records[url]=dict(row,seen=seen)
sources=json.loads(P('scripts/feeds.json').read_text(encoding='utf8'))
def collect(pair):
 i,(s,(url,pattern))=pair
 result={}
 for fallback in [False,True]:
  try:
   host=urlsplit(url).hostname.removeprefix('www.')
   if fallback:
    if result or i>=12:break
    raw=get('https://news.google.com/rss/search?q='+quote('site:'+host+' when:14d')+'&hl=en-US&gl=US&ceid=US:en')
   else:raw=P('../feedcheck/'+str(i)).read_bytes() if 'cached' in sys.argv else get(url)
   xml=b'<item' in raw
   doc=B(raw,'xml' if xml else 'html.parser',from_encoding='utf-8')
   for a in doc.select('item' if xml else 'a[href]'):
    t=' '.join((a.title if xml else a).get_text(' ',strip=True).split())
    u=urljoin(url,a.link.text if xml else a['href']).split('#')[0].split('?')[0]
    z=urlsplit(u)
    if z.scheme not in ('http','https') or not z.hostname or not 9<=len(t)<=260 or is_cta(t) or 'contributor-guidelines' in u:continue
    if fallback:
     if z.hostname!='news.google.com' or not a.source or host not in a.source.get('url',''):continue
    elif not re.search(pattern,z.path) or (not xml and z.hostname!=urlsplit(url).hostname and not (i==14 and z.hostname.endswith('.news.cn'))):continue
    d=''
    when=a.find(['pubDate','date']) if xml else None
    if when:
     try:d=str(parsedate_to_datetime(when.text).date())
     except ValueError:d=when.text[:10]
    m=re.search(r'/(20\d\d)/?(\d\d)/?(\d\d)/',u)
    if not d and m:d='-'.join(m.groups())
    if d and (d>day or d<str(today-dt.timedelta(days=45))):continue
    if not d and i>=12:continue
    result[u]=dict(title=t,url=u,source=s,month=(d or day)[:7],date=d or day,basis='新闻索引' if fallback else '发布日期' if d else '收录日期',kind='news' if i>=12 else 'think',tags=tags(t))
    if len(result)>=60:break
  except Exception as e:print(s,type(e).__name__)
 print(s,len(result),flush=True)
 return s,result
if __name__=='__main__':
 old=load('feeds',dict(items=[],status={}))
 records={r['url']:r for r in old['items']}
 with ThreadPoolExecutor(4) as pool:
  for s,result in pool.map(collect,enumerate(list(sources.items())[:12])):
   old['status'][s]=[day,len(result)]
   for u,r in result.items():merge_entry(records,u,r)
 old['items']=sorted(records.values(),key=lambda r:r['date'],reverse=True)
 save('feeds','feeds',old)
