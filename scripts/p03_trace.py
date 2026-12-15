"""Project normalized tool actions, matched result IDs and summary statistics only."""
import hashlib
import json
import re
from quantevo.p03 import LAB,OUT,save,read
from quantevo.trace.normalize import pi_steps

SENSITIVE=re.compile(r'(?i)(?:sk-[a-z0-9]{16}|qe-[0-9a-f]{32}|bearer\s+\S+|LLM_API_KEY|\.env\b|[A-Z]:\\\\|\b(?:sh|sz)\d{6}\b)')


def project(folder):
    run=folder.name
    steps=pi_steps(next((LAB/'runs'/run).glob('trace/sessions/*.jsonl')))
    actions=[]
    results={x['id']:x for x in steps if x['kind']=='tool_result'}
    for s in steps:
        if s['kind']!='tool_call':
            continue
        try:
            args=json.loads(s['args'])
        except json.JSONDecodeError:
            args={}
        cmd=args.get('command','')
        path=s.get('path') or ''
        resp=results.get(s['id'],{})
        action=dict(i=s['i'],tool=s['tool'],path=path,result=resp.get('i'),ok=resp.get('ok'),
                    duration_ms=resp.get('duration_ms'),
                    args_excerpt_hash=hashlib.sha256(s['args'].encode()).hexdigest())
        if cmd:
            # Never copy stdout tables or long inline programs into a public trace.
            action['command']=cmd.strip().splitlines()[0][:150]
            if SENSITIVE.search(action['command']):
                action['command']='[withheld]'
            if re.search(r'python[3]?\s+/check\.py',cmd):
                action['selfcheck']=True
            if re.search(r'python[3]?\s+/evaluate\.py',cmd):
                action['evaluation']=True
                if resp.get('ok'):
                    action['statistics']=re.findall(r"'(days|mean|t10|p)': ([-0-9.e+]+)",resp['text'])[:4]
        if SENSITIVE.search(json.dumps(action)):
            raise ValueError(run)
        actions.append(action)
    save(folder/'actions.json',actions)
    # Auxiliary programs are untrusted text. Withhold programs mentioning specific securities.
    workspace=LAB/'runs'/run/'workspace'
    aux={}
    for p in sorted(workspace.glob('*.py')):
        if p.name=='factor.py' or p.is_symlink() or p.stat().st_size>50000:
            continue
        if not re.fullmatch(r'[a-zA-Z0-9_]+\.py',p.name):
            continue
        buf=p.read_bytes()
        ok=not SENSITIVE.search(buf.decode('utf8'))
        aux[p.name]=dict(sha256=hashlib.sha256(buf).hexdigest(),published=ok)
        if ok:
            target=folder/'auxiliary'/(p.name+'.txt')
            target.parent.mkdir(exist_ok=True)
            target.write_bytes(buf)
    if aux:
        save(folder/'auxiliary.json',aux)


if __name__=='__main__':
    for d in sorted((OUT/'runs').iterdir()):
        if read(d/'run.json')['status']!='starting':
            project(d)
