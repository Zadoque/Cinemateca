import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pipeline'))
from drive_catalog import discover,deduplicate_drive,media_status,review_status

FID='test_video_123456'
CHECKSUM='a'*32
URL='https://example.org/documented'
def source(cls='A'):
    return {'id':'SRC-001','name':'Source','gemini_class':cls,'assets':[{'kind':'file','id':FID}]}
def meta(seconds=2400,checksum=CHECKSUM):
    return {'id':FID,'mimeType':'video/mp4','md5Checksum':checksum,'videoMediaMetadata':{'durationMillis':str(round(seconds*1000))}}
def review(**kw):
    return dict({'source_id':'SRC-001','drive_id':FID,'status':'APPROVED','title':'Film','year':2023,
                 'expected_seconds':2400,'credit':'Creator','license':'CC BY 4.0','reviewed_on':'2026-12-16',
                 'rights_basis':'OPEN_LICENSE','rights_evidence':URL,'language_evidence':URL,'embed_evidence':URL,
                 'region_evidence':URL,'rights_note':'Open license for this version','language_note':'Audio documented',
                 'embed_note':'Provider allows preview','region_note':'Manual test in Brazil',
                 'full_film':True,'embed_authorized':True,'player_verified_br':True,'md5_checksum':CHECKSUM,
                 'languages':{'audio_languages':['pt']}},**kw)
def registry(cls='A'):return {'input_counts':{cls:1},'sources':[source(cls)]}
def discover_with(reviews,cls='A',data=None,existing=None,key='fake'):
    return discover(registry(cls),reviews,existing or [],key,lambda *_:(data or meta(),None))
class DriveCatalogTests(unittest.TestCase):
    def test_class_a_does_not_authorize(self):
        movies,report=discover_with([])
        self.assertEqual(movies,[])
        self.assertEqual(report['file_status_counts'],{'INDIVIDUAL_REVIEW_REQUIRED':1})
    def test_blocked_class_never_requests(self):
        def fail(*_):self.fail('must not call Drive for class E')
        self.assertEqual(discover(registry('E'),[review()],[],'fake',fail)[0],[])
    def test_short_and_nonvideo(self):
        self.assertEqual(media_status(meta(2399.999))[0],'BELOW_MINIMUM')
        self.assertEqual(media_status({'mimeType':'application/pdf'})[0],'NOT_VIDEO')
    def test_approved_exact_file(self):
        movies,report=discover_with([review()])
        self.assertEqual(len(movies),1)
        self.assertEqual(movies[0]['source']['status'],'AVAILABLE_METADATA_ONLY')
        self.assertEqual(movies[0]['duration_seconds'],2400)
        self.assertEqual(report['playback_verified_this_run'],0)
    def test_bad_evidence_language_region_version(self):
        for r in (review(embed_authorized=False),review(player_verified_br=False),review(languages={'audio_languages':['en']}),review(year=1964),review(md5_checksum='b'*32),review(rights_evidence=''),review(full_film=False)):
            self.assertEqual(discover_with([r])[0],[])
    def test_duplicate_existing_wins(self):
        existing={'id':'yt-existing','title':'Film','year':2023,'source':{'type':'youtube'}}
        self.assertEqual(discover_with([review()],existing=[existing])[0],[existing])
    def test_tmdb_duplicate_after_enrichment(self):
        m=discover_with([review()])[0][0];m['tmdb_id']=42
        existing={'id':'yt-existing','title':'Other title','year':2023,'tmdb_id':42,'source':{'type':'youtube'}}
        self.assertEqual(deduplicate_drive([m,existing]),[existing])
    def test_no_key_no_publication(self):
        self.assertEqual(discover_with([review()],key='')[0],[])
    def test_public_report_redacts_unapproved_ids(self):
        self.assertNotIn(FID,str(discover_with([])[1]))
    def test_registry_complete_and_no_automatic_approvals(self):
        import json
        from drive_catalog import REGISTRY,REVIEWS
        registry=json.loads(REGISTRY.read_text())
        self.assertEqual(len(registry['sources']),33)
        self.assertEqual(sum(registry['input_counts'].values()),100)
        self.assertEqual(len({s['id'] for s in registry['sources']}),33)
        self.assertTrue(all(s['gemini_class'] in ('A','B') for s in registry['sources']))
        self.assertTrue(all(r.get('source_id') in {s['id'] for s in registry['sources']} for r in json.loads(REVIEWS.read_text())['reviews']))
