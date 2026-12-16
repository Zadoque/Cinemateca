import json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'pipeline'))
from open_catalog import approved_license,build
class OpenCatalogTest(unittest.TestCase):
    def test_every_public_record_has_source(self):
        a=json.loads((ROOT/'site/data/catalog.json').read_text())
        b=json.loads((ROOT/'site/data/playable.json').read_text())
        self.assertTrue(a)
        self.assertEqual({m['id'] for m in a},{m['id'] for m in b})
        self.assertEqual(len(a),len({m['id'] for m in a}))
        for m in a:
            self.assertTrue(m['source']['authorized'])
            self.assertTrue(m['source']['rights_evidence'])
            self.assertIn(m['source']['type'],('commons','youtube','drive'))
            self.assertFalse(m.get('source_records'))
    def test_licenses(self):
        self.assertIsNone(approved_license({'LicenseShortName':{'value':'Public domain'}},2000))
        self.assertIsNone(approved_license({'LicenseUrl':{'value':'https://example.org/cc'}},1920))
        self.assertTrue(approved_license({'LicenseUrl':{'value':'https://creativecommons.org/licenses/by/4.0/'}},2020))
    def test_mismatched_duration_excluded(self):
        row={k:{'value':v} for k,v in {'film':'http://www.wikidata.org/entity/Q123','video':'https://commons.wikimedia.org/wiki/Special:FilePath/Film.webm','year':'1920','filmLabel':'Film','minutes':'80','directorLabel':'Director'}.items()}
        info={'mime':'video/webm','duration':60,'url':'https://upload.wikimedia.org/wikipedia/commons/a/ab/Film.webm','extmetadata':{'LicenseShortName':{'value':'Public domain'}}}
        self.assertEqual(build([row],{'film.webm':info}),[])
        info['duration']=4800
        self.assertEqual(len(build([row],{'film.webm':info})),1)
