"""Bounded discovery of external film catalogs; publish only item-specific reviewed sources.
No media bytes are requested. Provider metadata and official embeds only.
"""
import json, math, re, urllib.parse, urllib.request, urllib.error, time
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from catalog_policy import eligible_public_movie, MIN_RUNTIME_SECONDS
from enrich import normalize
from drive_catalog import write_json

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'site/data'
REGISTRY=ROOT/'pipeline/alternative-source-candidates.json'
SEEDS=ROOT/'pipeline/alternative-film-reviews.json'
VIMEO=re.compile(r'[0-9]{1,16}')
ARCHIVE=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,99}')
UA='CinematecaCatalog/1.0 (+https://github.com/Zadoque/Cinemateca)'
CC=re.compile(r'https://creativecommons\.org/(?:licenses/(?:by|by-sa|by-nc|by-nc-sa|by-nd|by-nc-nd)/[1-4]\.[05]/?|publicdomain/zero/1\.0/?)')

def safe_url(url):
    try:
        u=urllib.parse.urlsplit(url)
        return u.scheme=='https' and bool(u.hostname) and not u.username and not u.password and not u.port
    except (ValueError,TypeError):return False

def request(url,json_mode=True):
    try:
        req=urllib.request.Request(url,headers={'User-Agent':UA,'Accept':'application/json' if json_mode else 'text/html','Referer':'https://cinemateca.vercel.app/'})
        with urllib.request.urlopen(req,timeout=12) as response:
            if not safe_url(response.geturl()):return None,'UNSAFE_REDIRECT'
            media_type=response.headers.get_content_type()
            if media_type not in (('application/json','text/json') if json_mode else ('text/html','application/xhtml+xml')):
                return None,'NON_METADATA_RESPONSE'
            content=response.read(2_000_001)
        if len(content)>2_000_000:return None,'RESPONSE_TOO_LARGE'
        return (json.loads(content) if json_mode else content.decode('utf-8','replace')),None
    except urllib.error.HTTPError as e:return None,'HTTP_'+str(e.code)
    except (urllib.error.URLError,TimeoutError,ValueError):return None,'NETWORK_OR_INVALID_RESPONSE'

def asset(url):
    if not safe_url(url):return None
    u=urllib.parse.urlsplit(url); p=u.path.strip('/').split('/')
    if u.hostname in ('vimeo.com','www.vimeo.com') and len(p)==1 and VIMEO.fullmatch(p[0]):
        return 'vimeo',p[0]
    if u.hostname=='player.vimeo.com' and len(p)==2 and p[0]=='video' and VIMEO.fullmatch(p[1]):
        return 'vimeo',p[1]
    if u.hostname in ('archive.org','www.archive.org') and len(p)==2 and p[0] in ('details','embed') and ARCHIVE.fullmatch(p[1]):
        return 'archive',p[1]
    return None

class Links(HTMLParser):
    def __init__(self,base):super().__init__();self.base=base;self.assets=set()
    def handle_starttag(self,tag,attrs):
        if tag not in ('a','iframe','video','source'):return
        for k,v in attrs:
            if k in ('href','src','data-src') and v:
                x=asset(urllib.parse.urljoin(self.base,v))
                if x:self.assets.add(x)

def seconds(value):
    try:
        parts=str(value).split(':')
        if len(parts)>3:return 0
        result=sum(float(n)*60**i for i,n in enumerate(reversed(parts)))
        return result if math.isfinite(result) and result>0 else 0
    except (ValueError,TypeError):return 0

def license_url(value):
    if not isinstance(value,str):return ''
    value=value.replace('http://creativecommons.org/','https://creativecommons.org/').rstrip('/')
    return value if CC.fullmatch(value) else ''

def close_duration(real,expected):
    return real>=MIN_RUNTIME_SECONDS and expected>=MIN_RUNTIME_SECONDS and abs(real-expected)<=max(90,expected*.05)

def fetch_vimeo(ident):
    q=urllib.parse.urlencode({'url':'https://vimeo.com/'+ident})
    return request('https://vimeo.com/api/oembed.json?'+q)

def fetch_archive(ident):
    return request('https://archive.org/metadata/'+urllib.parse.quote(ident,safe=''))

def archive_discover(collection):
    # Search is a discovery signal only; uploaded license is not evidence of ownership.
    q=urllib.parse.urlencode({'q':'collection:'+collection+' AND mediatype:movies AND year:[1965 TO 2099] AND (language:spa OR language:por OR language:Spanish OR language:Portuguese)','fl[]':'identifier','rows':50,'page':1,'output':'json'})
    data,error=request('https://archive.org/advancedsearch.php?'+q)
    if error:return [],error
    return [('archive',d['identifier']) for d in data.get('response',{}).get('docs',[]) if isinstance(d.get('identifier'),str) and ARCHIVE.fullmatch(d['identifier'])],None

