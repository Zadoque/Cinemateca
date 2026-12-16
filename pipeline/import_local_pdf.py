#!/usr/bin/env python3
"""Importa o PDF fornecido pelo usuário para diagnóstico LOCAL.
Não altera o catálogo público, não baixa vídeos e não envia arquivos ao GitHub.
"""
import argparse
from collections import Counter, defaultdict
import concurrent.futures
import functools
import http.server
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
MARK=re.compile(r'^[ \t]*(\d{1,4})[ \t]*\.+[ \t]*([^\n]*)',re.M)
URL=re.compile(r'https?://drive\.google\.com/[^\s<>"\']+')
ID=re.compile(r'^[A-Za-z0-9_-]+$')

def parse_url(url):
    u=urllib.parse.urlsplit(url)
    if u.scheme not in ('http','https') or u.hostname!='drive.google.com':
        return None,None
    file=re.match(r'^/file/d/([A-Za-z0-9_-]+)(?:/|$)',u.path)
    folder=re.match(r'^/drive/(?:u/\d+/)?folders/([A-Za-z0-9_-]+)(?:/|$)',u.path)
    if file or folder:
        return ('file' if file else 'folder'),(file or folder)[1]
    if u.path=='/open':
        id_=urllib.parse.parse_qs(u.query).get('id',[''])[0]
        if ID.fullmatch(id_):
            return 'unknown',id_
    return None,None

def extract_text(text):
    text=text.replace('\f','\n')
    marks=[m for m in MARK.finditer(text) if 1<=int(m[1])<=1000]
    rows=[]
    for i,m in enumerate(marks):
        block=text[m.start():marks[i+1].start() if i+1<len(marks) else len(text)]
        links=[]
        for url in dict.fromkeys(URL.findall(block)):
            kind,id_=parse_url(url)
            links.append(dict(url=url,kind=kind,drive_id=id_))
        rows.append(dict(number=int(m[1]),title=m[2].split('http')[0].strip() or None,links=links))
    if sorted(r['number'] for r in rows)!=list(range(1,1001)):
        raise ValueError('Numeração inesperada; o PDF não contém exatamente os registros 1–1000.')
    return dict(source=dict(title='Minha lista de 1000 filmes hospedados no Google Drive (parte 1)',credit_as_printed='Gustavo Santana' if 'Feito por: Gustavo Santana' in text else None),records=rows)

def classify_http_error(error, key, file_id):
    """Preserve structured Google diagnostics, without exposing credentials or IDs."""
    try:
        payload=json.loads(error.read(65536))
        info=payload.get('error',{})
        if not isinstance(info,dict):
            info={}
    except (ValueError, OSError, TypeError):
        info={}
    reasons=[]
    for item in info.get('errors',[])+info.get('details',[]):
        if isinstance(item,dict) and isinstance(item.get('reason'),str):
            reason=item['reason']
            if re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,79}',reason) and reason not in reasons:
                reasons.append(reason)
    codes={r.lower().replace('_','') for r in reasons}
    status={400:'BAD_REQUEST',401:'AUTH_ERROR',403:'FORBIDDEN_OR_QUOTA',404:'NOT_FOUND_OR_PRIVATE',429:'RATE_LIMITED'}.get(error.code,'HTTP_ERROR')
    if codes & {'apikeyinvalid','keyinvalid','apikeyexpired','keyexpired'}:
        status='INVALID_API_KEY'
    elif codes & {'servicedisabled','accessnotconfigured','apidisabled'}:
        status='API_DISABLED'
    elif codes & {'apikeyserviceblocked','apikeyhttprefererblocked','apikeyipaddressblocked','apikeyandroidappblocked','apikeyiosappblocked','iprefererblocked','apikeyblocked'}:
        status='API_KEY_RESTRICTED'
    elif codes & {'ratelimitexceeded','userratelimitexceeded','quotaexceeded','dailylimitexceeded','resourceexhausted'}:
        status='RATE_LIMITED'
    elif codes & {'autherror','required','unauthenticated','credentials_missing','credentialsmissing'}:
        status='AUTH_ERROR'
    message=str(info.get('message',''))
    for secret in (key,file_id):
        if secret:
            message=message.replace(secret,'[redacted]')
    message=re.sub(r'https?://\S+','[URL redacted]',message)
    message=re.sub(r'AIza[A-Za-z0-9_-]+','[key redacted]',message)
    message=re.sub(r'[A-Za-z0-9_-]{25,}','[identifier redacted]',message)
    return dict(status=status,http_status=error.code,google_reasons=reasons,google_status=str(info.get('status',''))[:80],google_message=message[:300])

