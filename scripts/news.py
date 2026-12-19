"""Public headlines, domain-validated DeepSeek discovery, and event digests."""
from collect import *
import hashlib,unicodedata
from urllib.parse import urlunsplit
TZ=dt.timezone(dt.timedelta(hours=8))
media=list(sources)[12:]
hosts=dict(zip(media,['chinanews.com.cn','people.com.cn','news.cn','cctv.com','bbc.com','theguardian.com','dw.com','aljazeera.com','guancha.cn','thepaper.cn','twz.com','reuters.com','apnews.com','nytimes.com','foxnews.com','abcnews.go.com','wired.com','technologyreview.com'],strict=True))
tech={'WIRED','MIT Technology Review'}
wired_sections=['https://www.wired.com/feed/category/'+section+'/latest/rss' for section in ('security','business','politics')]
topics=list(rules[0])
extra=topics[-2:]
def topic_update(item):
 names=set(item.get('newsTopics',item['tags'][0]))|set(item.get('editorTopics',[]))
 if item.get('kind')!='news' or 'newsTopics' not in item:names.update(tags(item['title'])[0])
 if item['source']=='TWZ' or item.get('channel')=='军事栏目':names.add('军事议题')
 item['tags'][0]=[t for t in topics if t in names]
def origin(u,s):
 try:z=urlsplit(u)
 except ValueError:return False
 if z.scheme not in ['http','https'] or not z.hostname or z.username or z.password:return False
 return any(z.hostname==h or z.hostname.endswith('.'+h) for h in [hosts[s]]+{'BBC':['bbc.co.uk'],'ABC News':['abcnews.com']}.get(s,[])) and z.hostname not in ('user.guancha.cn','bbs.guancha.cn')
def date_of(v,url=''):
 v=(v or '').strip()
 if v:
  try:
   try:t=dt.datetime.fromisoformat(v.replace('Z','+00:00'))
   except ValueError:t=parsedate_to_datetime(v)
   return str((t.astimezone(TZ) if t.tzinfo else t).date())
  except (ValueError,TypeError,OverflowError):pass
 m=re.search(r'/(20\d\d)[/_-]?(\d\d)[/_-]?(\d\d)(?:[/_-]|$)',url)
 if m:
  try:return str(dt.date.fromisoformat('-'.join(m.groups())))
  except ValueError:pass
 return ''
def item(s,url,t,date,basis,channel='',*,lookback=3):
 t=' '.join(B(t or '','html.parser').get_text(' ',strip=True).split()) if '<' in (t or '') else ' '.join((t or '').split())
 if s in tech:
  t=re.sub(r'\s+[-|–—]\s+'+re.escape(s)+r'$','',t,flags=re.I)
  if re.search(r'^(?:login|log in|sign in|subscribe|the download:|the spark:)|\b(?:promo codes?|coupon|gift guide|best deals?|sponsored)\b',t,re.I):return
  if basis!='新闻索引' and not re.search(sources[s][1],urlsplit(url).path,re.I):return
 if not (7<=len(t)<=270 and str(today-dt.timedelta(days=lookback))<=date<=day):return
 if basis=='新闻索引':
  if not url.startswith('https://news.google.com/rss/articles/'):return
  t=re.sub(r' - (AP News|Reuters|观察者网|The Paper|ThePaper.cn)$','',t)
 elif not origin(url,s):return
 url=url.split('#')[0].split('?')[0]
 # Ignore this exact malformed Google News entry; other publisher URLs remain eligible.
 if url=="https://news.google.com/rss/articles/CBMiT0FVX3lxTE1SY2VBUjZDX0pOenpBVmwzbTFBeTdHZkJVMEk3X0U1a0tfX0JNSElpWUJxVm82S1o3SmlwcmhPZjR3WEdtOUJvQk9jYkdOX2M":return
 if not urlsplit(url).path.strip('/') or re.search(r'/column/|/video/|/videos/|/sports/|/galleries/|/podcast/',url,re.I):return
 if '风闻' in t or '全球速报_最新' in t:return
 r=dict(source=s,url=url,title=t,month=date[:7],date=date,basis=basis,kind='news',tags=tags(t))
 if channel:r['channel']=channel
 topic_update(r)
 return r
def indexed(s):
 chinese=s in ['观察者网','澎湃新闻']
 q={'WIRED':'site:wired.com/story/ technology policy','MIT Technology Review':'site:technologyreview.com','观察者网':'site:guancha.cn 军事 国际','Reuters':'site:reuters.com/world/','Associated Press':'site:apnews.com/article/ world diplomacy','澎湃新闻':'site:thepaper.cn 国际'}.get(s,'site:'+hosts[s]+' world news')
 region='zh-CN&gl=CN&ceid=CN:zh-Hans' if chinese else 'en-US&gl=US&ceid=US:en'
 u='https://news.google.com/rss/search?q='+quote(q+(' when:3d' if s in tech else ' when:2d'))+'&hl='+region
 for a in B(get(u),'xml').select('item'):
  if a.source and origin(a.source.get('url',''),s) and a.title and a.link and a.pubDate:
   yield item(s,a.link.text,a.title.text,date_of(a.pubDate.text),'新闻索引')
