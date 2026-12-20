import unittest
from index_review import consolidate,navigation

class IndexReviewTests(unittest.TestCase):
    def test_repeat(self):
        row=dict(source='Example',title='Two records for the same long title',kind='think',basis='新闻索引',url='first')
        second=dict(row,url='second',directUrl='https://example.org/a')
        items=[row,second,dict(row,url='third',source='Other')]
        review=[]
        names={'first':'同一题名'}
        consolidate(items,names,{},review)
        self.assertEqual(len(items),2)
        self.assertEqual(names['second'],'同一题名')
        self.assertEqual(second['aliases'],['first'])
        items.append(dict(row))
        consolidate(items,names,{},review)
        self.assertEqual(len(items),2)
        self.assertEqual(len(review),1)
        items.append(dict(row,url='fourth',directUrl='https://example.org/b'))
        consolidate(items,names,{},review)
        self.assertEqual(len(items),3)

    def test_navigation(self):
        self.assertTrue(navigation(dict(basis='新闻索引',title='Register - Chatham House')))
        self.assertFalse(navigation(dict(basis='新闻索引',title='Register to vote in a polarized country')))
        self.assertFalse(navigation(dict(basis='发布日期',title='Our people')))
