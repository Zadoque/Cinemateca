import io,json,sys,tempfile,unittest
from pathlib import Path
from urllib.error import HTTPError
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pipeline'))
from tmdb_client import TMDBClient,BudgetExceeded
from channel_discovery import CANDIDATES,accept
class ScaleTests(unittest.TestCase):
    def test_candidates(self):
        self.assertGreaterEqual(len(CANDIDATES),100)
        self.assertEqual(len(CANDIDATES),len({c['name'].casefold() for c in CANDIDATES}))
    def test_rights_gate(self):
        c={'name':'Studio A'}
        r={'id':'x','snippet':{'title':'Studio A','description':'Movies for all'},'contentDetails':{'relatedPlaylists':{'uploads':'x'}}}
        self.assertFalse(accept(c,r))
        r['snippet']['description']='All our movies are legally licensed from the distributors.'
        self.assertTrue(accept(c,r))
        r['snippet']['title']='Unrelated'
        self.assertFalse(accept(c,r))
    def test_cache_rate_and_retry(self):
        now=[0.];calls=[]
        def sleep(n):now[0]+=n
        def transport(req,timeout):
            calls.append(now[0])
            if len(calls)==1:raise HTTPError(req.full_url,429,'rate',{'Retry-After':'7'},io.BytesIO())
            return io.BytesIO(b'{"ok":true}')
        with tempfile.TemporaryDirectory() as d:
            c=TMDBClient(3,3,Path(d)/'cache.db',clock=lambda:now[0],sleep=sleep,transport=transport)
            self.assertTrue(c.get('search/movie','token',query='x')['ok'])
            self.assertEqual(c.get('search/movie','token',query='x'),{'ok':True})
            self.assertEqual(len(calls),2)
            self.assertGreaterEqual(calls[1]-calls[0],7)
            c.get('search/movie','token',query='y')
            self.assertGreaterEqual(calls[2]-calls[1],1/3-.00001)
            with self.assertRaises(BudgetExceeded):c.get('search/movie','token',query='z')
            self.assertEqual(c.stats()['cache_hits'],1)
            c.db.close()
