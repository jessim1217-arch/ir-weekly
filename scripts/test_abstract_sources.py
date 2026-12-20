import unittest
from unittest.mock import patch
import abstract_sources as a

class Sources(unittest.TestCase):
    def test_cn_identity_and_text(self):
        r=dict(source='外交评论(外交学院学报)',title='策略：选择',issue='2',month='2026-04')
        record=dict(lngid='WJPL2026002',mediac='外交评论：外交学院学报',num='02',mediasQk='2026年第2期',titlec='策略:选择',remarkc='保留原来句子、专业术语和标点。'*8)
        check=lambda **kw:a.chinese(r,record['lngid'],{**record,**kw})
        self.assertEqual(check(),record['remarkc'])
        for bad in [dict(num='03'),dict(lngid='other'),dict(mediac='别刊'),dict(mediasQk='2025年'),dict(titlec='策略'),dict(remarkc='试读'*80+'。')]:
            self.assertIsNone(check(**bad))
    def test_doi_index(self):
        r=dict(title='Paper',url='https://doi.org/10.1080/abc')
        words={'This':[0],'study':[1],'explores':[2],'governance':list(range(3,30)),'issues.':[30]}
        data=dict(title='Paper',doi=r['url'],abstract_inverted_index=words)
        self.assertEqual(a.openalex(r,data),'This study explores '+'governance '*27+'issues.')
        for x in [dict(doi='other'),dict(title='different'),dict(abstract_inverted_index={**words,'study':[0]}),dict(abstract_inverted_index={**words,'study':[1,40]})]:
            self.assertIsNone(a.openalex(r,{**data,**x}))
    def test_fragment(self):
        for s in ['An abstract is not available for this content.','View a book.','The data that support this study are available.']:
            self.assertFalse(a.complete(s*12))
    def test_existing_abstract_never_replaced(self):
        with patch.object(a,'lookup') as mock:
            u='https://doi.org/10.1080/xyz'
            self.assertEqual(a.fill([dict(url=u,cn=False)],{u:'original'}),0)
            mock.assert_not_called()
