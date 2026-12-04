#!/usr/bin/env python3
"""Match 4 CLI, compatible with prior League entry-point conventions."""
import argparse,json,os,re,socket,sys,time,tempfile,subprocess
from pathlib import Path

def empty(): return {'answer':'','citations':[],'confidence':0.0,'evidence':[]}
SOCK=os.getenv('WEB_SOCKET','/tmp/knight-web.sock')
DEFAULT_CORPUS=os.getenv('WEB_CORPUS','/app/corpus')
INDEX_STATE=Path(os.getenv('WEB_INDEX_STATE','/tmp/knight-web-corpus.json'))

_child=None

def ask_model(question,blocks,deadline):
    if not hasattr(socket,'AF_UNIX'): raise RuntimeError('resident model unavailable')
    if _child is not None:
        end=min(deadline-2 if deadline else time.monotonic()+8,time.monotonic()+8)
        while not os.path.exists(SOCK) and _child.poll() is None and time.monotonic()<end: time.sleep(.1)
    if not os.path.exists(SOCK): raise RuntimeError('resident model unavailable')
    timeout=min(12,max(.2,deadline-time.monotonic())) if deadline else 12
    req={'question':question,'blocks':[{'source':b.source,'title':b.title,'heading':b.heading,'text':b.text} for b in blocks]}
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
        s.settimeout(timeout); s.connect(SOCK); s.sendall((json.dumps(req)+'\n').encode()); chunks=bytearray()
        while not chunks.endswith(b'\n'):
            chunk=s.recv(65536)
            if not chunk: break
            chunks.extend(chunk)
            if len(chunks)>1000000: raise ValueError('oversized response')
    return json.loads(chunks)

def get(d,*keys,default=None):
    return next((d[k] for k in keys if d.get(k) is not None),default)

def records(path):
    raw=Path(path).read_text(encoding='utf-8'); stem=Path(path).stem
    try: data=json.loads(raw)
    except ValueError: data=raw.strip()
    if isinstance(data,dict) and isinstance(data.get('questions'),list): data=data['questions']
    if not isinstance(data,list): data=[data]
    for i,item in enumerate(data,1):
        if isinstance(item,str): item={'question':item}
        if isinstance(item,dict): yield str(get(item,'query_id','id','qid','question_id',default=stem if len(data)==1 else f'{stem}_{i}')),item

def write(outdir,qid,result,official=False,announce=True):
    safe=qid if official and re.fullmatch(r'[A-Za-z0-9_.-]+',qid) and qid not in ('.','..') else (re.sub(r'[^\w.-]+','_',qid).strip('._') or 'query'); out=Path(outdir); out.mkdir(parents=True,exist_ok=True)
    path=out/f'{safe}_output.json'
    # Only the established fields by default; optional extended diagnostics.
    payload={k:result[k] for k in ('answer','citations','confidence')}
    if official:
        sources=list(dict.fromkeys(u for u in result['citations'] if isinstance(u,str) and u.startswith(('http://','https://'))))
        payload={'answer':result['answer'],'source_urls':sources} if result['answer'] and sources else {'answer':'','source_urls':[]}
    elif os.getenv('WEB_EXTENDED_OUTPUT')=='1': payload.update(evidence=result.get('evidence',[]),source_url=next(iter(result['citations']),''))
    with tempfile.NamedTemporaryFile('w',dir=out,delete=False,encoding='utf-8') as f:
        json.dump(payload,f,ensure_ascii=False); tmp=f.name
    if official: os.chmod(tmp,0o644)
    os.replace(tmp,path)
    if announce: print(json.dumps(payload,ensure_ascii=False))
    return payload

