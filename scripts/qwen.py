"""Qwen API. Credentials exist only in the Actions job. Do not log response bodies."""
import json,os,sys,time,urllib.request,urllib.error,datetime,pathlib,re,hashlib
from pathlib import Path as P
from datetime import datetime,timedelta,timezone
os.chdir(P(__file__).resolve().parents[1])
ENDPOINT='https://maas.qianwenaiapi.com/compatible-mode/v1/chat/completions'
MT='qwen-mt-plus'
CHAT='qwen3.7-flash'
class Direct(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args):return None
opener=urllib.request.build_opener(Direct)
def month():return datetime.now(timezone(timedelta(hours=8))).strftime('%Y-%m')
def read(f,default):return json.loads(P(f).read_text(encoding='utf8')) if P(f).exists() else default
def write(f,d):P(f).write_text(json.dumps(d,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
ledger=read('usage.json',{})
def reserve(limit):
 k=month()
 if not os.getenv('QWEN_API_KEY'):raise SystemExit('Missing QWEN_API_KEY')
 if k in ledger and ledger[k].get('run')==os.environ['GITHUB_RUN_ID']+':'+os.environ['GITHUB_RUN_ATTEMPT']:raise SystemExit('Reservation exists')
 spent=ledger.get(k,{}).get('total',0)
 budget=min(limit,29000000-spent)
 if budget<65000:raise SystemExit('Budget exhausted')
 ledger[k]=dict(total=spent+budget,reserved=budget,run=os.environ['GITHUB_RUN_ID']+':'+os.environ['GITHUB_RUN_ATTEMPT'])
 write('usage.json',ledger)
 print('Reserved CNY',budget/1e6)
class Client:
 def __init__(self):
  self.k=month();self.entry=ledger[self.k]
  if self.entry.get('run')!=os.environ['GITHUB_RUN_ID']+':'+os.environ['GITHUB_RUN_ATTEMPT']:raise SystemExit('Missing committed reservation')
  self.left=self.entry['reserved']
  self.calls=0
 def ask(self,text,mt=True,target='Chinese'):
  if self.k!=month() or self.left<65000:raise StopIteration
  if len(text.encode())>7400:raise ValueError('Input too long')
  req={'model':MT if mt else CHAT,'messages':[{'role':'user','content':text}]}
  if mt:req['translation_options']={'source_lang':'auto','target_lang':target}
  else:req.update(enable_thinking=False,max_tokens=900,response_format={'type':'json_object'})
  body=json.dumps(req,ensure_ascii=False).encode()
  self.calls+=1
  self.left-=65000
  try:
   r=urllib.request.Request(ENDPOINT,body,{'Authorization':'Bearer '+os.environ['QWEN_API_KEY'],'Content-Type':'application/json'})
   with opener.open(r,timeout=45) as res:out=json.load(res)
  except urllib.error.HTTPError as err:
   if err.code==429 and os.getenv('IR_BATCH'):raise BlockingIOError() from None
   print('API status',err.code,req['model'],flush=True)
   raise RuntimeError('Model endpoint declined call') from None
  usage=out.get('usage',{})
  if 'prompt_tokens' in usage and 'completion_tokens' in usage:
   cost=int((usage['prompt_tokens']*(1.8 if mt else .2)+usage['completion_tokens']*(5.4 if mt else .8))*1.15)+1
   self.left+=65000-cost
  content=out['choices'][0]['message']['content'].strip()
  if not content or 'sk-' in content and os.environ['QWEN_API_KEY'] in content:raise ValueError('Invalid response')
  time.sleep(1.15)
  return content
 def finish(self):
  self.entry['total']-=max(0,self.left)
  self.entry['reserved']=0
  write('usage.json',ledger)
  print('Calls',self.calls,'current conservative monthly estimate CNY',self.entry['total']/1e6)
if __name__=='__main__':
 if sys.argv[1]=='reserve':reserve(int(sys.argv[2]))
 elif sys.argv[1]=='test':
  client=Client()
  try:
   result=client.ask('International cooperation and global governance')
   print('MT valid:',bool(re.search('[一-龥]',result)))
   if not re.search('[一-龥]',result):raise ValueError('Translation missing')
   print('Classifier valid:',bool(json.loads(client.ask('用一个中文词给题名“全球治理与国际合作”归类。只返回 JSON 对象 {"topic":"..."}',False))['topic']))
  finally:client.finish()

