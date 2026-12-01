#!/usr/bin/env python3
"""Match 4 CLI, compatible with prior League entry-point conventions."""
import argparse,json,os,re,socket,sys,time,tempfile,subprocess
from pathlib import Path
from retrieval import URL_RE, local_pages, discover, solve, empty
SOCK=os.getenv('WEB_SOCKET','/tmp/knight-web.sock')
DEFAULT_CORPUS=os.getenv('WEB_CORPUS','/app/corpus')
INDEX_STATE=Path(os.getenv('WEB_INDEX_STATE','/tmp/knight-web-corpus.json'))

def ask_model(question,blocks,deadline):
    if not hasattr(socket,'AF_UNIX') or not os.path.exists(SOCK): raise RuntimeError('resident model unavailable')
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

def write(outdir,qid,result):
    safe=re.sub(r'[^\w.-]+','_',qid).strip('._') or 'query'; out=Path(outdir); out.mkdir(parents=True,exist_ok=True)
    path=out/f'{safe}_output.json'
    # Only the established fields by default; optional extended diagnostics.
    payload={k:result[k] for k in ('answer','citations','confidence')}
    if os.getenv('WEB_EXTENDED_OUTPUT')=='1': payload.update(evidence=result.get('evidence',[]),source_url=next(iter(result['citations']),''))
    with tempfile.NamedTemporaryFile('w',dir=out,delete=False,encoding='utf-8') as f:
        json.dump(payload,f,ensure_ascii=False); tmp=f.name
    os.replace(tmp,path); print(json.dumps(payload,ensure_ascii=False)); return payload

def run(item,args):
    deadline=time.monotonic()+float(os.getenv('WEB_BUDGET','24'))
    question=str(get(item,'question','query','request','text','prompt',default='')).strip()
    if not question: return empty()
    urls=get(item,'urls','url','start_url','website',default=args.url or [])
    if isinstance(urls,str): urls=[urls]
    urls=[str(u) for u in urls if u] if isinstance(urls,list) else []
    urls=list(dict.fromkeys(urls+[m.group().rstrip('.,;)') for m in URL_RE.finditer(question)]))
    corpus=get(item,'corpus','corpus_path',default=args.corpus or args.index)
    if not corpus:
        try: corpus=json.loads(INDEX_STATE.read_text())['corpus']
        except (OSError,ValueError,KeyError): corpus=DEFAULT_CORPUS if Path(DEFAULT_CORPUS).exists() else None
    pages=local_pages(corpus,deadline) if corpus else []
    if not pages and not args.offline:
        # Reserve inference time when the model is ready.
        browse_end=min(deadline-2,time.monotonic()+(10 if os.path.exists(SOCK) else 18))
        pages=discover(question,urls,browse_end)
    return solve(question,pages,None if args.no_model else ask_model,deadline)

def main():
    p=argparse.ArgumentParser(); p.add_argument('--query','--question','--request',dest='question'); p.add_argument('--query-id','--query_id','--qid','--id','--question-id',dest='qid'); p.add_argument('--url','--start-url','--website',action='append'); p.add_argument('--corpus','--corpus-path'); p.add_argument('--index',nargs='?',const=DEFAULT_CORPUS); p.add_argument('--input','--query-file','--input-file','--questions',dest='input'); p.add_argument('--output-dir','--output_dir',default=os.getenv('WEB_OUTPUT','/app/output')); p.add_argument('--offline',action='store_true'); p.add_argument('--no-model',action='store_true'); p.add_argument('positional',nargs='*'); args=p.parse_args()
    if args.index:
        INDEX_STATE.parent.mkdir(parents=True,exist_ok=True); INDEX_STATE.write_text(json.dumps({'corpus':str(Path(args.index).resolve())})); print(json.dumps({'indexed':str(Path(args.index).resolve())}))
        if not (args.question or args.input or args.positional): return
    items=list(records(args.input)) if args.input else [(args.qid or 'query',{'question':args.question or ' '.join(args.positional)})]
    if args.qid and len(items)==1: items=[(args.qid,items[0][1])]
    for qid,item in items:
        try: result=run(item,args)
        except Exception as e: print(f'[mc4] {type(e).__name__}: {e}',file=sys.stderr); result=empty()
        write(args.output_dir,qid,result)
if __name__=='__main__': main()
