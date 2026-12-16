#!/usr/bin/env python3
"""One-command local diagnostic: metadata audit plus automated browser smoke test."""
import argparse
from collections import Counter
import functools
import http.server
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time
from import_local_pdf import ROOT

OUT=ROOT/'.local'/'cinemateca'
DATA=OUT/'data'

def summarize(doc):
    counts=Counter()
    review=[]
    for r in doc['records']:
        reasons=set()
        if not r['title']: reasons.add('MISSING_TITLE')
        if not r['catalog_id']: reasons.add('UNMAPPED_TITLE')
        if not r['links']: reasons.add('MISSING_LINK')
        for l in r['links']:
            if l['shared_with']: reasons.add('SHARED_IDENTIFIER')
            if l['status']!='VIDEO_METADATA_AVAILABLE': reasons.add(l['status'])
            if l['status']=='VIDEO_METADATA_AVAILABLE':
                duration=(l.get('video_metadata') or {}).get('durationMillis')
                runtime=r.get('movie',{}).get('runtime')
                if duration and runtime:
                    try:
                        if abs(int(duration)/60000-runtime)>max(10,runtime*.15):
                            reasons.add('DURATION_MISMATCH')
                    except (ValueError,TypeError):
                        reasons.add('INVALID_DURATION')
                else:
                    reasons.add('DURATION_UNKNOWN')
        counts.update(reasons)
        if reasons: review.append({'number':r['number'],'reasons':sorted(reasons)})
    return {'records':len(doc['records']),'records_with_accessible_video_metadata':sum(any(l['status']=='VIDEO_METADATA_AVAILABLE' for l in r['links']) for r in doc['records']),'records_flagged':len(review),'reason_counts':dict(counts),'review':review}

def browser_smoke():
    """Exercise real UI and approved player, not third-party copies."""
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    driver_path=shutil.which('chromedriver')
    binary=shutil.which('chromium') or shutil.which('google-chrome')
    if not driver_path or not binary:
        raise RuntimeError('Chromium/chromedriver unavailable')
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*args): pass
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(OUT)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    base=f'http://127.0.0.1:{server.server_port}'
    driver=None
    result={}
    try:
        options=webdriver.ChromeOptions()
        options.binary_location=binary
        options.add_argument('--headless=new')
        options.add_argument('--window-size=1280,900')
        driver=webdriver.Chrome(service=Service(driver_path),options=options)
        driver.set_page_load_timeout(30)
        wait=WebDriverWait(driver,20)
        driver.get(base+'/')
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR,'article.movie')))
        result['catalog_renders']=True
        driver.find_element(By.ID,'watch-here').click()
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR,'.watch-button')))
        driver.find_element(By.CSS_SELECTOR,'.watch-button').click()
        frame=wait.until(EC.presence_of_element_located((By.CSS_SELECTOR,'dialog .player-frame')))
        result['approved_player_iframe']=bool(frame.get_attribute('src'))
        # A valid iframe is not proof of media playback.
        driver.find_element(By.ID,'close').click()
        wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR,'dialog .player-frame')))
        result['player_removed_on_close']=True
        driver.get(base+'/local-preview.html')
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR,'#rows section')))
        result['local_rows_render']=len(driver.find_elements(By.CSS_SELECTOR,'#rows section'))
        result['local_import_ui']=result['local_rows_render']==1000
    except Exception as e:
        result['error_type']=type(e).__name__
    finally:
        if driver: driver.quit()
        server.shutdown()
        server.server_close()
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('pdf',type=Path)
    p.add_argument('--control-id',help='ID de um arquivo próprio público para controle positivo')
    p.add_argument('--offline',action='store_true',help='skip Drive API metadata requests')
    p.add_argument('--skip-browser',action='store_true',help='skip Selenium smoke test')
    args=p.parse_args()
    if not args.offline and not os.getenv('GOOGLE_DRIVE_API_KEY'):
        p.error('Configure GOOGLE_DRIVE_API_KEY locally (or use --offline).')
    print('1/3 Importação e diagnóstico dos identificadores',flush=True)
    cmd=[sys.executable,str(ROOT/'pipeline/import_local_pdf.py'),str(args.pdf)]
    if not args.offline: cmd.append('--check')
    if args.control_id: cmd.extend(['--control-id',args.control_id])
    subprocess.run(cmd,check=True,cwd=ROOT)
    doc=json.loads((DATA/'catalogo_local.json').read_text(encoding='utf-8'))
    print('2/3 Classificação dos registros',flush=True)
    report=summarize(doc)
    print('3/3 Teste de integração do navegador',flush=True)
    if args.skip_browser:
        browser={'status':'SKIPPED'}
    else:
        try: browser=browser_smoke()
        except Exception as e: browser={'error_type':type(e).__name__}
    output={'import':doc['stats'],'classification':{k:v for k,v in report.items() if k!='review'},'browser':browser,'playback_verified':0,'note':'A API valida metadados; o smoke test valida integração do player, não confirma reprodução dos 1000 filmes.'}
    (DATA/'review-records.json').write_text(json.dumps(report['review'],ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (DATA/'automated-report.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(output,ensure_ascii=False,indent=2))
    print('Relatório:',DATA/'automated-report.json')
    preflight=doc['stats'].get('api_preflight',{})
    if preflight.get('status')=='FAILED' or 'batch_abort' in preflight:
        print('Diagnóstico da API inconclusivo; consulte import.api_preflight.',file=sys.stderr)
        raise SystemExit(2)
    if browser.get('error_type') or (not args.skip_browser and not all(browser.get(k) for k in ('catalog_renders','approved_player_iframe','player_removed_on_close','local_import_ui'))):
        raise SystemExit(1)
if __name__=='__main__':
    main()
