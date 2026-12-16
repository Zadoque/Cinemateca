"""Check explicitly authorized Drive sources; never treat availability as permission."""
import json
import os
import re
import urllib.request
import urllib.parse
import urllib.error
from pathlib import Path
from enrich import CATALOG, save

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
    return "AVAILABLE_METADATA_ONLY"

if __name__=="__main__":
    entries=json.loads(SOURCES.read_text(encoding="utf-8"))
    print(json.dumps([{"movie_id":e.get("movie_id"),"status":check(e)} for e in entries],ensure_ascii=False))
