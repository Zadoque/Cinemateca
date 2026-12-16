import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"pipeline"))
from check_sources import build_manifest
from audit_pdf import audit

class PlaybackTests(unittest.TestCase):
    def test_unverified_never_called(self):
        def fail(_): self.fail("must not request an unapproved file")
        result,report=build_manifest([{"movie_id":"a","drive_id":"x"}],[{"id":"a"}],[],fail)
        self.assertEqual(result,[])
        self.assertEqual(report[0]["status"],"LICENSE_UNVERIFIED")
    def test_approved_manifest(self):
        entry={"movie_id":"a","drive_id":"abc","authorized":True,"rights_evidence":"https://example.org/license","license":"CC BY","credit":"Creator"}
        result,_=build_manifest([entry],[{"id":"a","title":"Film","runtime":40,"year":1965,"languages":{"audio_languages":["pt"]}}],[],lambda _:"AVAILABLE_METADATA_ONLY")
        self.assertEqual(result[0]["source"]["status"],"AVAILABLE_METADATA_ONLY")
    def test_audit_redacts_link(self):
        result=audit("1. Film\nhttps://drive.google.com/file/d/example/view\n2. Other\n",[{"id":"a","source_records":[1],"metadata_status":"matched"}])
        self.assertEqual(result["stats"]["records"],2)
        self.assertEqual(result["records"][0]["catalog_id"],"a")
        self.assertNotIn("example",str(result))
