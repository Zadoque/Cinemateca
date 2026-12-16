import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"pipeline"))
from expand import expand
from deduplicate import deduplicate
from check_sources import check
class TestPipeline(unittest.TestCase):
    def test_discovery_dedup(self):
        def fetch(path,**kwargs): return {"total_pages":1,"results":[{"id":1,"title":"A"},{"id":1,"title":"A"},{"id":2,"title":"B"}]}
        self.assertEqual(len(expand([],2,fetch)),2)
    def test_canonical_dedup(self):
        self.assertEqual(len(deduplicate([{"id":"a","tmdb_id":1},{"id":"b","tmdb_id":1}])),1)
    def test_no_authorization(self):
        self.assertEqual(check({"drive_id":"test"}),"LICENSE_UNVERIFIED")
