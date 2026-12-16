"""Translate batched titles; never pair a translation by position alone."""
from qwen import Client,month
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import re,json,threading,time,os
def data(name):
 path=Path('docs/'+name+'.js')
 return json.loads(path.read_text(encoding='utf8').split('=',1)[1].strip().rstrip(';')) if path.exists() else {}
def valid(t,to_en):
 return bool(2<=len(t)<=800 and not re.search(r'\[\s*\d{3}\s*\]|\n|<[^>]+>',t) and (re.search('[A-Za-z]',t) and not re.search('[一-龥]',t) if to_en else re.search('[一-龥]',t)))
def save(db):
 Path('docs/titles.js').write_text('window.alternateTitles='+json.dumps(db,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf8')
def rows():
 return data('year-data')+data('feeds')['items']
def tasks(db):
 lang=data('language')
 groups=[{},{}]
 for r in rows():
  u=r['url']; t=r['title']; to_en=bool(re.search('[一-龥]',t))
  if u in db:continue
  cached=lang.get(u,{}).get('title','')
  if valid(cached,to_en):db[u]=cached;continue
  groups[int(to_en)].setdefault(' '.join(t.split()),[]).append(u)
 jobs=[]
 for i,group in enumerate(groups):
  part=[]
  for x in group.items():
   if part and (len(part)>=20 or sum(len(t.encode())+10 for t,_ in part+[x])>4700):
    jobs.append((i,part));part=[]
   part.append(x)
  if part:jobs.append((i,part))
 return jobs
def parse(raw,part,to_en):
 if len(part)==1:
  values=[raw.strip()]
 else:
  matches=list(re.finditer(r'[\[【［]\s*(\d{3})\s*[\]】］]',raw))
  if [int(m[1]) for m in matches]!=list(range(101,101+len(part))):return {}
  values=[raw[m.end():matches[i+1].start() if i+1<len(matches) else None].strip() for i,m in enumerate(matches)]
 return {url:v for (t,urls),v in zip(part,values) if valid(v,to_en) for url in urls}
def run(client,limit=1800):
 db=data('titles')
 jobs=tasks(db)
 print('Initial',len(db),'batches',len(jobs),flush=True)
 lock=threading.Lock();start=time.monotonic();failure=0
 def worker(job):
  nonlocal failure
  en,part=job
  with lock:
   if client.left<65000 or failure>=16 or month()!=client.k or time.monotonic()-start>limit:return {}
   client.left-=65000
   client.calls+=1
  c=Client();c.left=65000
  try:
   raw=part[0][0] if len(part)==1 else '\n\n'.join(f'[{i+101}] {t}' for i,(t,_) in enumerate(part))
   return parse(c.ask(raw,target='English' if en else 'Chinese'),part,en)
  except Exception as e:
   print('Title request deferred',type(e).__name__,flush=True)
   with lock:failure+=1
   if isinstance(e,BlockingIOError):time.sleep(50)
   return {}
  finally:
   with lock:client.left+=c.left
 try:
  with ThreadPoolExecutor(5) as pool:
   for round_ in range(3):
    for i in range(0,len(jobs),30):
     if client.left<65000 or failure>=16 or time.monotonic()-start>limit:break
     for got in pool.map(worker,jobs[i:i+30]):db.update(got)
     save(db)
     print('Translated',len(db),'requests',client.calls,'deferred',failure,flush=True)
    jobs=tasks(db)
    if not jobs or len(db)==0:break
    if round_==0 and len(jobs)<40:jobs=[(en,[item]) for en,g in jobs for item in g]
 finally:save(db)
 print('Missing',sum(r['url'] not in db for r in rows()),flush=True)
if __name__=='__main__':
 os.environ['IR_BATCH']='1'
 client=Client()
 try:run(client,4000)
 finally:client.finish()
