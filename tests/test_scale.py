import io,json,sys,tempfile,unittest
from pathlib import Path
from urllib.error import HTTPError
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pipeline'))
from tmdb_client import TMDBClient,BudgetExceeded,RetryLater,BadResponse
from retry_queue import run_queue
from channel_discovery import CANDIDATES,CHANNEL_CANDIDATES,ORGANIZATION_PROSPECTS,accept
class ScaleTests(unittest.TestCase):
    def test_candidates(self):
        self.assertGreaterEqual(len(CANDIDATES),100)
        self.assertEqual(len(CANDIDATES),len({c['name'].casefold() for c in CANDIDATES}))
    def test_rights_gate(self):
        c={'name':'Studio A'}
        r={'id':'x','snippet':{'title':'Studio A','description':'Movies for all'},'contentDetails':{'relatedPlaylists':{'uploads':'x'}}}
        self.assertFalse(accept(c,r))
        r['snippet']['description']='All our movies are legally licensed from the distributors.'
        self.assertTrue(accept(c,r))
        r['snippet']['title']='Unrelated'
        self.assertFalse(accept(c,r))
    def test_cache_rate_and_retry(self):
        now=[0.];calls=[]
        def sleep(n):now[0]+=n
        def transport(req,timeout):
            calls.append(now[0])
            if len(calls)==1:raise HTTPError(req.full_url,429,'rate',{'Retry-After':'7'},io.BytesIO())
            return io.BytesIO(b'{"ok":true}')
        with tempfile.TemporaryDirectory() as d:
            c=TMDBClient(3,3,Path(d)/'cache.db',clock=lambda:now[0],sleep=sleep,transport=transport)
            with self.assertRaises(RetryLater):c.get('search/movie','token',query='x')
            # Simulate the persisted cooldown expiring (wall clock).
            c.db.execute('UPDATE failures SET ready=0');c.db.execute('UPDATE cooldown SET ready=0');c.db.commit();sleep(7)
            self.assertTrue(c.get('search/movie','token',query='x')['ok'])
            self.assertEqual(c.get('search/movie','token',query='x'),{'ok':True})
            self.assertEqual(len(calls),2)
            self.assertGreaterEqual(calls[1]-calls[0],7)
            c.get('search/movie','token',query='y')
            self.assertGreaterEqual(calls[2]-calls[1],1/3-.00001)
            with self.assertRaises(BudgetExceeded):c.get('search/movie','token',query='z')
            self.assertEqual(c.stats()['cache_hits'],1)
            c.db.close()

    def test_fifo_defers_failed_candidate(self):
        clock=[0.];order=[];counts={}
        def sleep(n):clock[0]+=n
        def work(x):
            order.append(x);counts[x]=counts.get(x,0)+1
            if x=='A' and counts[x]==1:raise RetryLater(2,'HTTP_503')
            return x
        done,report=run_queue(['A','B','C'],work,clock=lambda:clock[0],sleep=sleep)
        self.assertEqual(order,['A','B','C','A'])
        self.assertEqual(len(done),3)
        self.assertEqual(report['requeues'],1)
    def test_bad_request_does_not_abort_queue(self):
        def work(x):
            if x=='A':raise BadResponse('HTTP_404')
            return x
        done,report=run_queue(['A','B'],work)
        self.assertEqual(done,[('B','B')])
        self.assertEqual(report['bad'][0]['status'],'BAD_RESPONSE')
    def test_long_cooldown_is_deferred(self):
        def work(x):raise RetryLater(120,'HTTP_429')
        done,report=run_queue(['A','B'],work,tail_wait=0)
        self.assertEqual(len(done),0)
        self.assertEqual(len(report['deferred']),2)
    def test_five_network_attempts_only(self):
        calls=[]
        def transport(req,timeout):
            calls.append(req.full_url)
            raise HTTPError(req.full_url,503,'unavailable',{},io.BytesIO())
        with tempfile.TemporaryDirectory() as d:
            c=TMDBClient(3,100,Path(d)/'cache.db',transport=transport,sleep=lambda _:None)
            for i in range(4):
                with self.assertRaises(RetryLater):c.get('search/movie','token',query='bad')
                c.db.execute('UPDATE failures SET ready=0');c.db.commit()
            with self.assertRaises(BadResponse):c.get('search/movie','token',query='bad')
            with self.assertRaises(BadResponse):c.get('search/movie','token',query='bad')
            self.assertEqual(len(calls),5)
            c.db.close()

    def test_concurrent_io_without_serializing_network(self):
        import threading
        from concurrent.futures import ThreadPoolExecutor
        barrier=threading.Barrier(2,timeout=3)
        def transport(req,timeout):
            barrier.wait()
            return io.BytesIO(b'{"ok":true}')
        with tempfile.TemporaryDirectory() as d:
            c=TMDBClient(20,10,Path(d)/'cache.db',transport=transport,max_rate=30)
            with ThreadPoolExecutor(max_workers=2) as pool:
                results=list(pool.map(lambda x:c.get('search/movie','token',query=x),['a','b']))
            self.assertEqual(results,[{'ok':True},{'ok':True}])
            self.assertEqual(c.stats()['peak_inflight'],2)
            c.db.close()
    def test_adaptive_reduction_and_recovery(self):
        now=[0.];calls=[]
        def transport(req,timeout):
            calls.append(req.full_url)
            if len(calls)==1:raise HTTPError(req.full_url,429,'rate',{'Retry-After':'5'},io.BytesIO())
            return io.BytesIO(b'{"ok":true}')
        with tempfile.TemporaryDirectory() as d:
            c=TMDBClient(20,10,Path(d)/'cache.db',clock=lambda:now[0],sleep=lambda x:now.__setitem__(0,now[0]+x),transport=transport,max_rate=30)
            with self.assertRaises(RetryLater):c.get('search/movie','token',query='a')
            self.assertEqual(c.rate,10)
            with self.assertRaises(RetryLater):c.get('search/movie','token',query='b')
            self.assertEqual(len(calls),1)
            c.db.execute('UPDATE cooldown SET ready=0');c.db.commit();now[0]=11
            c.get('search/movie','token',query='b')
            self.assertEqual(c.rate,12)
            c.db.close()
    def test_parallel_queue_preserves_all_outcomes(self):
        done,report=run_queue(range(30),lambda x:x*2,workers=4)
        self.assertEqual(len(done),30)
        self.assertEqual(dict(done),{i:i*2 for i in range(30)})
        self.assertFalse(report['deferred'])

    def test_iberian_rights_declarations(self):
        from channel_discovery import rights_signal
        self.assertTrue(rights_signal('Todas las películas tienen licencia de las principales distribuidoras.'))
        self.assertTrue(rights_signal('Os conteúdos são completos, 𝗹𝗶𝗰𝗲𝗻𝗰𝗶𝗮𝗱𝗼𝘀, dublados.'))
        self.assertTrue(rights_signal('Film&Clips Película Completa es un canal de Minerva Pictures.'))
        self.assertFalse(rights_signal('Películas gratis en español.'))

    def test_institutional_directory_is_not_playback_permission(self):
        self.assertGreaterEqual(len(ORGANIZATION_PROSPECTS),200)
        c=ORGANIZATION_PROSPECTS[0]
        row={'id':'x','snippet':{'title':c['name'],'description':'Our official channel'},'contentDetails':{'relatedPlaylists':{'uploads':'x'}}}
        self.assertFalse(accept(c,row))
    def test_cinenet_network_channel(self):
        c=next(x for x in CHANNEL_CANDIDATES if x['name']=='CiNENET Brasil')
        row={'id':c['channel_id'],'snippet':{'title':c['name'],'customUrl':'@CiNENET-BR'},'contentDetails':{'relatedPlaylists':{'uploads':'x'}}}
        self.assertTrue(accept(c,row))
        row['snippet']['customUrl']='@unrelated'
        self.assertFalse(accept(c,row))

    def test_archived_channels_not_in_active_candidates(self):
        import json
        from channel_discovery import CANDIDATES,norm
        root=Path(__file__).resolve().parents[1]
        inactive=json.loads((root/'pipeline/archived-channels.json').read_text())
        active=CANDIDATES+json.loads((root/'pipeline/official-channels.json').read_text())
        self.assertFalse({norm(c['name']) for c in inactive}&{norm(c['name']) for c in active})

    def test_channel_batch_and_pending_rotation(self):
        from unittest.mock import patch
        from channel_discovery import resolve_candidates
        candidates=[{'name':'Studio '+str(i),'group':'test','discovery_url':'https://example.org','channel_id':'id'+str(i)} for i in range(51)]
        candidates.extend({'name':'Pending '+str(i),'group':'test','discovery_url':'https://example.org','priority':0 if i==0 else 2} for i in range(42))
        calls=[]
        def yt(api,key,**kw):
            calls.append((api,kw))
            if api=='channels':
                return {'items':[{'id':i,'snippet':{'title':'Studio '+i[2:],'description':'All movies legally licensed'},'contentDetails':{'relatedPlaylists':{'uploads':'up'+i}}} for i in kw['id'].split(',')]}
            return {'items':[]}
        with patch('channel_discovery.CANDIDATES',candidates):
            approved,registry=resolve_candidates('key',yt,{'Pending 0':{'attempts':4,'status':'NOT_RESOLVED'}},set())
        self.assertEqual(len(approved),51)
        self.assertEqual(sum(a=='channels' for a,_ in calls),2)
        names=[p['q'] for a,p in calls if a=='search']
        self.assertEqual(len(names),40)
        self.assertNotIn('Pending 0',names)
        self.assertEqual(registry['Pending 1']['attempts'],1)

    def test_researched_id_needs_identity(self):
        c={'name':'Studio A','channel_id':'id','research_source':'gemini'}
        row={'id':'id','snippet':{'title':'Unrelated','description':'All movies legally licensed'},'contentDetails':{'relatedPlaylists':{'uploads':'up'}}}
        self.assertFalse(accept(c,row))
        row['snippet']['title']='Studio A'
        self.assertTrue(accept(c,row))

    def test_search_rate_limit_does_not_discard_approved_channels(self):
        from unittest.mock import patch
        from channel_discovery import resolve_candidates
        candidates=[{'name':'Studio','group':'test','discovery_url':'https://example.org','channel_id':'id'}]
        candidates.extend({'name':'Pending '+str(i),'group':'test','discovery_url':'https://example.org'} for i in range(3))
        calls=[]
        def yt(api,key,**kw):
            calls.append(api)
            if api=='search':raise RuntimeError('YouTube Data API HTTP 429 (rateLimitExceeded)')
            return {'items':[{'id':'id','snippet':{'title':'Studio','description':'All movies legally licensed'},'contentDetails':{'relatedPlaylists':{'uploads':'up'}}}]}
        metrics={}
        with patch('channel_discovery.CANDIDATES',candidates):
            approved,registry=resolve_candidates('key',yt,{},set(),metrics)
        self.assertIn('Studio',approved)
        self.assertEqual(calls,['channels','search'])
        self.assertEqual(registry['Pending 0']['status'],'API_ERROR')
        self.assertEqual(registry['Pending 1']['status'],'PENDING_RATE_LIMIT')
        self.assertEqual(metrics['deferred_search'],2)
        self.assertFalse(registry['Pending 1']['attempted_this_run'])

    def test_content_rocket_contractual_declaration(self):
        from channel_discovery import rights_signal
        self.assertTrue(rights_signal('Este canal é propriedade da CONTENT ROCKET LTD. Todo o nosso conteúdo possui as licenças necessárias e dispomos de contratos que comprovam isso.'))
        self.assertFalse(rights_signal('Este canal é propriedade da CONTENT ROCKET LTD. Filmes grátis.'))
        self.assertFalse(rights_signal('Filmes completos dublados em português.'))
