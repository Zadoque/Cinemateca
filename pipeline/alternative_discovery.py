"""Provider-specific metadata discovery. Candidates are never publication approvals."""
import os,re,urllib.parse
from collections import deque
from html.parser import HTMLParser
from alternative_http import request,safe_url,host

VIMEO=re.compile(r'[0-9]{1,16}')
ARCHIVE=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,99}')
RELEVANT=re.compile(r'(?:film|cine|pel[ií]cul|document|audiovis|video|catalog|colec|acervo|obra|watch|assist|/page/|/pagina/|[?&]page=|[?&]paged=|/20\d\d/|/\d+[-/])',re.I)
SKIP=re.compile(r'(?:/(?:login|register|account|search|feed|tag|author|wp-admin|logout|privacy|terms|contact|contato|about|faq)(?:/|$)|\.(?:pdf|mp4|webm|zip|jpg|png|mp3|m3u8)(?:$|\?))',re.I)

def asset(url):
    if not safe_url(url):return None
    u=urllib.parse.urlsplit(url);p=u.path.strip('/').split('/')
    if u.hostname in ('vimeo.com','www.vimeo.com') and len(p)==1 and VIMEO.fullmatch(p[0]):return 'vimeo',p[0]
    if u.hostname=='player.vimeo.com' and len(p)==2 and p[0]=='video' and VIMEO.fullmatch(p[1]):
        # Do not strip access hashes from private/unlisted videos.
        if 'h' in urllib.parse.parse_qs(u.query):return None
        return 'vimeo',p[1]
    if u.hostname in ('archive.org','www.archive.org') and len(p)==2 and p[0] in ('details','embed') and ARCHIVE.fullmatch(p[1]):return 'archive',p[1]
    return None

class Links(HTMLParser):
    def __init__(self,base):super().__init__();self.base=base;self.assets=set();self.pages=set()
    def handle_starttag(self,tag,attrs):
        if tag not in ('a','iframe','video','source','link'):return
        a=dict(attrs)
        for k in ('href','src','data-src'):
            v=a.get(k)
            if not v:continue
            url=urllib.parse.urldefrag(urllib.parse.urljoin(self.base,v))[0]
            x=asset(url)
            if x:self.assets.add(x);continue
            if tag not in ('a','link') or not safe_url(url) or host(url)!=host(self.base):continue
            if not SKIP.search(url) and (RELEVANT.search(urllib.parse.urlsplit(url).path+'?'+urllib.parse.urlsplit(url).query) or a.get('rel')=='next'):
                self.pages.add(url)

def crawl(url,get=request,max_pages=6,max_depth=2):
    queue=deque([(url,0)]);seen=set();assets=set();errors=[];pages=0
    while queue and len(seen)<max_pages:
        u,depth=queue.popleft()
        if u in seen:continue
        seen.add(u)
        content,error=get(u,False)
        if error:errors.append(error);continue
        pages+=1
        parser=Links(u)
        try:parser.feed(content)
        except (ValueError,TypeError):errors.append('INVALID_HTML');continue
        assets.update(parser.assets)
        if depth<max_depth:
            # Prioritize specific film pages and pagination over generic site navigation.
            for nxt in sorted(parser.pages,key=lambda x:(not bool(re.search(r'/page/|[?&]page|[?&]paged',x)),len(x),x))[:25]:
                if nxt not in seen:queue.append((nxt,depth+1))
        if len(assets)>=150:break
    return sorted(assets)[:150],{'status':'SCANNED_PAGES' if pages else (errors[0] if errors else 'NO_PAGES'),
        'pages_requested':len(seen),'pages_ok':pages,'page_errors':errors,'truncated':bool(queue)}

