"""Audit all original records without publishing unverified third-party addresses.
Usage: pdftotext -layout input.pdf /tmp/cinemateca.txt
       python pipeline/audit_pdf.py /tmp/cinemateca.txt
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
MARK=re.compile(r"^[ \t]*(\d{1,4})[ \t]*\.+[ \t]*([^\n\f]*)",re.M)
LINK=re.compile(r"https?://drive\.google\.com/(?:file/d/|drive/(?:u/\d+/)?folders/|open\?id=)([A-Za-z0-9_-]+)")

def audit(text,catalog):
    marks=[m for m in MARK.finditer(text) if 1<=int(m[1])<=1000]
    items=[]
    for i,m in enumerate(marks):
        part=text[m.start():marks[i+1].start() if i+1<len(marks) else len(text)]
        ids=set(LINK.findall(part))
        items.append((int(m[1]),m[2].split("http")[0].strip(),ids))
    counts=Counter(id for _,_,ids in items for id in ids)
    mapped={n:m for m in catalog for n in m.get("source_records",[])}
    records=[]
    for n,title,ids in items:
        movie=mapped.get(n,{})
        records.append({"number":n,"title":title or None,"source_status":"LICENSE_UNVERIFIED" if ids else "MISSING_OR_UNRECOGNIZED_LINK","link_count":len(ids),"shared_identifier":any(counts[id]>1 for id in ids),"catalog_id":movie.get("id"),"metadata_status":movie.get("metadata_status","missing_title" if not title else "unmapped"),"tmdb_id":movie.get("tmdb_id")})
    return {"stats":{"records":len(items),"with_recognized_drive_link":sum(bool(ids) for _,_,ids in items),"missing_or_unrecognized":sum(not ids for _,_,ids in items),"distinct_drive_ids":len(counts),"records_sharing_identifier":sum(r["shared_identifier"] for r in records),"missing_title":sum(not title for _,title,_ in items),"license_verified":0,"availability_checked":0,"playback_verified":0},"records":records}

if __name__=="__main__":
    catalog=json.loads((ROOT/"site/data/catalog.json").read_text())
    report=audit(Path(sys.argv[1]).read_text(),catalog)
    if report["stats"]["records"]!=1000:
        raise SystemExit("Expected 1000 records; review extraction")
    (ROOT/"pipeline/pdf-audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
