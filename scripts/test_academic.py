"""Offline checks. No credentials or network access needed."""
import unittest
from academic import apply,decode,title_check,countries
from study_search import match

class ClassificationTest(unittest.TestCase):
    def setUp(self):
        self.r={'title':'中美气候外交与非盟合作','url':'https://doi.org/10.1234/paper','cn':True}
        self.group=[(self.r,'采用案例研究。','key')]
        self.row=[1,'外交政策|气候与环境|外交政策|其他','国际合作','案例研究=案例研究|定量分析=回归分析','非洲','US=中美|CN=中美|AU=非盟|JP=日本',0]

    def test_anchors(self):
        _,s=decode(self.row,self.group)
        self.assertEqual(s['dims'],[['外交政策','气候与环境'],['国际合作'],['案例研究'],['非洲','北美','东亚'],['美国','中国']])
        self.assertNotIn('案例研究。',str(s))

    def test_ambiguous_response(self):
        apply(self.group,[self.row,self.row])
        self.assertNotIn('study',self.r)
        for row in [[],[3]+self.row[1:],self.row[:-1],['bad']+self.row[1:]]:
            self.assertIsNone(decode(row,self.group))

    def test_gaps_and_geography(self):
        self.row[3:6]=['','','']
        apply(self.group,[self.row])
        title_check(self.r)
        title_check(self.r)
        dims=self.r['study']['dims']
        self.assertEqual(dims[2],[])
        self.assertEqual(set(dims[3]),{'东亚','北美','非洲'})
        self.assertEqual(sorted(dims[4]),sorted(['中国','美国']))

    def test_regional_only(self):
        r={'title':'欧盟与东盟的经济联系','study':{'kind':3,'dims':[[],[],[],[],[]]}}
        title_check(r)
        self.assertEqual(r['study']['dims'][3:],[['欧洲','东南亚'],[]])

    def test_institute(self):
        r={'title':'An article about international affairs','url':'https://www.csis.org/analysis/article','source':'CSIS','kind':'think'}
        example=dict(r,summary='An article on the governance of international relations. '*6)
        self.assertTrue(match(r,example))
        self.assertIsNone(match(r,dict(example,url='https://another.example/article')))

    def test_match(self):
        snippet={'title':'Other paper','url':'https://www.tandfonline.com/doi/10.1234/paper','summary':'这是一段测试文字。'*20}
        self.assertTrue(match(self.r,snippet))
        self.assertIsNone(match(self.r,dict(snippet,url=snippet['url']+'21')))
        self.assertIsNone(match(self.r,dict(snippet,url='https://tandfonline.com.example.org/doi/10.1234/paper')))
        self.assertIsNone(match(self.r,dict(snippet,url='https://www.tandfonline.com/doi/10.1234/different')))

if __name__=='__main__':unittest.main()