def archive_discover(collection,get=request,pages=3,language_filter=True):
    results=[];errors=[];ok=0;truncated=False
    if not ARCHIVE.fullmatch(collection):return [],{'status':'INVALID_COLLECTION','pages_requested':0,'pages_ok':0}
    base='collection:'+collection+' AND mediatype:movies AND year:[1965 TO 2099]'
    if language_filter:base+=' AND (language:spa OR language:por OR language:Spanish OR language:Portuguese OR language:es OR language:pt)'
    for page in range(1,pages+1):
        q=urllib.parse.urlencode({'q':base,'fl[]':'identifier','rows':50,'page':page,'output':'json','sort[]':'identifier asc'})
        data,error=get('https://archive.org/advancedsearch.php?'+q)
        if error:errors.append(error);break
        ok+=1
        response=data.get('response',{});docs=response.get('docs',[])
        results.extend(('archive',d['identifier']) for d in docs if isinstance(d.get('identifier'),str) and ARCHIVE.fullmatch(d['identifier']))
        if len(docs)<50 or page*50>=response.get('numFound',0):break
        truncated=page==pages
    return sorted(set(results)),{'status':'SCANNED_COLLECTION' if ok else (errors[0] if errors else 'NO_PAGES'),
        'pages_requested':ok+len(errors),'pages_ok':ok,'page_errors':errors,'truncated':truncated}

def vimeo_oembed(ident,get=request,fresh=False):
    return get('https://vimeo.com/api/oembed.json?'+urllib.parse.urlencode({'url':'https://vimeo.com/'+ident}),fresh=fresh)

def vimeo_account(seed,get=request,token=None,pages=3):
    """Resolve account from the official seed. Token only for public Vimeo API.
    Without token, bounded public profile discovery; never extract protected media.
    """
    assets={('vimeo',seed)}
    data,error=vimeo_oembed(seed,get)
    if error:return sorted(assets),{'status':'SEED_METADATA_'+error,'pages_requested':1,'pages_ok':0}
    profile=data.get('author_url','');count=1;ok=1;errors=[]
    if token:
        v,error=get('https://api.vimeo.com/videos/'+seed+'?fields=user.uri',token=token)
        count+=1
        if not error:
            ok+=1
            uri=v.get('user',{}).get('uri','')
            if re.fullmatch(r'/users/\d+',uri):
                for page in range(1,pages+1):
                    params=urllib.parse.urlencode({'page':page,'per_page':50,'fields':'data.uri,paging.next'})
                    listing,err=get('https://api.vimeo.com'+uri+'/videos?'+params,token=token)
                    count+=1
                    if err:errors.append(err);break
                    ok+=1
                    for item in listing.get('data',[]):
                        match=re.fullmatch(r'/videos/(\d+)',item.get('uri',''))
                        if match:assets.add(('vimeo',match[1]))
                    if not listing.get('paging',{}).get('next'):break
                return sorted(assets),{'status':'SCANNED_VIMEO_ACCOUNT','pages_requested':count,'pages_ok':ok,'page_errors':errors,'account':uri,'discovery_method':'official_api'}
        else:errors.append(error)
    if safe_url(profile) and host(profile)=='vimeo.com' and not asset(profile):
        candidates,report=crawl(profile,get,max_pages=3,max_depth=1)
        assets.update(candidates)
        return sorted(assets),{'status':'SCANNED_VIMEO_PROFILE' if report['pages_ok'] else 'SEED_ONLY_PROFILE_UNAVAILABLE',
            'pages_requested':count+report['pages_requested'],'pages_ok':ok+report['pages_ok'],
            'page_errors':errors+report.get('page_errors',[]),'account':profile,'discovery_method':'public_profile'}
    return sorted(assets),{'status':'SEED_ONLY_NO_ACCOUNT','pages_requested':count,'pages_ok':ok,'page_errors':errors}

def scan_source(source):
    mode=source['mode'];url=source['url'];a=asset(url)
    if mode=='collection':
        return archive_discover(a[1]) if a and a[0]=='archive' else ([],{'status':'INVALID_COLLECTION','pages_requested':0,'pages_ok':0})
    if mode=='vimeo' and a and a[0]=='vimeo':
        return vimeo_account(a[1],token=os.getenv('VIMEO_ACCESS_TOKEN','').strip() or None)
    if a:return [a],{'status':'SEED_REGISTERED','pages_requested':0,'pages_ok':0}
    return crawl(url)