def run(item,args):
    from retrieval import URL_RE, local_pages, discover, solve, origin, ranked
    deadline=time.monotonic()+float(os.getenv('WEB_BUDGET','24'))
    question=str(get(item,'question','query','request','text','prompt',default='')).strip()
    if not question: return empty()
    urls=get(item,'urls','url','start_url','website',default=args.url or [])
    if isinstance(urls,str): urls=[urls]
    urls=[str(u) for u in urls if u] if isinstance(urls,list) else []
    urls=list(dict.fromkeys(urls+[m.group().rstrip('.,;)') for m in URL_RE.finditer(question)]))
    corpus=get(item,'corpus','corpus_path',default=args.corpus or args.index)
    if not corpus and not getattr(args,'official',False):
        try: corpus=json.loads(INDEX_STATE.read_text())['corpus']
        except (OSError,ValueError,KeyError): corpus=DEFAULT_CORPUS if Path(DEFAULT_CORPUS).exists() else None
    pages=local_pages(corpus,deadline) if corpus else []
    if not pages and not args.offline:
        # Reserve inference time when the model is ready.
        browse_end=min(deadline-2,time.monotonic()+(10 if os.path.exists(SOCK) else 18))
        # Only the explicit harness URL is authorized as a private origin.
        trusted={origin(u) for u in (args.url or []) if u.startswith(('http://','https://'))} if getattr(args,'official',False) else set()
        pages=discover(question,urls,browse_end,trusted)
    if getattr(args,'official',False):
        # Prefer a supported deterministic answer; only spend GPU time on unresolved requests.
        baseline=solve(question,pages,None,deadline)
        if baseline['answer'] or args.no_model or not ranked(question,pages):
            return baseline
        if time.monotonic()<deadline-2:
            start_model()
            return solve(question,pages,ask_model,deadline)
        return baseline
    return solve(question,pages,None if args.no_model else ask_model,deadline)

def start_model():
    global _child
    if os.path.exists(SOCK) or _child is not None: return
    if not Path(os.getenv('WEB_MODEL','/models/qwen3-4b')).is_dir(): return
    # A CPU-only run must not try importing/loading the packaged GPU model.
    if sys.platform.startswith('linux') and not Path('/dev/kfd').exists(): return
    try:
        _child=subprocess.Popen([sys.executable,str(Path(__file__).with_name('server.py'))],stdin=subprocess.DEVNULL,stdout=sys.stderr,stderr=sys.stderr)
    except OSError as e: print(f'[mc4] model startup: {e}',file=sys.stderr)

def main():
    official=any(a=='--find-id' or a.startswith('--find-id=') for a in sys.argv[1:])
    p=argparse.ArgumentParser(); p.add_argument('--query','--question','--request','--description',dest='question'); p.add_argument('--query-id','--query_id','--qid','--id','--question-id','--find-id',dest='qid'); p.add_argument('--url','--start-url','--website',action='append'); p.add_argument('--corpus','--corpus-path'); p.add_argument('--index',nargs='?',const=DEFAULT_CORPUS); p.add_argument('--input','--query-file','--input-file','--questions',dest='input'); p.add_argument('--output-dir','--output_dir',default=os.getenv('WEB_OUTPUT','/app/output')); p.add_argument('--offline',action='store_true'); p.add_argument('--no-model',action='store_true'); p.add_argument('positional',nargs='*'); args=p.parse_args(); args.official=official
    if official and not any(a in ('--output-dir','--output_dir') or a.startswith(('--output-dir=','--output_dir=')) for a in sys.argv[1:]):
        args.output_dir='/app/output'
    if args.index:
        INDEX_STATE.parent.mkdir(parents=True,exist_ok=True); INDEX_STATE.write_text(json.dumps({'corpus':str(Path(args.index).resolve())})); print(json.dumps({'indexed':str(Path(args.index).resolve())}))
        if not (args.question or args.input or args.positional): return
    items=list(records(args.input)) if args.input else [(args.qid or 'query',{'question':args.question or ' '.join(args.positional)})]
    if args.qid and len(items)==1: items=[(args.qid,items[0][1])]
    try:
        for qid,item in items:
            # Establish the required file before network calls or importing heavy dependencies.
            # A later failure must never leave the grader with no JSON file.
            if official: write(args.output_dir,qid,empty(),official=True,announce=False)
            try: result=run(item,args)
            except Exception as e: print(f'[mc4] {type(e).__name__}: {e}',file=sys.stderr); result=empty()
            write(args.output_dir,qid,result,official=official)
    finally:
        if _child is not None and _child.poll() is None:
            _child.terminate()
            try: _child.wait(timeout=2)
            except subprocess.TimeoutExpired: _child.kill(); _child.wait()
            try: os.unlink(SOCK)
            except OSError: pass
if __name__=='__main__': main()
