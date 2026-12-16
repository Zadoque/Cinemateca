"""Audit public upload coverage without changing movie eligibility or rights."""
import re

VIDEO_ID=re.compile(r'^[A-Za-z0-9_-]{11}$')

def public_video_count(row):
    value=row.get('statistics',{}).get('videoCount')
    try:
        count=int(value)
        return count if count>=0 else None
    except (TypeError,ValueError):
        return None

def fatal_api_error(error):
    return any(x in str(error).lower() for x in ('quotaexceeded','dailylimitexceeded','http 429','http 401','http 403'))

def paginated(key,yt,endpoint,params,limit,budget=None):
    """Follow tokens even on short/empty pages; never loop on repeated tokens."""
    items=[];pages=0;token=None;tokens=set();reported_total=None
    for _ in range(limit):
        if budget is not None and budget['remaining']<=0:
            return items,pages,reported_total,'FALLBACK_BUDGET',None
        args={**params,'maxResults':50}
        if token:args['pageToken']=token
        if budget is not None:budget['remaining']-=1
        try:response=yt(endpoint,key,**args)
        except RuntimeError as e:
            return items,pages,reported_total,'API_ERROR',str(e)
        pages+=1
        if reported_total is None:reported_total=response.get('pageInfo',{}).get('totalResults')
        items.extend(response.get('items',[]))
        token=response.get('nextPageToken')
        if not token:return items,pages,reported_total,'NO_NEXT_PAGE',None
        if token in tokens:return items,pages,reported_total,'REPEATED_TOKEN',None
        tokens.add(token)
    return items,pages,reported_total,'PAGE_LIMIT',None

def unique_ids(items):
    return list(dict.fromkeys(v for x in items if isinstance(v:=x.get('contentDetails',{}).get('videoId'),str) and VIDEO_ID.fullmatch(v)))

def scan_channel_ids(key,yt,channel,limit,budget):
    """Count only verified public videos uploaded by this exact channel.

    Public playlists are discovery hints, not proof that their items belong to
    the playlist owner. Video-level ownership and privacy are checked again.
    """
    cid=channel['channel_id'];declared=channel.get('public_video_count')
    items,pages,total,stop,error=paginated(key,yt,'playlistItems',{'part':'contentDetails','playlistId':channel['uploads']},limit)
    uploads=unique_ids(items)
    audit={'channel_id':cid,'resolved_title':channel.get('resolved_title'),'resolved_handle':channel.get('resolved_handle'),
           'uploads_playlist_id':channel['uploads'],'public_video_count':declared,'uploads_page_limit':limit,
           'uploads_pages':pages,'uploads_pageinfo_total':total,'uploads_stop':stop,'uploads_raw_items':len(items),
           'uploads_unique_ids':len(uploads),'playlist_listing_stop':'NOT_NEEDED','fallback_playlists':[],
           'fallback_unique_ids':0,'extra_public_owned_videos':0,'errors':[],'fatal_error':False,
           'video_details_requested':0,'video_details_returned':0,'foreign_videos':0,'nonpublic_videos':0}
    def record_error(message,global_scope=True):
        if not message:return
        audit['errors'].append(message)
        # A private/deleted playlist can return 403; do not treat that local
        # error as exhaustion of the entire API unless the reason says so.
        if fatal_api_error(message) and (global_scope or 'http 403' not in message.lower() or any(x in message.lower() for x in ('quota','dailylimit','ratelimit'))):
            audit['fatal_error']=True
    record_error(error)
    owned={};requested=set()
    def validate(ids):
        ids=[v for v in ids if v not in requested]
        for start in range(0,len(ids),50):
            chunk=ids[start:start+50]
            audit['video_details_requested']+=len(chunk)
            requested.update(chunk)
            try:rows=yt('videos',key,part='snippet,contentDetails,status',id=','.join(chunk)).get('items',[])
            except RuntimeError as e:
                record_error(str(e));break
            audit['video_details_returned']+=len(rows)
            for row in rows:
                if row.get('id') not in chunk:continue
                if row.get('snippet',{}).get('channelId')!=cid:
                    audit['foreign_videos']+=1;continue
                if row.get('status',{}).get('privacyStatus')!='public':
                    audit['nonpublic_videos']+=1;continue
                owned[row['id']]=row
    if not audit['fatal_error']:validate(uploads)
    audit['uploads_public_owned_videos']=len(owned)
    initial=set(owned)
    # A known deficit, suspicious token termination, or unknown declared
    # count warrants fallback. Bound it per channel and per workflow.
    needs_fallback=(declared is None or len(owned)<declared or stop!='NO_NEXT_PAGE')
    if needs_fallback and not audit['fatal_error']:
        if budget['remaining']<=0:audit['playlist_listing_stop']='FALLBACK_BUDGET'
        else:
            local={'remaining':min(35,budget['remaining'])}
            initial_budget=local['remaining']
            playlists,_,_,listing_stop,listing_error=paginated(key,yt,'playlists',{'part':'id,snippet,status,contentDetails','channelId':cid},5,local)
            audit['playlist_listing_stop']=listing_stop
            record_error(listing_error,global_scope=False)
            eligible={p['id']:p for p in playlists if p.get('id') and p['id']!=channel['uploads'] and p.get('snippet',{}).get('channelId')==cid and p.get('status',{}).get('privacyStatus')=='public'}
            def priority(p):
                title=p.get('snippet',{}).get('title','').casefold()
                is_film=bool(re.search(r'filmes?|pel[ií]culas?|movies?|cinema|longas?',title))
                try:count=int(p.get('contentDetails',{}).get('itemCount',0))
                except (TypeError,ValueError):count=0
                return (not is_film,-count,p['id'])
            audit['public_playlists_found']=len(eligible)
            extras={}
            for p in sorted(eligible.values(),key=priority):
                if local['remaining']<=0 or audit['fatal_error']:break
                if declared is not None and len(owned)>=declared:break
                entries,np,nt,reason,err=paginated(key,yt,'playlistItems',{'part':'contentDetails','playlistId':p['id']},20,local)
                record_error(err,global_scope=False)
                found=unique_ids(entries)
                new=[v for v in found if v not in requested]
                extras.update(dict.fromkeys(new))
                audit['fallback_playlists'].append({'id':p['id'],'pages':np,'reported_total':nt,'stop':reason,'unique_ids':len(found),'new_ids':len(new)})
                if not audit['fatal_error']:validate(new)
            audit['fallback_unique_ids']=len(extras)
            budget['remaining']-=initial_budget-local['remaining']
    audit['extra_public_owned_videos']=len(set(owned)-initial)
    audit['public_owned_videos']=len(owned)
    audit['coverage_percent']=round(100*len(owned)/declared,2) if declared else None
    audit['missing_public_videos']=max(0,declared-len(owned)) if declared is not None else None
    audit['coverage_status']='UNKNOWN' if declared is None else ('GAP' if len(owned)<declared else ('COUNT_EXCEEDS_DECLARED' if len(owned)>declared else 'COUNT_MATCH'))
    return audit,list(owned.values())
