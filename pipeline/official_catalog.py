#!/usr/bin/env python3
"""Discover official full films; keep provider players, ads and regional controls intact."""
import concurrent.futures, html, json, os, re, sys, time, unicodedata
from pathlib import Path
from urllib.parse import urlencode,urlsplit,parse_qs,urljoin
from urllib.request import Request,urlopen
from urllib.error import HTTPError,URLError
from catalog_policy import eligible_movie,eligible_public_movie,eligible_language,MIN_RUNTIME_SECONDS
from tmdb_client import api as tmdb_api, client as tmdb_client, BudgetExceeded
from retry_queue import run_queue
from channel_discovery import resolve_candidates
from video_languages import video_languages, preferred_language
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'site/data'
CHANNELS=json.loads((ROOT/'pipeline/official-channels.json').read_text())
CANDIDATES=json.loads((ROOT/'pipeline/official-candidates.json').read_text())
BY_NAME={c['name']:c for c in CHANNELS}
BLOCKED_BR={r['video_id'] for r in json.loads((ROOT/'pipeline/blocked-videos.json').read_text()) if r.get('country')=='BR'}
def blocked_br(video):return video in BLOCKED_BR
UA='CinematecaOfficialCatalog/1.0 (https://github.com/Zadoque/Cinemateca)'
FILMELIER=BY_NAME['Filmelier TV BR']['evidence']
ID=re.compile(r'^[A-Za-z0-9_-]{11}$')
FULL=re.compile(r'\b(?:full(?:\s+[\w-]+){0,4}\s+(?:movie|film|documentary)|(?:filme|pel[ií]cula|film)(?:\s+[\w-]+){0,3}\s+complet[oa]|longa completo|filme na [ií]ntegra|full length|filme dublado completo)\b',re.I)
EXCLUDE=re.compile(r'\b(?:trailer|teaser|clip|clipe|making.of|episode|epis[oó]dio|part[ea]?\s+\d+|part (?:one|two|three|four)|temporada|season|shorts|commentary|entrevista|interview|compilation|compila[cç][aã]o)\b',re.I)
def norm(s):
    return ' '.join(re.sub(r'[^\w]+',' ',unicodedata.normalize('NFKD',s or '').encode('ascii','ignore').decode().casefold()).split())
def read_url(url,params=None,headers=None,as_json=True):
    if params: url+='?'+urlencode(params)
    req=Request(url,headers={'User-Agent':UA,'Accept':'application/json' if as_json else 'text/html',**(headers or {})})
    with urlopen(req,timeout=25) as r:
        raw=r.read(12_000_000)
    return json.loads(raw) if as_json else raw.decode('utf-8','replace')
def video_id(url):
    try:
        u=urlsplit(url)
        if u.scheme!='https' or u.username or u.password or u.port:return None
        if u.hostname in ('www.youtube.com','youtube.com','m.youtube.com') and u.path=='/watch': v=parse_qs(u.query).get('v',[''])[0]
        elif u.hostname=='youtu.be':v=u.path.strip('/')
        elif u.hostname in ('www.youtube.com','youtube.com','www.youtube-nocookie.com') and u.path.startswith('/embed/'):v=u.path.split('/')[2]
        else:return None
        return v if ID.fullmatch(v) else None
    except ValueError:return None
