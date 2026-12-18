"""Check publisher routing without downloading article bodies."""
import re,time,requests,unicodedata
from urllib.parse import urljoin,urlsplit,quote
from bs4 import BeautifulSoup
from zlib import crc32

def normalized(value):
    return ''.join(c for c in unicodedata.normalize('NFKD',value).casefold() if c.isalnum())

def fa_issue(year,number):
    return f'https://www.foreignaffairs.com/issues/{year}/{int(year)-1921}/{number}'

def match_issue(rows,year,number,html):
    """Use exact titles (including subtitles), bylines and issue. Keep the old ID for bookmarks."""
    issue=fa_issue(year,number)
    doc=BeautifulSoup(html,'html.parser')
    matches={}
    for a in doc.select('h3 a[href]'):
        link=urljoin(issue,a['href'])
        parts=urlsplit(link)
        if parts.scheme!='https' or parts.hostname!='www.foreignaffairs.com' or not parts.path.strip('/'):continue
        block=a.parent.parent
        title=' '.join(x.get_text(' ',strip=True) for x in block.select('a[href]') if x['href']==a['href'])
        author=' '.join(x.get_text(' ',strip=True) for x in block.select('a[href^="/authors/"]'))
        if title and author:
            matches.setdefault((normalized(title),normalized(author)),set()).add(link)
    count=0
    for r in rows:
        if r['source']!='Foreign Affairs' or r['month'][:4]!=str(year) or str(r['issue'])!=str(number):continue
        key=(normalized(r['title']),normalized(re.sub(r'\band\b',' ',r['author'],flags=re.I)))
        urls=matches.get(key,set())
        if len(urls)==1:
            r.update(directUrl=next(iter(urls)),ref=issue)
            count+=1
    return count

def refresh_issues(rows,get):
    pending={(r['month'][:4],r['issue']) for r in rows if r['source']=='Foreign Affairs' and not r.get('directUrl') and r.get('issue')}
    for year,number in sorted(pending):
        try:
            match_issue(rows,year,number,get(fa_issue(year,number)))
        except requests.RequestException:
            print('Issue lookup deferred',year,number)
        time.sleep(1)

def is_issue_page(location):
    return bool(re.fullmatch(r'https?://bookshop\.iseas\.edu\.sg/publication/\d+/?',location))

def issue_abstracts(rows,location,html):
    """Match an ISEAS abstract to the complete title inside its issue."""
    doc=BeautifulSoup(html,'html.parser')
    found={}
    for section in doc.select('li'):
        label=section.select_one('span.me-2')
        abstract=section.select_one('[id^="abstract-cid"]')
        if label and abstract:
            name=re.sub(r'^\d+\.\s*','',label.get_text(' ',strip=True)).split(', by')[0]
            pdf=section.select_one('a[href="/component/get/'+abstract['id'][12:]+'"]') if re.fullmatch(r'abstract-cid\d+',abstract['id']) else None
            found.setdefault(normalized(name),[]).append((abstract.get_text(' ',strip=True),name,pdf))
    result={}
    for r in rows:
        if r.get('ref')!=location:continue
        candidates=found.get(normalized(r['title']),[])
        if len(candidates)==1 and len(candidates[0][0])>80:
            text,name,pdf=candidates[0]
            if is_issue_page(location):
                r['articleEntry']=location+'#:~:text='+quote(name,safe='').replace('-','%2D')
                if pdf:
                    r['directUrl']=urljoin(location,pdf['href'])
                    r.pop('directUnavailable',None)
            result[r['url']]=text
            r['hasAbstract']=True
    return result

def resolve_status(code,location):
    # A paywall, a temporary service fault or an automated-access block
    # does not establish that a DOI is broken.
    if code in (404,410) or is_issue_page(location):return False
    if code in (301,302,303,307,308):
        target=urlsplit(location)
        if target.scheme in ('http','https') and target.hostname and target.hostname!='doi.org':
            return bool(target.path.strip('/') or target.query)
    return None

def refresh_dois(rows,today):
    # Check newly discovered records immediately and rotate older records quarterly.
    week=today.toordinal()//7
    with requests.Session() as http:
        for r in rows:
            url=r['url']
            if not url.startswith('https://doi.org/'):continue
            if not (r.get('directUnavailable') or r.get('seen')==str(today) or crc32(url.encode())%13==week%13):continue
            time.sleep(.35)
            try:
                with http.get(url,stream=True,allow_redirects=False,timeout=8) as response:
                    if response.status_code==429:break
                    location=response.headers.get('Location','')
                    result=resolve_status(response.status_code,location)
                    if is_issue_page(location):r['ref']=location
            except (requests.RequestException,ValueError):continue
            if result is True:r.pop('directUnavailable',None)
            elif result is False:r['directUnavailable']=True

