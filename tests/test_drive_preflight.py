import io,json,sys,unittest
from pathlib import Path
from urllib.error import HTTPError
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pipeline'))
from import_local_pdf import classify_http_error,api_preflight,merge

class DrivePreflightTest(unittest.TestCase):
    def test_redacts_and_classifies_key(self):
        secret='test-secret-key'
        e=HTTPError('https://example.org',400,'Bad Request',{},io.BytesIO(json.dumps({'error':{'message':'Invalid '+secret,'status':'INVALID_ARGUMENT','details':[{'reason':'API_KEY_INVALID'}]}}).encode()))
        result=classify_http_error(e,secret,'file-id')
        self.assertEqual(result['status'],'INVALID_API_KEY')
        self.assertNotIn(secret,json.dumps(result))
    def test_failed_preflight_stops_batch(self):
        doc={'source':{},'records':[{'number':1,'title':'Test','links':[{'drive_id':'abc','kind':'file'}]}]}
        calls=[]
        def check(id_):
            calls.append(id_)
            return {'status':'INVALID_API_KEY','http_status':400}
        out=merge(doc,[],check)
        self.assertEqual(len(calls),1)
        self.assertEqual(out['stats']['checked_unique_ids'],0)
        self.assertEqual(out['records'][0]['links'][0]['status'],'NOT_CHECKED_API_FAILURE')
    def test_missing_probe_is_not_positive_control(self):
        check=lambda _: {'status':'NOT_FOUND_OR_PRIVATE'}
        self.assertEqual(api_preflight(check)['status'],'PASSED')
        self.assertEqual(api_preflight(check,'owned-file')['status'],'FAILED')
    def test_positive_control(self):
        self.assertEqual(api_preflight(lambda _: {'status':'VIDEO_METADATA_AVAILABLE'},'owned-file')['status'],'PASSED')
