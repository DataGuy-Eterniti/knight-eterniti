import json, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
APP=Path(__file__).resolve().parents[1]/'app'/'app.py'
class ReleaseSafetyTests(unittest.TestCase):
    def test_import_failure_still_writes_exact_schema(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); shutil.copy(APP,root/'app.py'); (root/'retrieval.py').write_text('raise ImportError("synthetic dependency failure")\n')
            out=root/'out'; proc=subprocess.run([sys.executable,str(root/'app.py'),'--find-id','find_03','--description','What is the support email?','--url','http://example.org','--output-dir',str(out)],capture_output=True,text=True,timeout=5)
            self.assertEqual(proc.returncode,0,proc.stderr)
            self.assertEqual(json.loads((out/'find_03_output.json').read_text()),{'answer':'','source_urls':[]})
    def test_official_mode_ignores_stale_corpus_state(self):
        # A stale legacy corpus must not replace the grader's supplied website.
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); corpus=root/'corpus'; corpus.mkdir(); (corpus/'wrong.html').write_text('<p>Support email: wrong@example.org</p>'); state=root/'state.json'; state.write_text(json.dumps({'corpus':str(corpus)})); out=root/'out'
            proc=subprocess.run([sys.executable,str(APP),'--find-id','find_03','--description','What is the support email?','--url','http://127.0.0.1:1/','--output-dir',str(out)],env=dict(os.environ,WEB_INDEX_STATE=str(state),WEB_CORPUS=str(corpus)),capture_output=True,text=True,timeout=10)
            self.assertEqual(proc.returncode,0,proc.stderr); self.assertEqual(json.loads((out/'find_03_output.json').read_text()),{'answer':'','source_urls':[]})
