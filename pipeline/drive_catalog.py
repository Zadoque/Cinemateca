"""Metadata-only Drive discovery. Gemini classification is never an approval."""
import hashlib,json,os,re,urllib.parse,urllib.request,urllib.error
from collections import Counter
from pathlib import Path
from catalog_policy import eligible_public_movie, MIN_RUNTIME_SECONDS
from enrich import normalize

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'site/data'
REGISTRY=ROOT/'pipeline/drive-source-candidates.json'
REVIEWS=ROOT/'pipeline/drive-reviews.json'
ID=re.compile(r'[A-Za-z0-9_-]{10,200}')
FIELDS='id,mimeType,trashed,version,md5Checksum,videoMediaMetadata(durationMillis)'
TRANSIENT={'NETWORK_ERROR','RATE_LIMITED','FORBIDDEN_OR_QUOTA','HTTP_ERROR','KEY_NOT_CONFIGURED'}

def https_url(value):
    try:
        u=urllib.parse.urlsplit(value or '')
        return u.scheme=='https' and bool(u.hostname) and not u.username and not u.password and not u.port
    except ValueError:return False

def api(path,key,**params):
    if not key:return None,'KEY_NOT_CONFIGURED'
    query=urllib.parse.urlencode({'key':key,**params})
    try:
        req=urllib.request.Request('https://www.googleapis.com/drive/v3/'+path+'?'+query,headers={'Accept':'application/json'})
        with urllib.request.urlopen(req,timeout=15) as response:
            return json.load(response),None
    except urllib.error.HTTPError as e:
        return None,{404:'NOT_FOUND_OR_PRIVATE',403:'FORBIDDEN_OR_QUOTA',429:'RATE_LIMITED'}.get(e.code,'HTTP_ERROR')
    except (urllib.error.URLError,TimeoutError,ValueError):
        return None,'NETWORK_ERROR'

def file_metadata(file_id,key):
    if not ID.fullmatch(file_id):return None,'INVALID_ID'
    return api('files/'+file_id,key,fields=FIELDS,supportsAllDrives='true')

def folder_metadata(folder_id,key):
    if not ID.fullmatch(folder_id):return [],'INVALID_ID'
    items=[]; token=None
    for _ in range(3):
        params={'q':"'"+folder_id+"' in parents and trashed = false",'fields':'nextPageToken,files('+FIELDS+')','pageSize':100}
        if token:params['pageToken']=token
        data,error=api('files',key,**params)
        if error:return items,error
        items.extend(data.get('files',[]))
        token=data.get('nextPageToken')
        if not token:return items,None
    return items,'FOLDER_PAGE_LIMIT'

def media_status(data):
    if not data or data.get('trashed') or not str(data.get('mimeType','')).startswith('video/'):
        return 'NOT_VIDEO',None
    try: milliseconds=int(data.get('videoMediaMetadata',{}).get('durationMillis',0))
    except (TypeError,ValueError,AttributeError):return 'DURATION_UNKNOWN',None
    if milliseconds<=0:return 'DURATION_UNKNOWN',None
    seconds=milliseconds/1000
    return ('BELOW_MINIMUM' if seconds<MIN_RUNTIME_SECONDS else 'DURATION_ELIGIBLE'),seconds

def review_status(review,source,file_id,data,seconds):
    if not review or review.get('status')!='APPROVED':return 'INDIVIDUAL_REVIEW_REQUIRED'
    if source.get('gemini_class') not in ('A','B') or source.get('excluded'):
        return 'SOURCE_NOT_ELIGIBLE'
    if review.get('source_id')!=source['id'] or review.get('drive_id')!=file_id:
        return 'REVIEW_ID_MISMATCH'
    if not all(review.get(k) for k in ('title','credit','license','reviewed_on','rights_note','language_note','embed_note','region_note')):
        return 'INCOMPLETE_REVIEW'
    if review.get('rights_basis') not in ('OPEN_LICENSE','RIGHTSHOLDER_PUBLIC_RELEASE'):
        return 'RIGHTS_REVIEW_REQUIRED'
    if not all(https_url(review.get(k)) for k in ('rights_evidence','language_evidence','embed_evidence','region_evidence')):
        return 'EVIDENCE_REQUIRED'
    if review.get('full_film') is not True or review.get('embed_authorized') is not True or review.get('player_verified_br') is not True:
        return 'FULL_FILM_EMBED_OR_REGION_REVIEW_REQUIRED'
    # A review must apply to this exact binary, not a subsequently replaced upload.
    checksum=review.get('md5_checksum')
    if not isinstance(checksum,str) or not re.fullmatch(r'[a-fA-F0-9]{32}',checksum) or checksum.lower()!=str(data.get('md5Checksum','')).lower():
        return 'FILE_VERSION_REVIEW_REQUIRED'
    expected=review.get('expected_seconds')
    if type(expected) not in (int,float) or expected<MIN_RUNTIME_SECONDS or abs(expected-seconds)>max(60,expected*.02):
        return 'DURATION_MISMATCH'
    movie={'year':review.get('year'),'runtime':round(seconds/60),'duration_seconds':seconds,'languages':review.get('languages') or {}}
    if not eligible_public_movie(movie):return 'CATALOG_POLICY_REJECTED'
    return 'APPROVED_METADATA'

