#!/usr/bin/env python3
"""Run the exact grader command in ten fresh containers, no GPU or env overrides.
Check output by docker cp after exit, not stdout. Never use an entrypoint override.
"""
import argparse, json, pathlib, subprocess, tempfile, time, uuid
from release_fixtures import PAGES, CASES

def docker(*args,timeout=60):
    p=subprocess.run(['docker',*args],text=True,capture_output=True,timeout=timeout)
    if p.returncode:
        raise RuntimeError(f'docker {args[0]} failed: {p.stdout}\n{p.stderr}')
    return p.stdout.strip()

def main():
    p=argparse.ArgumentParser(); p.add_argument('image'); p.add_argument('--report',default='runtime-release-results.json'); args=p.parse_args()
    key=uuid.uuid4().hex[:10]; network='mc4-test-'+key; fixture='mc4-fixture-'+key
    base='http://mc4-fixture:8080'; results=[]
    config=json.loads(docker('image','inspect',args.image))[0]
    assert config['Architecture']=='amd64',config['Architecture']
    assert not config['Config'].get('Entrypoint'),config['Config'].get('Entrypoint')
    try:
        with tempfile.TemporaryDirectory() as t:
            root=pathlib.Path(t); web=root/'web'; web.mkdir()
            for path,html in PAGES.items(): (web/path).write_text(html,encoding='utf-8')
            docker('network','create','--internal',network)
            docker('run','-d','--name',fixture,'--network',network,'--network-alias','mc4-fixture','-v',f'{web}:/fixtures:ro',args.image,'python3','-m','http.server','8080','--bind','0.0.0.0','--directory','/fixtures')
            for _ in range(20):
                try:
                    docker('exec',fixture,'python3','-c','import urllib.request; urllib.request.urlopen("http://127.0.0.1:8080/index.html",timeout=1).read()',timeout=5); break
                except RuntimeError: time.sleep(.5)
            else: raise RuntimeError('fixture did not start')
            for ident,question,path,answer,source in CASES:
                name=f'{fixture}-{ident}'; start=time.monotonic()
                want={'answer':answer,'source_urls':[base+'/'+source] if source else []}
                try:
                    docker('create','--name',name,'--network',network,args.image,'python3','/app/app.py','--find-id',ident,'--description',question,'--url',base+'/'+path)
                    stdout=docker('start','-a',name,timeout=45)
                    status=docker('inspect','--format','{{.State.ExitCode}}',name)
                    assert status=='0',f'exit={status}'
                    out=root/ident; out.mkdir()
                    docker('cp',f'{name}:/app/output/.',str(out))
                    files=sorted(x.name for x in out.iterdir()); filename=ident+'_output.json'
                    assert files==[filename],f'wrong files: {files}'
                    actual=json.loads((out/filename).read_text(encoding='utf-8'))
                    assert actual==want,f'expected {want!r}; got {actual!r}; stdout={stdout!r}'
                    results.append({'id':ident,'passed':True,'seconds':round(time.monotonic()-start,3),'expected':want,'actual':actual})
                    print(f'{ident}: PASS',flush=True)
                except Exception as e:
                    results.append({'id':ident,'passed':False,'error':str(e),'expected':want})
                    print(f'{ident}: FAIL: {e}',flush=True)
                finally: subprocess.run(['docker','rm','-f',name],capture_output=True)
    finally:
        subprocess.run(['docker','rm','-f',fixture],capture_output=True)
        subprocess.run(['docker','network','rm',network],capture_output=True)
        pathlib.Path(args.report).write_text(json.dumps({'image_id':config['Id'],'image':args.image,'cases':results,'gpu_tested':False},indent=2),encoding='utf-8')
    assert len(results)==len(CASES) and all(x['passed'] for x in results),'Release gate failed; do not publish'
    print('10/10 FRESH-CONTAINER CONTRACT FIXTURES PASS (CPU; not official score)',flush=True)
if __name__=='__main__': main()
