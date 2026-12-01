"""Evidence-first retrieval. No external search/model API required."""
from __future__ import annotations
import collections, dataclasses, ipaddress, json, math, os, re, socket, time
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit, unquote
import requests
from bs4 import BeautifulSoup

STOP=set('a an the is are was were be been being to of in on at for from by with and or as what which who when where how much many does do did can could please find tell me give get return listed shown website page site information exact'.split())
ALIASES={'cost':'price','pricing':'price','fee':'price','fees':'price','telephone':'phone','tel':'phone','contact':'phone','release':'version','released':'version','deadline':'deadline','closes':'deadline','closing':'deadline','ends':'deadline','email':'email','mail':'email','founder':'founded','founded':'founded','ships':'shipping','ship':'shipping','delivery':'shipping','refunds':'refund','returns':'return','plans':'plan','hours':'hour','days':'day','months':'month','years':'year','supported':'support','supports':'support','latest':'current','newest':'current'}
URL_RE=re.compile(r'https?://[^\s<>"\]]+',re.I)
PATTERNS={
 'email':re.compile(r'\b[A-Z0-9._%+\-]+@[A-Z0-9.\-]+\.[A-Z]{2,}\b',re.I),
 'phone':re.compile(r'(?<!\w)(?:\+\d{1,3}[ .-]?)?(?:\(\d{2,4}\)|\d{2,4})[ .-]?\d{3,4}[ .-]?\d{3,4}(?!\w)'),
 'price':re.compile(r'(?:US\$|USD\s*|EUR\s*|GBP\s*|NGN\s*|[$€£₦₹])\s*\d[\d,]*(?:\.\d{1,2})?|\b\d[\d,]*(?:\.\d{1,2})?\s*(?:USD|EUR|GBP|NGN|dollars|euros|pounds)\b',re.I),
 'version':re.compile(r'\bv?\d+\.\d+(?:\.\d+){0,3}(?:[-+][A-Za-z0-9.\-]+)?\b',re.I),
 'date':re.compile(r'\b(?:\d{4}-\d{2}-\d{2}|(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?\s+\d{1,2}(?:st|nd|rd|th)?(?:,?\s+\d{4})?|\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4})\b',re.I),
 'duration':re.compile(r'\b\d+(?:\s*[–-]\s*\d+)?\s*(?:business\s+|working\s+|calendar\s+)?(?:minutes?|hours?|days?|weeks?|months?|years?)\b',re.I),
 'number':re.compile(r'\b\d[\d,]*(?:\.\d+)?(?:\s*%)?\b'),
}
@dataclasses.dataclass
class Block:
    source:str; title:str; heading:str; text:str
@dataclasses.dataclass
class Page:
    source:str; blocks:list; links:list

def norm(s): return ' '.join(str(s).split())
def tokens(s):
    out=[]
    for t in re.findall(r'[\w]+(?:[-.]\w+)*',s.lower()):
        if t in STOP: continue
        t=ALIASES.get(t,t)
        if len(t)>4 and t.endswith('s') and not t.endswith('ss'): t=t[:-1]
        out.append(t)
    return out

def kind(q):
    q=q.lower()
    for k, p in [('email',r'\b(e-?mail|email address)\b'),('phone',r'\b(phone|telephone|hotline|contact number)\b'),('price',r'\b(price|cost|pricing|fee|cheapest|most expensive|how much)\b'),('version',r'\b(version|release number)\b'),('duration',r'\b(how long|how many (?:days|weeks|months|hours|years)|return window|refund period|warranty period)\b'),('date',r'\b(when|date|deadline|closing date)\b'),('number',r'\b(how many|percentage|capacity|number of)\b'),('name',r'\b(who|name of|called|founder|ceo)\b')]:
        if re.search(p,q): return k
    return 'text'

