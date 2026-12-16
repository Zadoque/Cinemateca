#!/usr/bin/env python3
"""Import full films from Wikidata and independently inspect Commons file licenses.
No third-party Drive or unreviewed YouTube links are imported.
"""
import html,json,re,time,urllib.parse,urllib.request,urllib.error
from pathlib import Path
from catalog_policy import MIN_RUNTIME_SECONDS, eligible_movie, eligible_year, eligible_public_movie
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'site/data'
SEED=ROOT/'pipeline/open-seed.json'
UA='CinematecaOpenFilmCatalog/1.0 (https://github.com/Zadoque/Cinemateca)'
QUERY='''
SELECT DISTINCT ?film ?video ?filmLabel ?year ?minutes ?directorLabel ?genreLabel WHERE {
 ?film p:P10 ?statement; wdt:P577 ?date.
 ?statement ps:P10 ?video; pq:P3831 wd:Q89347362.
 ?film wdt:P31/wdt:P279* wd:Q11424.
 BIND(YEAR(?date) AS ?year)
 OPTIONAL { ?film wdt:P2047 ?minutes. }
 OPTIONAL { ?film wdt:P57 ?director. }
 OPTIONAL { ?film wdt:P136 ?genre. }
 SERVICE wikibase:label { bd:serviceParam wikibase:language "pt-br,pt,en". }
}
LIMIT 15000
'''
def get(url,params):
    full=url+'?'+urllib.parse.urlencode(params)
    for attempt in range(3):
        try:
            req=urllib.request.Request(full,headers={'User-Agent':UA,'Accept':'application/json'})
            with urllib.request.urlopen(req,timeout=90) as r: return json.load(r)
        except (urllib.error.URLError,TimeoutError) as e:
            if attempt==2: raise
            time.sleep(3*(attempt+1))
def clean(s):
    return html.unescape(re.sub(r'<[^>]*>',' ',str(s))).strip()
def value(row,key): return row.get(key,{}).get('value','')
def approved_license(meta,year):
    license=clean(meta.get('LicenseShortName',{}).get('value',''))
    url=meta.get('LicenseUrl',{}).get('value','')
    normalized=url.replace('http://','https://')
    if re.fullmatch(r'https://creativecommons\.org/(?:licenses/(?:by|by-sa)/[1-4]\.[05](?:/[^/?#]+)?|publicdomain/zero/1\.0)/?',normalized):
        return license or normalized
    if year<=1930 and license.lower() in ('public domain','pd','public domain mark','pdm'):
        return 'Domínio público (indicação do acervo)'
    return None
def media_host(url):
    u=urllib.parse.urlsplit(url)
    return u.scheme=='https' and u.netloc=='upload.wikimedia.org' and u.path.startswith('/wikipedia/commons/')
