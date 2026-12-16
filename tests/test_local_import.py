import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pipeline'))
from import_local_pdf import parse_url,merge,extract_text
class LocalImportTest(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse_url('https://drive.google.com/file/d/abc/view'),('file','abc'))
        self.assertEqual(parse_url('https://drive.google.com/drive/u/0/folders/abc'),('folder','abc'))
        self.assertEqual(parse_url('https://example.org/file/d/abc/view'),(None,None))
    def test_pdf_count(self):
        doc=extract_text('\n'.join(f'{n}. Film {n}\nhttps://drive.google.com/file/d/abc/view' for n in range(1,1001)))
        self.assertEqual(len(doc['records']),1000)
        r=merge(doc,[{'id':'a','source_records':[1],'metadata_status':'matched'}])
        self.assertEqual(r['stats']['mapped'],1)
        self.assertEqual(r['stats']['distinct_ids'],1)
        self.assertEqual(r['stats']['shared_id_records'],1000)
        self.assertEqual(r['records'][0]['links'][0]['playback_status'],'NOT_TESTED')
