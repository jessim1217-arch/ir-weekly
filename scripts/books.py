"""Publisher-level book discovery and review. No chapters or retailer URLs."""
import datetime as dt
import json
import re
import time
import hashlib
from pathlib import Path
from urllib.parse import urlsplit
from collections import Counter
import requests
from bs4 import BeautifulSoup
from collect import day, load, save
from briefing import write

# Publisher name in Crossref, prefix, Chinese label, accepted book detail paths.
PRESSES = {
    'Princeton University Press': ('10.1515','普林斯顿大学出版社',{'press.princeton.edu':r'/books/[^/]+/\d{13}/[^/]+'}),
    'Cambridge University Press': ('10.1017','剑桥大学出版社',{'www.cambridge.org':r'/core/(?:books/|elements/|product/identifier/).+'}),
    'Oxford University Press': ('10.1093','牛津大学出版社',{'academic.oup.com':r'/(?:book|edited-volume)/\d+/?','global.oup.com':r'/academic/product/.+'}),
    'Cornell University Press': ('10.1515','康奈尔大学出版社',{'cornellpress.cornell.edu':r'/book/\d{13}/.+','www.cornellpress.cornell.edu':r'/book/\d{13}/.+'}),
    'Stanford University Press': ('10.1515','斯坦福大学出版社',{'www.sup.org':r'/books/[^/]+/[^/]+/?','sup.org':r'/books/[^/]+/[^/]+/?'}),
    'Columbia University Press': ('10.7312','哥伦比亚大学出版社',{'cup.columbia.edu':r'/book/[^/]+/\d{13}/?'}),
    'Harvard University Press': ('10.4159','哈佛大学出版社',{'www.hup.harvard.edu':r'/books/\d{13}.*'}),
    'Yale University Press': ('10.12987','耶鲁大学出版社',{'yalebooks.yale.edu':r'/book/\d{13}/.+'}),
    'The MIT Press': ('10.7551','麻省理工学院出版社',{'direct.mit.edu':r'/books/book/\d+/.+','mitpress.mit.edu':r'/\d{13}/.+'}),
    'Routledge': ('10.4324','劳特利奇出版社',{'www.routledge.com':r'/.+/p/book/\d{13}/?','www.taylorfrancis.com':r'/books/.+'}),
    'De Gruyter': ('10.1515','德古意特出版社',{'www.degruyterbrill.com':r'/document/doi/10\.1515/[^/]+/html'}),
}
SUBJECTS={
    '国际关系史':r'cold war|world wars?|diplomatic history|international history|postwar|interwar|ottoman empire|decolonization|korean war|colonialism|world order in britain',
    '国家安全':r'(?:national|international|global|european|regional|asian|maritime|energy|human) security|security stud\w*|strategic studies|intelligence (?:agenc\w*|studies)|military|deterrence|defen[cs]e policy|arms control|nonproliferation|geostrateg\w*|nato|warfare|armed conflict\w*|civil war\w*|counterterrorism|terrorism|nuclear order|hybrid war',
    '国际政治经济学':r'political economy|economic statecraft|economic security|trade war\w*|international trade|geoeconom\w*|sanctions|oil wars|chip war|globali[sz]ation',
    '国际关系':r'international relations|world (?:order|politics)|global (?:governance|politics|order)|foreign polic\w*|international behavio\w*|geopolitic\w*|diploma(?:cy|tic|ts?)|multilateralis\w*|statecraft|great power\w*|power transition|united nations|international (?:law|criminal law|organizations?|politics)|peacemaking|peacebuilding|peace process|peacekeeping|alliances?|(?:us|china|russia|european|american|japan|indian) relations|forced migration|conflict resolution|war and peace|conflicts in africa',
    '政治学':r'political (?:science|institutions?|parties|party|power|representation|leadership|theory|thought|control|freedom|philosophy|violence|regimes?|systems?|participation|behavior|behaviour|polarization)|comparative politics|electoral|elections?|autocra\w*|authoritarian\w*|democrac\w*|democrati[sz]\w*|populism|parliament\w*|voting|governance|party politics|public policy|dictators?|nationalism|(?:american|chinese|european|russian|indian|african) politics'
}
QUEUE=Path('dot/books.json')
def catalog():
    return load('books',dict(items=[],status={}))
def store(db):
    db['publishers']={k:v[1] for k,v in PRESSES.items()}
    db['subjects']=list(SUBJECTS)
    db['items'].sort(key=lambda x:(x['date'],x['doi']),reverse=True)
    save('books','bookCatalog',db)
def queue():
    return json.loads(QUEUE.read_bytes()) if QUEUE.exists() else {}
def valid_url(source,url):
    if not isinstance(url,str) or not re.fullmatch(r'https://[^\s<>"\\?#]+',url):return False
    try:
        z=urlsplit(url)
        pattern=PRESSES[source][2].get(z.netloc)
        return bool(pattern and re.fullmatch(pattern,z.path) and '..' not in z.path and '%' not in z.netloc)
    except (KeyError,ValueError):return False
def norm(s):
    return re.sub(r'[\W_]','',s.casefold())