def duration(value):
    m=re.fullmatch(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?',value or '')
    return sum(int(n or 0)*factor for n,factor in zip(m.groups(),(3600,60,1))) if m else 0
def available_video(v,channel_id):
    s=v.get('snippet',{}); status=v.get('status',{}); c=v.get('contentDetails',{}); region=c.get('regionRestriction',{})
    return (not blocked_br(v.get('id')) and s.get('channelId')==channel_id and status.get('privacyStatus')=='public' and status.get('embeddable') is True
      and s.get('liveBroadcastContent','none')=='none' and c.get('contentRating',{}).get('ytRating')!='ytAgeRestricted'
      and ('allowed' not in region or 'BR' in region['allowed']) and 'BR' not in region.get('blocked',[])
      and duration(c.get('duration'))>=MIN_RUNTIME_SECONDS)
_last_yt_request=0.
_last_yt_search=0.
YT_STATS={'attempts':{},'errors':{},'retries':0}
def yt(api,key,**params):
    global _last_yt_request,_last_yt_search
    for attempt in range(3):
        now=time.monotonic()
        wait=max(0,.4-(now-_last_yt_request))
        if api=='search':wait=max(wait,5-(now-_last_yt_search))
        if wait:time.sleep(wait)
        _last_yt_request=time.monotonic()
        if api=='search':_last_yt_search=_last_yt_request
        YT_STATS['attempts'][api]=YT_STATS['attempts'].get(api,0)+1
        try:return read_url('https://www.googleapis.com/youtube/v3/'+api,{'key':key,**params})
        except HTTPError as e:
            reason=''
            try:
                errors=json.loads(e.read(65536)).get('error',{}).get('errors',[])
                reason=','.join(str(x.get('reason','')) for x in errors)
                reason=re.sub(r'[^A-Za-z0-9_,.-]','',reason)[:150]
            except (ValueError,TypeError,AttributeError):pass
            label='YouTube Data API HTTP '+str(e.code)+(' ('+reason+')' if reason else '')
            YT_STATS['errors'][api+': '+label]=YT_STATS['errors'].get(api+': '+label,0)+1
            # Never try to circumvent a daily quota. Respect Retry-After; if
            # the requested delay is too long, defer instead of retrying early.
            retryable=(e.code in (429,500,502,503,504) or 'rateLimitExceeded' in reason) and not any(x in reason.lower() for x in ('quotaexceeded','dailylimitexceeded'))
            try:delay=max(5*(2**attempt),float(e.headers.get('Retry-After') or 0))
            except (ValueError,TypeError,AttributeError):
                # Retry-After may be an HTTP date; defer rather than ignoring it.
                delay=61
            if retryable and attempt<2 and delay<=60:
                YT_STATS['retries']+=1;time.sleep(delay);continue
            raise RuntimeError(label) from None
        except (URLError,TimeoutError,ValueError):
            label='YouTube Data API communication failed'
            YT_STATS['errors'][api+': '+label]=YT_STATS['errors'].get(api+': '+label,0)+1
            if attempt<2:
                YT_STATS['retries']+=1;time.sleep(5*(2**attempt));continue
            raise RuntimeError(label) from None
def resolve_channels(key):
    resolved={}
    for c in CHANNELS:
        query={'id':c['channel_id']} if c.get('channel_id') else {'forHandle':c['handle']}
        items=yt('channels',key,part='id,snippet,contentDetails',**query).get('items',[])
        if len(items)==1:
            row=items[0]
            resolved[c['name']]={**c,'channel_id':row['id'],'uploads':row['contentDetails']['relatedPlaylists']['uploads']}
    return resolved
def oembed(c):
    """A public embeddable response with exact official channel URL, not a playback test."""
    try:
        data=read_url('https://www.youtube.com/oembed',{'url':'https://www.youtube.com/watch?v='+c['video_id'],'format':'json'})
    except (HTTPError,URLError,TimeoutError,ValueError):
        return None
    conf=BY_NAME[c['channel']]
    u=urlsplit(data.get('author_url',''))
    if u.hostname not in ('youtube.com','www.youtube.com'):return None
    path=u.path.rstrip('/').casefold()
    paths={'/'+conf['handle'].casefold()}
    if conf.get('channel_id'):paths.add('/channel/'+conf['channel_id'].casefold())
    if conf['name']=='Museu Mazzaropi': paths.add('/c/museumazzaropi')
    if path not in paths:return None
    if c['video_id'] not in html.unescape(data.get('html','')):return None
    if EXCLUDE.search(data.get('title','')):return None
    return data
def candidate_record(c,seconds=None,validation='OFFICIAL_OEMBED',poster=None,language_info=None):
    if blocked_br(c['video_id']):return None
    m={'id':'yt-'+c['video_id'],'title':c['title'],'original_title':c.get('original_title',c['title']),'year':c['year'],'runtime':round(seconds/60) if seconds is not None else c['runtime'],'genres':c.get('genres',[]),'directors':c.get('directors',[]),'metadata_status':'matched','playback_status':'NOT_TESTED'}
    if language_info is not None:m['languages']=language_info
    elif c.get('languages'):m['languages']=c['languages']
    if seconds is not None:m['duration_seconds']=seconds
    if poster and urlsplit(poster).hostname in ('i.ytimg.com','img.youtube.com','image.tmdb.org'):m['poster']=poster
    m['source']={'type':'youtube','video_id':c['video_id'],'authorized':True,'license':'Publicação oficial; direitos reservados','credit':c['channel'],'collection':c['channel'],'rights_evidence':c['evidence'],'status':'AUTHORIZED_EMBED','availability_validation':validation,'official_channel':c['channel'],'region_status':'API_AVAILABLE_BR' if validation=='YOUTUBE_API_EMBEDDABLE_BR' else 'UNVERIFIED_BR'}
    return m if eligible_movie(m) else None
def filmelier_discovery():
    """Discover links only from the distributor's own free YouTube film pages."""
    from bs4 import BeautifulSoup
    pages=set()
    for i in range(1,8):
        text=read_url(FILMELIER,{'page':i},as_json=False)
        soup=BeautifulSoup(text,'html.parser')
        more=set()
        for a in soup.select('a[href]'):
            href=urljoin(FILMELIER,a['href'])
            u=urlsplit(href)
            if u.hostname=='www.filmelier.com' and re.fullmatch(r'/br/filmes/\d+/[^/]+/?',u.path):
                more.add('https://www.filmelier.com'+u.path)
        if not more-pages:break
        pages.update(more)
    def parse(page):
        try:
            soup=BeautifulSoup(read_url(page,as_json=False),'html.parser')
            return parse_filmelier_page(soup,page)
        except (HTTPError,URLError,TimeoutError,ValueError):return None
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        return [x for x in pool.map(parse,sorted(pages)) if x]
def parse_filmelier_page(soup,page):
    # A free provider label must be attached to this exact YouTube link.
    found=set()
    for label in soup.find_all(string=lambda x:x and x.strip()=='Filmelier TV YouTube'):
        node=label.parent
        for _ in range(6):
            if not node:break
            ids={video_id(a.get('href','')) for a in node.select('a[href]')}-{None}
            t=norm(node.get_text(' ',strip=True))
            if len(ids)==1 and 'com anuncios' in t and 'aluguel' not in t and 'compra' not in t:
                found.update(ids);break
            if len(ids)>1:break
            node=node.parent
    if len(found)!=1:return None
    text=soup.get_text('\n',strip=True)
    name=soup.find('h1')
    if not name:return None
    yr=re.search(r'Ano de produ[cç][aã]o\s*(\d{4})',text)
    r=re.search(r'Dura[cç][aã]o\s*(?:(\d+)\s*h\s*)?(\d+)\s*min',text)
    if not yr or not r:return None
    # The production year is a conservative eligibility check, but not the
    # original release year; require the TMDB match before auto-publishing.
    orig=re.search(r'T[ií]tulo Original\s*\n([^\n]+)',text)
    runtime=int(r[1] or 0)*60+int(r[2])
    if int(yr[1])<1965 or runtime<40:return None
    return {'video_id':next(iter(found)),'title':name.get_text(strip=True),'original_title':orig[1].strip() if orig else name.get_text(strip=True),'production_year':int(yr[1]),'runtime':runtime,'channel':'Filmelier TV BR','evidence':page,'discovery':'official_title_page'}
MATCH_VERSION=3
RECOVERY_LIMIT=2500
DEFAULT_SCAN_PAGES=18
def title_text(value):
    # Preserve letters/numbers, internal punctuation and accents; strip decorative
    # Unicode symbols at the edges (not parts of film names).
    return re.sub(r'^[^\w]+|[^\w]+$','',value.strip(),flags=re.UNICODE).strip()

def clean_video_title(title,channel):
    title=unicodedata.normalize('NFKC',title)
    if EXCLUDE.search(title):return None
    if channel=='Korean Classic Film':
        m=re.search(r'\((19\d{2}|20\d{2})\)\s*/\s*(.+)',title)
        if not m:return None
        return re.sub(r'\s*\([^)]*\)\s*$','',m[2]).strip(),int(m[1])
    if not FULL.search(title):return None
    title=re.sub(r'^\[4K\]\s*','',title,flags=re.I)
    # Pipe, double slash and promotional bullets are common distributor formats.
    title=re.split(r'\s*(?:\||//|[•🎬🎞🧨])\s*|\s+-\s+(?:filme|full|pel[ií]cula|dublado|legendado)',title_text(title),maxsplit=1,flags=re.I)[0]
    title=re.sub(r'\s*\([^()]*\b(?:filme|pel[ií]cula|full)\s+complet[oa][^()]*\)\s*(r'^Mazzaropi\s*-\s*','',title,flags=re.I)
    y=re.search(r'\((19\d{2}|20\d{2})\)',title)
    if y:title=title[:y.start()]
    title=title_text(title)
    return (title,int(y[1]) if y else None) if len(title)>=3 else None

def title_options(title,description,channel):
    options=[]
    # Only structured original/localized-title declarations are trusted as
    # additional queries; never use an arbitrary cast name as a film title.
    for m in re.finditer(r'^\s*(?:t[ií]tulo original|original title|t[ií]tulo em portugu[eê]s|t[ií]tulo en espa[nñ]ol|t[ií]tulo de la pel[ií]cula)\s*:\s*([^\r\n]{3,150})',description or '',re.I|re.M):
        value=title_text(m[1])
        if value and not EXCLUDE.search(value):options.append(value)
    cleaned=clean_video_title(title,channel)
    if cleaned:options.append(cleaned[0])
    # A literal segment preceding the full-film label is preferable to the
    # marketing headline, e.g. "Watch now | Mortdecai | Filme Completo".
    parts=re.split(r'\s*(?:\||//|[•🎬🎞🧨])\s*',title)
    for i,p in enumerate(parts):
        if i and FULL.search(p):
            v=title_text(re.sub(r'\s*\((?:19|20)\d{2}\)\s*$','',parts[i-1]))
            if len(v)>=3 and not FULL.search(v) and not EXCLUDE.search(v):options.append(v)
    return list(dict.fromkeys(options))[:3]

def marketing_title(title,channel):
    """Extract only explicit actor marketing constructions; verify in TMDB."""
    cleaned=clean_video_title(title,channel)
    if not cleaned:return None,()
    value=cleaned[0]
    patterns=(r'^(?:com|con)\s+(.+?)\s*:\s*(.+)$',r'^(.+?)\s+(?:em|en)\s*:\s*(.+)$')
    for pattern in patterns:
        m=re.match(pattern,value,re.I)
        if m:
            names,film=m.groups()
            break
    else:
        m=re.match(r'^(.+?)\s+(?:com|con|starring|avec)\s+(.+)$',value,re.I)
        if not m:return None,()
        film,names=m.groups()
    actors=tuple(title_text(n) for n in re.split(r'\s+(?:e|y|and|&)\s+|\s*,\s*',names,flags=re.I))
    if not actors or not all(2<=len(n.split())<=5 and all(ch.isalpha() or ch in " .'-" for ch in n) for n in actors):
        return None,()
    return title_text(film),actors

def tmdb_match(title,year_hint,runtime,token,original=None,prefer_spanish=False,actors=(),diagnostics=None):
    if not token:return None
    diagnostics=diagnostics if diagnostics is not None else []
    keys={norm(title),norm(original or title)}-{''}
    locales=('es-MX','es-ES','pt-BR') if prefer_spanish else ('pt-BR','pt-PT')
    actor_keys={norm(a) for a in actors}
    for query in dict.fromkeys((original or title,title)):
        for locale in locales:
            data=tmdb_api('search/movie',query=query,language=locale,include_adult='false')
            rows=data.get('results',[])
            if not rows:diagnostics.append('NO_SEARCH_RESULTS');continue
            candidates={}
            exact={}
            for row in rows:
                is_exact=bool(keys.intersection({norm(row.get('title')),norm(row.get('original_title'))}))
                if not re.match(r'\d{4}',row.get('release_date') or ''):
                    if is_exact:diagnostics.append('MISSING_YEAR')
                    continue
                year=int(row['release_date'][:4])
                if year<1965 or (year_hint and abs(year-year_hint)>1):
                    if is_exact:diagnostics.append('YEAR_MISMATCH_OR_INELIGIBLE')
                    continue
                candidates[row['id']]=row
                if is_exact:exact[row['id']]=row
            # Alternative titles are an exact, independently returned TMDB
            # alias, not fuzzy similarity. Limit expensive ambiguous queries.
            matches=exact or candidates
            if len(matches)>4:
                diagnostics.append('AMBIGUOUS_SEARCH' if exact else 'NO_EXACT_TITLE')
                if exact:return None
                continue
            valid=[]
            for mid in matches:
                d=tmdb_api('movie/'+str(mid),language='pt-BR',append_to_response='credits,keywords,images,alternative_titles',include_image_language='pt,en,null')
                aliases={norm(a.get('title')) for a in d.get('alternative_titles',{}).get('titles',[])}
                if mid not in exact and not keys.intersection(aliases|{norm(d.get('title')),norm(d.get('original_title'))}):
                    diagnostics.append('NO_EXACT_TITLE');continue
                minutes=d.get('runtime') or 0
                date=d.get('release_date') or ''
                if not re.match(r'\d{4}',date):diagnostics.append('MISSING_YEAR');continue
                year=int(date[:4])
                if d.get('id')!=mid or year<1965 or (year_hint and abs(year-year_hint)>1):
                    diagnostics.append('YEAR_MISMATCH_OR_INELIGIBLE');continue
                if minutes<40 or abs(minutes-runtime)>max(8,minutes*.12):
                    diagnostics.append('RUNTIME_MISMATCH');continue
                if actor_keys:
                    cast={norm(a.get('name')) for a in d.get('credits',{}).get('cast',[])}
                    if not actor_keys.issubset(cast):
                        diagnostics.append('CAST_MISMATCH');continue
                valid.append(d)
            if len(valid)>1:diagnostics.append('AMBIGUOUS_MATCH');return None
            if len(valid)==1:
                d=valid[0]
                return {'title':d.get('title') or title,'original_title':d.get('original_title') or query,'year':int(d['release_date'][:4]),'runtime':runtime,'genres':[g['name'] for g in d.get('genres',[])],'tmdb_id':d['id'],'poster':'https://image.tmdb.org/t/p/w342'+d['poster_path'] if d.get('poster_path') else None}
    return None

def scan_page_limit(name,channel):
    return 30 if name in BY_NAME else max(DEFAULT_SCAN_PAGES,min(30,int(channel.get('scan_pages',6))))

def discover_api(key,token,resolved,known_ids=None,queue_report=None,prior_outcomes=None):
    results=[]
    seen_video=set(known_ids or ())
    scan_stats={}
    scan_caps=[];scan_errors={}
    language_excluded=0
    recovery_count=0
    prior_outcomes=prior_outcomes or {}
    cutoff=time.time()-7*86400
    for name,c in resolved.items():
        ids=[]; page=None
        for _ in range(scan_page_limit(name,c)):
            params={'part':'contentDetails','playlistId':c['uploads'],'maxResults':50}
            if page:params['pageToken']=page
            try:p=yt('playlistItems',key,**params)
            except RuntimeError as e:
                scan_errors[name]=str(e);break
            ids.extend(x['contentDetails']['videoId'] for x in p.get('items',[]))
            page=p.get('nextPageToken')
            if not page:break
        if page and name not in scan_errors:scan_caps.append(name)
        for start in range(0,len(ids),50):
            try:videos=yt('videos',key,part='snippet,contentDetails,status',id=','.join(ids[start:start+50])).get('items',[])
            except RuntimeError as e:
                scan_errors[name]=str(e);break
            for v in videos:
                if v['id'] in seen_video or not available_video(v,c['channel_id']):continue
                seen_video.add(v['id'])
                if not preferred_language(video_languages(v)):
                    language_excluded+=1
                    continue
                s=v['snippet']
                old=prior_outcomes.get(v['id'],{})
                if old.get('ts',0)>cutoff and old.get('title')==s.get('title'):
                    if old.get('status')=='BAD_RESPONSE':continue
                    if old.get('status')=='NO_MATCH' and old.get('match_version',1)>=MATCH_VERSION:continue
                t=clean_video_title(s.get('title',''),name)
                if not t:continue
                title,year=t
                desc=s.get('description','')
                hint=re.search(r'(?:Year of production|Ano de produ[cç][aã]o|Ano de lan[cç]amento|Año de producci[oó]n|Año de estreno)\s*:\s*(\d{4})',desc,re.I)
                if hint:year=int(hint[1])
                seconds=duration(v['contentDetails']['duration'])
                results.append((v,c,title,year,seconds))
        scan_stats[name]=len(ids)
        print('Channel scanned:',name,len(ids),flush=True)
        if any(x in scan_errors.get(name,'').lower() for x in ('quotaexceeded','dailylimitexceeded','http 429','http 401','http 403')):
            break
    def match(x):
        v,c,title,year,seconds=x
        # Marketing titles often put the actual film after a pipe.
        options=title_options(v['snippet'].get('title',''),v['snippet'].get('description',''),c['name'])
        stripped,actors=marketing_title(v['snippet'].get('title',''),c['name'])
        if stripped:options=list(dict.fromkeys([stripped,*options]))[:4]
        diagnostics=[]
        info=video_languages(v)
        spanish='es' in info['audio_languages'] or 'es' in info['subtitle_languages']
        data=None
        for option in options:
            data=tmdb_match(option,year,seconds/60,token,prefer_spanish=spanish,actors=actors,diagnostics=diagnostics)
            if data:break
        if not data:return None,sorted(set(diagnostics)) or ['NO_TITLE_OPTION']
        d=candidate_record({**data,'video_id':v['id'],'channel':c['name'],'evidence':c['evidence']},seconds,'YOUTUBE_API_EMBEDDABLE_BR',data.get('poster') or v['snippet'].get('thumbnails',{}).get('high',{}).get('url'),language_info=info)
        if d:d['tmdb_id']=data['tmdb_id']
        return d,[] if d else ['POLICY_REJECTED']
    # Round-robin across channels, so one large channel cannot exhaust TMDB.
    buckets={}
    for x in results:buckets.setdefault(x[1]['name'],[]).append(x)
    ordered=[]
    while buckets:
        for name in list(buckets):
            ordered.append(buckets[name].pop(0))
            if not buckets[name]:del buckets[name]
    # Stable priority: Portuguese/Spanish evidence first, then other/unknown; preserve round-robin.
    # Fresh candidates retain precedence; recover old negatives gradually.
    fresh=[];recovery=[]
    for x in ordered:
        old=prior_outcomes.get(x[0]['id'],{})
        if old.get('status')=='NO_MATCH' and old.get('match_version',1)<MATCH_VERSION:recovery.append(x)
        else:fresh.append(x)
    # Retry v2 failures first: they have not seen cast/alias disambiguation.
    recovery.sort(key=lambda x:-prior_outcomes.get(x[0]['id'],{}).get('match_version',1))
    selected_recovery=recovery[:RECOVERY_LIMIT]
    recovery_count=len(selected_recovery)
    # Interleave recovery with fresh candidates so either class can progress
    # even when the shared TMDB budget is reached.
    ordered=[]
    from collections import deque
    f=deque(fresh);r=deque(selected_recovery)
    while f or r:
        for _ in range(3):
            if f:ordered.append(f.popleft())
        if r:ordered.append(r.popleft())
    print('TMDB matching started:',len(ordered),'candidates;',sum(preferred_language(video_languages(x[0])) for x in ordered),'PT/ES priority',flush=True)
    done,q=run_queue(ordered,match,key=lambda x:x[0]['id'],label='TMDB discovery',stats=tmdb_client().stats,workers=int(os.getenv('TMDB_WORKERS','16')))
    outcomes={vid:o for vid,o in prior_outcomes.items() if o.get('ts',0)>cutoff}
    titles={x[0]['id']:x[0]['snippet'].get('title') for x in ordered}
    for x,(m,reasons) in done:
        outcomes[x[0]['id']]={'status':'MATCHED' if m else 'NO_MATCH','ts':time.time(),'title':titles[x[0]['id']],'match_version':MATCH_VERSION,'reasons':reasons}
    for failure in q['bad']:
        outcomes[failure['id']]={'status':'BAD_RESPONSE','ts':time.time(),'title':titles[failure['id']],'reason':failure['reason'],'match_version':MATCH_VERSION}
    negative_reasons={}
    for _,(m,reasons) in done:
        for reason in reasons:negative_reasons[reason]=negative_reasons.get(reason,0)+1
    if queue_report is not None:queue_report.update(q,video_outcomes=outcomes,scanned_by_channel=scan_stats,scanned_uploads=sum(scan_stats.values()),language_excluded_before_tmdb=language_excluded,match_version=MATCH_VERSION,recovery_queued=recovery_count,recovery_waiting=max(0,len(recovery)-recovery_count),scan_capped_channels=scan_caps,scan_errors=scan_errors,no_match_reasons=negative_reasons)
    return [m for _,(m,_) in done if m]

def main():
    token=os.getenv('TMDB_READ_TOKEN','').strip()
    key=os.getenv('YOUTUBE_API_KEY','').strip() or os.getenv('GOOGLE_DRIVE_API_KEY','').strip()
    existing=json.loads((DATA/'catalog.json').read_text())
    rows={m['id']:m for m in existing if eligible_public_movie(m) and not blocked_br(m.get('source',{}).get('video_id'))}
    for m in rows.values():
        s=m.get('source',{})
        if s.get('type')=='youtube':
            s['region_status']='API_AVAILABLE_BR' if s.get('availability_validation')=='YOUTUBE_API_EMBEDDABLE_BR' else 'UNVERIFIED_BR'
    report={'before':len(rows),'curated_candidates':len(CANDIDATES),'api':'NOT_CONFIGURED','official_page_discovered':0}
    curated={c['video_id']:c for c in CANDIDATES if not blocked_br(c['video_id'])}
    # Unknown-language records are private pipeline candidates, not public movies.
    review_path=ROOT/'pipeline/language-review.json'
    review=json.loads(review_path.read_text()) if review_path.exists() else []
    # Revalidate previously published and pending-language YouTube titles.
    for m in list(rows.values())+review:
        s=m.get('source',{})
        if s.get('type')=='youtube' and s.get('official_channel') and s.get('video_id'):
            curated.setdefault(s['video_id'],{**m,'video_id':s['video_id'],'channel':s['official_channel'],'evidence':s['rights_evidence']})
    try:
        discovered=filmelier_discovery()
        report['official_page_discovered']=len(discovered)
        candidates=[c for c in discovered if c['video_id'] not in curated and not blocked_br(c['video_id'])]
        done,report['filmelier_queue']=run_queue(candidates,lambda c:tmdb_match(c['title'],c['production_year'],c['runtime'],token,c.get('original_title')),key=lambda c:c['video_id'],label='Filmelier metadata',stats=tmdb_client().stats,workers=int(os.getenv('TMDB_WORKERS','16')))
        for c,m in done:
            if m:curated[c['video_id']]={**c,**m}
    except Exception as e:
        report['official_page_error']=type(e).__name__
    resolved={};api_records={};api_verified=False
    if key:
        try:
            resolved=resolve_channels(key)
            prior={}
            report_path=DATA/'official-report.json'
            if report_path.exists():prior=json.loads(report_path.read_text()).get('candidate_registry',{})
            report['candidate_discovery_metrics']={}
            additional,registry=resolve_candidates(key,yt,prior,{c['channel_id'] for c in resolved.values()},metrics=report['candidate_discovery_metrics'])
            resolved.update(additional)
            report['candidate_registry']=registry
            report['candidate_sources']=len(registry)
            report['candidate_sources_approved']=len(additional)
            for start in range(0,len(curated),50):
                items=yt('videos',key,part='snippet,contentDetails,status',id=','.join(list(curated)[start:start+50])).get('items',[])
                api_records.update({v['id']:v for v in items})
            api_verified=True
            report['api']='AVAILABLE'
        except RuntimeError as e:
            report['api']=str(e)
    count=0
    pending=0
    rejected=[]
    for c in curated.values():
        if not eligible_movie(c) or blocked_br(c['video_id']):continue
        conf=resolved.get(c['channel'])
        if api_verified and conf:
            v=api_records.get(c['video_id'])
            if not v or not available_video(v,conf['channel_id']):
                rows.pop('yt-'+c['video_id'],None)
                rejected.append({'id':c['video_id'],'title':c['title'],'reason':'UNAVAILABLE_OR_REGION_OR_CHANNEL_OR_DURATION'})
                continue
            if not preferred_language(video_languages(v)):
                rows.pop('yt-'+c['video_id'],None)
                rejected.append({'id':c['video_id'],'title':c['title'],'reason':'NO_DOCUMENTED_PT_ES'})
                continue
            seconds=duration(v['contentDetails']['duration'])
            if abs(seconds/60-c['runtime'])>max(8,c['runtime']*.12):
                rows.pop('yt-'+c['video_id'],None)
                rejected.append({'id':c['video_id'],'title':c['title'],'reason':'DURATION_MISMATCH'})
                continue
            m=candidate_record(c,seconds,'YOUTUBE_API_EMBEDDABLE_BR',v['snippet'].get('thumbnails',{}).get('high',{}).get('url'),language_info=video_languages(v))
        else:
            # oEmbed proves neither regional access nor video duration.
            # Keep existing unconfirmed titles labeled; do not promote new ones.
            pending+=1
            continue
        if m:
            previous=rows.get(m['id'],{})
            if (previous.get('poster') or '').startswith('https://image.tmdb.org/'):
                m['poster']=previous['poster'];m['poster_source']='TMDB'
            rows[m['id']]={**previous,**m};count+=1
    report['curated_validated']=count
    report['rejected_candidates']=rejected
    report['resolved_channels']=sorted(resolved)
    report['pending_regional_validation']=pending
    if api_verified and token:
        try:
            report['discovery_queue']={}
            previous_report=json.loads((DATA/'official-report.json').read_text()) if (DATA/'official-report.json').exists() else {}
            additions=discover_api(key,token,resolved,{m['source']['video_id'] for m in rows.values() if m.get('source',{}).get('type')=='youtube' and m.get('source',{}).get('region_status')=='API_AVAILABLE_BR' and m.get('languages',{}).get('language_status') in ('DOCUMENTED','UNKNOWN')},queue_report=report['discovery_queue'],prior_outcomes=previous_report.get('discovery_queue',{}).get('video_outcomes',{}))
            for m in additions:rows[m['id']]=m
            report['channel_imported']=len(additions)
        except RuntimeError as e:report['channel_import_error']=str(e)
    # Deduplicate across source providers and encodings by canonical identity.
    merged={}
    tmdb_seen=set()
    for m in rows.values():
        if not eligible_public_movie(m) or blocked_br(m.get('source',{}).get('video_id')):continue
        mid=m.get('tmdb_id')
        if mid is not None and mid in tmdb_seen:continue
        identity=(norm(m.get('original_title') or m['title']),m['year'])
        if identity not in merged or (m.get('source',{}).get('availability_validation')=='YOUTUBE_API_EMBEDDABLE_BR' and merged[identity].get('source',{}).get('availability_validation')!='YOUTUBE_API_EMBEDDABLE_BR'):
            merged[identity]=m
            if mid is not None:tmdb_seen.add(mid)
    result=sorted(merged.values(),key=lambda m:(norm(m['title']),m['year']))
    if not result:raise RuntimeError('No eligible movies; refusing empty catalog')
    report['youtube_request_stats']=YT_STATS
    report['catalog']=len(result)
    report['by_source']={name:sum(m['source'].get('collection')==name for m in result) for name in sorted({m['source'].get('collection','') for m in result})}
    report['playback_verified']=0
    report['language_counts']={lang:{'audio':sum(lang in m.get('languages',{}).get('audio_languages',[]) for m in result),'subtitles_declared':sum(lang in m.get('languages',{}).get('subtitle_languages',[]) for m in result)} for lang in ('pt','es')}
    report['language_unknown']=sum(not m.get('languages',{}).get('audio_languages') and not m.get('languages',{}).get('subtitle_languages') for m in result)
    report['tmdb_discovery_requests']=tmdb_client().stats() if token else {}
    report['blocked_br_excluded']=len(BLOCKED_BR)
    report['youtube_api_available_br']=sum(m.get('source',{}).get('region_status')=='API_AVAILABLE_BR' for m in result)
    report['youtube_region_unverified']=sum(m.get('source',{}).get('region_status')=='UNVERIFIED_BR' for m in result)
    for filename,content in [('catalog.json',result),('playable.json',result),('official-report.json',report)]:
        p=DATA/filename;tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(content,ensure_ascii=False,indent=2)+'\n');tmp.replace(p)
    print(json.dumps({**report,'discovery_queue':{k:v for k,v in report.get('discovery_queue',{}).items() if k!='video_outcomes'}},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
, '',title,flags=re.I)
    title=FULL.sub('',title)
    title=re.sub(r'^Mazzaropi\s*-\s*','',title,flags=re.I)
    y=re.search(r'\((19\d{2}|20\d{2})\)',title)
    if y:title=title[:y.start()]
    title=title_text(title)
    return (title,int(y[1]) if y else None) if len(title)>=3 else None

def title_options(title,description,channel):
    options=[]
    # Only structured original/localized-title declarations are trusted as
    # additional queries; never use an arbitrary cast name as a film title.
    for m in re.finditer(r'^\s*(?:t[ií]tulo original|original title|t[ií]tulo em portugu[eê]s|t[ií]tulo en espa[nñ]ol|t[ií]tulo de la pel[ií]cula)\s*:\s*([^\r\n]{3,150})',description or '',re.I|re.M):
        value=title_text(m[1])
        if value and not EXCLUDE.search(value):options.append(value)
    cleaned=clean_video_title(title,channel)
    if cleaned:options.append(cleaned[0])
    # A literal segment preceding the full-film label is preferable to the
    # marketing headline, e.g. "Watch now | Mortdecai | Filme Completo".
    parts=re.split(r'\s*(?:\||//|[•🎬🎞🧨])\s*',title)
    for i,p in enumerate(parts):
        if i and FULL.search(p):
            v=title_text(re.sub(r'\s*\((?:19|20)\d{2}\)\s*$','',parts[i-1]))
            if len(v)>=3 and not FULL.search(v) and not EXCLUDE.search(v):options.append(v)
    return list(dict.fromkeys(options))[:3]

def tmdb_match(title,year_hint,runtime,token,original=None,prefer_spanish=False):
    if not token:return None
    keys={norm(title),norm(original or title)}-{''}
    locales=('es-MX','es-ES','pt-BR') if prefer_spanish else ('pt-BR','pt-PT')
    for query in dict.fromkeys((original or title,title)):
        for locale in locales:
            data=tmdb_api('search/movie',query=query,language=locale,include_adult='false')
            matches={}
            for row in data.get('results',[]):
                if not keys.intersection({norm(row.get('title')),norm(row.get('original_title'))}):continue
                if not re.match(r'\d{4}',row.get('release_date') or ''):continue
                year=int(row['release_date'][:4])
                if year<1965 or (year_hint and abs(year-year_hint)>1):continue
                matches[row['id']]=row
            # Reject very broad homonyms rather than guessing or spending
            # an unbounded number of requests.
            if len(matches)>4:return None
            valid=[]
            for mid in matches:
                d=tmdb_api('movie/'+str(mid),language='pt-BR',append_to_response='credits,keywords,images',include_image_language='pt,en,null')
                minutes=d.get('runtime') or 0
                date=d.get('release_date') or ''
                if not re.match(r'\d{4}',date):continue
                year=int(date[:4])
                if d.get('id')!=mid or year<1965 or (year_hint and abs(year-year_hint)>1):continue
                if minutes<40 or abs(minutes-runtime)>max(8,minutes*.12):continue
                valid.append(d)
            if len(valid)>1:return None
            if len(valid)==1:
                d=valid[0]
                return {'title':d.get('title') or title,'original_title':d.get('original_title') or query,'year':int(d['release_date'][:4]),'runtime':runtime,'genres':[g['name'] for g in d.get('genres',[])],'tmdb_id':d['id'],'poster':'https://image.tmdb.org/t/p/w342'+d['poster_path'] if d.get('poster_path') else None}
    return None
def discover_api(key,token,resolved,known_ids=None,queue_report=None,prior_outcomes=None):
    results=[]
    seen_video=set(known_ids or ())
    scan_stats={}
    language_excluded=0
    recovery_count=0
    prior_outcomes=prior_outcomes or {}
    cutoff=time.time()-7*86400
    for name,c in resolved.items():
        ids=[]; page=None
        for _ in range(30 if name in BY_NAME else max(6,min(30,int(c.get('scan_pages',6))))):
            params={'part':'contentDetails','playlistId':c['uploads'],'maxResults':50}
            if page:params['pageToken']=page
            p=yt('playlistItems',key,**params)
            ids.extend(x['contentDetails']['videoId'] for x in p.get('items',[]))
            page=p.get('nextPageToken')
            if not page:break
        for start in range(0,len(ids),50):
            videos=yt('videos',key,part='snippet,contentDetails,status',id=','.join(ids[start:start+50])).get('items',[])
            for v in videos:
                if v['id'] in seen_video or not available_video(v,c['channel_id']):continue
                seen_video.add(v['id'])
                if not preferred_language(video_languages(v)):
                    language_excluded+=1
                    continue
                s=v['snippet']
                old=prior_outcomes.get(v['id'],{})
                if old.get('ts',0)>cutoff and old.get('title')==s.get('title'):
                    if old.get('status')=='BAD_RESPONSE':continue
                    if old.get('status')=='NO_MATCH' and old.get('match_version',1)>=MATCH_VERSION:continue
                t=clean_video_title(s.get('title',''),name)
                if not t:continue
                title,year=t
                desc=s.get('description','')
                hint=re.search(r'(?:Year of production|Ano de produ[cç][aã]o|Ano de lan[cç]amento|Año de producci[oó]n|Año de estreno)\s*:\s*(\d{4})',desc,re.I)
                if hint:year=int(hint[1])
                seconds=duration(v['contentDetails']['duration'])
                results.append((v,c,title,year,seconds))
        scan_stats[name]=len(ids)
        print('Channel scanned:',name,len(ids),flush=True)
    def match(x):
        v,c,title,year,seconds=x
        # Marketing titles often put the actual film after a pipe.
        options=title_options(v['snippet'].get('title',''),v['snippet'].get('description',''),c['name'])
        info=video_languages(v)
        spanish='es' in info['audio_languages'] or 'es' in info['subtitle_languages']
        data=None
        for option in options:
            data=tmdb_match(option,year,seconds/60,token,prefer_spanish=spanish)
            if data:break
        if not data:return None
        d=candidate_record({**data,'video_id':v['id'],'channel':c['name'],'evidence':c['evidence']},seconds,'YOUTUBE_API_EMBEDDABLE_BR',data.get('poster') or v['snippet'].get('thumbnails',{}).get('high',{}).get('url'),language_info=info)
        if d:d['tmdb_id']=data['tmdb_id']
        return d
    # Round-robin across channels, so one large channel cannot exhaust TMDB.
    buckets={}
    for x in results:buckets.setdefault(x[1]['name'],[]).append(x)
    ordered=[]
    while buckets:
        for name in list(buckets):
            ordered.append(buckets[name].pop(0))
            if not buckets[name]:del buckets[name]
    # Stable priority: Portuguese/Spanish evidence first, then other/unknown; preserve round-robin.
    # Fresh candidates retain precedence; recover old negatives gradually.
    fresh=[];recovery=[]
    for x in ordered:
        old=prior_outcomes.get(x[0]['id'],{})
        if old.get('status')=='NO_MATCH' and old.get('match_version',1)<MATCH_VERSION:recovery.append(x)
        else:fresh.append(x)
    selected_recovery=recovery[:RECOVERY_LIMIT]
    recovery_count=len(selected_recovery)
    # Interleave recovery with fresh candidates so either class can progress
    # even when the shared TMDB budget is reached.
    ordered=[]
    from collections import deque
    f=deque(fresh);r=deque(selected_recovery)
    while f or r:
        for _ in range(3):
            if f:ordered.append(f.popleft())
        if r:ordered.append(r.popleft())
    print('TMDB matching started:',len(ordered),'candidates;',sum(preferred_language(video_languages(x[0])) for x in ordered),'PT/ES priority',flush=True)
    done,q=run_queue(ordered,match,key=lambda x:x[0]['id'],label='TMDB discovery',stats=tmdb_client().stats,workers=int(os.getenv('TMDB_WORKERS','16')))
    outcomes={vid:o for vid,o in prior_outcomes.items() if o.get('ts',0)>cutoff}
    titles={x[0]['id']:x[0]['snippet'].get('title') for x in ordered}
    for x,m in done:
        outcomes[x[0]['id']]={'status':'MATCHED' if m else 'NO_MATCH','ts':time.time(),'title':titles[x[0]['id']],'match_version':MATCH_VERSION}
    for failure in q['bad']:
        outcomes[failure['id']]={'status':'BAD_RESPONSE','ts':time.time(),'title':titles[failure['id']],'reason':failure['reason'],'match_version':MATCH_VERSION}
    if queue_report is not None:queue_report.update(q,video_outcomes=outcomes,scanned_by_channel=scan_stats,scanned_uploads=sum(scan_stats.values()),language_excluded_before_tmdb=language_excluded,match_version=MATCH_VERSION,recovery_queued=recovery_count,recovery_waiting=max(0,len(recovery)-recovery_count))
    return [m for _,m in done if m]

def main():
    token=os.getenv('TMDB_READ_TOKEN','').strip()
    key=os.getenv('YOUTUBE_API_KEY','').strip() or os.getenv('GOOGLE_DRIVE_API_KEY','').strip()
    existing=json.loads((DATA/'catalog.json').read_text())
    rows={m['id']:m for m in existing if eligible_public_movie(m) and not blocked_br(m.get('source',{}).get('video_id'))}
    for m in rows.values():
        s=m.get('source',{})
        if s.get('type')=='youtube':
            s['region_status']='API_AVAILABLE_BR' if s.get('availability_validation')=='YOUTUBE_API_EMBEDDABLE_BR' else 'UNVERIFIED_BR'
    report={'before':len(rows),'curated_candidates':len(CANDIDATES),'api':'NOT_CONFIGURED','official_page_discovered':0}
    curated={c['video_id']:c for c in CANDIDATES if not blocked_br(c['video_id'])}
    # Unknown-language records are private pipeline candidates, not public movies.
    review_path=ROOT/'pipeline/language-review.json'
    review=json.loads(review_path.read_text()) if review_path.exists() else []
    # Revalidate previously published and pending-language YouTube titles.
    for m in list(rows.values())+review:
        s=m.get('source',{})
        if s.get('type')=='youtube' and s.get('official_channel') and s.get('video_id'):
            curated.setdefault(s['video_id'],{**m,'video_id':s['video_id'],'channel':s['official_channel'],'evidence':s['rights_evidence']})
    try:
        discovered=filmelier_discovery()
        report['official_page_discovered']=len(discovered)
        candidates=[c for c in discovered if c['video_id'] not in curated and not blocked_br(c['video_id'])]
        done,report['filmelier_queue']=run_queue(candidates,lambda c:tmdb_match(c['title'],c['production_year'],c['runtime'],token,c.get('original_title')),key=lambda c:c['video_id'],label='Filmelier metadata',stats=tmdb_client().stats,workers=int(os.getenv('TMDB_WORKERS','16')))
        for c,m in done:
            if m:curated[c['video_id']]={**c,**m}
    except Exception as e:
        report['official_page_error']=type(e).__name__
    resolved={};api_records={};api_verified=False
    if key:
        try:
            resolved=resolve_channels(key)
            prior={}
            report_path=DATA/'official-report.json'
            if report_path.exists():prior=json.loads(report_path.read_text()).get('candidate_registry',{})
            additional,registry=resolve_candidates(key,yt,prior,{c['channel_id'] for c in resolved.values()})
            resolved.update(additional)
            report['candidate_registry']=registry
            report['candidate_sources']=len(registry)
            report['candidate_sources_approved']=len(additional)
            for start in range(0,len(curated),50):
                items=yt('videos',key,part='snippet,contentDetails,status',id=','.join(list(curated)[start:start+50])).get('items',[])
                api_records.update({v['id']:v for v in items})
            api_verified=True
            report['api']='AVAILABLE'
        except RuntimeError as e:
            report['api']=str(e)
    count=0
    pending=0
    rejected=[]
    for c in curated.values():
        if not eligible_movie(c) or blocked_br(c['video_id']):continue
        conf=resolved.get(c['channel'])
        if api_verified and conf:
            v=api_records.get(c['video_id'])
            if not v or not available_video(v,conf['channel_id']):
                rows.pop('yt-'+c['video_id'],None)
                rejected.append({'id':c['video_id'],'title':c['title'],'reason':'UNAVAILABLE_OR_REGION_OR_CHANNEL_OR_DURATION'})
                continue
            if not preferred_language(video_languages(v)):
                rows.pop('yt-'+c['video_id'],None)
                rejected.append({'id':c['video_id'],'title':c['title'],'reason':'NO_DOCUMENTED_PT_ES'})
                continue
            seconds=duration(v['contentDetails']['duration'])
            if abs(seconds/60-c['runtime'])>max(8,c['runtime']*.12):
                rows.pop('yt-'+c['video_id'],None)
                rejected.append({'id':c['video_id'],'title':c['title'],'reason':'DURATION_MISMATCH'})
                continue
            m=candidate_record(c,seconds,'YOUTUBE_API_EMBEDDABLE_BR',v['snippet'].get('thumbnails',{}).get('high',{}).get('url'),language_info=video_languages(v))
        else:
            # oEmbed proves neither regional access nor video duration.
            # Keep existing unconfirmed titles labeled; do not promote new ones.
            pending+=1
            continue
        if m:
            previous=rows.get(m['id'],{})
            if (previous.get('poster') or '').startswith('https://image.tmdb.org/'):
                m['poster']=previous['poster'];m['poster_source']='TMDB'
            rows[m['id']]={**previous,**m};count+=1
    report['curated_validated']=count
    report['rejected_candidates']=rejected
    report['resolved_channels']=sorted(resolved)
    report['pending_regional_validation']=pending
    if api_verified and token:
        try:
            report['discovery_queue']={}
            previous_report=json.loads((DATA/'official-report.json').read_text()) if (DATA/'official-report.json').exists() else {}
            additions=discover_api(key,token,resolved,{m['source']['video_id'] for m in rows.values() if m.get('source',{}).get('type')=='youtube' and m.get('source',{}).get('region_status')=='API_AVAILABLE_BR' and m.get('languages',{}).get('language_status') in ('DOCUMENTED','UNKNOWN')},queue_report=report['discovery_queue'],prior_outcomes=previous_report.get('discovery_queue',{}).get('video_outcomes',{}))
            for m in additions:rows[m['id']]=m
            report['channel_imported']=len(additions)
        except RuntimeError as e:report['channel_import_error']=str(e)
    # Deduplicate across source providers and encodings by canonical identity.
    merged={}
    tmdb_seen=set()
    for m in rows.values():
        if not eligible_public_movie(m) or blocked_br(m.get('source',{}).get('video_id')):continue
        mid=m.get('tmdb_id')
        if mid is not None and mid in tmdb_seen:continue
        identity=(norm(m.get('original_title') or m['title']),m['year'])
        if identity not in merged or (m.get('source',{}).get('availability_validation')=='YOUTUBE_API_EMBEDDABLE_BR' and merged[identity].get('source',{}).get('availability_validation')!='YOUTUBE_API_EMBEDDABLE_BR'):
            merged[identity]=m
            if mid is not None:tmdb_seen.add(mid)
    result=sorted(merged.values(),key=lambda m:(norm(m['title']),m['year']))
    if not result:raise RuntimeError('No eligible movies; refusing empty catalog')
    report['catalog']=len(result)
    report['by_source']={name:sum(m['source'].get('collection')==name for m in result) for name in sorted({m['source'].get('collection','') for m in result})}
    report['playback_verified']=0
    report['language_counts']={lang:{'audio':sum(lang in m.get('languages',{}).get('audio_languages',[]) for m in result),'subtitles_declared':sum(lang in m.get('languages',{}).get('subtitle_languages',[]) for m in result)} for lang in ('pt','es')}
    report['language_unknown']=sum(not m.get('languages',{}).get('audio_languages') and not m.get('languages',{}).get('subtitle_languages') for m in result)
    report['tmdb_discovery_requests']=tmdb_client().stats() if token else {}
    report['blocked_br_excluded']=len(BLOCKED_BR)
    report['youtube_api_available_br']=sum(m.get('source',{}).get('region_status')=='API_AVAILABLE_BR' for m in result)
    report['youtube_region_unverified']=sum(m.get('source',{}).get('region_status')=='UNVERIFIED_BR' for m in result)
    for filename,content in [('catalog.json',result),('playable.json',result),('official-report.json',report)]:
        p=DATA/filename;tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(content,ensure_ascii=False,indent=2)+'\n');tmp.replace(p)
    print(json.dumps({**report,'discovery_queue':{k:v for k,v in report.get('discovery_queue',{}).items() if k!='video_outcomes'}},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
