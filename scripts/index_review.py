"""Separate navigational pages and duplicate index hits from publication."""
from pathlib import Path
import json,re

REVIEW=Path('dot/index-review.json')

def navigation(row):
    if row.get('basis')!='新闻索引':return False
    label=row['title'].strip()
    return bool(re.match(r'^[-–—]\s+',label) or re.fullmatch(
        r'(?:Student Subscription|Register|Upcoming events|Our people|Search publications|Homepage|RAND Congressional Relations)(?: - .+)?',label,re.I))

def consolidate(items, names, language, review):
    old={x['row']['url']:x for x in review}
    groups={}
    for r in items:
        u=r['url']
        if u in old:
            if old[u]['row']['title']==r['title']:continue
            del old[u]
        if navigation(r):
            old[u]=dict(reason='navigation',row=r)
        elif r.get('kind')=='think' and r.get('basis')=='新闻索引' and len(r['title'])>=26:
            groups.setdefault((r['source'],' '.join(r['title'].split()).casefold()),[]).append(r)
    def rank(r):
        v=language.get(r['url'],{})
        return (bool(r.get('directUrl')),bool(v.get('zh') or v.get('summary')),bool(r.get('study')),bool(names.get(r['url'])))
    for group in groups.values():
        if len(group)<2 or len({r['directUrl'] for r in group if r.get('directUrl')})>1:continue
        keep=max(group,key=rank)
        for r in group:
            if r is keep:continue
            aliases=keep.setdefault('aliases',[])
            for alias in [r['url'],*r.get('aliases',[])]:
                if alias not in aliases:aliases.append(alias)
            old[r['url']]=dict(reason='duplicate',canonical=keep['url'],row=r)
            if not names.get(keep['url']) and names.get(r['url']):names[keep['url']]=names[r['url']]
    items[:]=[r for r in items if r['url'] not in old]
    review[:]=list(old.values())

def check(items,names,language):
    review=json.loads(REVIEW.read_bytes()) if REVIEW.exists() else []
    consolidate(items,names,language,review)
    REVIEW.write_text(json.dumps(review,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
