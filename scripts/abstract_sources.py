"""Public bibliographic lookups. Never send archive data to a provider."""
import datetime as dt
import hashlib,html,json,re,time,unicodedata,urllib.request
from urllib.parse import urlsplit,parse_qs
from collections import Counter
from pathlib import Path
from bs4 import BeautifulSoup
import requests

def norm(text):
    return ''.join(c for c in unicodedata.normalize('NFKD',html.unescape(text or '')).casefold() if c.isalnum())

def nc_code(url):
    a=urlsplit(url)
    if a.hostname!='ncpssd.org':return
    code=parse_qs(a.query).get('id',[''])[0]
    if re.fullmatch('[A-Za-z0-9_-]{6,64}',code):return code

def chinese(r,code,data):
    if not code or data.get('lngid')!=code:return
    if norm(r['title'])!=norm(data.get('titlec')):return
    if norm(r['source'])!=norm(data.get('mediac')):return
    issue=str(r.get('issue','')).lstrip('0')
    if not issue or str(data.get('num','')).lstrip('0')!=issue:return
    if not (data.get('mediasQk') or '').startswith(r['month'][:4]+'年'):return
    a=(data.get('remarkc') or '').strip()
    if len(a)<60 or not re.search('[一-龥]',a) or re.search(r'试读|展开全部|<[^>]+>|…$|\.{3}$',a):return
    if a.endswith(('。','！','？','”','）')):return a

def nc_record(code):
    payload=json.dumps(dict(lngid=code,type='中文期刊文章',pageType=1)).encode()
    req=urllib.request.Request('https://ncpssd.org/articleinfoHandler/getjournalarticletable',
            data=payload,headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=12) as f:
        result=json.load(f)
    return result.get('data') or {} if result.get('code')==200 else {}

def complete(a):
    if not isinstance(a,str) or not 180<=len(a)<=4300:return False
    if re.search(r'^(\s*view |data availability|the data that support|an abstract is not available|book review|this is the united states. average|10\.\d+/)|ISBN|<[^>]+>|\.{3}$|…$',a,re.I):return False
    return bool(re.search(r'[.?!][”’"\)]?$',a))

def openalex(r,data):
    u=r['url'].lower()
    if not u.startswith('https://doi.org/') or u!=(data.get('doi') or '').lower():return
    if norm(data.get('title'))!=norm(r['title']):return
    # These journals frequently have bibliography or full-text snippets in the index.
    if not u.startswith(tuple('https://doi.org/10.'+v+'/' for v in ('1080','1016','1007','1057','1111','1177'))):return
    if u.endswith('/jcms.70172'):return  # indexed excerpt does not match the paper
    index=data.get('abstract_inverted_index')
    if not isinstance(index,dict):return
    tokens={}
    for word,positions in index.items():
        if not isinstance(word,str) or not isinstance(positions,list):return
        for k in positions:
            if type(k)!=int or not 0<=k<2000 or k in tokens:return
            tokens[k]=word
    if not tokens or len(tokens)!=max(tokens)+1:return
    a=' '.join(tokens[k] for k in range(len(tokens))).strip()
    if complete(a):return a

def publisher(r,doc):
    if 'https://doi.org/'+(doc.get('citation_doi') or '').lower()!=r['url'].lower():return
    if norm(doc.get('citation_title') or doc.get('dc.title'))!=norm(r['title']):return
    for a in doc.get('abstracts',[]):
        a=re.sub(r'^Abstract\s+','',a.strip())
        if complete(a):return a

def lookup(r):
    url=r.get('abstractUrl') or r['url']
    code=nc_code(url)
    if r['cn']:
        if code:return chinese(r,code,nc_record(code)),'国家哲学社会科学文献中心'
        return None,None
    if not url.startswith('https://doi.org/'):return None,None
    if url.startswith(('https://doi.org/10.1007/','https://doi.org/10.1057/')):
        rep=requests.get('https://link.springer.com/article/'+url[16:],timeout=12)
        if rep.ok:
            page=BeautifulSoup(rep.content,'html.parser')
            doc={x.get('name'):x.get('content') for x in page.select('meta[name^="citation_"],meta[name="dc.title"]')}
            doc['abstracts']=[x.get_text(' ',strip=True) for x in page.select('#Abs1-content,.c-article-section__content[id*="Abs"]')]
            a=publisher(r,doc)
            if a:return a,'Springer Nature'
    rep=requests.get('https://api.openalex.org/works/'+url,timeout=12)
    rep.raise_for_status()
    return openalex(r,rep.json()),'OpenAlex'

def attach(r,a,provider):
    r.update(hasAbstract=True,abstractSource=provider,abstractDigest=hashlib.sha256(a.encode()).hexdigest())
    # Preserve the evidence flag of an existing title-only classification.

def fill(rows,originals,limit=120,seconds=480):
    started=time.monotonic()
    today=str(dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date())
    found=Counter()
    blocked=set()
    candidates=[r for r in rows if not r.get('hasAbstract') and r['url'] not in originals and (nc_code(r.get('abstractUrl') or r['url']) or r['url'].startswith('https://doi.org/'))]
    candidates.sort(key=lambda r:(r.get('abstractChecked',''),not r['cn']))
    attempts=0
    for r in candidates:
        if attempts>=limit or time.monotonic()-started>seconds:break
        if r['cn'] in blocked or r.get('abstractChecked')==today:continue
        attempts+=1
        time.sleep(.85)
        r['abstractChecked']=today
        try:
            a,provider=lookup(r)
        except (OSError,requests.RequestException,ValueError,TypeError,AttributeError) as e:
            if getattr(e,'code',None) in (429,403) or getattr(getattr(e,'response',None),'status_code',None) in (429,403):
                blocked.add(r['cn'])
            continue
        if a:
            originals[r['url']]=a
            attach(r,a,provider)
            found[provider]+=1
    print('Original abstract checks',attempts,'new',dict(found))
    return sum(found.values())
