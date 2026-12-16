"""Bounded discovery of external film catalogs; publish only item-specific reviewed sources.
No media bytes are requested. Provider metadata and official embeds only.
"""
import json, math, re, urllib.parse, time, os
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from catalog_policy import eligible_public_movie, MIN_RUNTIME_SECONDS
from enrich import normalize
from drive_catalog import write_json
from alternative_http import request,safe_url,STATS
from alternative_discovery import asset,Links,scan_source,archive_discover,VIMEO,ARCHIVE,vimeo_oembed

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'site/data'
REGISTRY=ROOT/'pipeline/alternative-source-candidates.json'
SEEDS=ROOT/'pipeline/alternative-film-reviews.json'
CC=re.compile(r'https://creativecommons\.org/(?:licenses/(?:by|by-sa|by-nc|by-nc-sa|by-nd|by-nc-nd)/[1-4]\.[05]/?|publicdomain/zero/1\.0/?)')
PRIOR=ROOT/'pipeline/alternative-prior-candidates.json'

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

def fetch_vimeo(ident):return vimeo_oembed(ident)

def fetch_archive(ident):return request('https://archive.org/metadata/'+urllib.parse.quote(ident,safe=''))

def reviewed(r):
    # A creator's explicit permission is an alternative to an open license, not an inference from embeddability.
    basis=r.get('rights_basis')
    rights=(basis=='OPEN_LICENSE' and bool(license_url(r.get('license_url')))) or (
        basis=='RIGHTSHOLDER_EMBED_PERMISSION' and r.get('provider')=='vimeo'
        and r.get('embed_authorized') is True and safe_url(r.get('embed_evidence')) and bool(r.get('rights_note')))
    return (r.get('status')=='REVIEWED_DOCUMENTARY' and rights
        and r.get('region_basis') in ('WORLDWIDE_OPEN_RELEASE','DOCUMENTED_BR_RELEASE')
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
        'duration_seconds':duration,'genres':r.get('genres',[]),'languages':r['languages'],
        'metadata_status':'source_documented','playback_status':'unverified',
        'source':{'type':provider,provider+'_id':ident,'alternative_source_id':s['id'],'authorized':True,
        'license':r['license'],'credit':r['credit'],'rights_evidence':r['rights_evidence'],
        'status':'AUTHORIZED_EMBED','collection':s['name'],
        'region_status':('OPEN_RELEASE_BR_PLAYBACK_UNVERIFIED' if r['region_basis']=='WORLDWIDE_OPEN_RELEASE' else 'DOCUMENTED_BR_PLAYBACK_UNVERIFIED'),
        'availability_validation':'PUBLIC_PROVIDER_METADATA','language_evidence':r['language_evidence'],
        'region_evidence':r['region_evidence'],'metadata_evidence':r['metadata_evidence'],'last_metadata_ok_at':int(time.time())}}

def language_hint(value):
    values=value if isinstance(value,list) else [value]
    allowed={'pt','por','portuguese','português','pt-br','pt-pt','es','spa','spanish','español','castellano'}
    return 'PT_ES_METADATA_HINT' if any(str(x).strip().lower() in allowed for x in values) else 'LANGUAGE_NOT_DOCUMENTED'