def build_movie(review,source,file_id,seconds):
    return {'id':'drive-'+file_id,'title':review['title'],'original_title':review.get('original_title') or review['title'],
            'year':review['year'],'runtime':round(seconds/60),'duration_seconds':seconds,
            'directors':review.get('directors',[]),'genres':review.get('genres',['Documentário']),
            'languages':review['languages'],'metadata_status':'source_documented','playback_status':'unverified',
            'source':{'type':'drive','drive_id':file_id,'drive_registry_id':source['id'],'authorized':True,
                      'rights_evidence':review['rights_evidence'],'license':review['license'],'credit':review['credit'],
                      'status':'AVAILABLE_METADATA_ONLY','collection':source['name'],'region_status':'MANUAL_REVIEW_BR',
                      'availability_validation':'DRIVE_PUBLIC_API_METADATA','language_evidence':review['language_evidence'],
                      'embed_evidence':review['embed_evidence'],'region_evidence':review['region_evidence'],
                      'reviewed_on':review['reviewed_on']}}

def managed(movie):
    return movie.get('source',{}).get('type')=='drive' and bool(movie.get('source',{}).get('drive_registry_id'))

def identity(movie):
    return {(normalize(t),movie.get('year')) for t in (movie.get('title'),movie.get('original_title')) if isinstance(t,str) and t.strip()}

def deduplicate_drive(movies):
    # Preserve existing non-Drive choices and IDs; only remove duplicate managed Drive rows.
    ids=set(); titles=set(); mids=set(); result=[]
    for m in [x for x in movies if not managed(x)]+[x for x in movies if managed(x)]:
        names=identity(m); mid=m.get('tmdb_id')
        if managed(m) and (m['id'] in ids or bool(names & titles) or (mid is not None and mid in mids)):continue
        result.append(m); ids.add(m['id']); titles.update(names)
        if mid is not None:mids.add(mid)
    return sorted(result,key=lambda m:(normalize(m['title']),m['year']))

def discover(registry,reviews,existing,key,fetch=file_metadata,list_folder=folder_metadata):
    review_map={}
    for r in reviews:
        pair=(r.get('source_id'),r.get('drive_id'))
        if pair in review_map:raise ValueError('Duplicate individual review')
        review_map[pair]=r
    prior={m['id']:m for m in existing if managed(m)}
    found={}; reports=[]; metadata_cache={}
    for s in registry['sources']:
        sr={'source_id':s['id'],'name':s['name'],'gemini_class':s['gemini_class'],'files':[],'folder_statuses':[]}
        reports.append(sr)
        if s['gemini_class'] not in ('A','B') or s.get('excluded'):
            sr['status']=s.get('excluded','SOURCE_CLASS_BLOCKED');continue
        if not s['assets']:
            sr['status']='NO_DIRECT_ASSET';continue
        if not key:
            sr['status']='KEY_NOT_CONFIGURED';continue
        candidates={}
        for asset in s['assets']:
            aid=asset['id']
            if not ID.fullmatch(aid):continue
            if asset['kind']=='file':
                if aid not in metadata_cache:metadata_cache[aid]=fetch(aid,key)
                candidates[aid]=metadata_cache[aid]
            elif asset['kind']=='folder':
                entries,error=list_folder(aid,key)
                sr['folder_statuses'].append(error or 'LISTED')
                for item in entries:
                    fid=item.get('id','')
                    if ID.fullmatch(fid) and str(item.get('mimeType','')).startswith('video/'):
                        candidates.setdefault(fid,(item,None))
        for fid,(data,error) in candidates.items():
            # Never expose unresolved source IDs or filenames in the report.
            item={'file_ref':hashlib.sha256(fid.encode()).hexdigest()[:16]}
            sr['files'].append(item)
            if error:item['status']=error;continue
            if not data or data.get('id')!=fid:item['status']='METADATA_ID_MISMATCH';continue
            status,seconds=media_status(data)
            if seconds is not None:item['duration_seconds']=seconds
            if status!='DURATION_ELIGIBLE':item['status']=status;continue
            review=review_map.get((s['id'],fid))
            status=review_status(review,s,fid,data,seconds)
            item['status']=status
            if status=='APPROVED_METADATA':
                m=build_movie(review,s,fid,seconds)
                if m['id'] not in found:
                    found[m['id']]={**prior.get(m['id'],{}),**m}
        sr['status']='SCANNED' if candidates else 'NO_FILE_METADATA'
    # Fail closed for managed records on unconfirmed rights/availability. Never remove other providers.
    result=deduplicate_drive([m for m in existing if not managed(m)]+list(found.values()))
    published={m['id'] for m in result if managed(m)}
    report={'input_counts':registry['input_counts'],'sources':reports,'source_status_counts':dict(Counter(s['status'] for s in reports)),
            'file_status_counts':dict(Counter(f['status'] for s in reports for f in s['files'])),
            'individual_approvals':sum(r.get('status')=='APPROVED' for r in reviews),
            'metadata_eligible_approved':len(found),'drive_published_before_tmdb_dedup':len(published),
            'drive_new':len(published-set(prior)),'playback_verified_this_run':0}
    return result,report

def write_json(path,content):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(content,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    tmp.replace(path)

def main():
    registry=json.loads(REGISTRY.read_text(encoding='utf-8'))
    reviews=json.loads(REVIEWS.read_text(encoding='utf-8'))['reviews']
    existing=json.loads((DATA/'catalog.json').read_text(encoding='utf-8'))
    key=os.getenv('GOOGLE_DRIVE_API_KEY','').strip()
    result,report=discover(registry,reviews,existing,key)
    if not result:raise RuntimeError('Refusing empty catalog')
    for name in ('catalog.json','playable.json'):write_json(DATA/name,result)
    write_json(DATA/'drive-report.json',report)
    print(json.dumps({k:v for k,v in report.items() if k!='sources'},ensure_ascii=False),flush=True)
if __name__=='__main__':main()
