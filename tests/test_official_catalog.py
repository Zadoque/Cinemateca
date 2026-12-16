import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pipeline'))
from official_catalog import duration, available_video, video_id, clean_video_title, candidate_record, blocked_br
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

    def test_reported_regional_block(self):
        self.assertTrue(blocked_br('ZihaeT4co74'))
        c={'video_id':'ZihaeT4co74','title':'Test','year':2013,'runtime':84,'channel':'Filmelier TV BR','evidence':'https://www.filmelier.com/'}
        self.assertIsNone(candidate_record(c,5040,'YOUTUBE_API_EMBEDDABLE_BR'))
        v={'id':'ZihaeT4co74','snippet':{'channelId':'x'},'status':{'privacyStatus':'public','embeddable':True},'contentDetails':{'duration':'PT84M'}}
        self.assertFalse(available_video(v,'x'))
    def test_candidate_regional_status(self):
        c={'video_id':'Q3hBLv-HLEc','title':'Test','year':1979,'runtime':162,'channel':'Mosfilm','evidence':'https://www.mosfilm.ru/'}
        self.assertEqual(candidate_record(c)['source']['region_status'],'UNVERIFIED_BR')
        self.assertEqual(candidate_record(c,9720,'YOUTUBE_API_EMBEDDABLE_BR')['source']['region_status'],'API_AVAILABLE_BR')

    def test_marketing_title_cleanup(self):
        from official_catalog import title_options
        self.assertEqual(clean_video_title('🎬 Americano 🎞️ Filme Completo Dublado 🎞️ Filme de COMÉDIA | VideoFlix','Video Flix'),('Americano',None))
        self.assertEqual(clean_video_title('Super Urso (2019) • Filme Completo | Cine Família','Cine Família'),('Super Urso',2019))
        self.assertIn('The Perfect Wave',title_options('A Onda Perfeita // Filme Completo Dublado','Título Original: The Perfect Wave','Film Plus Family'))

    def test_tmdb_homonym_runtime_disambiguation(self):
        from unittest.mock import patch
        from official_catalog import tmdb_match
        def api(path,**kwargs):
            if path=='search/movie':
                return {'results':[{'id':i,'title':'Test Film','release_date':'2000-01-01'} for i in (1,2)]}
            mid=int(path.split('/')[-1])
            return {'id':mid,'title':'Test Film','original_title':'Test Film','release_date':'2000-01-01','runtime':90 if mid==1 else 145,'genres':[]}
        with patch('official_catalog.tmdb_api',side_effect=api):
            self.assertEqual(tmdb_match('Test Film',2000,91,'token')['tmdb_id'],1)
            self.assertIsNone(tmdb_match('Test Film',1960,91,'token'))
        def ambiguous(path,**kwargs):
            row=api(path,**kwargs)
            if path!='search/movie':row['runtime']=90
            return row
        with patch('official_catalog.tmdb_api',side_effect=ambiguous):
            self.assertIsNone(tmdb_match('Test Film',2000,91,'token'))

    def test_marketing_cast_and_alias_matching(self):
        from unittest.mock import patch
        from official_catalog import marketing_title,tmdb_match
        self.assertEqual(marketing_title('Perdido em Londres com WOODY HARRELSON - Filme Completo Dublado','Filmelier TV BR'),('Perdido em Londres',('WOODY HARRELSON',)))
        self.assertEqual(marketing_title('Rosamund Pike e Ana de Armas em: O Informante • Filme Dublado Completo','Channel'),('O Informante',('Rosamund Pike','Ana de Armas')))
        def api(path,**kwargs):
            if path=='search/movie':return {'results':[{'id':1,'title':'Lost in London','release_date':'2017-01-01'}]}
            return {'id':1,'title':'Lost in London','original_title':'Lost in London','release_date':'2017-01-01','runtime':100,'genres':[],'credits':{'cast':[{'name':'Woody Harrelson'}]},'alternative_titles':{'titles':[{'title':'Perdido em Londres'}]}}
        with patch('official_catalog.tmdb_api',side_effect=api):
            self.assertEqual(tmdb_match('Perdido em Londres',2017,100,'token',actors=('Woody Harrelson',))['tmdb_id'],1)
            reasons=[]
            self.assertIsNone(tmdb_match('Perdido em Londres',2017,100,'token',actors=('Other Actor',),diagnostics=reasons))
            self.assertIn('CAST_MISMATCH',reasons)
            self.assertIsNone(tmdb_match('Unrelated',2017,100,'token'))
            self.assertIsNone(tmdb_match('Perdido em Londres',2017,150,'token'))
    def test_expanded_scan_limits(self):
        from official_catalog import scan_page_limit,RECOVERY_LIMIT
        self.assertEqual(RECOVERY_LIMIT,2500)
        self.assertEqual(scan_page_limit('New Channel',{'scan_pages':6}),18)
        self.assertEqual(scan_page_limit('New Channel',{'scan_pages':100}),30)

    def test_adaptive_scan_limit_uses_public_count(self):
        from official_catalog import scan_page_limit
        self.assertEqual(scan_page_limit('NetMovies',{'public_video_count':1705}),37)
        self.assertEqual(scan_page_limit('NetMovies',{'public_video_count':100000}),100)
        self.assertEqual(scan_page_limit('NetMovies',{}),30)