def technical(provider,ident,data):
    if not isinstance(data,dict):return {'status':'INVALID_METADATA'}
    if provider=='vimeo':
        if str(data.get('video_id'))!=ident or data.get('type')!='video':return {'status':'IDENTITY_UNVERIFIED'}
        duration=seconds(data.get('duration'));title=data.get('title','');creator=data.get('author_name','')
        lang='LANGUAGE_NOT_DOCUMENTED'
    else:
        m=data.get('metadata') or {}
        if m.get('identifier')!=ident or m.get('mediatype')!='movies':return {'status':'NOT_MOVIE_ITEM'}
        if data.get('is_dark') or str(m.get('access-restricted-item','')).lower() in ('true','1','yes'):return {'status':'ACCESS_RESTRICTED'}
        durations=[seconds(f.get('length')) for f in data.get('files',[]) if not f.get('private') and re.search(r'\.(mp4|webm|ogv)
    registry=json.loads(REGISTRY.read_text())
    reviews=json.loads(SEEDS.read_text())['reviews']
    existing=json.loads((DATA/'catalog.json').read_text())
    result,report=run(registry,reviews,existing,prior_candidates=json.loads(PRIOR.read_text())['candidates'])
    if not result:raise RuntimeError('Refusing empty catalog')
    for name in ('catalog.json','playable.json'):write_json(DATA/name,result)
    # Detailed discovery queue is a CI artifact, not public website data.
    write_json(ROOT/'alternative-audit-report.json',report)
    summary={k:v for k,v in report.items() if k not in ('review_candidates','sources','reviewed_items','technical_triage')}
    write_json(DATA/'alternative-report.json',summary)
    print(json.dumps(summary,ensure_ascii=False,indent=2),flush=True)
if __name__=='__main__':main()
,str(f.get('name','')),re.I)]
        duration=max(durations,default=0);title=m.get('title','');creator=m.get('creator','');lang=language_hint(m.get('language'))
    out={'duration_seconds':duration,'title':str(title)[:250],'creator':str(creator)[:200],'language_signal':lang}
    if re.search(r'\b(trailer|teaser|making.of|fragmento|excerpt|clipe)\b',str(title),re.I):out['status']='NOT_FULL_FILM_HINT'
    elif not duration:out['status']='DURATION_UNKNOWN'
    elif duration<MIN_RUNTIME_SECONDS:out['status']='BELOW_MINIMUM'
    else:out['status']='DURATION_ELIGIBLE_REVIEW_REQUIRED'
    return out

TRANSIENT={'NETWORK_OR_INVALID_RESPONSE','HTTP_408','HTTP_429','HTTP_500','HTTP_502','HTTP_503','HTTP_504','RATE_LIMIT_DEFERRED'}

def retain_transient(prior,r,error):
    if not prior or error not in TRANSIENT:return False
    s=prior.get('source',{})
    # Only retain a recent successful validation with unchanged documentary evidence.
    stamp=s.get('last_metadata_ok_at',0)
    return (type(stamp) is int and 0<=time.time()-stamp<=7*86400
        and s.get('rights_evidence')==r.get('rights_evidence') and s.get('license')==r.get('license')
        and s.get('language_evidence')==r.get('language_evidence')
        and s.get('region_evidence')==r.get('region_evidence')
        and s.get('metadata_evidence')==r.get('metadata_evidence')
        and prior.get('year')==r.get('year') and prior.get('languages')==r.get('languages')
        and eligible_public_movie(prior))

