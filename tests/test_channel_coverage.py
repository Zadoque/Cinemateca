import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pipeline'))
from channel_coverage import paginated,public_video_count,scan_channel_ids

def item(v):return {'contentDetails':{'videoId':v}}
def video(v,cid='owner',privacy='public'):return {'id':v,'snippet':{'channelId':cid},'status':{'privacyStatus':privacy}}

class CoverageTest(unittest.TestCase):
    def test_follow_short_and_empty_pages(self):
        calls=[]
        def yt(endpoint,key,**params):
            calls.append(params.get('pageToken'))
            if len(calls)==1:return {'items':[item('aaaaaaaaaaa')],'nextPageToken':'p2','pageInfo':{'totalResults':2}}
            if len(calls)==2:return {'items':[],'nextPageToken':'p3'}
            return {'items':[item('bbbbbbbbbbb')]}
        rows,pages,total,stop,error=paginated('key',yt,'playlistItems',{},10)
        self.assertEqual((len(rows),pages,total,stop,error),(2,3,2,'NO_NEXT_PAGE',None))
        self.assertEqual(calls,[None,'p2','p3'])

    def test_repeated_token_and_cap(self):
        def yt(*args,**kwargs):return {'items':[],'nextPageToken':'same'}
        self.assertEqual(paginated('key',yt,'playlistItems',{},10)[3],'REPEATED_TOKEN')
        self.assertEqual(paginated('key',yt,'playlistItems',{},1)[3],'PAGE_LIMIT')
        self.assertEqual(paginated('key',yt,'playlistItems',{},10,{'remaining':0})[3],'FALLBACK_BUDGET')

    def test_fallback_checks_video_owner_and_privacy(self):
        def yt(endpoint,key,**params):
            if endpoint=='playlistItems':
                if params['playlistId']=='uploads':return {'items':[item('aaaaaaaaaaa'),item('aaaaaaaaaaa')]}
                self.assertEqual(params['playlistId'],'official')
                return {'items':[item(v) for v in ('aaaaaaaaaaa','bbbbbbbbbbb','ccccccccccc','ddddddddddd')]}
            if endpoint=='playlists':
                return {'items':[{'id':'official','snippet':{'channelId':'owner','title':'Filmes'},'status':{'privacyStatus':'public'}},
                                 {'id':'foreign','snippet':{'channelId':'other'},'status':{'privacyStatus':'public'}},
                                 {'id':'private','snippet':{'channelId':'owner'},'status':{'privacyStatus':'private'}}]}
            if endpoint=='videos':
                return {'items':[video(v,'other' if v=='ccccccccccc' else 'owner','unlisted' if v=='ddddddddddd' else 'public') for v in params['id'].split(',')]}
            self.fail(endpoint)
        budget={'remaining':10}
        audit,rows=scan_channel_ids('key',yt,{'channel_id':'owner','uploads':'uploads','public_video_count':2},30,budget)
        self.assertEqual(audit['uploads_raw_items'],2)
        self.assertEqual(audit['uploads_unique_ids'],1)
        self.assertEqual(audit['extra_public_owned_videos'],1)
        self.assertEqual(audit['public_owned_videos'],2)
        self.assertEqual(audit['coverage_percent'],100)
        self.assertEqual(audit['coverage_status'],'COUNT_MATCH')
        self.assertEqual(audit['foreign_videos'],1)
        self.assertEqual(audit['nonpublic_videos'],1)
        self.assertEqual({v['id'] for v in rows},{'aaaaaaaaaaa','bbbbbbbbbbb'})
        self.assertEqual(budget['remaining'],8)

    def test_missing_count_not_claimed_complete(self):
        def yt(endpoint,key,**params):return {'items':[]}
        audit,_=scan_channel_ids('key',yt,{'channel_id':'owner','uploads':'uploads'},30,{'remaining':0})
        self.assertEqual(audit['coverage_status'],'UNKNOWN')
        self.assertIsNone(audit['coverage_percent'])
        self.assertEqual(audit['playlist_listing_stop'],'FALLBACK_BUDGET')
        self.assertEqual(public_video_count({'statistics':{'videoCount':'1705'}}),1705)
        self.assertIsNone(public_video_count({}))

    def test_partial_error_retains_ids(self):
        def yt(endpoint,key,**params):
            if endpoint=='playlistItems':
                if params.get('pageToken'):raise RuntimeError('YouTube Data API HTTP 500')
                return {'items':[item('aaaaaaaaaaa')],'nextPageToken':'next'}
            if endpoint=='videos':return {'items':[video('aaaaaaaaaaa')]}
            return {'items':[]}
        audit,rows=scan_channel_ids('key',yt,{'channel_id':'owner','uploads':'uploads','public_video_count':3},30,{'remaining':0})
        self.assertEqual(len(rows),1)
        self.assertEqual(audit['uploads_stop'],'API_ERROR')
        self.assertEqual(audit['missing_public_videos'],2)
        self.assertEqual(audit['coverage_status'],'GAP')
