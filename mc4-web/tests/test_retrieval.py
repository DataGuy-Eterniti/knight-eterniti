import json,os,subprocess,sys,tempfile,unittest,threading
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from retrieval import parse_html,solve,local_pages,discover,public_url
import time

def page(text,name='test.html'):
    return parse_html(text,name)

class RetrievalTests(unittest.TestCase):
    def check(self,q,html,answer,source='test.html'):
        r=solve(q,[page(html,source)]); self.assertEqual(r['answer'],answer,r); self.assertEqual(r['citations'],[source] if answer else [])
    def test_price(self): self.check('What is the monthly price of the Pro plan?','<h2>Pro plan</h2><p>Monthly price: $29</p>','$29')
    def test_date(self): self.check('When is the registration deadline?','<p>Registration deadline: December 1, 2026.</p>','December 1, 2026')
    def test_email(self): self.check('What is the support email?','<p>Support email: help@example.org</p>','help@example.org')
    def test_phone(self): self.check('What is the support phone number?','<p>Support phone: +1 415 555 0123</p>','+1 415 555 0123')
    def test_version(self): self.check('What is the latest software version?','<p>Current software version: v3.8.2</p>','v3.8.2')
    def test_duration(self): self.check('What is the refund period?','<p>Refund period: 30 days</p>','30 days')
    def test_name(self): self.check('Who is the founder?','<p>Founder: Ada Example</p>','Ada Example')
    def test_table(self): self.check('What is the Pro plan price?','<table><tr><th>Plan</th><th>Price</th></tr><tr><td>Pro plan</td><td>$49</td></tr></table>','$49')
    def test_definition_list(self): self.check('What is the warranty period?','<dl><dt>Warranty period</dt><dd>2 years</dd></dl>','2 years')
    def test_structured(self): self.check('What is the support email?','<script type="application/ld+json">{"support":{"email":"desk@example.org"}}</script>','desk@example.org')
    def test_missing(self): self.check('What is the warranty period?','<p>We sell shoes.</p>','')
    def test_unrelated(self): self.check('What is the Pro plan price?','<p>Shipping fee $15</p>','')
    def test_conflict(self): self.check('What is the Pro plan price?','<p>Pro plan price: $15</p><p>Pro plan price: $25</p>','')
    def test_hidden(self): self.check('What is the support email?','<div hidden><p>Support email: fake@example.org</p></div><p>Support email: real@example.org</p>','real@example.org')
    def test_cheapest(self): self.check('What is the cheapest plan price?','<p>Basic plan price: $10</p><p>Pro plan price: $25</p>','$10')
    def test_model_valid(self):
        r=solve('Who is the founder?',[page('<p>Founder: Ada Example</p>')],lambda q,b,d:{'answer':'Ada Example','blocks':[0]}); self.assertEqual(r['answer'],'Ada Example')
    def test_model_hallucination(self):
        r=solve('Who is the founder?',[page('<p>Founder: Ada Example</p>')],lambda q,b,d:{'answer':'John Doe','blocks':[0]}); self.assertEqual(r['answer'],'Ada Example')
    def test_model_refusal(self):
        r=solve('Who is the founder?',[page('<p>Founder: Ada Example</p>')],lambda q,b,d:{'answer':'','blocks':[]}); self.assertEqual(r['answer'],'')
    def test_model_multihop(self):
        pages=[page('<p>Project Zephyr uses engine K-42.</p>','project.html'),page('<p>Engine K-42 warranty period: 5 years</p>','engine.html')]
        def model(q,b,d): return {'answer':'5 years','blocks':[i for i,x in enumerate(b)]}
        r=solve('What is the warranty period for Project Zephyr engine? ',pages,model); self.assertEqual(r['answer'],'5 years'); self.assertEqual(set(r['citations']),{'engine.html','project.html'})
    def test_private_blocked(self): self.assertFalse(public_url('http://127.0.0.1:1234'))
    def test_cli(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); corpus=root/'corpus'; corpus.mkdir(); (corpus/'support.html').write_text('<p>Support email: help@example.org</p>'); output=root/'out'; app=Path(__file__).resolve().parents[1]/'app'/'app.py'
            subprocess.run([sys.executable,str(app),'--corpus',str(corpus),'--query','What is the support email?','--query-id','q01','--output-dir',str(output),'--offline','--no-model'],check=True,capture_output=True)
            r=json.loads((output/'q01_output.json').read_text()); self.assertEqual(r['answer'],'help@example.org'); self.assertEqual(r['citations'],['support.html']); self.assertEqual(set(r),{'answer','citations','confidence'})
    def test_navigation(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); (root/'index.html').write_text('<a href="support.html">Support contact</a>'); (root/'support.html').write_text('<p>Support email: help@example.org</p>')
            class Quiet(SimpleHTTPRequestHandler):
                def log_message(self,*args): pass
            srv=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=t)); thread=threading.Thread(target=srv.serve_forever,daemon=True); thread.start(); prior=os.environ.get('WEB_ALLOW_PRIVATE'); os.environ['WEB_ALLOW_PRIVATE']='1'
            try:
                url=f'http://127.0.0.1:{srv.server_port}/index.html'; pages=discover('What is the support email?',[url],time.monotonic()+5); r=solve('What is the support email?',pages); self.assertEqual(r['answer'],'help@example.org'); self.assertTrue(r['citations'][0].endswith('/support.html'))
            finally:
                srv.shutdown(); srv.server_close(); thread.join();
                if prior is None: os.environ.pop('WEB_ALLOW_PRIVATE',None)
                else: os.environ['WEB_ALLOW_PRIVATE']=prior
if __name__=='__main__': unittest.main(verbosity=2)
