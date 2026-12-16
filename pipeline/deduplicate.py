"""Merge records identified by the same canonical TMDB ID."""
import json
from enrich import CATALOG, save

def deduplicate(movies):
    seen={}
    result=[]
    for m in movies:
        mid=m.get("tmdb_id")
        if not mid:
            result.append(m)
            continue
        if mid not in seen:
            seen[mid]=len(result)
            result.append(m)
            continue
        i=seen[mid]
        old=result[i]
        best=m if m.get("metadata_status")=="matched" and old.get("metadata_status")!="matched" else old
        result[i]={**best,"id":old["id"],"source_records":sorted(set(old.get("source_records",[])+m.get("source_records",[])))}
    return result

if __name__=="__main__":
    save(deduplicate(json.loads(CATALOG.read_text(encoding="utf-8"))))
