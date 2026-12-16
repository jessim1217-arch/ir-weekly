import datetime,unittest
from unittest.mock import patch
from article_links import match_issue,resolve_status,refresh_dois

class ArticleLinks(unittest.TestCase):
    def test_routes(self):
        self.assertTrue(resolve_status(302,'https://example.org/articles/12'))
        self.assertFalse(resolve_status(302,'https://example.org/'))
        self.assertFalse(resolve_status(302,'https://bookshop.iseas.edu.sg/publication/8006'))
        for code in [404,410]:self.assertFalse(resolve_status(code,''))
        for code in [403,429,502]:self.assertIsNone(resolve_status(code,''))
        self.assertIsNone(resolve_status(302,'javascript:void(0)'))

    @patch('article_links.time.sleep')
    @patch('article_links.requests.Session')
    def test_recovery(self,session,sleep):
        result=session.return_value.__enter__.return_value.get.return_value.__enter__.return_value
        result.headers={'Location':'https://example.org/article'}
        today=datetime.date(2026,12,16)
        row=dict(url='https://doi.org/10.1234/test',seen=str(today))
        for code,blocked in [(404,True),(403,True),(302,False),(503,False)]:
            result.status_code=code
            refresh_dois([row],today)
            self.assertEqual(bool(row.get('directUnavailable')),blocked)

    def test_issue(self):
        doc='<section><h3><a href="/us/x">Power</a></h3><p><a href="/us/x">and policy</a></p><a href="/authors/a">A. B</a><a href="/authors/c">C. D</a></section>'
        r=dict(source='Foreign Affairs',issue='6',month='2026-11',title='Power. And Policy',author='A. B and C. D',url='old')
        for bad in [doc.replace('policy','politics'),doc.replace('C. D','C. E'),doc+doc.replace('/us/x','/us/y')]:
            self.assertEqual(match_issue([r],2026,6,bad),0)
        self.assertEqual(match_issue([r],2026,5,doc),0)
        self.assertEqual(match_issue([r],2026,6,doc),1)
        self.assertEqual(r['url'],'old')
        self.assertEqual(r['directUrl'],'https://www.foreignaffairs.com/us/x')
        self.assertEqual(r['ref'],'https://www.foreignaffairs.com/issues/2026/105/6')

if __name__=='__main__':unittest.main()

