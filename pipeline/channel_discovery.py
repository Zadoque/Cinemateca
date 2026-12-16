"""Resolve researched candidates without treating a directory listing as permission."""
import json,re,unicodedata,time
from pathlib import Path
from channel_coverage import public_video_count
ROOT=Path(__file__).resolve().parents[1]
CHANNEL_CANDIDATES=json.loads((ROOT/'pipeline/channel-candidates.json').read_text())
ORGANIZATION_PROSPECTS=json.loads((ROOT/'pipeline/organization-prospects.json').read_text())
CANDIDATES=CHANNEL_CANDIDATES+ORGANIZATION_PROSPECTS
def norm(s):
    return ' '.join(re.sub(r'[^\w]+',' ',unicodedata.normalize('NFKD',s or '').encode('ascii','ignore').decode().casefold()).split())
LICENSE=re.compile(r'\b(?:legally licensed|under legal license|under licence|licensed (?:to|from|by|films|movies|content)|licen[cs]ia (?:legal|de distribuci[oó]n)|licenciado[s]? (?:pelos|por|para)|licencia legal|tienen licencia legal|acquired the rights|possess(?:es)? (?:the )?rights|licen[cs]iad[oa]s?|licen[cs]a(?:dos?|das?)|licen[cs]ia legal|licen[cs]e legal|licen[cs]iadas legalmente|derechos de (?:distribuci[oó]n|exhibici[oó]n|difusi[oó]n)|con licencia|tienen licencia|pel[ií]culas (?:est[aá]n )?(?:debidamente )?licenciadas|contenidos (?:son )?(?:completos, )?licenciados|sous licence|droits (?:acquis|de diffusion)|100% legal|owns? (?:all|the) (?:rights|copyright)|copyright (?:owner|holder)|our own (?:films|movies|productions)|produced by us|rights holder)\b',re.I)
OWNER=re.compile(r'\b(?:film production (?:company|studio|house)|film distributor|production house|movie production company|official channel of (?:the )?(?:film|movie) (?:studio|distributor|production)|produtora de filmes|distribuidora de filmes|produtora de conte[uú]dos? para cinema|produzir e distribuir filmes|distribui[cç][aã]o\s*\|\s*produ[cç][aã]o\s*\|\s*licenciamento|canal de Minerva Pictures|produtora de conte[uú]do audiovisual|parte (?:del grupo|de) V Channels|parte (?:de|da|del grupo) Greater Fool (?:Media|Network)|productora cinematogr[aá]fica|distribuidora cinematogr[aá]fica|distribuidora de pel[ií]culas|productora de pel[ií]culas)\b',re.I)
def rights_signal(description):
    description=unicodedata.normalize('NFKC',description or '')
    # Explicit contractual licensing declaration used by Content Rocket.
    contractual=re.search(r'\btodo (?:o )?(?:nosso )?conte[uú]do (?:deste canal )?possui as licen[cç]as necess[aá]rias\b.{0,180}\bcontratos\b',description,re.I|re.S)
    return bool(LICENSE.search(description) or OWNER.search(description) or contractual)
def exact_name(candidate,row):
    return norm(candidate['name'])==norm(row.get('snippet',{}).get('title',''))
def accept(candidate,row):
    s=row.get('snippet',{})
    # Exact directory name OR explicitly researched channel ID/handle; require a live rights statement.
    identity=(candidate.get('channel_id')==row.get('id') or (candidate.get('handle') and norm(candidate['handle'])==norm(s.get('customUrl',''))) or exact_name(candidate,row))
    # A researched ID alone does not prove a Gemini-proposed channel's identity.
    if candidate.get('research_source'):
        identity=identity and (exact_name(candidate,row) or bool(candidate.get('handle') and norm(candidate['handle'])==norm(s.get('customUrl',''))))
    # Explicitly linked channels from a distributor's own network page, not generic directory memberships.
    official_ucm={'@cinenet-br','@cinenet-pt','@cinenet-es','@cinenet-mx','@cinenet-la'}
    corroborated=(candidate.get('discovery_url')=='https://ucm.one/en/cinenet/' and (candidate.get('handle') or '').lower() in official_ucm and norm(s.get('customUrl',''))==norm(candidate.get('handle')))
    cindie_ids={'UCJIM8E9xYsQR4UUKVLpUN1w','UCIk43JAOwpgW5c33-QS82nw'}
    corroborated=corroborated or (candidate.get('owner')=='CINDIE' and candidate.get('channel_id') in cindie_ids and row.get('id')==candidate.get('channel_id'))
    return bool(identity and (corroborated or rights_signal(s.get('description',''))) and row.get('contentDetails',{}).get('relatedPlaylists',{}).get('uploads'))
