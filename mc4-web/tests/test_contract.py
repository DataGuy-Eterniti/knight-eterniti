import json, os, subprocess, sys, tempfile, threading, unittest
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial

APP=Path(__file__).resolve().parents[1]/'app'/'app.py'

class ContractTests(unittest.TestCase):
    def test_official_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); web=root/'web'; web.mkdir(); out=root/'out'
            (web/'index.html').write_text('<a href="support.html">Support contact</a>')
            (web/'support.html').write_text('<p>Support email: help@example.org</p>')
            class Quiet(SimpleHTTPRequestHandler):
                def log_message(self,*args): pass
            server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(web)))
            thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
            try:
                base=f'http://127.0.0.1:{server.server_port}'
                env=dict(os.environ,WEB_ALLOW_PRIVATE='0',WEB_OUTPUT=str(out),WEB_EXTENDED_OUTPUT='1',WEB_SOCKET=str(root/'unused.sock'),WEB_MODEL=str(root/'no-model'),WEB_INDEX_STATE=str(root/'unused.json'),WEB_CORPUS=str(root/'missing'))
                for ident,question,expected in [('find_03','What is the support email?',{'answer':'help@example.org','source_urls':[base+'/support.html']}),('find_04','What is the warranty period?',{'answer':'','source_urls':[]})]:
                    subprocess.run([sys.executable,str(APP),'--find-id',ident,'--description',question,'--url',base+'/index.html','--output-dir',str(out)],env=env,check=True,capture_output=True,timeout=30)
                    self.assertEqual(json.loads((out/(ident+'_output.json')).read_text()),expected)
                self.assertEqual(sorted(p.name for p in out.iterdir()),['find_03_output.json','find_04_output.json'])
            finally:
                server.shutdown(); server.server_close(); thread.join()

if __name__=='__main__': unittest.main()
