"""No keys, network, or changes to real site data."""
import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
import production as p

class DotTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        root=Path(d.name)
        self.r=dict(url='https://test.invalid/1',title='US climate policy',kind='news',
                    source='BBC',tags=[[],[],[]],date='2026-12-16')
        self.u=self.r['url']
        self.answer=dict(translation='美国气候政策',topics=[p.news.topics[0]])
        mocked=patch.multiple(p,ROOT=root,INBOX=root/'inbox.json',PLAN=root/'pending',
            index={self.u:self.r},inbox={'jobs':[]},src={},lang={},translated={},names={},
            feeds={'events':[]},persist=lambda:None,create=True)
        mocked.start()
        self.addCleanup(mocked.stop)
    def job(self):
        p.prepare()
        j=p.inbox['jobs'][0]
        x=json.loads(p.jobfile(j['batch']).read_bytes())['records'][0]
        self.answer['id']=x['id']
        return x
    def merge(self,answer):
        with patch.object(p,'receipt',return_value=answer),patch.dict(p.os.environ,{'GITHUB_OUTPUT':''}):
            p.merge()
        return json.loads(p.PLAN.read_bytes())
    def test_title_gate_roundtrip(self):
        gate=p.title_gate
        self.report_fixture()
        items=[self.r]
        with patch.object(gate,'QUEUE',p.ROOT/'held.json'):
            feeds={'items':items}
            gate.stage([],feeds,{self.u:'译名待补'})
            self.assertFalse(items)
            gate.restore([],feeds)
            gate.restore([],feeds)
            self.assertEqual(len(items),1)
            p.index[self.u]=items[0]
            x=self.job()
            self.assertEqual(x['tasks'],['reportTitle'])
            self.merge(dict(records=[self.answer]))
            gate.stage([],feeds,p.names)
            self.assertEqual(items[0]['url'],self.u)
            self.assertNotIn('_awaitTitle',items[0])
            p.prepare()
            j=p.inbox['jobs'][0]
            self.assertEqual(json.loads(p.jobfile(j['batch']).read_bytes())['records'][0]['tasks'],['reportReview'])

    def test_title_direction(self):
        valid=p.title_gate.valid
        self.assertTrue(valid('Lost in translation','在翻译中迷失'))
        self.assertFalse(valid('US policy','US policy'))
        self.assertFalse(valid('US policy','译名待补'))
        self.assertFalse(valid('美国政策','美国政策研究'))
        self.assertTrue(valid('美国政策','US policy'))

    def test_complete(self):
        self.job()
        self.assertEqual(self.merge(dict(records=[self.answer],events=[])),{})
        self.assertEqual(p.names[self.u],'美国气候政策')
        self.assertEqual(p.inbox['jobs'],[])
        p.prepare()
        self.assertFalse(p.inbox['jobs'])
    def test_timeout(self):
        self.job()
        p.prepare()
        self.assertEqual(len(p.inbox['jobs']),1)
        self.assertFalse(self.merge({}))
        p.inbox['jobs'][0]['deadline']='2020-01-01T00:00+08:00'
        self.assertEqual(self.merge({})[self.u],['translation','topics','events'])
    def test_partial(self):
        self.job()
        self.answer['topics']=['unknown']
        self.assertEqual(self.merge(dict(records=[self.answer],events=[])),{self.u:['topics']})
        self.assertIn(self.u,p.names)
    def test_duplicate(self):
        self.job()
        self.merge(dict(records=[self.answer]*2,events=[]))
        self.assertFalse(p.names)
    def test_event_links(self):
        self.job()
        event=dict(name='美国气候政策',summary='美国对气候政策的最新表态',topics=self.answer['topics'],ids=['unknown'])
        self.assertEqual(self.merge(dict(records=[self.answer],events=[event])),{self.u:['events']})
        self.assertFalse(p.feeds['events'])
    def test_restricted(self):
        self.r.pop('kind')
        self.r['cn']=False
        p.src[self.u]='restricted abstract'
        x=self.job()
        self.assertNotIn('original',x)
        self.assertIn('privateTranslation',x['tasks'])
        self.assertFalse(p.apply_field(x,dict(abstractZh='伪造内容'*20),'privateTranslation'))
        self.assertFalse(p.lang)
    def test_academic(self):
        self.r.pop('kind')
        self.r.update(cn=False,openLicense='https://creativecommons.org/licenses/by/4.0/')
        p.src[self.u]='Climate policy study. '*12
        x=self.job()
        self.answer.update(countries=['US=US'],concepts=[],methods=[],regions=[],kind=0,abstractZh='这是一个气候政策研究。'*10)
        self.assertEqual(self.merge(dict(records=[self.answer])),{})
        self.assertEqual(self.r['study']['provider'],'Dot')
        self.assertIn('美国',self.r['study']['dims'][4])
        self.assertEqual(p.lang[self.u]['original'],p.src[self.u])
    def test_deadline(self):
        t=p.dt.datetime.fromisoformat('2026-12-16T11:29+08:00')
        self.assertEqual(p.deadline(t),'2026-12-17T02:30+08:00')
        self.assertEqual(p.deadline(t.replace(hour=10)),'2026-12-16T14:30+08:00')
    def test_empty_file_waits(self):
        self.job()
        self.assertFalse(self.merge(dict(records=[])))
        self.assertTrue(p.inbox['jobs'])

    def test_no_paid_clients_for_success(self):
        self.job()
        self.merge(dict(records=[self.answer],events=[]))
        with patch.object(p.qwen,'Client') as mt, patch.object(p.ds,'DeepSeek') as ds, patch.dict(p.os.environ,{'MT':'','DS':''}):
            p.backup()
            mt.assert_not_called()
            ds.assert_not_called()

    def test_translation_fallback_excludes_topics(self):
        self.job()
        self.answer['translation']='<script>中文'
        self.assertEqual(self.merge(dict(records=[self.answer],events=[])),{self.u:['translation']})
        with patch.object(p.qwen,'Client') as mt, patch.object(p.ds,'DeepSeek') as ds, patch.dict(p.os.environ,{'MT':'yes','DS':''}):
            mt.return_value.ask.return_value='美国气候政策'
            p.backup()
            mt.return_value.ask.assert_called_once_with(self.r['title'],target='Chinese')
            ds.assert_not_called()
            self.assertEqual(p.names[self.u],'美国气候政策')
            self.assertEqual(self.r['newsProvider'],'Dot')



    def report_fixture(self):
        self.r.update(kind='think',source='Dot Test',basis='官网',study={'topicCheck':True})
        mocked=patch.dict(p.sources,{'Dot Test':('https://test.invalid/feed',)})
        mocked.start()
        self.addCleanup(mocked.stop)

    def test_report_author_abstract_is_preserved(self):
        self.report_fixture()
        original='This authorized abstract presents a policy analysis.'
        license='https://creativecommons.org/licenses/by/4.0/'
        p.lang[self.u]={'original':original,'license':license,'reportChecked':True}
        x=self.job()
        self.assertEqual(x['tasks'],['reportTitle','reportReview'])
        self.assertEqual(x['original'],original)
        self.assertEqual(self.merge(dict(records=[dict(self.answer,status='translatedAbstract',
            abstractZh='这份获准翻译的摘要介绍了一项政策分析。',original='wrong')])),{})
        self.assertEqual(p.names[self.u],'美国气候政策')
        self.assertEqual(p.lang[self.u]['original'],original)
        self.assertEqual(p.lang[self.u]['zh'],'这份获准翻译的摘要介绍了一项政策分析。')
        self.assertEqual(p.lang[self.u]['license'],license)
        p.prepare()
        self.assertFalse(p.inbox['jobs'])

    def test_report_abstract_without_permission_links_to_source(self):
        self.report_fixture()
        p.lang[self.u]={'reportChecked':True,'reportStatus':'hasAbstract'}
        x=self.job()
        self.assertNotIn('original',x)
        y=dict(self.answer,status='hasAbstract',original='do not publish',abstractZh='不得发布')
        self.assertEqual(self.merge(dict(records=[y])),{})
        self.assertEqual(p.lang[self.u]['reportStatus'],'hasAbstract')
        self.assertNotIn('original',p.lang[self.u])
        self.assertNotIn('zh',p.lang[self.u])
        p.prepare()
        self.assertFalse(p.inbox['jobs'])

    def test_report_public_article_without_abstract(self):
        self.report_fixture()
        self.job()
        summary='这篇文章梳理美国气候政策的主要争论，区分联邦监管和地方政策的不同职责，并指出评价政策效果需要同时考虑排放数据、执行进度和政策覆盖范围。'
        y=dict(self.answer,status='read',summary=summary)
        self.assertGreaterEqual(len(summary),60)
        self.assertEqual(self.merge(dict(records=[y])),{})
        self.assertEqual(p.lang[self.u]['summary'],summary)
        self.assertNotIn('original',p.lang[self.u])

    def test_report_cannot_replace_original_with_summary(self):
        self.report_fixture()
        p.lang[self.u]={'original':'Existing source abstract.'}
        x=self.job()
        self.assertNotIn('original',x)
        self.assertFalse(p.apply_field(x,{'status':'read','summary':'虚构的中文概述。'*10},'reportReview'))
        self.assertNotIn('summary',p.lang[self.u])

    def test_report_lookup_failure_only_retries_on_dot(self):
        self.report_fixture()
        self.job()
        self.assertEqual(self.merge(dict(records=[{'id':self.answer['id'],'status':'unavailable'}])),{})
        self.assertEqual(p.inbox['lastReview']['needsBackup'],{})
        self.assertEqual(p.inbox['lastReview']['needsDotRetry'],{'reportTitle':1,'reportReview':1})
        p.prepare()
        self.assertEqual(len(p.inbox['jobs']),1)
