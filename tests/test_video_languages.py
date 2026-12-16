import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pipeline'))
from video_languages import video_languages,preferred_language
class VideoLanguageTests(unittest.TestCase):
    def test_audio_not_title_language(self):
        m=video_languages({'snippet':{'defaultLanguage':'pt-BR','defaultAudioLanguage':'es-MX'},'contentDetails':{'caption':'true'}})
        self.assertEqual(m['audio_languages'],['es'])
        self.assertEqual(m['subtitle_languages'],[])
        self.assertTrue(m['captions_available'])
        self.assertTrue(preferred_language(m))
    def test_explicit_declarations(self):
        m=video_languages({'snippet':{'title':'Filme completo','description':'Áudio em português. Subtítulos en español latino.'}})
        self.assertEqual(m['audio_languages'],['pt'])
        self.assertEqual(m['subtitle_languages'],['es'])
        self.assertEqual(m['audio_language_evidence']['pt'],'UPLOADER_DECLARATION')
    def test_spanish_title_tag(self):
        m=video_languages({'snippet':{'title':'Película completa en español latino'}})
        self.assertEqual(m['audio_languages'],['es'])
    def test_unknown(self):
        m=video_languages({'snippet':{'defaultLanguage':'pt','title':'Filme completo'},'contentDetails':{'caption':'true'}})
        self.assertEqual(m['language_status'],'UNKNOWN')
        self.assertFalse(preferred_language(m))

    def test_genre_before_full_movie_and_dubbing(self):
        self.assertEqual(video_languages({'snippet':{'title':'Full Action Movie in Spanish'}})['audio_languages'],['es'])
        self.assertEqual(video_languages({'snippet':{'title':'Filme Completo Dublado em Português'}})['audio_languages'],['pt'])
        self.assertEqual(video_languages({'snippet':{'title':'Película de Terror Completa en Español'}})['audio_languages'],['es'])