def direct(s):
 u,pattern=sources[s]
 if s=='WIRED':
  for feed in wired_sections+[u]:
   try:yield from parse_feed(s,feed,pattern,get(feed))
   except requests.RequestException as e:print(s,feed,type(e).__name__)
 else:yield from parse_feed(s,u,pattern,get(u))
def parse_feed(s,u,pattern,raw,*,lookback=3):
 if s=='澎湃新闻':
  data=B(raw,'html.parser',from_encoding='utf-8').select_one('#__NEXT_DATA__')
  for a in json.loads(data.text)['props']['pageProps']['data']['list']:
   yield item(s,urljoin(u,'/newsDetail_forward_'+str(a['contId'])),a['name'],date_of(a.get('publishTime')),'全球速报')
 elif b'<item' in raw:
  for a in B(raw,'xml').select('item'):
   if not a.link or not a.title:continue
   if s=='WIRED' and any(re.match('Gear|Culture|Shopping',c.get_text(strip=True),re.I) for c in a.select('category')):continue
   url=urljoin(u,a.link.text)
   if not re.search(pattern,urlsplit(url).path,re.I):continue
   when=a.find(['pubDate','date'])
   yield item(s,url,a.title.text,date_of(when.text if when else '',url),'公开订阅',lookback=lookback)
 else:
  for a in B(raw,'html.parser',from_encoding='utf8').select('a[href]'):
   url=urljoin(u,a['href'])
   if not re.search(pattern,urlsplit(url).path):continue
   yield item(s,url,a.get_text(' ',strip=True),date_of('',url),'栏目目录','军事栏目' if s=='观察者网' else '')
def discover(s):
 found={}
 for f in [direct,indexed]:
  try:
   for r in f(s):
    if r:found.setdefault(r['url'],r)
    if len(found)>=30:break
  except Exception as e:print(s,f.__name__,type(e).__name__)
  if found:break
 return list(found.values())
def norm(t):
 return re.sub(r'[\W_]','',unicodedata.normalize('NFKC',t).casefold())
def collect_news(ds=None):
 old=load('feeds',dict(items=[],status={}))
 current=old['items']
 for r in current:topic_update(r)
 with ThreadPoolExecutor(5) as pool:
  candidates=dict(zip(media,pool.map(discover,media)))
 if ds:
  for s,q in [
   ('观察者网','军事 国防外交 军事演习'),('观察者网','国际关系 全球治理'),('澎湃新闻','国际 全球速报'),
   ('TWZ','defense policy military'),('Reuters','world geopolitics'),('Associated Press','international diplomacy'),
   ('The New York Times','international relations'),('Fox News','world diplomacy'),('ABC News','world affairs'),
   ('WIRED','technology policy international security chip controls'),('MIT Technology Review','artificial intelligence governance geopolitics chips'),
   ('人民网','人工智能治理 科技政策'),('BBC','AI regulation international security'),
   ('新华网','国际关系 外交'),('中国新闻网','国际 全球治理'),('央视网','国际新闻'),
   ('The Guardian','foreign policy'),('DW','international relations'),('Al Jazeera','diplomacy')]:
   for a in ds.search(q+' site:'+hosts[s]+' after:'+str(today-dt.timedelta(days=2))):
    u=a.get('url','')
    if not origin(u,s):continue
    r=item(s,u,a.get('title',''),date_of(a.get('date'),u),'DeepSeek 搜索')
    if r and (r['tags'][0] or s in tech or s in ['观察者网','澎湃新闻','TWZ']):
     # Prefer the publisher link when the same headline also came from an index.
     if s in tech and any(v['basis']!='新闻索引' and norm(v['title'])==norm(r['title']) for v in candidates[s]):continue
     candidates[s].insert(0,r)
 seen={r['url'] for r in current}
 titles={(r['source'],norm(r['title'])) for r in current}
 for s,items in candidates.items():
  recent={}
  for r in items:recent.setdefault(norm(r['title']),r)
  old['status'][s]=[day,len(recent)]
  added=0
  for key,r in recent.items():
   if r['url'] in seen or (s,key) in titles:continue
   seen.add(r['url']);titles.add((s,key));r["seen"]=day;current.append(r);added+=1
  print(s,len(recent),'new',added,flush=True)
 old['items']=sorted(current,key=lambda r:r['date'],reverse=True)
 old['newsTime']=dt.datetime.now(TZ).strftime('%Y-%m-%d %H:%M')
 old['categories']=topics
 old['newsMedia']=media
 return old
def update_papers():
 papers=load('year-data',[])
 for r in papers:topic_update(r)
 save('year-data','yearData',papers)
if __name__=='__main__':
 update_papers()
 save('feeds','feeds',collect_news())