def scan_source(source):
    if source['mode']=='restricted':return [],'CATALOG_ONLY_RESTRICTIONS'
    if source['mode']=='collection':
        a=asset(source['url'])
        return archive_discover(a[1]) if a and a[0]=='archive' else ([], 'INVALID_COLLECTION')
    a=asset(source['url'])
    if a:return [a],None
    html,error=request(source['url'],False)
    if error:return [],error
    parser=Links(source['url'])
    try:parser.feed(html)
    except ValueError:return [],'INVALID_HTML'
    return sorted(parser.assets)[:30],None

def reviewed(r):
    return (r.get('status')=='REVIEWED_DOCUMENTARY' and r.get('rights_basis')=='OPEN_LICENSE'
        and r.get('region_basis')=='WORLDWIDE_OPEN_RELEASE' and license_url(r.get('license_url'))
        and all(r.get(k) for k in ('title','credit','license'))
        and all(safe_url(r.get(k)) for k in ('rights_evidence','language_evidence','metadata_evidence','region_evidence'))
        and eligible_public_movie({'year':r.get('year'),'runtime':r.get('expected_seconds',0)/60,'languages':r.get('languages',{})}))

def vimeo_status(r,data):
    if not isinstance(data,dict) or data.get('type')!='video' or str(data.get('video_id'))!=r['id']:return 'IDENTITY_UNVERIFIED',0
    if normalize(data.get('author_name') or '')!=normalize(r.get('creator') or ''):return 'UPLOADER_MISMATCH',0
    # Full oEmbed response must contain the exact public player, not arbitrary HTML or privacy hash.
    html=data.get('html') or ''
    if not re.search(r'https://player\.vimeo\.com/video/'+re.escape(r['id'])+r'(?=[?"\s])',html) or not data.get('title') or not data.get('author_url'):
        return 'EMBED_UNVERIFIED',0
    duration=seconds(data.get('duration'))
    return ('METADATA_ELIGIBLE',duration) if close_duration(duration,r['expected_seconds']) else ('DURATION_MISMATCH',duration)

def archive_status(r,data):
    if not isinstance(data,dict):return 'INVALID_METADATA',0
    m=data.get('metadata') or {}
    if m.get('identifier')!=r['id'] or m.get('mediatype')!='movies':return 'IDENTITY_UNVERIFIED',0
    if data.get('is_dark') or any(str(m.get(k,'')).lower() in ('true','1','yes') for k in ('access-restricted-item','noindex')):
        return 'ACCESS_RESTRICTED',0
    if license_url(m.get('licenseurl'))!=license_url(r['license_url']):return 'LICENSE_MISMATCH',0
    # Multiple encodings are fine, multiple unrelated original films are not.
    original=[]; playable=[]
    for f in data.get('files') or []:
        name=f.get('name','')
        if f.get('private') or not isinstance(name,str):continue
        if re.search(r'\.(mp4|m4v|webm|ogv|mov|mkv|avi)$',name,re.I):
            dur=seconds(f.get('length'))
            if f.get('source')=='original':original.append((name,dur))
            if re.search(r'\.(mp4|webm|ogv)$',name,re.I) and dur:playable.append(dur)
    if len(original)!=1 or not playable:return 'AMBIGUOUS_OR_NO_PLAYABLE_VIDEO',0
    if any(not close_duration(d,r['expected_seconds']) for d in playable):return 'DURATION_MISMATCH',0
    if original[0][1] and not close_duration(original[0][1],r['expected_seconds']):return 'DURATION_MISMATCH',0
    return 'METADATA_ELIGIBLE',playable[0]

def managed(m):
    return m.get('source',{}).get('type') in ('vimeo','archive') and bool(m.get('source',{}).get('alternative_source_id'))

def identity(m):
    return {(normalize(t),m.get('year')) for t in (m.get('title'),m.get('original_title')) if isinstance(t,str) and t.strip()}

def deduplicate_alternatives(movies):
    ids=set(); names=set(); mids=set(); result=[]
    for m in [x for x in movies if not managed(x)]+[x for x in movies if managed(x)]:
        mid=m.get('tmdb_id'); keys=identity(m)
        if managed(m) and (m['id'] in ids or keys&names or (mid is not None and mid in mids)):continue
        result.append(m);ids.add(m['id']);names.update(keys)
        if mid is not None:mids.add(mid)
    return sorted(result,key=lambda m:(normalize(m['title']),m['year']))