def build(rows,lookup):
    films={}
    release_years={}
    # Use earliest known release across all candidate rows, not a later re-release.
    for row in rows:
        qid=value(row,'film').rsplit('/',1)[-1]
        try: year=int(value(row,'year'))
        except ValueError: continue
        release_years[qid]=min(year,release_years.get(qid,year))
    for row in rows:
        qid=value(row,'film').rsplit('/',1)[-1]
        filename=urllib.parse.unquote(value(row,'video').rsplit('/',1)[-1]).replace('_',' ')
        if not re.fullmatch(r'Q\d+',qid) or not re.search(r'\.(webm|ogv|ogg|mp4)$',filename,re.I):continue
        if re.search(r'\b(trailer|teaser|fragment|excerpt|clip|part \d|making.of|preview)\b',filename,re.I):continue
        year=release_years.get(qid)
        if not eligible_year({'year':year}):continue
        title=value(row,'filmLabel')
        if not title or title==qid:continue
        key=(qid,filename)
        m=films.setdefault(key,dict(id='wd-'+qid,title=title,year=year,genres=[],directors=[],runtime=None,metadata_status='matched'))
        m['year']=min(year,m['year'])
        for field,prop in [('genres','genreLabel'),('directors','directorLabel')]:
            x=value(row,prop)
            if x and not re.fullmatch(r'Q\d+',x) and x not in m[field]:m[field].append(x)
        try:
            duration=float(value(row,'minutes'))
            if 0<duration<1000:m['runtime']=duration
        except ValueError:pass
    results={}
    for (qid,filename),m in films.items():
        if qid in results:continue
        info=lookup.get(filename.casefold(),{})
        meta=info.get('extmetadata',{})
        license=approved_license(meta,m['year'])
        url=info.get('url','')
        if not license or not media_host(url) or not info.get('mime','').startswith('video/'):continue
        try: seconds=float(info.get('duration',0))
        except (ValueError,TypeError):continue
        if not (MIN_RUNTIME_SECONDS<=seconds<float('inf')):continue
        actual=seconds/60
        expected=m['runtime']
        if expected and abs(actual-expected)>max(3,expected*.20):continue
        credit=clean(meta.get('Artist',{}).get('value','')) or '; '.join(m['directors'])
        if not credit:continue
        m['duration_seconds']=seconds
        m['runtime']=round(actual)
        m['source']=dict(type='commons',media_url=url,authorized=True,license=license,credit=credit[:1000],rights_evidence='https://commons.wikimedia.org/wiki/File:'+urllib.parse.quote(filename.replace(' ','_')),status='AUTHORIZED_EMBED',collection='Wikimedia Commons')
        if media_host(info.get('thumburl','')):m['poster']=info['thumburl']
        results[qid]=m
    return list(results.values())
def main():
    seed=[m for m in json.loads(SEED.read_text(encoding='utf-8')) if eligible_public_movie(m)]
    # Retain official-channel entries; Wikimedia refresh must not erase them.
    seed += [m for m in json.loads((DATA/'catalog.json').read_text(encoding='utf-8')) if eligible_public_movie(m) and m.get('source',{}).get('type') in ('youtube','drive','vimeo','archive')]
    rows=get('https://query.wikidata.org/sparql',{'query':QUERY,'format':'json'})['results']['bindings']
    release_years={}
    for row in rows:
        qid=value(row,'film')
        try: year=int(value(row,'year'))
        except ValueError: continue
        release_years[qid]=min(year,release_years.get(qid,year))
    rows=[row for row in rows if eligible_year({'year':release_years.get(value(row,'film'))})]
    names=sorted({urllib.parse.unquote(value(r,'video').rsplit('/',1)[-1]).replace('_',' ') for r in rows if value(r,'video')})
    lookup={}
    for i in range(0,len(names),25):
        batch=names[i:i+25]
        data=get('https://commons.wikimedia.org/w/api.php',{'action':'query','format':'json','formatversion':2,'titles':'|'.join('File:'+n for n in batch),'prop':'videoinfo','viprop':'url|size|mime|extmetadata','viurlwidth':320,'vilimit':1,'redirects':1})
        for p in data.get('query',{}).get('pages',[]):
            if p.get('videoinfo'):
                lookup[p['title'].removeprefix('File:').replace('_',' ').casefold()]=p['videoinfo'][0]
        time.sleep(.3)
    result=seed[:]
    seen={(m['source'].get('rights_evidence','').casefold(),m.get('year')) for m in seed}
    for m in build(rows,lookup):
        identity=(m['source']['rights_evidence'].casefold(),m['year'])
        if identity not in seen:
            result.append(m);seen.add(identity)
    result=[m for m in result if eligible_public_movie(m)]
    result.sort(key=lambda m:(m['title'].casefold(),m['year']))
    if not result:raise RuntimeError('No eligible films; retaining published catalog.')
    for name in ('catalog.json','playable.json'):
        tmp=DATA/(name+'.tmp');tmp.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');tmp.replace(DATA/name)
    print(json.dumps({'catalog':len(result),'seed':len(seed),'commons_added':len(result)-len(seed),'full_film_candidates':len(names)},ensure_ascii=False))
if __name__=='__main__': main()
