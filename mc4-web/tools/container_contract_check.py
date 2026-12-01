import json, os, subprocess, sys, tempfile, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from pathlib import Path
with tempfile.TemporaryDirectory() as t:
    root=Path(t)
    (root/'index.html').write_text('<a href="support.html">Support contact</a>')
    (root/'support.html').write_text('<p>Support email: help@example.org</p>')
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=t))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    base=f'http://127.0.0.1:{server.server_port}'
    env=dict(os.environ); env.pop('WEB_ALLOW_PRIVATE',None); env.pop('WEB_OUTPUT',None)
    try:
        for ident,question,want in [('find_build_01','What is the support email?',{'answer':'help@example.org','source_urls':[base+'/support.html']}),('find_build_02','What is the warranty period?',{'answer':'','source_urls':[]})]:
            path=Path('/app/output')/f'{ident}_output.json'
            try:
                subprocess.run(['python3','/app/app.py','--find-id',ident,'--description',question,'--url',base+'/index.html'],env=env,check=True,timeout=40)
                assert json.loads(path.read_text())==want, path.read_text()
            finally:
                path.unlink(missing_ok=True)
        print('CONTAINER CONTRACT SMOKE PASS (CPU fixture; not GPU validation)',flush=True)
    finally:
        server.shutdown(); server.server_close()