def movie(r,s,duration):
    provider=r['provider']; ident=r['id']
    return {'id':provider+'-'+ident,'title':r['title'],'year':r['year'],'runtime':round(duration/60),
        'duration_seconds':duration,'genres':['Documentário'],'languages':r['languages'],
        'metadata_status':'source_documented','playback_status':'unverified',
        'source':{'type':provider,provider+'_id':ident,'alternative_source_id':s['id'],'authorized':True,
        'license':r['license'],'credit':r['credit'],'rights_evidence':r['rights_evidence'],
        'status':'AUTHORIZED_EMBED','collection':s['name'],
        'region_status':'OPEN_RELEASE_BR_PLAYBACK_UNVERIFIED',
        'availability_validation':'PUBLIC_PROVIDER_METADATA','language_evidence':r['language_evidence'],
        'region_evidence':r['region_evidence'],'metadata_evidence':r['metadata_evidence']}}

def run(registry,reviews,existing,scan=scan_source,vimeo=fetch_vimeo,archive=fetch_archive):
    if any(s.get('mode') not in ('site','vimeo','archive','collection') for s in registry['sources']):
        raise ValueError('Catalog-only or restricted sources are not allowed in the registry')
    sources={s['id']:s for s in registry['sources']}
    prior={m['id']:m for m in existing if managed(m)}
    discovered={}; source_report=[]
    # Fixed allowlisted pages, no recursive crawl, no access-control bypass; max eight parallel reads.
    with ThreadPoolExecutor(max_workers=8) as pool:
        for s,(assets,error) in zip(sources.values(),pool.map(scan,sources.values())):
            source_report.append({'source_id':s['id'],'name':s['name'],'status':error or 'SCANNED','candidate_count':len(assets)})
            for provider,ident in assets:
                discovered.setdefault((provider,ident),set()).add(s['id'])
    reviewed_pairs=set(); item_report=[]; approved=[]
    for r in reviews:
        p=r.get('provider'); i=r.get('id',''); sid=r.get('source_id')
        if p not in ('vimeo','archive') or not (VIMEO if p=='vimeo' else ARCHIVE).fullmatch(i) or sid not in sources:raise ValueError('Invalid seed')
        pair=(p,i)
        if pair in reviewed_pairs:raise ValueError('Duplicate review')
        reviewed_pairs.add(pair)
        if not reviewed(r):item_report.append({'source_id':sid,'provider':p,'status':'DOCUMENTARY_REVIEW_REQUIRED'});continue
        data,error=(vimeo if p=='vimeo' else archive)(i)
        if error:item_report.append({'source_id':sid,'provider':p,'status':error});continue
        status,duration=(vimeo_status if p=='vimeo' else archive_status)(r,data)
        item_report.append({'source_id':sid,'provider':p,'status':status,'duration_seconds':duration})
        if status=='METADATA_ELIGIBLE':
            m=movie(r,sources[sid],duration)
            if eligible_public_movie(m):approved.append({**prior.get(m['id'],{}),**m})
    # Never promote a directory discovery automatically.
    result=deduplicate_alternatives([m for m in existing if not managed(m)]+approved)
    published=[m for m in result if managed(m)]
    report={'registered_sources':len(sources),'source_status_counts':dict(Counter(x['status'] for x in source_report)),
        'sources':source_report,'discovered_assets':len(discovered),'unreviewed_assets':len(set(discovered)-reviewed_pairs),
        'review_candidates':[{'provider':p,'id':i,'source_ids':sorted(sids)} for (p,i),sids in sorted(discovered.items()) if (p,i) not in reviewed_pairs],
        'reviewed_items':item_report,'item_status_counts':dict(Counter(x['status'] for x in item_report)),
        'published_before_tmdb_dedup':len(published),'new_before_tmdb_dedup':sum(m['id'] not in prior for m in published),
        'playback_verified_this_run':0}
    return result,report

def main():
    registry=json.loads(REGISTRY.read_text())
    reviews=json.loads(SEEDS.read_text())['reviews']
    existing=json.loads((DATA/'catalog.json').read_text())
    result,report=run(registry,reviews,existing)
    if not result:raise RuntimeError('Refusing empty catalog')
    for name in ('catalog.json','playable.json'):write_json(DATA/name,result)
    # Detailed discovery queue is a CI artifact, not public website data.
    write_json(ROOT/'alternative-audit-report.json',report)
    summary={k:v for k,v in report.items() if k not in ('review_candidates','sources','reviewed_items')}
    write_json(DATA/'alternative-report.json',summary)
    print(json.dumps(summary,ensure_ascii=False,indent=2),flush=True)
if __name__=='__main__':main()
