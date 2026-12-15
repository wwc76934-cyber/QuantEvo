"""Load the production Pi prompt and extension with no internet and no paid token.
Local sink closes at request capture. Never interprets a response as a research result.
"""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile
from unittest.mock import patch,Mock
from quantevo.p04 import adapter
from . import AGENTS_H0,LAB,OUT,ROOT,config,save,read
from .gates import preflight

SINK=r"""
import http.server,subprocess,json,sys,hashlib,os
assert os.getuid()!=0
class Capture(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        data=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        msg=next(m["content"] for m in data["messages"] if m["role"]=="user")
        if isinstance(msg,list):
            msg="".join(m.get("text","") for m in msg)
        tools={t["function"]["name"]:t["function"]["description"] for t in data["tools"]}
        print(json.dumps(dict(model=data["model"],user_hash=hashlib.sha256(msg.encode()).hexdigest(),
             tools=sorted(tools),extension="Commands without a timeout" in tools["bash"])),flush=True)
        self.send_error(403)
s=http.server.HTTPServer(("127.0.0.1",8123),Capture)
s.timeout=20
p=subprocess.Popen(sys.argv[1:],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    s.handle_request()
finally:
    p.terminate()
    p.wait(timeout=4)
"""


class Captured(Exception):
    pass


def inspect(root,key,task_id):
    from .screen import OPEN
    c=config(key)
    c['tasks'][OPEN['id']]=OPEN
    receipt={}
    with tempfile.TemporaryDirectory(dir=LAB) as temp:
        folder=Path(temp)
        def capture(args,*ignored):
            # Replace only network destination. Use adapter's actual mounts and Pi command.
            ad=next(folder.glob('*/agent/models.json'))
            spec=read(ad)
            spec['providers']['qe']['baseUrl']='http://127.0.0.1:8123/v1'
            save(ad,spec)
            i=args.index(c['pi_image'])
            cmd=['docker','run','--rm','--network','none','--log-driver','none',*args[2:i],
                 args[i],'python','-IBc',SINK,*args[i+1:]]
            result=subprocess.run(cmd,timeout=35,capture_output=True,check=True)
            r=json.loads(result.stdout)
            prompt=args[-1]
            parts=[(root/'base.md').read_text('utf8')]
            parts.extend(p.read_text('utf8').strip() for p in (root/'skills').glob('*.md')
                if 'no extra heuristic rules beyond' not in p.read_text('utf8'))
            digest=hashlib.sha256(prompt.encode()).hexdigest()
            receipt.update(r,task=task_id,expected_hash=digest,
                passed=r['user_hash']==digest and r['model']==c['model'] and r['extension']
                  and all(x in prompt for x in parts) and set(r['tools'])=={'read','bash','edit','write'})
            raise Captured()
        with patch.object(adapter,'_docker'),patch.object(adapter,'run_container',capture):
            try:
                adapter.run_pi_harness_session(cfg=c,harness_dir=root,task=c['tasks'][task_id],
                    block_id='offline',arm_name='probe',on_switches=[],gateway_container='none',
                    gateway_rt=Mock(),out_runs_dir=folder,lab_runs_dir=folder,probe_store=None)
            except Captured:
                return receipt
        raise RuntimeError('no Pi request')


def probe(path,key):
    if path=='H0':
        root=AGENTS_H0
        checks={}
    else:
        record=read(OUT/'candidates'/path/'candidate.json')
        root=ROOT/record['candidate_dir']/'files'
        review=read(OUT/'reviews'/(path+'.json'))
        checks=preflight(record,review['verified'] and review['hash']==record['candidate_harness_hash'])
        if not checks['ready_for_runtime_probe'] or not review['semantic_pass']:
            raise ValueError('preflight failed')
    from .screen import TASKS
    results=[inspect(root,key,t) for t in TASKS]
    save(OUT/'reach'/(path+'-'+key+'.json'),dict(offline=True,checks=checks,requests=results,
        passed=all(x['passed'] for x in results)))
    print(results)


if __name__=='__main__':
    probe(*sys.argv[1:])
