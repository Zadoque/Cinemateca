import json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'pipeline'))
from open_catalog import approved_license,build
from catalog_policy import eligible_runtime, eligible_year, eligible_movie, eligible_public_movie
class OpenCatalogTest(unittest.TestCase):
    def test_every_public_record_has_source(self):
        a=json.loads((ROOT/'site/data/catalog.json').read_text())
        b=json.loads((ROOT/'site/data/playable.json').read_text())
        self.assertTrue(a)
        self.assertEqual({m['id'] for m in a},{m['id'] for m in b})
        self.assertEqual(len(a),len({m['id'] for m in a}))
        for m in a:
            self.assertTrue(eligible_public_movie(m))
            self.assertTrue(m['source']['authorized'])
            self.assertTrue(m['source']['rights_evidence'])
            self.assertIn(m['source']['type'],('commons','youtube','drive','vimeo','archive'))
            self.assertFalse(m.get('source_records'))
    def test_licenses(self):
        self.assertIsNone(approved_license({'LicenseShortName':{'value':'Public domain'}},2000))
        self.assertIsNone(approved_license({'LicenseUrl':{'value':'https://example.org/cc'}},1920))
        self.assertTrue(approved_license({'LicenseUrl':{'value':'https://creativecommons.org/licenses/by/4.0/'}},2020))
    def test_mismatched_duration_excluded(self):
        row={k:{'value':v} for k,v in {'film':'http://www.wikidata.org/entity/Q123','video':'https://commons.wikimedia.org/wiki/Special:FilePath/Film.webm','year':'1965','filmLabel':'Film','minutes':'80','directorLabel':'Director'}.items()}
        info={'mime':'video/webm','duration':60,'url':'https://upload.wikimedia.org/wikipedia/commons/a/ab/Film.webm','extmetadata':{'LicenseUrl':{'value':'https://creativecommons.org/licenses/by/4.0/'}}}
        self.assertEqual(build([row],{'film.webm':info}),[])
        info['duration']=4800
        self.assertEqual(len(build([row],{'film.webm':info})),1)

    def test_runtime_boundary(self):
        for bad in ({},{'runtime':39},{'runtime':40,'duration_seconds':2399.999},{'runtime':float('nan')},{'runtime':True}):
            self.assertFalse(eligible_runtime(bad))
        self.assertTrue(eligible_runtime({'runtime':40,'duration_seconds':2400}))
    def test_import_exact_minimum(self):
        row={k:{'value':v} for k,v in {'film':'http://www.wikidata.org/entity/Q123','video':'https://commons.wikimedia.org/wiki/Special:FilePath/Film.webm','year':'1965','filmLabel':'Film','directorLabel':'Director'}.items()}
        info={'mime':'video/webm','duration':2399.999,'url':'https://upload.wikimedia.org/wikipedia/commons/a/ab/Film.webm','extmetadata':{'LicenseUrl':{'value':'https://creativecommons.org/licenses/by/4.0/'}}}
        self.assertEqual(build([row],{'film.webm':info}),[])
        info['duration']=2400
        self.assertEqual(build([row],{'film.webm':info})[0]['runtime'],40)

    def test_release_year_boundary(self):
        for year in (1964, None, '1965', 1965.5, True):
            self.assertFalse(eligible_year({'year':year}))
        self.assertTrue(eligible_year({'year':1965}))
        self.assertTrue(eligible_movie({'year':1965,'runtime':40}))
        self.assertFalse(eligible_movie({'year':1965,'runtime':39}))
    def test_rerelease_does_not_admit_old_film(self):
        row={k:{'value':v} for k,v in {'film':'http://www.wikidata.org/entity/Q123','video':'https://commons.wikimedia.org/wiki/Special:FilePath/Film.webm','year':'1965','filmLabel':'Film','directorLabel':'Director'}.items()}
        info={'mime':'video/webm','duration':2400,'url':'https://upload.wikimedia.org/wikipedia/commons/a/ab/Film.webm','extmetadata':{'LicenseUrl':{'value':'https://creativecommons.org/licenses/by/4.0/'}}}
        self.assertEqual(len(build([row],{'film.webm':info})),1)
        older=dict(row,year={'value':'1964'})
        self.assertEqual(build([row,older],{'film.webm':info}),[])

    def test_public_language_policy(self):
        m={'year':2000,'runtime':90}
        self.assertFalse(eligible_public_movie(m))
        self.assertFalse(eligible_public_movie({**m,'languages':{'audio_languages':['en']}}))
        self.assertTrue(eligible_public_movie({**m,'languages':{'audio_languages':['es']}}))
        self.assertTrue(eligible_public_movie({**m,'languages':{'audio_languages':['en'],'subtitle_languages':['pt']}}))
