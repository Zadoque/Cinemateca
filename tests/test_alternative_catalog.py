import json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pipeline'))
from alternative_catalog import REGISTRY,SEEDS,asset,seconds,license_url,vimeo_status,archive_status,run,deduplicate_alternatives,reviewed

class AlternativeCatalogTests(unittest.TestCase):
    def setUp(self):
        self.registry=json.loads(REGISTRY.read_text())
        self.reviews=json.loads(SEEDS.read_text())['reviews']
        self.r=next(x for x in self.reviews if x['provider']=='vimeo' and reviewed(x))
        self.a=next(x for x in self.reviews if x['provider']=='archive' and reviewed(x))
    def test_registry(self):
        src=self.registry['sources']
        self.assertGreaterEqual(len(src),70)
        self.assertTrue(all(s['mode'] in ('site','vimeo','archive','collection') for s in src))
        self.assertTrue(all(s['status']=='REPRODUCTION_CANDIDATE' for s in src))
        self.assertEqual(len(src),len({s['id'] for s in src}))
        self.assertEqual(len(src),len({s['url'] for s in src}))
        self.assertTrue(all('youtube.com' not in s['url'] and 'drive.google.com' not in s['url'] for s in src))
    def test_safe_provider_ids(self):
        self.assertEqual(asset('https://vimeo.com/123'),('vimeo','123'))
        self.assertEqual(asset('https://archive.org/embed/valid-id'),('archive','valid-id'))
        for x in ('https://vimeo.com.evil.test/123','https://archive.org/details/../bad','https://user@vimeo.com/123','https://vimeo.com/123/privatehash','https://archive.org/details/id/file.mp4'):
            self.assertIsNone(asset(x))
    def test_duration_and_license(self):
        self.assertEqual(seconds('00:40:00'),2400)
        self.assertEqual(seconds('NaN'),0)
        self.assertEqual(license_url('https://example.org/by/4.0/'),'')
    def vdata(self,**kw):
        return dict({'type':'video','video_id':int(self.r['id']),'author_name':self.r['creator'],'author_url':'https://vimeo.com/producer','title':self.r['title'],'duration':self.r['expected_seconds'],'html':'<iframe src="https://player.vimeo.com/video/'+self.r['id']+'"></iframe>'},**kw)
    def test_vimeo_metadata(self):
        self.assertEqual(vimeo_status(self.r,self.vdata())[0],'METADATA_ELIGIBLE')
        self.assertEqual(vimeo_status(self.r,self.vdata(author_name='Other'))[0],'UPLOADER_MISMATCH')
        self.assertEqual(vimeo_status(self.r,self.vdata(duration=2399))[0],'DURATION_MISMATCH')
        self.assertEqual(vimeo_status(self.r,self.vdata(html=''))[0],'EMBED_UNVERIFIED')
    def test_archive_multiple_original_rejected(self):
        r=self.a
        d={'metadata':{'identifier':r['id'],'mediatype':'movies','licenseurl':r['license_url']},'files':[{'name':'film.mp4','source':'original','length':str(r['expected_seconds'])}]}
        self.assertEqual(archive_status(r,d)[0],'METADATA_ELIGIBLE')
        d['files'].append({'name':'other.mp4','source':'original','length':'600'})
        self.assertNotEqual(archive_status(r,d)[0],'METADATA_ELIGIBLE')
    def test_unreviewed_discovery_never_published(self):
        films,rep=run(self.registry,[],[],scan=lambda s:([('vimeo','999')],None))
        self.assertEqual(films,[])
        self.assertEqual(rep['unreviewed_assets'],1)
    def test_review_gate_and_dedup(self):
        films,rep=run(self.registry,[self.r],[],scan=lambda s:([],None),vimeo=lambda i:(self.vdata(),None))
        self.assertEqual(len(films),1)
        self.assertEqual(rep['playback_verified_this_run'],0)
        existing={'id':'yt-existing','title':self.r['title'],'year':self.r['year'],'source':{'type':'youtube'}}
        self.assertEqual(deduplicate_alternatives([*films,existing]),[existing])
        self.assertFalse(reviewed(dict(self.r,region_basis='PENDING')))
        self.assertFalse(reviewed(dict(self.r,languages={'audio_languages':['en']})))