def run(registry,reviews,existing,scan=scan_source,vimeo=fetch_vimeo,archive=fetch_archive,prior_candidates=None):
    if any(s.get('mode') not in ('site','vimeo','archive','collection') for s in registry['sources']):
        raise ValueError('Catalog-only or restricted sources are not allowed in the registry')
    sources={s['id']:s for s in registry['sources']}
    prior={m['id']:m for m in existing if managed(m)}
    discovered={}; source_report=[]
    # Seed-only registrations and actual network scans have separate metrics.
    ordered=sorted(sources.values(),key=lambda s:(s.get('priority',3),s['id']))
    with ThreadPoolExecutor(max_workers=6) as pool:
        for s,(assets,report) in zip(ordered,pool.map(scan,ordered)):
            if not isinstance(report,dict):report={'status':report or 'SCANNED_TEST','pages_requested':0,'pages_ok':0}
            source_report.append({'source_id':s['id'],'name':s['name'],**report,'candidate_count':len(assets)})
            for p,i in assets:discovered.setdefault((p,i),set()).add(s['id'])
    review_map={}; historical={}
    for r in reviews:
        p=r.get('provider');i=r.get('id','');sid=r.get('source_id')
        if p not in ('vimeo','archive') or not (VIMEO if p=='vimeo' else ARCHIVE).fullmatch(i) or sid not in sources:raise ValueError('Invalid seed')
        if (p,i) in review_map:raise ValueError('Duplicate review')
        review_map[p,i]=r
    for x in prior_candidates or []:
        p=x.get('provider');i=x.get('id','');sids=set(x.get('source_ids',[]))&sources.keys()
        if p in ('vimeo','archive') and (VIMEO if p=='vimeo' else ARCHIVE).fullmatch(i) and sids:
            historical[p,i]=x
            discovered.setdefault((p,i),set()).update(sids)
    # Existing reviewed items and previous audit candidates first. Round robin the rest by source.
    tasks=list(dict.fromkeys([*review_map,*historical]))
    seen=set(tasks);per_source={}
    for pair,sids in discovered.items():
        if pair not in seen:per_source.setdefault(sorted(sids)[0],[]).append(pair)
    while per_source:
        for sid in sorted(list(per_source)):
            pair=per_source[sid].pop(0)
            if pair not in seen:tasks.append(pair);seen.add(pair)
            if not per_source[sid]:del per_source[sid]
    budget=max(len(review_map)+len(historical),min(600,max(1,int(os.getenv('ALT_METADATA_BUDGET','240')))))
    # Explicit known short films do not require a redundant metadata request.
    def fetch(pair):
        p,i=pair
        if historical.get(pair,{}).get('documentary_status')=='BELOW_MINIMUM':return None,'DOCUMENTED_BELOW_MINIMUM'
        return (vimeo if p=='vimeo' else archive)(i)
    item_report=[];approved=[];queue=[]
    with ThreadPoolExecutor(max_workers=6) as pool:
        outcomes=list(pool.map(fetch,tasks[:budget]))
    for idx,(p,i) in enumerate(tasks):
        pair=(p,i);r=review_map.get(pair);sids=sorted(discovered.get(pair,set())|({r['source_id']} if r else set()))
        if idx>=budget:data,error=None,'METADATA_BUDGET_DEFERRED'
        else:data,error=outcomes[idx]
        if error:triage={'status':error}
        else:triage=technical(p,i,data)
        entry={'provider':p,'id':i,'source_ids':sids,**triage}
        if pair in historical:
            entry['prior_research']=historical[pair].get('note','')
        if r:
            entry['review_status']=r.get('status')
            if reviewed(r):
                if error:
                    status=error
                    previous=prior.get(p+'-'+i)
                    if retain_transient(previous,r,error):
                        approved.append(previous);status='RETAINED_RECENT_TRANSIENT'
                else:
                    status,duration=(vimeo_status if p=='vimeo' else archive_status)(r,data)
                    if status=='METADATA_ELIGIBLE':
                        m=movie(r,sources[r['source_id']],duration)
                        if eligible_public_movie(m):approved.append({**prior.get(m['id'],{}),**m})
                item_report.append({'source_id':r['source_id'],'provider':p,'id':i,'status':status,'duration_seconds':triage.get('duration_seconds',0)})
            else:item_report.append({'source_id':r['source_id'],'provider':p,'id':i,'status':'DOCUMENTARY_REVIEW_REQUIRED','technical_status':triage['status']})
        queue.append(entry)
    result=deduplicate_alternatives([m for m in existing if not managed(m)]+approved)
    published=[m for m in result if managed(m)]
    report={'registered_sources':len(sources),'source_status_counts':dict(Counter(x['status'] for x in source_report)),
        'sources':source_report,'pages_requested':sum(x.get('pages_requested',0) for x in source_report),
        'pages_ok':sum(x.get('pages_ok',0) for x in source_report),
        'sources_network_checked':sum(x.get('pages_requested',0)>0 for x in source_report),
        'discovered_assets':len(discovered),'unreviewed_assets':len(set(discovered)-review_map.keys()),
        'review_candidates':[x for x in queue if (x['provider'],x['id']) not in review_map],
        'technical_triage':queue,'technical_status_counts':dict(Counter(x['status'] for x in queue)),
        'reviewed_items':item_report,'item_status_counts':dict(Counter(x['status'] for x in item_report)),
        'published_before_tmdb_dedup':len(published),'new_before_tmdb_dedup':sum(m['id'] not in prior for m in published),
        'http_stats':dict(STATS),'playback_verified_this_run':0}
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
