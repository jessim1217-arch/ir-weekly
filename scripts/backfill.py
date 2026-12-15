from qwen import Client,month
from archive_ir import *
import re,time,threading,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
p=Path('scripts/translations.bin')
src=unpack('scripts/source.bin')
done=unpack(p) if p.exists() else {}
def js(name):return json.loads(Path('docs/'+name+'.js').read_text(encoding='utf8').split('=',1)[1].strip().rstrip(';'))
for u,v in js('language').items():
 if v.get('zh') and u in src:done[u]=v['zh']
queue=[r['url'] for r in js('year-data') if not r['cn'] and r['url'] in src and r['url'] not in done]
print('Pending',len(queue),flush=True)
budget=Client()
lock=threading.Lock()
start=time.monotonic()
failed=0
next_at=0
interval=.74
def translate(u):
 global interval,next_at
 for attempt in range(4):
  while True:
   with lock:
    if failed>=25 or budget.left<65000 or time.monotonic()-start>6750:return u,None
    pause=next_at-time.monotonic()
    if pause<=0:
     next_at=time.monotonic()+interval
     break
   time.sleep(pause)
  try:return attempt_one(u)
  except BlockingIOError:
   with lock:
    if next_at<time.monotonic()+10:
     interval=min(3,interval*1.3)
     next_at=time.monotonic()+45
     print('Rate limit: pausing and spacing requests',interval,flush=True)
 return u,None
def attempt_one(u):
 global failed
 with lock:
  if failed>=25 or budget.left<65000 or time.monotonic()-start>6800 or budget.k!=month():return u,None
  budget.left-=65000
  budget.calls+=1
 c=Client()
 c.left=65000
 try:
  t=c.ask(src[u])
  if len(re.findall('[一-龥]',t))<4 or len(t)<len(src[u])*.1:raise ValueError()
  return u,t
 except BlockingIOError:raise
 except Exception as e:
  with lock:failed+=1
  print('Deferred',type(e).__name__,flush=True)
  return u,None
 finally:
  with lock:budget.left+=c.left
def checkpoint():
 pack(p,done)
 assert unpack(p)==done
 Path('docs/progress.json').write_text(json.dumps(dict(translated=len(done),total=len(src)-sum(r['cn'] and r['url'] in src for r in js('year-data')),updated=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()))))
 print('Translated',len(done),'deferred',failed,'budget left',budget.left/1e6,flush=True)
def batch():
 with ThreadPoolExecutor(8) as pool:
  for i in range(0,len(queue),200):
   if failed>=25 or budget.left<65000 or time.monotonic()-start>6800:break
   for j,(u,t) in enumerate(pool.map(translate,queue[i:i+200])):
    if t:done[u]=t
    if j%50==49:print('Completed',len(done),flush=True)
   checkpoint()
   subprocess.run(['git','add',str(p),'docs/progress.json'],check=True)
   if subprocess.run(['git','diff','--cached','--quiet']).returncode:
    subprocess.run(['git','commit','-m','Save encrypted translations '+str(len(done))],check=True)
    subprocess.run(['git','push'],check=True)
try:batch()
finally:
 checkpoint()
 budget.finish()
if len(done)<len(queue)+len([u for u in done if u not in queue]):sys.exit('Pending items remain')