def parse_html(html,source):
    soup=BeautifulSoup(html,'html.parser'); title=norm(soup.title.get_text(' ',strip=True)) if soup.title else ''
    blocks=[]; links=[]
    for a in soup.find_all('a',href=True):
        h=a['href'].strip(); label=norm(a.get_text(' ',strip=True) or a.get('aria-label',''))
        if h and not h.startswith(('#','javascript:','mailto:','tel:')): links.append((urljoin(source,h),label))
    def add(text,heading=''):
        text=norm(text)
        if text and len(text)>=3:
            for start in range(0,len(text),900):
                b=Block(source,title,heading,text[max(0,start-80):start+900]);
                if not blocks or b.text!=blocks[-1].text: blocks.append(b)
    for script in soup.find_all('script',type='application/ld+json'):
        try:
            data=json.loads(script.string or script.get_text());
            def flatten(x,p=''):
                if isinstance(x,dict):
                    for k,v in x.items(): flatten(v,(p+' '+k).strip())
                elif isinstance(x,list):
                    for v in x: flatten(v,p)
                elif isinstance(x,(str,int,float)) and not p.endswith(('@context','@type')): add(f'{p}: {x}','Structured data')
            flatten(data)
        except (ValueError,TypeError,RecursionError): pass
    for t in soup(['script','style','noscript','svg','template','iframe','head']): t.decompose()
    heading=''; tags=['h1','h2','h3','h4','h5','p','li','tr','dt','dd','pre','blockquote','div','section','article','address']
    for el in soup.find_all(tags):
        if el.get('hidden') is not None or el.get('aria-hidden')=='true': continue
        if any(p.get('hidden') is not None or p.get('aria-hidden')=='true' for p in el.parents if getattr(p,'attrs',None) is not None): continue
        if el.name.startswith('h') and el.name[1:].isdigit(): heading=norm(el.get_text(' ',strip=True)); continue
        if el.name in ('div','section','article','li','blockquote') and el.find(tags): continue
        if el.name=='tr':
            cells=el.find_all(['td','th'],recursive=False); text=' | '.join(norm(c.get_text(' ',strip=True)) for c in cells)
        elif el.name=='dd' and el.find_previous_sibling('dt'):
            text=el.find_previous_sibling('dt').get_text(' ',strip=True)+': '+el.get_text(' ',strip=True)
        else: text=el.get_text(' ',strip=True)
        add(text,heading)
    if not blocks: add(soup.get_text(' ',strip=True))
    return Page(source,blocks[:1200],links[:300])

def origin(url):
    p=urlsplit(url)
    return (p.scheme,p.hostname,p.port or (443 if p.scheme=='https' else 80))

def public_url(url, trusted_origins=()):
    p=urlsplit(url)
    if p.scheme not in ('http','https') or not p.hostname or p.username or p.password: return False
    if os.getenv('WEB_ALLOW_PRIVATE')=='1': return True
    try:
        ips=socket.getaddrinfo(p.hostname,p.port or (443 if p.scheme=='https' else 80),type=socket.SOCK_STREAM)
        addresses=[ipaddress.ip_address(x[4][0]) for x in ips]
        if not addresses: return False
        if all(a.is_global for a in addresses): return True
        # The evaluator's explicit task URL can name an internal fixture server.
        # Only that exact origin is trusted, never arbitrary discovered origins.
        # Reject link-local/metadata, unspecified and multicast addresses even here.
        if origin(url) not in trusted_origins: return False
        if p.hostname.lower().rstrip('.') in {'metadata','metadata.google.internal','instance-data'}: return False
        return all((a.is_private or a.is_loopback) and not (a.is_link_local or a.is_unspecified or a.is_multicast or a.is_reserved) for a in addresses)
    except (OSError,ValueError): return False

def canonical(url):
    p=urlsplit(url); return urlunsplit((p.scheme,p.netloc,p.path or '/',p.query,''))

