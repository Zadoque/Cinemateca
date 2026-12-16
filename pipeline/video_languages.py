"""Language evidence refers to the particular upload, never the movie's original language."""
import re,unicodedata

def code(value):
    if not isinstance(value,str):return None
    lang=value.strip().lower().replace('_','-').split('-')[0]
    return lang if re.fullmatch(r'[a-z]{2,3}',lang) and lang not in ('und','mul','zxx') else None

def fold(value):
    return ''.join(c for c in unicodedata.normalize('NFKD',value or '').casefold() if not unicodedata.combining(c))

LANG_PATTERNS={'pt':r'(?:portugues(?: brasileiro)?|portuguese|pt[- ]br)', 'es':r'(?:espanol(?: latino| castellano)?|castellano|spanish|es[- ](?:es|mx|419))'}
def video_languages(video):
    s=video.get('snippet',{})
    c=video.get('contentDetails',{})
    default=code(s.get('defaultAudioLanguage'))
    title=fold(s.get('title'))
    # Only explicit language-of-track declarations, not title language or channel nationality.
    text=title+'\n'+fold(s.get('description'))[:12000]
    audio={default:'YOUTUBE_DEFAULT_AUDIO'} if default else {}
    subs={}
    for lang,p in LANG_PATTERNS.items():
        a=rf'\b(?:audio|dublad[oa]|doblad[oa]|doblaje|dubbed|narrad[oa])(?:\s+(?:em|en|in|a|al))?[\s:=-]+{p}\b|\b{p}\s+(?:audio|dubbed|dublad[oa]|doblad[oa])\b'
        b=rf'\b(?:legendas?|legendado|subtitulos?|subtitulado|subtitles?|subbed|captions?)(?:\s+(?:em|en|in|a|al))?[\s:=-]+{p}\b|\b{p}\s+(?:subtitles?|captions?|legendas?|subtitulos?)\b'
        if re.search(a,text):audio.setdefault(lang,'UPLOADER_DECLARATION')
        # Common full-film title tags, e.g. "Película completa en español latino".
        if re.search(rf'\b(?:pelicula(?:\s+\w+){{0,3}}\s+completa|filme(?:\s+\w+){{0,3}}\s+completo|full(?:\s+\w+){{0,3}}\s+(?:movie|film))(?:\s+(?:dublad[oa]|doblad[oa]|dubbed))?\s+(?:en|em|in)\s+{p}\b',title):audio.setdefault(lang,'UPLOADER_DECLARATION')
        if re.search(b,text):subs[lang]='UPLOADER_DECLARATION'
    return {'audio_languages':sorted(audio),'subtitle_languages':sorted(subs),'audio_language_evidence':audio,'subtitle_language_evidence':subs,'captions_available':{'true':True,'false':False}.get(str(c.get('caption','')).lower()),'language_status':'DOCUMENTED' if audio or subs else 'UNKNOWN'}

def preferred_language(info):
    return bool({'pt','es'} & (set(info.get('audio_languages',[]))|set(info.get('subtitle_languages',[]))))
