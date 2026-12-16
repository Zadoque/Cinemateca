"""Check explicitly authorized Drive sources; never treat availability as permission."""
import json
import os
import re
import urllib.request
import urllib.parse
import urllib.error
from pathlib import Path
from enrich import CATALOG, save
from catalog_policy import eligible_runtime, eligible_year, eligible_movie, eligible_public_movie, eligible_language, MIN_RUNTIME_SECONDS

SOURCES=Path(__file__).resolve().parents[1]/"pipeline/authorized-sources.json"

def check(entry):
    if not entry.get("rights_evidence") or not entry.get("authorized"):
        return "LICENSE_UNVERIFIED"
    file_id=entry.get("drive_id","")
    if not re.fullmatch(r"[A-Za-z0-9_-]+",file_id):
        return "INVALID_ID"
    key=os.environ.get("GOOGLE_DRIVE_API_KEY")
    if not key:
        return "KEY_NOT_CONFIGURED"
    params=urllib.parse.urlencode({"key":key,"fields":"id,name,mimeType,trashed,videoMediaMetadata"})
    try:
        with urllib.request.urlopen("https://www.googleapis.com/drive/v3/files/"+file_id+"?"+params,timeout=20) as r:
            data=json.load(r)
    except urllib.error.HTTPError as e:
        return {404:"NOT_FOUND_OR_PRIVATE",403:"FORBIDDEN_OR_QUOTA",429:"RATE_LIMITED"}.get(e.code,"HTTP_ERROR")
    except (urllib.error.URLError,TimeoutError):
        return "NETWORK_ERROR"
    if data.get("trashed") or not data.get("mimeType","").startswith("video/"):
        return "INVALID_MEDIA"
    try:
        if int(data.get('videoMediaMetadata', {}).get('durationMillis', 0)) < MIN_RUNTIME_SECONDS * 1000:
            return "DURATION_BELOW_MINIMUM_OR_UNKNOWN"
    except (TypeError, ValueError):
        return "DURATION_BELOW_MINIMUM_OR_UNKNOWN"
    return "AVAILABLE_METADATA_ONLY"

MANIFEST=Path(__file__).resolve().parents[1]/"site/data/playable.json"

def build_manifest(entries,catalog,existing,validate=check):
    movies={m["id"]:m for m in catalog}
    # Preserve reviewed official embeds, but revalidate all approved Drive sources.
    output=[m for m in existing if eligible_public_movie(m) and m.get("source",{}).get("type")in ("youtube","commons")]
    report=[]
    for e in entries:
        mid=e.get("movie_id")
        if mid not in movies:
            status="UNKNOWN_MOVIE"
        elif not all(e.get(k) for k in ("authorized","rights_evidence","license","credit")):
            status="LICENSE_UNVERIFIED"
        elif not eligible_year(movies[mid]):
            status="RELEASE_YEAR_BELOW_MINIMUM_OR_UNKNOWN"
        elif not eligible_runtime(movies[mid]):
            status="DURATION_BELOW_MINIMUM_OR_UNKNOWN"
        elif not eligible_language(movies[mid]):
            status='NO_DOCUMENTED_PT_ES'
        else:
            status=validate(e)
        report.append({"movie_id":mid,"status":status})
        if status=="AVAILABLE_METADATA_ONLY":
            m=movies[mid]
            source={k:e[k] for k in ("drive_id","authorized","rights_evidence","license","credit")}
            source.update(type="drive",status=status)
            output.append({k:v for k,v in m.items() if k!="source"}|{"source":source})
    return output,report

if __name__=="__main__":
    entries=json.loads(SOURCES.read_text(encoding="utf-8"))
    catalog=json.loads(CATALOG.read_text(encoding="utf-8"))
    manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))
    output,report=build_manifest(entries,catalog,manifest)
    tmp=MANIFEST.with_suffix(".tmp")
    tmp.write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    tmp.replace(MANIFEST)
    print(json.dumps(report,ensure_ascii=False))
