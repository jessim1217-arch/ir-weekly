"""Public weekly facts for scheduled delivery. No provider calls or private archive access."""
import datetime as dt, json, re, hashlib
from collections import Counter
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
DOCS=BASE/'docs'
TZ=dt.timezone(dt.timedelta(hours=8))
def load(name):
    return json.loads((DOCS/(name+'.js')).read_text('utf8').split('=',1)[1].strip().rstrip(';'))
def write(path,x):
    path.write_text(json.dumps(x,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
def group(r):
    return r.get('kind') or ('cn' if r['cn'] else 'en')
def published(r):
    if r.get('estimated') or r.get('basis')=='收录日期':return ''
    if r.get('date'):return r['date']
    match=re.search(r'(20\d\d)-(\d{1,2})-(\d{1,2})\b',r.get('basis',''))
    if match:
        try:return str(dt.date(*map(int,match.groups())))
        except ValueError:pass
    return ''
def material(r,language):
    url=r['url']
    row={'group':group(r),'source':r['source'],'title':r['title'],'url':url}
    v=language.get(url,{})
    if re.fullmatch(r'https://creativecommons.org/licenses/by(-nc)?/4.0/?',v.get('license') or '') and v.get('original'):
        row.update(original=v['original'],license=v['license'],author=r.get('author',''))
    row['id']=hashlib.sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()[:20]
    return row
def count(rows):
    c=Counter(map(group,rows))
    return {k:c[k] for k in ('cn','en','think','news')}
def build():
    now=dt.datetime.now(TZ)
    start=str(now.date()-dt.timedelta(days=6))
    end=str(now.date())
    queue=BASE/'dot/pending-titles.json'
    waiting=sum(map(len,json.loads(queue.read_bytes()).values())) if queue.exists() else 0
    papers=load('year-data')
    feeds=load('feeds')
    items=papers+feeds['items']
    health=load('health')
    language=load('language')
    titles=load('titles')
    first=[r for r in items if start<=r.get('seen','')<=end]
    recent=[r for r in items if start<=published(r)<=end]
    facts={'generatedBeijing':now.isoformat(timespec='minutes'),'start':start,'end':end,
           'firstIndexed':count(first),'published':count(recent),
           'coverageNote':'收录按首次入库日统计，可能含历史补录。旧记录没有入库日的不计入收录。发表只计明确到日的记录，期号推算、收录日代替发布日期的除外。',
           'unknownFirstSeen':count([r for r in items if not r.get('seen')]),
           'journalCheck':health['day'],'newsCheck':feeds.get('newsTime'),
           'thinkCheck':max((v[0] for s,v in feeds['status'].items() if s not in feeds['newsMedia']),default=None),
           'zeroOrFailedJournals':[s for s,n in health['counts'].items() if n<=0],
           'zeroOrFailedFeeds':[s for s,v in feeds['status'].items() if v[1]<=0],
           'manualSearchAll':sum(bool(r.get('directUnavailable') and not r.get('articleEntry')) for r in papers),
           'issueLinks':sum(bool(r.get('directUnavailable') and r.get('articleEntry')) for r in papers),
           'pendingTitles':waiting,
           'missingTitlesAll':waiting+sum(not titles.get(r['url']) for r in items),
           'missingAcademicAnalysisAll':sum(not r.get('study') for r in items if group(r)!='news'),
           'topics':{},'reading':[]}
    bookfile=DOCS/'books.js'
    if bookfile.exists():
        catalog=load('books')
        entries=catalog['items']
        facts['books']={'checked':catalog.get('checked'),'total':len(entries),
                        'firstIndexed':sum(start<=b.get('seen','')<=end for b in entries),
                        'published':sum(start<=b['date']<=end for b in entries),
                        'failedPrefixes':[k for k,v in catalog['status'].items() if not v['ok']],
                        'pending':len(load('bookpending')) if (DOCS/'bookpending.js').exists() else 0}
    progress=json.loads((DOCS/'progress.json').read_text('utf8'))
    facts['abstractQueueAtLastCheckpoint']={k:progress.get(k) for k in ['total','translated','updated']}
    facts['originalAbstracts']={k:sum(bool(r.get('hasAbstract')) for r in papers if group(r)==k) for k in ('cn','en')}
    for k in ('cn','en','think','news'):
        active=[r for r in recent if group(r)==k]
        def labels(r):
            return r['study']['dims'][0] if r.get('study') else r['tags'][0]
        facts['topics'][k]=Counter(t for r in active for t in labels(r)).most_common(6)
        pool=active+[r for r in first if group(r)==k and not start<=published(r)<=end]
        if k in ('think','news'):pool=[r for r in pool if labels(r)]
        picked=set()
        for r in sorted(pool,key=lambda x:(start<=published(x)<=end,bool(language.get(x['url'],{}).get('original')),published(x)),reverse=True):
            if r['source'] in picked or r.get('directUnavailable') or r.get('study',{}).get('kind')==1:continue
            if group(r)=='en' and not (r.get('directUrl') or r['url'].startswith('https://doi.org/')):continue
            picked.add(r['source'])
            facts['reading'].append(dict(group=k,source=r['source'],title=r['title'],alternate=titles.get(r['url']),published=published(r),indexed=r.get('seen'),topics=labels(r),url=r.get('directUrl') or r['url']))
            if len(picked)>=6:break
    write(DOCS/'weekly.json',facts)
    lines=['# IR Weekly · 最近七天',f"{start} 至 {end}（北京时间）",'',
           '| 类别 | 新收录（含补录） | 可确认在本期发表 |','|---|---:|---:|']
    groups={'cn':'中文期刊','en':'外文期刊','think':'智库','news':'新闻'}
    for k,name in groups.items():
        lines.append(f"| {name} | {facts['firstIndexed'][k]} | {facts['published'][k]} |")
    lines.extend(['',facts['coverageNote'],'','首次部署之前的存量题录缺少完整的收录日期。零条表示未记录到相应数据。智库和新闻按题录统计，可能包含活动或索引页。'])
    for k,name in groups.items():
        lines+=['','## '+name,'']
        if facts['topics'][k]:
            lines+=['按发表日统计，议题可以重叠。'+'、'.join(f'{t} {n} 条' for t,n in facts['topics'][k]),'']
        for x in facts['reading']:
            if x['group']!=k:continue
            title=x['title'] if re.search('[一-龥]',x['title']) else x['alternate'] or x['title']
            title=re.sub(r'[<>\[\]]','',title)
            if not x['url'].startswith(('https://','http://')):continue
            url=x['url'].replace(')','%29').replace('(','%28').replace(' ','%20')
            when=x['published'] or '收录于 '+x['indexed']
            lines.append(f"- [{title}]({url}) · {x['source']} · {when}")
    if 'books' in facts:
        info=facts['books']
        lines+=['','## 学术书籍','',f"已核实 {info['total']} 本，本周入库 {info['firstIndexed']} 本，按出版日计算本周出版 {info['published']} 本。另有 {info['pending']} 条候选书目待核。"]
    lines+=['','## 数据状态','',f"期刊核对日 {health['day']}，智库核对日 {facts['thinkCheck']}，新闻采集时间 {facts['newsCheck']}。",
            f"全库待补译题名 {facts['missingTitlesAll']} 条，待分类学术和智库记录 {facts['missingAcademicAnalysisAll']} 条，可定位至期刊目录 {facts['issueLinks']} 条，仅可手动检索的外文期刊记录 {facts['manualSearchAll']} 条。"]
    counts=facts['originalAbstracts']
    lines+=['',f"原摘要归档：中文 {counts['cn']} 篇，外文 {counts['en']} 篇。外文已译 {progress.get('translated',0)} 篇。归档数量含个人阅读版，公开展示范围受原站可用性及许可限制。"]
    (DOCS/'weekly.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
if __name__=='__main__':build()
