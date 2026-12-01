#!/usr/bin/env python3
"""Run inside a built container: verify HIP and real resident inference."""
import json,os,socket,sys,time,subprocess,tempfile
from pathlib import Path

def main():
    import torch
    assert torch.version.hip, 'not ROCm torch'
    assert torch.cuda.is_available(), 'AMD GPU not visible'
    print('GPU:',torch.cuda.get_device_name(0),'HIP:',torch.version.hip,flush=True)
    sock=os.getenv('WEB_SOCKET','/tmp/knight-web.sock'); deadline=time.monotonic()+300
    while time.monotonic()<deadline:
        try:
            with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
                s.settimeout(20); s.connect(sock)
                t=time.monotonic(); s.sendall((json.dumps({'question':'What is the support email?','blocks':[{'source':'support.html','title':'Support','heading':'Contact','text':'Support email: help@example.org'}]})+'\n').encode()); buf=b''
                while not buf.endswith(b'\n'):
                    chunk=s.recv(65536)
                    if not chunk: break
                    buf+=chunk
                r=json.loads(buf); assert r.get('answer')=='help@example.org' and r.get('blocks')==[0],r
                print('Resident model response:',r,'seconds:',round(time.monotonic()-t,2),flush=True); break
        except (FileNotFoundError,ConnectionRefusedError): time.sleep(2)
    else: raise RuntimeError('model server never became ready')
    with tempfile.TemporaryDirectory() as t:
        root=Path(t); (root/'corpus').mkdir(); (root/'corpus'/'support.html').write_text('<h1>Support</h1><p>Support email: help@example.org</p>'); out=root/'output'; start=time.monotonic()
        subprocess.run([sys.executable,'/app/app.py','--query','What is the support email?','--query-id','smoke','--corpus',str(root/'corpus'),'--output-dir',str(out),'--offline'],check=True,timeout=29)
        result=json.loads((out/'smoke_output.json').read_text()); assert result['answer']=='help@example.org' and result['citations']==['support.html'],result
        print('End-to-end seconds:',round(time.monotonic()-start,2)); print('GPU SMOKE PASS')
if __name__=='__main__': main()