def validate_id(file_id,key):
    if not ID.fullmatch(file_id):
        return dict(status='INVALID_ID')
    q=urllib.parse.urlencode(dict(key=key,fields='id,name,mimeType,trashed,videoMediaMetadata'))
    try:
        with urllib.request.urlopen('https://www.googleapis.com/drive/v3/files/'+file_id+'?'+q,timeout=15) as r:
            data=json.load(r)
    except urllib.error.HTTPError as e:
        return classify_http_error(e,key,file_id)
    except (urllib.error.URLError,TimeoutError,ValueError):
        return dict(status='NETWORK_OR_RESPONSE_ERROR')
    status='VIDEO_METADATA_AVAILABLE' if not data.get('trashed') and data.get('mimeType','').startswith('video/') else 'NOT_VIDEO_OR_TRASHED'
    return dict(status=status,name=data.get('name'),mime_type=data.get('mimeType'),video_metadata=data.get('videoMediaMetadata'))

FATAL_STATUSES={'INVALID_API_KEY','API_DISABLED','API_KEY_RESTRICTED','AUTH_ERROR','BAD_REQUEST','RATE_LIMITED','NETWORK_OR_RESPONSE_ERROR','HTTP_ERROR'}

def api_preflight(check,control_id=None):
    # Deliberately nonexistent identifier: a 404 verifies that the request
    # was understood, not that access to a real public file is possible.
    probe=control_id or 'cinemateca_preflight_nonexistent_test_file'
    result=check(probe)
    status=result.get('status')
    accepted=status in ('VIDEO_METADATA_AVAILABLE','NOT_VIDEO_OR_TRASHED') if control_id else status=='NOT_FOUND_OR_PRIVATE'
    return {'status':'PASSED' if accepted else 'FAILED','mode':'known_file' if control_id else 'request_validation_only','response':{k:v for k,v in result.items() if k not in ('name','video_metadata')}}

