import datetime as dt
import unittest
from unittest.mock import patch
import requests
import books as b
import book_review as review
from production import digest,zh

class Books(unittest.TestCase):
    def setUp(self):
        self.raw=dict(type='monograph',publisher='Oxford University PressOxford',
                DOI='10.1093/9780197857472.001.0001',ISBN=['9780197857472'],title=['Open Secrets'],
                subtitle=['Power and Influence in Proxy Alliances'],author=[{'given':'Erica D','family':'Lonergan'}],
                published={'date-parts':[[2026,12,15]]},resource={'primary':{'URL':'https://academic.oup.com/book/63829'}})
        self.row=b.parse(self.raw)
        self.db={'items':[]}
        self.pending={self.row['doi']:self.row}
        self.x=review.book_jobs(self.pending,set(),digest)[0]
        self.y=dict(status='verified',publisherPage=self.row['url'],date='2026-12-15',edition='在线出版',subjects=['国际关系'],
                    translation='公开的秘密',summary='此处文字来自测试样本，用于检查书籍摘要的长度和处理流程。'*3,basis='出版社书介')
    def test_metadata(self):
        self.assertIsNone(b.parse(dict(self.raw,type='book-chapter')))
        self.assertIsNone(b.parse(dict(self.raw,title=['Geometry'],subtitle=[])))
        self.assertIsNone(b.parse(dict(self.raw,published={'date-parts':[[2099,1,1]]})))
        self.assertIsNone(b.parse(dict(self.raw,published={'date-parts':[[2025]]})))
    def test_publisher(self):
        for u in ['https://evil.invalid/book/63829','https://academic.oup.com.evil.com/book/63829',
                  'https://academic.oup.com/book/63829/chapter/12','https://academic.oup.com/book/1?next=other']:
            self.assertFalse(b.valid_url(self.row['source'],u))
        self.assertTrue(b.valid_url('Oxford University Press','https://academic.oup.com/edited-volume/59634'))
    def test_batch(self):
        self.assertEqual(review.book_jobs(self.pending,{self.x['url']},digest),[])
        review.review(self.db,self.pending,self.x,self.y,zh)
        self.assertFalse(self.pending)
        self.assertEqual(self.db['items'][0]['provider'],'Dot')
    def test_not_published(self):
        for y in [dict(self.y,date='2099-01-01'),dict(self.y,publisherPage='https://academic.oup.com/book/8888'),
                  dict(self.y,status='unavailable'),dict(self.y,subjects=['无效']),dict(self.y,status='forthcoming',date='2099-01-01')]:
            self.assertEqual(review.review(self.db,self.pending,self.x,y,zh),[])
        self.assertFalse(self.db['items'])
        self.assertFalse(review.book_jobs(self.pending,set(),digest))
    def test_partial(self):
        self.y['summary']='<script>无效</script>'
        self.assertEqual(review.review(self.db,self.pending,self.x,self.y,zh),['bookSummary'])
        self.assertFalse(self.db['items'])
    def test_history(self):
        db={'items':[self.row],'status':{}}
        pending={}
        def fetch(prefix,start):
            if prefix=='10.1093':return [self.raw,dict(self.raw,DOI='10.1093/reprint')]
            if prefix=='10.1017':raise requests.Timeout()
            return []
        with patch.object(b,'catalog',return_value=db),patch.object(b,'queue',return_value=pending),patch.object(b,'store'),patch.object(b,'write'):
            b.collect(fetch,'2025-01-01')
        self.assertFalse(pending)
        self.assertFalse(db['status']['10.1017']['ok'])
        self.assertEqual(len(db['items']),1)
    def test_paged_catalog(self):
        with patch.object(b.requests,'get') as get,patch.object(b.time,'sleep'):
            get.return_value.json.side_effect=[
                {'message':{'items':[self.raw],'total-results':2,'next-cursor':'page2'}},
                {'message':{'items':[dict(self.raw,DOI='10.1093/another')],'total-results':2}}]
            self.assertEqual(len(b.discover('10.1093',b.day)),2)
            self.assertEqual(get.call_count,2)
    def test_short_title_and_print_isbn(self):
        self.row.update(source='The MIT Press',title='Epic Fail: How Hacktivists Expose Democracy’s Flaws',isbn=['9780262056441'],url='')
        self.x['title']=self.row['title']
        for slug in ('epic-failure','epic-fail'):
            self.y['publisherPage']='https://mitpress.mit.edu/9780262056427/'+slug+'/'
            review.review(self.db,self.pending,self.x,self.y,zh)
            self.assertEqual(len(self.db['items']),int(slug=='epic-fail'))

