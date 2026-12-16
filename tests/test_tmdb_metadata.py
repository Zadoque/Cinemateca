import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pipeline'))
from tmdb_metadata import enrich_movie,compatible
class MetadataTest(unittest.TestCase):
    def test_preserve_source_and_runtime(self):
        m={'id':'x','title':'Film','year':2000,'runtime':90,'duration_seconds':5400,'source':{'type':'youtube','video_id':'abcdefghijk'},'poster':'https://i.ytimg.com/vi/x/hqdefault.jpg'}
        d={'id':12,'title':'Film','original_title':'Film','release_date':'2000-01-01','runtime':91,'poster_path':'/poster.jpg'}
        def fetch(path,**kw):return {'results':[d]} if path=='search/movie' else d
        out=enrich_movie(m,fetch)
        self.assertEqual(out['source'],m['source'])
        self.assertEqual(out['runtime'],90)
        self.assertEqual(out['duration_seconds'],5400)
        self.assertEqual(out['poster'],'https://image.tmdb.org/t/p/w342/poster.jpg')
        self.assertEqual(out['poster_fallback'],m['poster'])
        self.assertFalse(compatible(m,{**d,'release_date':'1980-01-01'}))
