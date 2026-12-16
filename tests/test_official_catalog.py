import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pipeline'))
from official_catalog import duration, available_video, video_id, clean_video_title, candidate_record
class OfficialCatalogTest(unittest.TestCase):
    def test_video_id(self):
        self.assertEqual(video_id('https://www.youtube.com/watch?v=Q3hBLv-HLEc'),'Q3hBLv-HLEc')
        self.assertIsNone(video_id('https://youtube.com.evil.example/watch?v=Q3hBLv-HLEc'))
    def test_filter_video(self):
        v={'snippet':{'channelId':'x'},'status':{'privacyStatus':'public','embeddable':True},'contentDetails':{'duration':'PT40M'}}
        self.assertTrue(available_video(v,'x'))
        self.assertFalse(available_video(v,'y'))
        v['contentDetails']['regionRestriction']={'blocked':['BR']}
        self.assertFalse(available_video(v,'x'))
        v['contentDetails'].pop('regionRestriction')
        v['contentDetails']['duration']='PT39M59S'
        self.assertFalse(available_video(v,'x'))
    def test_titles(self):
        self.assertIsNone(clean_video_title('Film | trailer | full movie','Mosfilm'))
        self.assertIsNone(clean_video_title('Film | part one | full movie','Mosfilm'))
        self.assertEqual(clean_video_title('Stalker | FULL MOVIE','Mosfilm'),('Stalker',None))
        self.assertEqual(duration('PT1H30M'),5400)
    def test_rules(self):
        c={'video_id':'Q3hBLv-HLEc','title':'Test','year':1965,'runtime':40,'channel':'Mosfilm','evidence':'https://www.mosfilm.ru/'}
        self.assertIsNotNone(candidate_record(c,2400))
        self.assertIsNone(candidate_record(c,2399))
        self.assertIsNone(candidate_record({**c,'year':1964},2400))