def resolve_candidates(key,yt,prior,used,metrics=None):
    registry={c['name']:{**prior.get(c['name'],{}),'group':c['group'],'discovery_url':c['discovery_url']} for c in CANDIDATES}
    approved={}
    metrics=metrics if metrics is not None else {}
    metrics.update(id_batches=0,handle_lookups=0,name_searches=0,errors={},deferred_search=0)
    for r in registry.values():
        r['attempted_this_run']=False
        r.pop('deferred_reason',None)
    def language_priority(c):
        name=norm(c['name'])
        return 0 if c.get('language_hint') in ('pt','es') or c.get('group')=='Brasil e português' or re.search(r'espa[nñ]?[oó]l|pel[ií]culas|pel[ií]s|latino|castellano|portugu[eê]s|brasil',name) else 1
    def process(c,items):
        n=c['name'];r=registry[n]
        r['attempts']=r.get('attempts',0)+1
        r['attempted_this_run']=True
        r['last_attempt_at']=time.time()
        r.pop('error',None)
        choices=[x for x in items if accept(c,x)]
        if len(choices)!=1:
            r['status']='RIGHTS_OR_IDENTITY_REVIEW' if items else 'NOT_RESOLVED'
            return
        x=choices[0];cid=x['id'];r['channel_id']=cid
        if cid in used:r['status']='DUPLICATE_CHANNEL';return
        used.add(cid)
        r['status']='APPROVED_CHANNEL_SIGNAL'
        approved[n]={'name':n,'channel_id':cid,'uploads':x['contentDetails']['relatedPlaylists']['uploads'],'evidence':c['discovery_url'] if c.get('owner') in ('UCM.ONE','CINDIE') else 'https://www.youtube.com/channel/'+cid+'/about','discovery_url':c['discovery_url'],'scan_pages':c.get('scan_pages',6),'public_video_count':public_video_count(x),'resolved_title':x.get('snippet',{}).get('title'),'resolved_handle':x.get('snippet',{}).get('customUrl')}
    def failed(c,e):
        r=registry[c['name']]
        reason=str(e)
        r['status']='API_ERROR';r['error']=reason
        r['attempted_this_run']=True;r['last_attempt_at']=time.time()
        metrics['errors'][reason]=metrics['errors'].get(reason,0)+1
    def fatal(e):
        return any(x in str(e).lower() for x in ('quotaexceeded','dailylimitexceeded','http 401','http 403'))
    def defer(c,reason):
        r=registry[c['name']]
        r['deferred_reason']=reason
        if r.get('status') in (None,'PENDING','PENDING_QUOTA','API_ERROR','PENDING_RATE_LIMIT'):
            r['status']='PENDING_RATE_LIMIT' if reason=='SEARCH_RATE_LIMIT' else 'PENDING_QUOTA'
            r.pop('error',None)
    def cid(c):return c.get('channel_id') or prior.get(c['name'],{}).get('channel_id')
    # Revalidate known IDs in batches; never use an old approval as live evidence.
    known=sorted((c for c in CANDIDATES if cid(c)),key=lambda c:(prior.get(c['name'],{}).get('status')!='APPROVED_CHANNEL_SIGNAL',language_priority(c),c.get('priority',2)))
    stopped=False
    for start in range(0,len(known),50):
        batch=known[start:start+50]
        try:
            metrics['id_batches']+=1
            ids=list(dict.fromkeys(cid(c) for c in batch))
            items=yt('channels',key,part='id,snippet,contentDetails,statistics',id=','.join(ids)).get('items',[])
            by_id={x['id']:x for x in items}
            for c in batch:process(c,[by_id[cid(c)]] if cid(c) in by_id else [])
        except RuntimeError as e:
            for c in batch:failed(c,e)
            if fatal(e) or 'HTTP 429' in str(e):
                stopped=True
                for c in known[start+50:]:defer(c,'CHANNEL_API_LIMIT')
                break
    # Handle lookup is cheap. A name search is expensive and must rotate across
    # never-attempted candidates before retrying the same unsuccessful names.
    pending=sorted((c for c in CANDIDATES if not cid(c)),key=lambda c:(not bool(c.get('handle')),prior.get(c['name'],{}).get('attempts',0),language_priority(c),c.get('priority',2)))
    searches=0
    search_paused=False
    for c in pending:
        if stopped:
            defer(c,'CHANNEL_API_LIMIT');continue
        if not c.get('handle') and (search_paused or searches>=40):
            defer(c,'SEARCH_RATE_LIMIT' if search_paused else 'SEARCH_RUN_LIMIT')
            metrics['deferred_search']+=1
            continue
        try:
            if c.get('handle'):
                metrics['handle_lookups']+=1
                items=yt('channels',key,part='id,snippet,contentDetails,statistics',forHandle=c['handle']).get('items',[])
            elif searches<40:
                searches+=1
                metrics['name_searches']+=1
                hits=yt('search',key,part='snippet',type='channel',q=c['name'],maxResults=5).get('items',[])
                ids=list(dict.fromkeys(x['id']['channelId'] for x in hits if norm(x.get('snippet',{}).get('title',''))==norm(c['name'])))
                items=yt('channels',key,part='id,snippet,contentDetails,statistics',id=','.join(ids)).get('items',[]) if ids else []
            else:continue
            process(c,items)
        except RuntimeError as e:
            failed(c,e)
            # Search has a separate quota/rate limit. Pause only name search;
            # retain live-approved channels for the video discovery stage.
            if not c.get('handle'):
                if 'HTTP 429' in str(e) or fatal(e):
                    search_paused=True
                    metrics['search_pause_reason']=str(e)
            elif fatal(e) or 'HTTP 429' in str(e):
                stopped=True
    for r in registry.values():r.setdefault('status','PENDING_QUOTA')
    return approved,registry
