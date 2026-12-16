"""Bounded, cached metadata HTTP access. Never requests video data."""
import hashlib,json,os,re,sqlite3,threading,time,urllib.request,urllib.error,urllib.parse
from pathlib import Path
from email.utils import parsedate_to_datetime

UA='CinematecaCatalog/2.0 (+https://github.com/Zadoque/Cinemateca)'
ORIGIN=os.getenv('CINEMATECA_ORIGIN','https://cinemateca-lime.vercel.app').rstrip('/')
LOCK=threading.Lock()
SLOTS={}
STATS={'requests':0,'cache_hits':0,'retries':0}
ROOT=Path(__file__).resolve().parents[1]
CACHE=Path(os.getenv('ALT_CACHE_PATH',str(ROOT/'.cache/alternative.sqlite3')))
TTL=6*3600

def safe_url(url):
    try:
        u=urllib.parse.urlsplit(url)
        return u.scheme=='https' and bool(u.hostname) and not u.username and not u.password and not u.port and not u.fragment
    except (ValueError,TypeError):return False

def host(url):
    return (urllib.parse.urlsplit(url).hostname or '').removeprefix('www.')

class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not safe_url(newurl) or host(newurl)!=host(req.full_url):
            raise urllib.error.HTTPError(req.full_url,code,'Cross-origin redirect refused',headers,fp)
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def cache_key(url,json_mode,token):
    # No token or URL is written to cache; distinguish authenticated metadata.
    return hashlib.sha256((str(json_mode)+'|'+url+'|'+str(bool(token))).encode()).hexdigest()

def db():
    CACHE.parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(CACHE,timeout=10)
    c.execute('CREATE TABLE IF NOT EXISTS responses (k TEXT PRIMARY KEY, ts REAL NOT NULL, body TEXT NOT NULL)')
    return c

def read_cache(key):
    try:
        with LOCK,db() as c:
            r=c.execute('SELECT ts,body FROM responses WHERE k=?',(key,)).fetchone()
            if r and time.time()-r[0]<TTL:
                STATS['cache_hits']+=1
                return json.loads(r[1])
    except (sqlite3.Error,OSError,ValueError):pass
    return None

def write_cache(key,data):
    try:
        with LOCK,db() as c:
            c.execute('INSERT OR REPLACE INTO responses VALUES(?,?,?)',(key,time.time(),json.dumps(data,ensure_ascii=False)))
            c.execute('DELETE FROM responses WHERE ts<?',(time.time()-7*86400,))
    except (sqlite3.Error,OSError):pass

def retry_after(value):
    try:return max(0,float(value))
    except (TypeError,ValueError):
        try:return max(0,parsedate_to_datetime(value).timestamp()-time.time())
        except (TypeError,ValueError,OverflowError):return 2

def request(url,json_mode=True,token=None,fresh=False):
    if not safe_url(url):return None,'UNSAFE_URL'
    if token and host(url)!='api.vimeo.com':return None,'TOKEN_HOST_MISMATCH'
    key=cache_key(url,json_mode,token)
    cached=None if fresh else read_cache(key)
    if cached is not None:return cached,None
    h=host(url)
    for attempt in range(3):
        with LOCK:
            now=time.monotonic();slot=max(now,SLOTS.get(h,0))
            if slot-now>30:return None,'RATE_LIMIT_DEFERRED'
            SLOTS[h]=slot+(3.2 if h=='api.vimeo.com' else .6)
            STATS['requests']+=1
        if slot>now:time.sleep(slot-now)
        headers={'User-Agent':UA,'Accept':'application/json' if json_mode else 'text/html','Referer':ORIGIN+'/','Origin':ORIGIN}
        if token:headers['Authorization']='Bearer '+token
        try:
            req=urllib.request.Request(url,headers=headers)
            with urllib.request.build_opener(Redirect()).open(req,timeout=12) as response:
                kind=response.headers.get_content_type()
                if kind not in (('application/json','text/json') if json_mode else ('text/html','application/xhtml+xml')):
                    return None,'NON_METADATA_RESPONSE'
                raw=response.read(2_000_001)
            if len(raw)>2_000_000:return None,'RESPONSE_TOO_LARGE'
            data=json.loads(raw) if json_mode else raw.decode('utf-8','replace')
            write_cache(key,data)
            return data,None
        except urllib.error.HTTPError as e:
            status='HTTP_'+str(e.code)
            if e.code not in (408,429,500,502,503,504):return None,status
            delay=max(2**attempt,retry_after(e.headers.get('Retry-After')))
            if e.code==429:
                with LOCK:SLOTS[h]=max(SLOTS.get(h,0),time.monotonic()+delay)
            if attempt==2 or delay>10:return None,status
        except (urllib.error.URLError,TimeoutError,ValueError):
            status='NETWORK_OR_INVALID_RESPONSE';delay=2**attempt
            if attempt==2:return None,status
        with LOCK:STATS['retries']+=1
        time.sleep(delay)
    return None,'NETWORK_OR_INVALID_RESPONSE'
