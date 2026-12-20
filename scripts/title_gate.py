"""Keep public metadata outside the site until both title languages are ready."""
import json
import re
import sys
from pathlib import Path

import titles
from collect import load, save

QUEUE = Path('dot/pending-titles.json')

def valid(title, other):
    return (isinstance(other, str) and title.strip() != other.strip()
            and titles.valid(other.strip(), bool(re.search('[一-龥]', title)))
            and not re.fullmatch(r'[【（\[]?(译名待补|待翻译|翻译中|暂无译名)[】）\]]?', other.strip()))

def restore(papers, feeds):
    if not QUEUE.exists():
        return
    pending = json.loads(QUEUE.read_bytes())
    for key, rows, sort in [('papers', papers, 'month'), ('items', feeds['items'], 'date')]:
        if not pending[key]:
            continue
        for r in pending[key]:
            r['_awaitTitle'] = True
        seen = {r['url'] for r in rows}
        rows[:0] = [r for r in pending[key] if r['url'] not in seen]
        rows.sort(key=lambda r: r.get(sort, ''), reverse=True)

def stage(papers, feeds, names):
    pending = {}
    for key, rows in [('papers', papers), ('items', feeds['items'])]:
        ready, waiting = [], []
        for r in rows:
            r.pop('_awaitTitle', None)
            (ready if valid(r['title'], names.get(r['url'])) else waiting).append(r)
        rows[:] = ready
        pending[key] = waiting
    QUEUE.write_text(json.dumps(pending, ensure_ascii=False, indent=1)+'\n', encoding='utf8')
    print('Waiting for alternate titles:', sum(map(len, pending.values())))

if __name__ == '__main__':
    papers, feeds = load('year-data', []), load('feeds', {})
    restore(papers, feeds)
    if sys.argv[1] == 'stage':
        from index_review import check
        names=load('titles', {})
        check(feeds['items'],names,load('language',{}))
        stage(papers, feeds, names)
        titles.save(names)
    else:
        assert sys.argv[1] == 'restore'
    save('year-data','yearData',papers)
    save('feeds','feeds',feeds)
