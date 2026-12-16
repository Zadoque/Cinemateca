"""Shared TMDB client: paced requests, shared disk cache and retry budget."""
import copy, email.utils, json, os, sqlite3, threading, time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from urllib.error import HTTPError,URLError

class BudgetExceeded(RuntimeError): pass
class TMDBClient:
    def __init__(self, rate=3, budget=3600, cache_path=None, clock=time.monotonic, sleep=time.sleep, transport=urlopen):
        self.rate=max(.1,min(3,float(rate)))
        self.budget=max(1,int(budget))
        self.clock=clock;self.sleep=sleep;self.transport=transport
        self.lock=threading.RLock();self.next_request=0.;self.attempts=0;self.hits=0;self.retries=0
        self.run=os.getenv('GITHUB_RUN_ID','local')+'-'+os.getenv('GITHUB_RUN_ATTEMPT','1')
        self.path=Path(cache_path or os.getenv('TMDB_CACHE_PATH','.cache/tmdb.sqlite3'))
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(self.path,check_same_thread=False)
        self.db.execute('CREATE TABLE IF NOT EXISTS responses (key TEXT PRIMARY KEY, ts REAL, body TEXT)')
        self.db.execute('CREATE TABLE IF NOT EXISTS usage (run TEXT PRIMARY KEY, n INTEGER)')
        self.db.commit()
    def reserve(self):
        n=self.db.execute('SELECT n FROM usage WHERE run=?',(self.run,)).fetchone()
        if (n[0] if n else 0)>=self.budget:raise BudgetExceeded('TMDB network budget reached')
        self.db.execute('INSERT INTO usage VALUES (?,1) ON CONFLICT(run) DO UPDATE SET n=n+1',(self.run,))
        self.db.commit()
        self.attempts+=1
    @staticmethod
    def retry_delay(header,attempt):
        if header:
            try:return max(0,float(header))
            except ValueError:
                try:return max(0,email.utils.parsedate_to_datetime(header).timestamp()-time.time())
                except (ValueError,TypeError,OverflowError):pass
        return min(120,2**(attempt+1))
    def get(self,path,token,**params):
        if not token:raise RuntimeError('TMDB_READ_TOKEN not configured')
        key=path+'?'+urlencode(sorted(params.items()))
        # Serializing the network call also coalesces identical concurrent requests.
        with self.lock:
            row=self.db.execute('SELECT ts,body FROM responses WHERE key=?',(key,)).fetchone()
            if row and time.time()-row[0]<7*86400 and path!='configuration':
                self.hits+=1;return json.loads(row[1])
            req=Request('https://api.themoviedb.org/3/'+key,headers={'Authorization':'Bearer '+token,'Accept':'application/json'})
            for attempt in range(5):
                self.reserve()
                self.sleep(max(0,self.next_request-self.clock()))
                self.next_request=self.clock()+1/self.rate
                try:
                    with self.transport(req,timeout=25) as response: data=json.load(response)
                    self.db.execute('INSERT OR REPLACE INTO responses VALUES (?,?,?)',(key,time.time(),json.dumps(data,ensure_ascii=False)))
                    self.db.commit();return data
                except HTTPError as e:
                    if e.code not in (429,500,502,503,504):raise
                    self.retries+=1
                    delay=self.retry_delay(e.headers.get('Retry-After'),attempt)
                    if e.code==429:
                        delay=max(5,delay)
                        print(f'TMDB HTTP 429; cooldown {delay:.1f}s (attempt {attempt+1}/5)',flush=True)
                    if delay>180:raise BudgetExceeded('TMDB requested extended cooldown; stop this batch') from None
                    self.next_request=max(self.next_request,self.clock()+delay)
                    if attempt==4:raise BudgetExceeded('TMDB retry limit reached; stop this batch') from None
                except (URLError,TimeoutError):
                    if attempt==4:raise
                    self.retries+=1;self.next_request=max(self.next_request,self.clock()+2**attempt)
    def stats(self):
        with self.lock:
            row=self.db.execute('SELECT n FROM usage WHERE run=?',(self.run,)).fetchone()
            return {'network_attempts_this_process':self.attempts,'network_attempts_run':row[0] if row else 0,'cache_hits':self.hits,'retries':self.retries,'rate_per_second':self.rate,'budget':self.budget}

_instance=None
_guard=threading.Lock()
def client():
    global _instance
    with _guard:
        if _instance is None:_instance=TMDBClient(rate=os.getenv('TMDB_RPS','3'),budget=os.getenv('TMDB_REQUEST_BUDGET','3600'))
        return _instance
def api(path,**params):
    return client().get(path,os.getenv('TMDB_READ_TOKEN','').strip(),**params)
