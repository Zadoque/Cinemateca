import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pipeline'))
from test_local_catalog import summarize
class AutomatedReportTest(unittest.TestCase):
    def test_summary(self):
        doc={'records':[{'number':1,'title':'Film','catalog_id':'a','movie':{'runtime':120},'links':[{'status':'VIDEO_METADATA_AVAILABLE','shared_with':[],'video_metadata':{'durationMillis':'60000'}}]},{'number':2,'title':None,'catalog_id':None,'links':[]}]}
        report=summarize(doc)
        self.assertEqual(report['records_with_accessible_video_metadata'],1)
        self.assertEqual(report['records_flagged'],2)
        self.assertEqual(report['reason_counts']['DURATION_MISMATCH'],1)
        self.assertEqual(report['reason_counts']['MISSING_LINK'],1)
