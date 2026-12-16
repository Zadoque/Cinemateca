"""Resolve researched candidates without treating a directory listing as permission."""
import json,re,unicodedata
from pathlib import Path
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
    return bool(LICENSE.search(description) or OWNER.search(description))
def exact_name(candidate,row):
    return norm(candidate['name'])==norm(row.get('snippet',{}).get('title',''))
def accept(candidate,row):
    s=row.get('snippet',{})
    # Exact directory name OR explicitly researched channel ID/handle; require a live rights statement.
    identity=(candidate.get('channel_id')==row.get('id') or (candidate.get('handle') and norm(candidate['handle'])==norm(s.get('customUrl',''))) or exact_name(candidate,row))
    # Explicitly linked channels from a distributor's own network page, not generic directory memberships.
    official_ucm={'@cinenet-br','@cinenet-pt','@cinenet-es','@cinenet-mx','@cinenet-la'}
    corroborated=(candidate.get('discovery_url')=='https://ucm.one/en/cinenet/' and (candidate.get('handle') or '').lower() in official_ucm and norm(s.get('customUrl',''))==norm(candidate.get('handle')))
    cindie_ids={'UCJIM8E9xYsQR4UUKVLpUN1w','UCIk43JAOwpgW5c33-QS82nw'}
    corroborated=corroborated or (candidate.get('owner')=='CINDIE' and candidate.get('channel_id') in cindie_ids and row.get('id')==candidate.get('channel_id'))
    return bool(identity and (corroborated or rights_signal(s.get('description',''))) and row.get('contentDetails',{}).get('relatedPlaylists',{}).get('uploads'))
def resolve_candidates(key,yt,prior,used):
    registry={c['name']:{**prior.get(c['name'],{}),'group':c['group'],'discovery_url':c['discovery_url']} for c in CANDIDATES}
    approved={};searches=0;search_paused=False
    # Reuse prior resolved IDs and alternate pending sources on each run.
    def language_priority(c):
        name=norm(c['name'])
        return 0 if c.get('language_hint') in ('pt','es') or c.get('group')=='Brasil e português' or re.search(r'espa[nñ]?[oó]l|pel[ií]culas|pel[ií]s|latino|castellano|portugu[eê]s|brasil',name) else 1
    order=sorted(CANDIDATES,key=lambda c:(not bool(c.get('channel_id') or c.get('handle') or prior.get(c['name'],{}).get('channel_id')),language_priority(c),c.get('priority',2),prior.get(c['name'],{}).get('attempts',0),CANDIDATES.index(c)))
    for c in order:
        n=c['name'];r=registry[n];cid=c.get('channel_id') or r.get('channel_id')
        try:
            if cid:items=yt('channels',key,part='id,snippet,contentDetails',id=cid).get('items',[])
            elif c.get('handle'):items=yt('channels',key,part='id,snippet,contentDetails',forHandle=c['handle']).get('items',[])
            elif not search_paused and searches<20:
                searches+=1
                hits=yt('search',key,part='snippet',type='channel',q=n,maxResults=5).get('items',[])
                ids=[x['id']['channelId'] for x in hits if norm(x.get('snippet',{}).get('title',''))==norm(n)]
                items=yt('channels',key,part='id,snippet,contentDetails',id=','.join(ids)).get('items',[]) if ids else []
            else:
                r.setdefault('status','PENDING_QUOTA');continue
            r['attempts']=r.get('attempts',0)+1
            choices=[x for x in items if accept(c,x)]
            if len(choices)!=1:
                r['status']='RIGHTS_OR_IDENTITY_REVIEW' if items else 'NOT_RESOLVED'
                continue
            x=choices[0];cid=x['id'];r['channel_id']=cid
            if cid in used:r['status']='DUPLICATE_CHANNEL';continue
            used.add(cid)
            r['status']='APPROVED_CHANNEL_SIGNAL'
            r.pop('error',None)
            approved[n]={'name':n,'channel_id':cid,'uploads':x['contentDetails']['relatedPlaylists']['uploads'],'evidence':c['discovery_url'] if c.get('owner') in ('UCM.ONE','CINDIE') else 'https://www.youtube.com/channel/'+cid+'/about','discovery_url':c['discovery_url'],'scan_pages':c.get('scan_pages',6)}
        except RuntimeError as e:
            r['status']='API_ERROR'
            r['error']=str(e)
            if 'HTTP 429' in str(e):search_paused=True
            if 'quota' in str(e).lower():break
    for r in registry.values():r.setdefault('status','PENDING')
    return approved,registry
