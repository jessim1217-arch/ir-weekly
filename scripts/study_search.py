"""Use verified article matches for an optional second look at title-only studies."""
from academic import *
from urllib.parse import urlsplit,unquote
import random
from collect import sources

def institute(r):
    if r.get("kind")=="think":return urlsplit(sources[r["source"]][0]).hostname.removeprefix("www.")

def query_title(r):
    return r["title"].rsplit(" - ",1)[0] if institute(r) else r["title"]
from html import unescape
from bs4 import BeautifulSoup

def clean(v):
    return ' '.join(BeautifulSoup(str(v or ''),'html.parser').stripped_strings)

def compact(s):
    return re.sub(r'[\W_]','',unescape(s).casefold())

def match(r,item):
    url=item.get('url','')
    if not isinstance(url,str) or not url.startswith('https://'):return
    try:host=urlsplit(url).hostname
    except ValueError:return
    if not host:return
    valid=('tandfonline.com','sciencedirect.com','oup.com','cambridge.org','sagepub.com','wiley.com','springer.com','elsevier.com','researchgate.net','repec.org','ssrn.com','semanticscholar.org','cnki.net','cnki.com.cn','wanfangdata.com.cn','ncpssd.cn','ncpssd.org','edu.cn','cass.cn','cqvip.com','pku.edu.cn','jstor.org','kluwerlawonline.com','mit.edu','foreignaffairs.com','journals.uchicago.edu','tandf.co.uk','thebulletin.org','doi.org')
    site=institute(r)
    if site:valid=(site,)
    if not any(host==h or host.endswith('.'+h) for h in valid):return
    name=compact(query_title(r))
    found=compact(clean(item.get('title')))
    doi=r['url'].lower().removeprefix('https://doi.org/')
    same='doi.org/' in r['url'] and bool(re.search(r'/'+re.escape(doi)+r'(?=$|[/?#])',unquote(url).lower()))
    if site:same=r['url'].rstrip('/')==url.rstrip('/')
    if not same and (len(name)<(8 if site else 12 if r.get('cn') else 32) or name not in found):return
    snippet=clean(item.get('summary'))
    page=clean(item.get('content'))
    # Restrict the input to the matched article. Never use an entire index or references.
    chunks=re.split(r'(?i)\b(?:references|related articles|bibliography|cited by|recommended articles)\b|参考文献|相关文章|相似文献',page,maxsplit=1)[0]
    marker=re.search(r'(?i)\babstract\b|摘\s*要[：: ]',chunks)
    if marker and name[:36] in compact(chunks[:marker.start()]):snippet=chunks[marker.end():].strip()[:2000]
    if len(compact(snippet).replace(name,''))<(65 if r.get('cn') else 150):return
    if not re.search(r'[一-龥]{4}|[A-Za-z]{3,} [A-Za-z]{3,}',snippet):return
    return snippet[:2000],host

def search(client,r):
    child=copy.copy(client)
    child.left=6000
    child.opener=provider.urllib.request.build_opener(provider.Direct)
    q=query_title(r).strip().replace('"',' ')
    if institute(r):q='site:'+institute(r)+' '+q
    out=child.request('v1/tools/search',{'query':q[:128],'count':6,'need_content':True},6000)
    results=out.get('results')
    if not isinstance(results,list):return False,None
    matches=[m for item in results if isinstance(item,dict) and (m:=match(r,item))]
    return True,max(matches,key=lambda m:len(m[0]),default=None)

def run_search(client,limit):
    papers=load('year-data',[])
    feeds=load('feeds',{})
    candidates=[r for r in papers if not r['hasAbstract'] and r.get('study') and r['study']['kind']!=1 and not r['study'].get('searched') and not all(r['study']['dims'])]
    if sys.argv[2]=='review':
        candidates.extend(r for r in feeds['items'] if r['kind']=='think' and r.get('study') and r['study']['kind']!=1 and not r['study'].get('searched') and (not r['study']['dims'][4] or not r['study']['dims'][0]))
    random.Random(26).shuffle(candidates)
    found={}
    print('Academic search queue',len(candidates),flush=True)
    start=time.monotonic()
    try:
        with ThreadPoolExecutor(12) as pool:
            for pos in range(0,min(limit,len(candidates)),36):
                if client.left<600000 or time.monotonic()-start>1550:break
                group=candidates[pos:min(pos+36,limit)]
                client.left-=6000*len(group)
                for r,job in zip(group,[pool.submit(search,client,r) for r in group]):
                    ok,candidate=job.result()
                    if not ok:continue
                    client.counts['search']+=1
                    if candidate:found[r['url']]=candidate
                    else:r['study']['searched']=True
                print('Academic search',client.counts['search'],'matched',len(found),flush=True)
                if pos>=36 and (client.counts['search']<pos/2 or len(found)<client.counts['search']*.08):break
            todo=[(r,found[r['url']][0],r['study']['key']) for r in candidates if r['url'] in found]
            gains=[0]*5
            queue=list(batches(todo,6 if sys.argv[2]=='review' else 14))
            while queue and client.left>=175000:
                jobs=[]
                count=min(12,len(queue),client.left//175000)
                for group,body in queue[:count]:
                    client.left-=175000
                    jobs.append((group,pool.submit(ask,client,body.replace('可用摘要','同题公开检索片段（只使用本论文的直接信息，不使用其他文献）'))))
                queue=queue[count:]
                for group,job in jobs:
                    results,refund,digests=job.result()
                    client.left+=refund
                    client.counts['digest']+=digests
                    parsed=[v for row in results if (v:=decode(row,group))]
                    counts=Counter(n for n,d in parsed)
                    for n,d in parsed:
                        if counts[n]!=1:continue
                        r=group[n-1][0]
                        s=r['study'];s['searched']=True
                        if d['kind']==1:continue
                        for i,labels in enumerate(d['dims']):
                            if not labels or (i<3 and s['dims'][i]):continue
                            new=[x for x in labels if x not in s['dims'][i]]
                            if not new:continue
                            s['dims'][i].extend(new)
                            s['sourceHost']=found[r['url']][1]
                            gains[i]+=1
                        if s['dims'][4]:s['kind']=0
                        elif s['dims'][3]:s['kind']=3
            print('Academic search gains',gains,'matched',len(found),flush=True)
    finally:
        save('year-data','yearData',papers)
        save('feeds','feeds',feeds)

if __name__=='__main__':
    if sys.argv[1]=='reserve':provider.reserve(1000000 if sys.argv[2]=='pilot' else 3500000 if sys.argv[2]=='review' else 19000000)
    else:
        client=provider.DeepSeek()
        try:run_search(client,72 if sys.argv[2]=='pilot' else 300 if sys.argv[2]=='review' else 3000)
        finally:client.finish()
