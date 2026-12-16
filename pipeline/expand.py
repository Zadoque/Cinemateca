"""Discover legal viewing options in Brazil and expand the title index."""
import argparse
import json
from enrich import api, CATALOG, save, normalize

def expand(movies, target, fetch=api):
    ids={m["tmdb_id"] for m in movies if m.get("tmdb_id")}
    names={normalize(m["title"]) for m in movies}
    for mode in ("free", "ads", "all"):
        for page in range(1,501):
            if len(movies)>=target:
                return movies
            args=dict(language="pt-BR",include_adult="false",include_video="false",sort_by="popularity.desc",page=page)
            if mode!="all":
                args.update(watch_region="BR",with_watch_monetization_types=mode)
            data=fetch("discover/movie",**args)
            for h in data.get("results",[]):
                title=h.get("title")
                if not title or h.get("adult") or h["id"] in ids or normalize(title) in names:
                    continue
                ids.add(h["id"])
                names.add(normalize(title))
                movies.append(dict(id="tmdb-"+str(h["id"]),tmdb_id=h["id"],title=title,original_title=h.get("original_title"),source_records=[],metadata_status="pending",playback_status="unverified",genres=[],cast=[],directors=[],keywords=[],overview=h.get("overview"),year=int(h["release_date"][:4]) if h.get("release_date") else None,poster="https://image.tmdb.org/t/p/w342"+h["poster_path"] if h.get("poster_path") else None,rating=h.get("vote_average") if h.get("vote_count") else None,discovery=mode))
                if len(movies)>=target:
                    return movies
            if page>=min(500,data.get("total_pages",0)):
                break
    return movies

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--target",type=int,default=2500)
    args=p.parse_args()
    movies=json.loads(CATALOG.read_text(encoding="utf-8"))
    save(expand(movies,args.target))
    print("Catalog records:",len(movies))

if __name__=="__main__":
    main()
