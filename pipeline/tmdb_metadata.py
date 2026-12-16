"""Enrich published films from TMDB without changing their playback source."""
import concurrent.futures,json,re,os
from collections import Counter
from pathlib import Path
from enrich import api,normalize
from tmdb_client import BudgetExceeded,RetryLater,BadResponse,client
from retry_queue import run_queue
from catalog_policy import eligible_public_movie
from drive_catalog import deduplicate_drive
from alternative_catalog import deduplicate_alternatives
DATA=Path(__file__).resolve().parents[1]/'site/data'

def compatible(m,d):
    date=d.get('release_date') or ''
    if not re.match(r'^\d{4}-',date) or abs(int(date[:4])-m['year'])>1 or int(date[:4])<1965:return False
    names={normalize(x) for x in (m.get('title'),m.get('original_title')) if x}
    other={normalize(x) for x in (d.get('title'),d.get('original_title')) if x}
    minutes=d.get('runtime') or 0
    return bool(names & other) and minutes>=40 and abs(minutes-m['runtime'])<=max(8,minutes*.12)

def details(mid,fetch):
    return fetch('movie/'+str(mid),language='pt-BR',append_to_response='credits,keywords,images',include_image_language='pt,en,null')

def match(m,fetch):
    if m.get('tmdb_id'):
        d=details(m['tmdb_id'],fetch)
        if compatible(m,d):return d
    hits={}
    for title in dict.fromkeys(x for x in (m.get('title'),m.get('original_title')) if x):
        for language in ('pt-BR','en-US'):
            for year in (m['year'],m['year']-1,m['year']+1):
                if year<1965:continue
                for h in fetch('search/movie',query=title,language=language,year=year,include_adult='false').get('results',[]):
                    if normalize(title) in {normalize(h.get('title') or ''),normalize(h.get('original_title') or '')}:hits[h['id']]=h
    matches=[d for mid in sorted(hits) if compatible(m,(d:=details(mid,fetch)))]
    exact=[d for d in matches if int(d['release_date'][:4])==m['year']]
    if len(exact)==1:return exact[0]
    return matches[0] if len(matches)==1 else None

def enrich_movie(m,fetch=api):
    d=match(m,fetch)
    if not d:return {**m,'tmdb_metadata_status':'UNMATCHED'}
    out={**m,'tmdb_id':d['id'],'tmdb_metadata_status':'MATCHED','tmdb_runtime':d['runtime'],'tmdb_release_year':int(d['release_date'][:4])}
    crew=d.get('credits',{}).get('crew',[])
    fields={'overview':d.get('overview'),'genres':[g['name'] for g in d.get('genres',[])],'cast':[c['name'] for c in d.get('credits',{}).get('cast',[])[:15]],'directors':[c['name'] for c in crew if c.get('job')=='Director'],'writers':list(dict.fromkeys(c['name'] for c in crew if c.get('job') in ('Writer','Screenplay','Story'))),'keywords':[k['name'] for k in d.get('keywords',{}).get('keywords',[])],'countries':[c['name'] for c in d.get('production_countries',[])]}
    for k,v in fields.items():
        if v:out[k]=v
    if d.get('vote_count',0)>0:out.update(rating=d.get('vote_average'),vote_count=d['vote_count'])
    def valid(p):return isinstance(p,str) and bool(re.fullmatch(r'/[A-Za-z0-9_.-]+\.(?:jpg|jpeg|png|webp)',p,re.I))
    path=d.get('poster_path')
    if not valid(path):
        images=[p for p in d.get('images',{}).get('posters',[]) if valid(p.get('file_path'))]
        images.sort(key=lambda p:(p.get('iso_639_1')=='pt',p.get('iso_639_1')=='en',p.get('vote_average') or 0),reverse=True)
        path=images[0]['file_path'] if images else None
    if valid(path):
        if m.get('poster') and not m['poster'].startswith('https://image.tmdb.org/'):out['poster_fallback']=m['poster']
        out.update(poster='https://image.tmdb.org/t/p/w342'+path,poster_source='TMDB')
    return out

def main():
    # The first actual metadata request validates the token; no extra preflight.
    movies=json.loads((DATA/'catalog.json').read_text())
    if not movies or not all(eligible_public_movie(m) for m in movies):raise RuntimeError('Catalog policy violation')
    tasks=[m for m in movies if not (m.get('tmdb_metadata_status')=='MATCHED' and m.get('poster_source')=='TMDB')]
    done,q=run_queue(tasks,enrich_movie,key=lambda m:m['id'],label='TMDB metadata',stats=client().stats,workers=int(os.getenv('TMDB_WORKERS','16')))
    updated={m['id']:out for m,out in done}
    for failure in q['bad']:
        updated[failure['id']]={**next(m for m in tasks if m['id']==failure['id']),'tmdb_metadata_status':'BAD_RESPONSE'}
    result=deduplicate_alternatives(deduplicate_drive([updated.get(m['id'],m) for m in movies]))
    report={'catalog':len(result),'matched':sum(m.get('tmdb_metadata_status')=='MATCHED' for m in result),'tmdb_posters':sum((m.get('poster') or '').startswith('https://image.tmdb.org/') for m in result),'other_posters':sum(bool(m.get('poster')) and not m['poster'].startswith('https://image.tmdb.org/') for m in result),'without_poster':sum(not m.get('poster') for m in result),'statuses':dict(Counter(m.get('tmdb_metadata_status') for m in result))}
    report['requests']=client().stats()
    report['queue']=q
    print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)
    # Keep valid source records even when metadata enrichment is deferred by budget.
    for name,content in [('catalog.json',result),('playable.json',result),('tmdb-report.json',report)]:
        p=DATA/name;tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(content,ensure_ascii=False,indent=2)+'\n');tmp.replace(p)
if __name__=='__main__':main()