def merge(doc,catalog,check=None,control_id=None):
    mapped=defaultdict(list)
    usage=defaultdict(set)
    for movie in catalog:
        for n in movie.get('source_records',[]):
            mapped[int(n)].append(movie)
    for row in doc['records']:
        for link in row['links']:
            if link['drive_id']:
                usage[link['drive_id']].add(row['number'])
    statuses={}
    preflight={'status':'SKIPPED'}
    if check:
        preflight=api_preflight(check,control_id)
    if check and preflight['status']=='PASSED':
        ids=list(dict.fromkeys(l['drive_id'] for r in doc['records'] for l in r['links'] if l['drive_id'] and l['kind']!='folder'))
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            for offset in range(0,len(ids),4):
                batch=ids[offset:offset+4]
                statuses.update(zip(batch,pool.map(check,batch)))
                fatal=next((statuses[i] for i in batch if statuses[i]['status'] in FATAL_STATUSES),None)
                if fatal:
                    preflight['batch_abort']={k:v for k,v in fatal.items() if k not in ('name','video_metadata')}
                    break
    out=[]
    for row in doc['records']:
        candidates=mapped[row['number']]
        movie=candidates[0] if len(candidates)==1 else {}
        links=[]
        for l in row['links']:
            id_=l['drive_id']
            status=dict(status='FOLDER') if l['kind']=='folder' else statuses.get(id_,dict(status='NOT_CHECKED_API_FAILURE' if check and (preflight['status']=='FAILED' or 'batch_abort' in preflight) else 'NOT_CHECKED')) if id_ else dict(status='UNRECOGNIZED_URL')
            links.append({**l,**status,'shared_with':sorted(usage[id_]-{row['number']}) if id_ else [],'rights_status':'UNKNOWN','playback_status':'NOT_TESTED'})
        out.append({**row,'links':links,'catalog_id':movie.get('id'),'tmdb_id':movie.get('tmdb_id'),'metadata_status':movie.get('metadata_status','UNMATCHED'),'movie':{k:movie[k] for k in ('title','original_title','year','runtime','genres','cast','directors','overview','rating','poster') if k in movie}})
    stats=dict(records=len(out),mapped=sum(bool(r['catalog_id']) for r in out),distinct_ids=len(usage),missing_title=sum(not r['title'] for r in out),without_link=sum(not r['links'] for r in out),shared_id_records=sum(any(l['shared_with'] for l in r['links']) for r in out),checked_unique_ids=len(statuses),status_counts=dict(Counter(s['status'] for s in statuses.values())),playback_verified=0)
    stats['api_preflight']=preflight
    return dict(source=doc['source'],stats=stats,records=out)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('pdf',type=Path,nargs='?')
    p.add_argument('--check',action='store_true',help='consulta metadados; requer GOOGLE_DRIVE_API_KEY local')
    p.add_argument('--preflight-only',action='store_true',help='testa a configuração da API sem consultar o PDF')
    p.add_argument('--control-id',help='ID de um arquivo próprio conhecido, acessível publicamente, para controle positivo')
    p.add_argument('--serve',action='store_true',help='serve somente em 127.0.0.1:8765')
    args=p.parse_args()
    key=os.getenv('GOOGLE_DRIVE_API_KEY')
    if key: key=key.strip()
    if (args.check or args.preflight_only) and not key:
        p.error('Configure GOOGLE_DRIVE_API_KEY localmente ou omita --check.')
    if args.preflight_only:
        result=api_preflight(lambda id_:validate_id(id_,key),args.control_id)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        raise SystemExit(0 if result['status']=='PASSED' else 1)
    if args.pdf is None: p.error('Informe o caminho do PDF.')
    if not shutil.which('pdftotext'):
        p.error('Instale pdftotext (poppler-utils).')
    doc=extract_text(subprocess.check_output(['pdftotext','-layout',str(args.pdf),'-'],text=True,encoding='utf-8'))
    catalog=json.loads((ROOT/'site/data/catalog.json').read_text(encoding='utf-8'))
    result=merge(doc,catalog,(lambda id_:validate_id(id_,key)) if args.check else None,args.control_id)
    out=ROOT/'.local'/'cinemateca'
    out.mkdir(parents=True,exist_ok=True)
    shutil.copytree(ROOT/'site',out,dirs_exist_ok=True)
    shutil.copyfile(ROOT/'pipeline/local_preview.html',out/'local-preview.html')
    shutil.copyfile(ROOT/'pipeline/local_preview.js',out/'local-preview.js')
    (out/'data/catalogo_local.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (out/'data/local-summary.json').write_text(json.dumps(result['stats'],ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result['stats'],ensure_ascii=False,indent=2))
    print('JSON local:',out/'data/catalogo_local.json')
    print('Resumo sem URLs:',out/'data/local-summary.json')
    if args.serve:
        handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(out))
        with http.server.ThreadingHTTPServer(('127.0.0.1',8765),handler) as server:
            print('Abra http://127.0.0.1:8765/local-preview.html (Ctrl+C encerra).',flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
if __name__=='__main__':
    main()
