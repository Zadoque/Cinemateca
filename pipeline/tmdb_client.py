"""Shared, paced TMDB client. One network attempt per queue turn."""
import email.utils,json,os,sqlite3,threading,time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from urllib.error import HTTPError,URLError

class BudgetExceeded(RuntimeError): pass
class RetryLater(RuntimeError):
    def __init__(self,delay,reason):
        super().__init__(reason)
        self.delay=max(0,float(delay));self.reason=reason
class BadResponse(RuntimeError):
    def __init__(self,reason):
        super().__init__(reason);self.reason=reason

MAX_ATTEMPTS=5  # initial attempt + at most four retries

class TMDBClient:
    def __init__(self,rate=3,budget=3600,cache_path=None,clock=time.monotonic,sleep=time.sleep,transport=urlopen,max_rate=None):
        self.rate=max(.1,min(30,float(rate)));self.max_rate=max(self.rate,min(30,float(max_rate or rate)));self.budget=max(1,int(budget))
        self.clock=clock;self.sleep=sleep;self.transport=transport
        self.lock=threading.RLock();self.next_request=0.;self.attempts=0;self.hits=0;self.retries=0
        self.inflight=set();self.last_adjust=self.clock();self.rate_limits=0;self.peak_inflight=0
        self.run=os.getenv('GITHUB_RUN_ID','local')+'-'+os.getenv('GITHUB_RUN_ATTEMPT','1')
        self.path=Path(cache_path or os.getenv('TMDB_CACHE_PATH','.cache/tmdb.sqlite3'))
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(self.path,check_same_thread=False)
        self.db.execute('CREATE TABLE IF NOT EXISTS responses (key TEXT PRIMARY KEY, ts REAL, body TEXT)')
        self.db.execute('CREATE TABLE IF NOT EXISTS usage (run TEXT PRIMARY KEY,n INTEGER)')
        self.db.execute('CREATE TABLE IF NOT EXISTS failures (run TEXT,key TEXT,n INTEGER,ready REAL,reason TEXT,PRIMARY KEY(run,key))')
        self.db.execute('CREATE TABLE IF NOT EXISTS cooldown (id INTEGER PRIMARY KEY,ready REAL)')
        self.db.commit()
    def reserve(self):
        n=self.db.execute('SELECT n FROM usage WHERE run=?',(self.run,)).fetchone()
        if (n[0] if n else 0)>=self.budget:raise BudgetExceeded('TMDB network budget reached')
        self.db.execute('INSERT INTO usage VALUES (?,1) ON CONFLICT(run) DO UPDATE SET n=n+1',(self.run,))
        self.db.commit();self.attempts+=1
    @staticmethod
    def retry_delay(header,attempt):
        if header:
            try:return max(0,float(header))
            except ValueError:
                try:return max(0,email.utils.parsedate_to_datetime(header).timestamp()-time.time())
                except (ValueError,TypeError,OverflowError):pass
        return min(60,2**attempt)
    def failure(self,key,n,reason,delay,global_pause=False):
        self.retries+=1
        ready=time.time()+delay
        self.db.execute('INSERT OR REPLACE INTO failures VALUES (?,?,?,?,?)',(self.run,key,n,ready,reason))
        if global_pause:
            self.rate_limits+=1
            self.rate=max(min(3,self.max_rate),self.rate/2)
            self.last_adjust=self.clock()
            self.db.execute('INSERT INTO cooldown VALUES (1,?) ON CONFLICT(id) DO UPDATE SET ready=max(ready,excluded.ready)',(ready,))
            print(f'TMDB 429: global cooldown {delay:.1f}s; request deferred',flush=True)
        self.db.commit()
        if n>=MAX_ATTEMPTS:raise BadResponse(reason)
        raise RetryLater(delay,reason)
    def get(self,path,token,**params):
        if not token:raise RuntimeError('TMDB_READ_TOKEN not configured')
        key=path+'?'+urlencode(sorted(params.items()))
        with self.lock:
            row=self.db.execute('SELECT ts,body FROM responses WHERE key=?',(key,)).fetchone()
            if row and time.time()-row[0]<7*86400 and path!='configuration':
                self.hits+=1;return json.loads(row[1])
            failed=self.db.execute('SELECT n,ready,reason FROM failures WHERE run=? AND key=?',(self.run,key)).fetchone()
            if failed and failed[0]>=MAX_ATTEMPTS:raise BadResponse(failed[2])
            pause=self.db.execute('SELECT ready FROM cooldown WHERE id=1').fetchone()
            delay=max(0,(failed[1]-time.time()) if failed else 0,(pause[0]-time.time()) if pause else 0)
            if delay>0:raise RetryLater(delay,'COOLDOWN')
            if key in self.inflight:raise RetryLater(.25,'IN_FLIGHT_DUPLICATE')
            self.sleep(max(0,self.next_request-self.clock()))
            # A start slot and budget are assigned under the lock; HTTP I/O is not.
            self.reserve()
            self.next_request=self.clock()+1/self.rate
            req=Request('https://api.themoviedb.org/3/'+key,headers={'Authorization':'Bearer '+token,'Accept':'application/json'})
            n=(failed[0] if failed else 0)+1
            self.inflight.add(key)
            self.peak_inflight=max(self.peak_inflight,len(self.inflight))
        try:
            try:
                with self.transport(req,timeout=10) as response:data=json.load(response)
                if not isinstance(data,dict):raise ValueError('Unexpected response')
            except HTTPError as e:
                with self.lock:
                    if e.code in (401,403):raise RuntimeError(f'TMDB authentication HTTP {e.code}') from None
                    if e.code not in (408,429,500,502,503,504):
                        self.db.execute('INSERT OR REPLACE INTO failures VALUES (?,?,?,?,?)',(self.run,key,MAX_ATTEMPTS,0,f'HTTP_{e.code}'))
                        self.db.commit();raise BadResponse(f'HTTP_{e.code}') from None
                    delay=self.retry_delay(e.headers.get('Retry-After'),n)
                    self.failure(key,n,f'HTTP_{e.code}',max(5,delay) if e.code==429 else delay,e.code==429)
            except (URLError,TimeoutError,ValueError,OSError):
                with self.lock:self.failure(key,n,'NETWORK_OR_INVALID_RESPONSE',min(60,2**n))
            with self.lock:
                self.db.execute('INSERT OR REPLACE INTO responses VALUES (?,?,?)',(key,time.time(),json.dumps(data,ensure_ascii=False)))
                self.db.execute('DELETE FROM failures WHERE run=? AND key=?',(self.run,key))
                self.db.commit()
                pause=self.db.execute('SELECT ready FROM cooldown WHERE id=1').fetchone()
                if self.clock()-self.last_adjust>=10 and (not pause or pause[0]<=time.time()):
                    self.rate=min(self.max_rate,self.rate+2);self.last_adjust=self.clock()
                return data
        finally:
            with self.lock:self.inflight.discard(key)
    def stats(self):
        with self.lock:
            row=self.db.execute('SELECT n FROM usage WHERE run=?',(self.run,)).fetchone()
            return {'network_attempts_this_process':self.attempts,'network_attempts_run':row[0] if row else 0,'cache_hits':self.hits,'retryable_failures':self.retries,'rate_per_second':self.rate,'budget':self.budget,'max_rate_per_second':self.max_rate,'http_429':self.rate_limits,'peak_inflight':self.peak_inflight}
_instance=None
_guard=threading.Lock()
def client():
    global _instance
    with _guard:
        if _instance is None:_instance=TMDBClient(rate=os.getenv('TMDB_RPS','20'),max_rate=os.getenv('TMDB_MAX_RPS','30'),budget=os.getenv('TMDB_REQUEST_BUDGET','10000'))
        return _instance
def api(path,**params):
    return client().get(path,os.getenv('TMDB_READ_TOKEN','').strip(),**params)