def fetch(url,deadline,trusted_origins=()):
    session=requests.Session(); session.trust_env=False
    try:
        for _ in range(5):
            if time.monotonic()>=deadline or not public_url(url,trusted_origins): return None
            rem=max(.2,min(4,deadline-time.monotonic()))
            with session.get(url,headers={'User-Agent':'KnightEterniti/1.0 (evidence retrieval)'},timeout=(rem,rem),allow_redirects=False,stream=True) as r:
                if r.is_redirect: url=urljoin(url,r.headers['Location']); continue
                if r.status_code!=200: return None
                ct=r.headers.get('Content-Type','').lower()
                if ct and not any(x in ct for x in ('html','text/plain','json','xml')): return None
                data=bytearray()
                for chunk in r.iter_content(65536):
                    if time.monotonic()>=deadline or len(data)+len(chunk)>2_000_000: break
                    data.extend(chunk)
                return parse_html(data.decode(r.encoding or 'utf-8',errors='replace'),canonical(r.url))
    except (requests.RequestException,ValueError,OSError,KeyError,LookupError): return None
    finally: session.close()

def local_pages(root,deadline):
    root=Path(root).resolve(); files=[root] if root.is_file() else root.rglob('*')
    pages=[]
    for f in files:
        if time.monotonic()>=deadline or len(pages)>=500: break
        try:
            if not f.is_file() or f.is_symlink() or f.suffix.lower() not in ('.html','.htm','.txt','.md','.json') or f.stat().st_size>2_000_000: continue
            src=f.name if root.is_file() else f.relative_to(root).as_posix()
            raw=f.read_text(encoding='utf-8',errors='replace')
            if f.suffix.lower() in ('.html','.htm'): pages.append(parse_html(raw,src))
            else: pages.append(Page(src,[Block(src,'','',norm(line)) for line in raw.splitlines() if norm(line)][:1200],[]))
        except (OSError,ValueError): continue
    return pages

def discover(question,urls,deadline,trusted_origins=()):
    # Search only when no explicit URL exists. Results are links, never evidence.
    if not urls and os.getenv('WEB_SEARCH','1')=='1':
        p=fetch('https://www.google.com/search?q='+requests.utils.quote(question),min(deadline,time.monotonic()+4))
        if p:
            for link,label in p.links:
                if '/url?' in link:
                    from urllib.parse import parse_qs
                    link=parse_qs(urlsplit(link).query).get('q',[''])[0]
                if link.startswith('http') and 'google.' not in urlsplit(link).netloc and label: urls.append(link)
                if len(urls)>=3: break
    queue=[(10.,canonical(u),0) for u in urls if u.startswith(('http://','https://'))]; seen=set(); pages=[]; q=set(tokens(question))
    allowed={urlsplit(u).hostname for u in urls}
    while queue and len(seen)<12 and time.monotonic()<deadline:
        queue.sort(reverse=True); _,u,depth=queue.pop(0)
        if u in seen: continue
        seen.add(u); page=fetch(u,deadline,trusted_origins)
        if page is None: continue
        pages.append(page)
        if depth>=2: continue
        for link,label in page.links:
            link=canonical(link); host=urlsplit(link).hostname
            if host not in allowed or link in seen or not link.startswith(('http://','https://')): continue
            if re.search(r'\.(?:zip|png|jpg|pdf|mp4|exe|css|js)(?:\?|$)',link,re.I): continue
            lt=set(tokens(label+' '+unquote(urlsplit(link).path))); score=2*len(lt&q)+.25*len(lt & {'about','support','contact','price','plan','help','faq','documentation','policy','product','version','deadline'})
            queue.append((score-depth*.2,link,depth+1))
    return pages

def ranked(question,pages,limit=35):
    q=tokens(URL_RE.sub('',question)); qset=set(q); docs=[b for p in pages for b in p.blocks if b.text]; N=len(docs)
    if not N: return []
    ts=[tokens(b.text) for b in docs]; df=collections.Counter(t for row in ts for t in set(row)); avg=sum(map(len,ts))/N or 1
    result=[]
    for b,row in zip(docs,ts):
        tf=collections.Counter(row); context=set(tokens(b.title+' '+b.heading+' '+b.source)); overlap=qset&set(row); ctx=qset&context
        score=sum(math.log(1+(N-df[t]+.5)/(df[t]+.5))*(tf[t]*2.2/(tf[t]+1.2*(.25+.75*len(row)/avg))) for t in overlap)+.55*len(ctx)
        if not (overlap or ctx): continue
        result.append((score,b))
    return sorted(result,key=lambda x:x[0],reverse=True)[:limit]

