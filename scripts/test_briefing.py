import copy,json,unittest
import briefing as b
import trial_check as trial

class TestBriefing(unittest.TestCase):
    def test_public_only(self):
        r={'url':'https://example.org/123','title':'Title','cn':False,'source':'Test'}
        for license in ['', 'https://creativecommons.org/licenses/by-nc-nd/4.0/']:
            lang={r['url']:dict(original='private',license=license,zh='answer')}
            self.assertNotIn('original',b.material(r,lang))
        lang[r['url']]['license']='https://creativecommons.org/licenses/by/4.0/'
        self.assertNotIn('zh',b.material(r,lang))
        self.assertIn('original',b.material(r,lang))
    def test_publication(self):
        self.assertFalse(b.published(dict(basis='收录日期',date='2026-12-16')))
        self.assertFalse(b.published(dict(basis='Crossref · 2026-12-3',estimated=True)))
        self.assertFalse(b.published(dict(basis='Crossref · 2026-12')))
        self.assertEqual(b.published(dict(basis='Crossref · 2026-12-3')),'2026-12-03')
    def test_topic_scope(self):
        sample=dict(batch='x',records=[dict(id='one',title='Public administration',group='cn')],newsTopics=['外交政策'],academicTopics=['外交政策','国内政治与公共政策'])
        answer=dict(batch='x',records=[dict(id='one',translation='公共行政',topics=['国内政治与公共政策'],regions=[],countries=[])])
        self.assertTrue(trial.assess(sample,answer))
        sample['records'][0]['group']='news'
        with self.assertRaises(ValueError):trial.assess(sample,answer)
    def test_trial(self):
        sample=dict(batch='x',records=[dict(id='one',title='Climate policy')],newsTopics=['气候与环境'])
        row=dict(id='one',translation='气候政策',topics=['气候与环境'],regions=[],countries=[])
        answer=dict(batch='x',records=[row])
        self.assertTrue(trial.assess(sample,answer))
        for bad in [dict(answer,batch='z'),dict(answer,records=[row,row]),dict(answer,records=[]),
                    dict(answer,records=[dict(row,id='wrong')]),dict(answer,records=[dict(row,translation='<script>中文')]),
                    dict(answer,records=[dict(row,abstractZh='无原文')])]:
            with self.assertRaises(ValueError):trial.assess(sample,bad)

if __name__=='__main__':unittest.main()
