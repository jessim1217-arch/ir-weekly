"""Treat the trial branch as untrusted data. Never import or execute branch code."""
import json,sys,re,os
from pathlib import Path
from collections import Counter
from briefing import DOCS,load

def require(ok,reason):
    if not ok:raise ValueError(reason)
def text(v,lo,hi):
    require(isinstance(v,str) and lo<=len(v.strip())<=hi and not re.search(r'[<>\x00]|https?://|sk-[\w.-]{12}',v),'invalid text')
def assess(batch,answer):
    require(set(answer)=={'batch','records'} and answer['batch']==batch['batch'],'wrong batch')
    records={r['id']:r for r in batch['records']}
    rows=answer['records']
    require(isinstance(rows,list) and Counter(r['id'] for r in rows)==Counter(records.keys()),'duplicate, missing or unknown record')
    for r in rows:
        source=records[r['id']]
        fields={'id','translation','topics','regions','countries'}
        if source.get('original'):fields.update(['abstractZh','summary'])
        require(set(r)==fields,'mismatched fields')
        target=r['translation']
        text(target,2,600)
        is_zh=lambda s:bool(re.search('[一-龥]',s))
        require(is_zh(target)!=is_zh(source['title']) and (is_zh(target) or re.search('[a-zA-Z]',target)),'translation language')
        for field in ['topics','regions','countries']:
            values=r[field]
            require(isinstance(values,list) and len(values)<=10,'invalid tags')
            for v in values:text(v,1,35)
            require(len(set(values))==len(values),'repeated tag')
        allowed=batch['newsTopics'] if source.get('group')=='news' else batch.get('academicTopics',batch['newsTopics'])
        require(set(r['topics']).issubset(allowed),'invalid topic')
        if 'original' in source:
            text(r['abstractZh'],max(24,len(source['original'])//7),len(source['original'])*2)
            text(r['summary'],12,200)
            require(is_zh(r['abstractZh']) and is_zh(r['summary']),'abstract language')
            require(set(re.findall(r'\b(?:19|20)\d{2}',source['original']))<=set(re.findall(r'\d{4}',r['abstractZh'])),'missing date')
    return records

def report(batch,answer):
    records=assess(batch,answer)
    titles=load('titles')
    papers={r['url']:r for r in load('year-data')+load('feeds')['items']}
    shared=compared=equal=0
    for r in answer['records']:
        url=records[r['id']]['url']
        original=papers[url]
        tags=original['study']['dims'][0] if original.get('study') else original['tags'][0]
        if tags or r['topics']:
            compared+=1
            shared+=bool(set(tags)&set(r['topics']))
        equal+=r['translation']==titles.get(url)
    return {'batch':batch['batch'],'validated':len(records),'abstracts':sum('original' in r for r in records.values()),
        'titlesExactMatch':equal,'topicOverlap':shared,'topicComparisons':compared,
        'editorialReviewRequired':True}
if __name__=='__main__':
    batch=json.loads((DOCS/'dot-trial.json').read_bytes())
    path=Path(sys.argv[1])
    require(path.stat().st_size<200000,'result too large')
    result=report(batch,json.loads(path.read_bytes()))
    print(json.dumps(result))
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf8') as f:
            print('## IR Weekly · Dot 测试\n',file=f)
            print('通过结构核对的条目',result['validated'],'，其中含摘要',result['abstracts'],'篇。',file=f)
            print('与原系统至少有一个共同议题的条目',result['topicOverlap'],'/',result['topicComparisons'],'。议题重合率不能替代人工质量评估。',file=f)

