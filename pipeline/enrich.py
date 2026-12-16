"""Enrich the title catalog via TMDB; never download audiovisual content."""
import argparse
import concurrent.futures
import json
import os
import re
import time
import unicodedata
import urllib.parse
import urllib.request
import urllib.error
from pathlib import Path

CATALOG = Path(__file__).resolve().parents[1] / "site/data/catalog.json"

def normalize(s):
    return " ".join(re.sub(r"[^\w]+", " ", "".join(c for c in unicodedata.normalize("NFKD", s.casefold()) if not unicodedata.combining(c))).split())

def api(path, **params):
    token = os.environ.get("TMDB_READ_TOKEN")
    if not token:
        raise RuntimeError("TMDB_READ_TOKEN not configured")
    req = urllib.request.Request("https://api.themoviedb.org/3/" + path + "?" + urllib.parse.urlencode(params), headers={"Authorization":"Bearer " + token,"Accept":"application/json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=25) as response:
                return json.load(response)
        except urllib.error.HTTPError as e:
            if e.code not in (429,500,502,503,504) or attempt == 3:
                raise
            delay = e.headers.get("Retry-After","")
            time.sleep(min(60,int(delay)) if delay.isdigit() else 2**attempt)
        except (urllib.error.URLError, TimeoutError):
            if attempt == 3:
                raise
            time.sleep(2**attempt)

def match(movie):
    title = movie["title"]
    year_match = re.search(r"\s+(19\d{2}|20\d{2})$",title)
    query = title[:year_match.start()].strip() if year_match else title
    args = {"query":query,"language":"pt-BR","include_adult":"false"}
    if year_match:
        args["year"] = year_match[1]
    if movie.get("tmdb_id"):
        mid = movie["tmdb_id"]
    else:
        hits = api("search/movie",**args).get("results",[])
        exact = [h for h in hits if normalize(query) in (normalize(h.get("title","")), normalize(h.get("original_title","")))]
        if len(exact) != 1:
            return {**movie,"metadata_status":"review","candidates":[{"tmdb_id":h["id"],"title":h.get("title"),"date":h.get("release_date")} for h in hits[:5]]}
        mid = exact[0]["id"]
    d = api("movie/"+str(mid), language="pt-BR", append_to_response="credits,keywords,watch/providers")
    crew=d.get("credits",{}).get("crew",[])
    p=d.get("watch/providers",{}).get("results",{}).get("BR",{})
    result={**movie,"metadata_status":"matched","tmdb_id":d["id"],"title":d.get("title") or title,"original_title":d.get("original_title"),"year":int(d["release_date"][:4]) if d.get("release_date") else None,"runtime":d.get("runtime"),"overview":d.get("overview"),"rating":d.get("vote_average") if d.get("vote_count",0)>0 else None,"vote_count":d.get("vote_count",0),"genres":[g["name"] for g in d.get("genres",[])],"cast":[c["name"] for c in d.get("credits",{}).get("cast",[])[:15]],"directors":[c["name"] for c in crew if c.get("job")=="Director"],"writers":list(dict.fromkeys(c["name"] for c in crew if c.get("job") in ("Writer","Screenplay","Story"))),"keywords":[k["name"] for k in d.get("keywords",{}).get("keywords",[])],"countries":[c["name"] for c in d.get("production_countries",[])],"poster":"https://image.tmdb.org/t/p/w342"+d["poster_path"] if d.get("poster_path") else None,"where_to_watch":p.get("link"),"providers":{k:[x["provider_name"] for x in p.get(k,[])] for k in ("free","ads","flatrate","rent","buy")}}
    result.pop("candidates",None);result.pop("error_type",None)
    return result

def save(movies):
    tmp=CATALOG.with_suffix(".tmp")
    tmp.write_text(json.dumps(movies,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    tmp.replace(CATALOG)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--limit",type=int,default=25)
    parser.add_argument("--workers",type=int,default=4)
    args=parser.parse_args()
    api("configuration")
    movies=json.loads(CATALOG.read_text(encoding="utf-8"))
    indices=[i for i,m in enumerate(movies) if m.get("metadata_status") in ("pending","error")][:max(0,args.limit)]
    def run(i):
        try: return match(movies[i])
        except Exception as e: return {**movies[i],"metadata_status":"error","error_type":type(e).__name__}
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1,min(8,args.workers))) as pool:
        for i,result in zip(indices,pool.map(run,indices)):
            movies[i]=result
            print(result["id"],result["metadata_status"],flush=True)
            save(movies)
    errors=sum(movies[i]["metadata_status"]=="error" for i in indices)
    if errors:
        raise SystemExit(f"{errors} records failed; output retained locally for inspection")

if __name__=="__main__":
    main()