def date_ok(value):
    try:return len(value)==10 and dt.date.fromisoformat(value).isoformat()==value and value<=day
    except (ValueError,TypeError):return False
def parse(x,filter_subject=True):
    if x.get('type') not in ('monograph','book','edited-book'):return
    source=x.get('publisher','')
    if source.startswith('Oxford University Press'):source='Oxford University Press'
    if source not in PRESSES:return
    doi=x.get('DOI','').lower()
    if not doi.startswith(PRESSES[source][0]+'/') or not re.fullmatch(r'10\.\d+/[\w./-]+',doi):return
    parts=x.get('published',{}).get('date-parts',[[]])[0]
    if len(parts)!=3:return
    try:date=str(dt.date(*parts))
    except (ValueError,TypeError):return
    if not date_ok(date):return
    title=': '.join(s.strip() for s in (x.get('title') or [])+(x.get('subtitle') or []) if s.strip())
    title=' '.join(BeautifulSoup(title,'html.parser').stripped_strings) if '<' in title else title
    subjects=[k for k,p in SUBJECTS.items() if re.search(r'\b(?:'+p+r')\b',title,re.I)]
    if not title or (filter_subject and not subjects):return
    authors=', '.join(' '.join(filter(bool,[i.get('given'),i.get('family') or i.get('name')])) for i in x.get('author') or x.get('editor') or []).strip()
    authors=', '.join(name for name in authors.split(', ') if not re.fullmatch(r'[\d -]{10,}',name))
    isbn=[s.replace('-','') for s in x.get('ISBN',[]) if re.fullmatch(r'97[89]\d{10}',s.replace('-',''))]
    if not isbn or not authors:return
    url=x.get('resource',{}).get('primary',{}).get('URL','')
    return dict(doi=doi,isbn=isbn,source=source,title=title,author=authors,subjects=subjects[:2],date=date,
                url=url if valid_url(source,url) else '',seen=day)

def discover(prefix,start):
    # Bound the query by date. Split large results instead of dropping the tail.
    def window(a,b):
        params={'filter':f'type:monograph,type:book,type:edited-book,from-pub-date:{a},until-pub-date:{b}',
                'rows':1000,'cursor':'*',
                'select':'DOI,title,subtitle,ISBN,author,editor,resource,published,publisher,type'}
        results={}
        for page in range(100):
            data=read_page(params)
            for entry in data['items']:results[entry['DOI']]=entry
            if len(results)>=data['total-results']:return list(results.values())
            if not data['items'] or not data.get('next-cursor') or params['cursor']==data['next-cursor']:break
            params['cursor']=data['next-cursor']
        if a>=b:raise ValueError('Book catalog truncated')
        m=a+(b-a)//2
        return window(a,m)+window(m+dt.timedelta(days=1),b)
    def read_page(params):
        for attempt in range(3):
            time.sleep([2,8,22][attempt])
            try:
                response=requests.get(f'https://api.crossref.org/prefixes/{prefix}/works',params=params,timeout=35)
                response.raise_for_status()
                data=response.json()['message']
                if not isinstance(data.get('items'),list):raise ValueError('Invalid catalog')
                return data
            except (requests.RequestException,ValueError,KeyError):
                if attempt==2:raise
    return window(dt.date.fromisoformat(start),dt.date.fromisoformat(day))

def collect(fetch=discover,start_date=None):
    db=catalog()
    candidates=queue()
    known=db['items']+list(candidates.values())
    dois={r['doi'] for r in known}
    isbn={i for r in known for i in r['isbn']}
    works={(r['source'],norm(r['title']),norm(r['author'])) for r in known}
    stats=db.setdefault('status',{})
    for prefix in dict.fromkeys(v[0] for v in PRESSES.values()):
        status=stats.setdefault(prefix,{})
        start=start_date or str(max(dt.date(2025,1,1),dt.date.fromisoformat(status.get('checked','2025-02-01'))-dt.timedelta(days=31)))
        try:
            entries=fetch(prefix,start)
            counts=Counter()
            for item in entries:
                r=parse(item)
                if not r or r['date']<start:continue
                counts[r['source']]+=1
                work=(r['source'],norm(r['title']),norm(r['author']))
                if r['doi'] in dois or isbn.intersection(r['isbn']) or work in works:continue
                candidates[r['doi']]=r
                dois.add(r['doi']);isbn.update(r['isbn']);works.add(work)
            stats[prefix]=dict(checked=day,ok=True,matched=dict(counts))
        except (requests.RequestException,KeyError,TypeError,ValueError) as e:
            print('::warning::Book metadata unavailable',prefix,type(e).__name__)
            status.update(ok=False,attempt=day)
    db['checked']=day
    store(db)
    write(QUEUE,candidates)
    print('Book candidates',len(candidates),'prefixes checked',sum(v['ok'] for v in stats.values()))
    if not any(v['ok'] for v in stats.values()):raise SystemExit('No book catalogs available')

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--backfill',action='store_true')
    collect(start_date='2025-01-01' if parser.parse_args().backfill else None)