def evidence_result(answer,block,confidence,citations=None):
    return {'answer':answer,'citations':citations or [block.source],'confidence':confidence,'evidence':[{'source':block.source,'quote':block.text}]}

def empty(): return {'answer':'','citations':[],'confidence':0.0,'evidence':[]}

def candidates(question,ranking):
    k=kind(question); out=[]; qset=set(tokens(URL_RE.sub('',question)))
    for score,b in ranking:
        matches=[]
        if k in PATTERNS: matches=[m.group() for m in PATTERNS[k].finditer(b.text)]
        elif k in ('name','text'):
            # Explicit key-value fields and narrowly phrased sentences only.
            m=re.search(r'^(?:[^:|]{2,80})\s*[:|]\s*(.{2,110})$',b.text)
            if m and (qset & set(tokens(b.text[:m.start(1)]))): matches=[m.group(1).strip()]
            if k=='name':
                m=re.search(r'\b(?:founded by|CEO is|founder is|directed by|written by)\s+([A-Z][\w.\-]+(?:\s+[A-Z][\w.\-]+){0,4})',b.text)
                if m: matches.append(m.group(1))
        for a in matches:
            a=a.strip();
            if len(a)>110: continue
            context=set(tokens(b.text.replace(a,'')+' '+b.heading+' '+b.title+' '+b.source)); matched=qset&context
            if not matched: continue
            # A type match alone is not proof: require query coverage beyond generic words.
            coverage=len(matched)/max(1,len(qset));
            if coverage<.40: continue
            out.append((score+2*coverage,a,b,coverage))
    return sorted(out,key=lambda x:x[0],reverse=True)

def solve(question,pages,model=None,deadline=None):
    ranking=ranked(question,pages); cand=candidates(question,ranking); k=kind(question)
    if not ranking: return empty()
    if model and (deadline is None or time.monotonic()<deadline-2):
        try:
            blocks=[b for _,b in ranking[:22]]
            response=model(question,blocks,deadline)
            answer=norm(response.get('answer','')); ids=response.get('blocks',[])
            if answer and len(answer)<=180 and isinstance(ids,list) and ids and all(type(i)==int and 0<=i<len(blocks) for i in ids):
                evidence=[blocks[i] for i in dict.fromkeys(ids)]; found=[b for b in evidence if re.search(r'(?<!\w)'+re.escape(answer)+r'(?!\w)',b.text,re.I)]
                if found and (k not in PATTERNS or PATTERNS[k].fullmatch(answer)):
                    if set(tokens(question)) & set(tokens(' '.join(b.text+' '+b.heading+' '+b.title for b in evidence))):
                        actual=re.search(r'(?<!\w)'+re.escape(answer)+r'(?!\w)',found[0].text,re.I).group()
                        return {'answer':actual,'citations':list(dict.fromkeys(b.source for b in evidence)),'confidence':.85,'evidence':[{'source':b.source,'quote':b.text} for b in evidence]}
            # An explicit model refusal is not overridden by a weaker heuristic.
            if response.get('answer')=='': return empty()
        except Exception: pass
    if not cand: return empty()
    top=cand[0]; q=question.lower()
    if k=='price' and re.search(r'cheapest|lowest|least expensive|most expensive|highest',q):
        # Compare only reasonably relevant candidates, in one currency.
        subset=[x for x in cand if x[3]>=.5 and x[0]>=top[0]*.45]; currencies={re.sub(r'[\d\s,.]','',x[1]).lower() for x in subset}
        if subset and len(currencies)==1:
            top=(max if re.search(r'most expensive|highest',q) else min)(subset,key=lambda x:float(re.search(r'\d[\d,]*(?:\.\d+)?',x[1]).group().replace(',','')))
        else: return empty()
    elif any(x[1].casefold()!=top[1].casefold() and x[0]>=top[0]*.92 for x in cand[1:]): return empty()
    if top[3]<.50: return empty()
    return evidence_result(top[1],top[2],round(min(.8,.45+.35*top[3]),2))
