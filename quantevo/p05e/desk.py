"""Offline Pi workbench. External operator file queue, no cloud credentials or network."""
import argparse
import hashlib
import json
import os
from contextlib import contextmanager
from pathlib import Path
import re
import secrets
import subprocess
import time

from quantevo.p05b.research_service import TrustedResearchServiceB, PANEL_FIELDS
from quantevo.p05c.memory_v2 import DualMemoryStore
from quantevo.p05c.workspace_v2 import snapshot_digest
from . import D0, LAB, OUT, PANEL, PLAN, ROOT, save, read, digest, fingerprint
from .delivery import project

HERE = Path(__file__).parent
IMAGE = read(ROOT/'configs/p05c.json')['pi_image']


def atomic(path, obj):
    tmp = path.with_suffix('.new')
    save(tmp,obj)
    tmp.replace(path)


def folder(name):
    if not re.fullmatch('[a-zA-Z0-9_-]{1,60}',name):
        raise ValueError('invalid work id')
    return LAB/'work'/name


def prepare(name,question,arm='B1'):
    root=folder(name)
    root.mkdir(exist_ok=False,parents=True)
    for part in ['workspace','trace','config','requests','answers','receipts']:
        (root/part).mkdir()
    config=root/'config'
    spec=read(ROOT/'agents/pi/agent-dir/models.json')['providers']['qe']
    spec.update(baseUrl='http://127.0.0.1:8199/v1',apiKey='offline',authHeader=False)
    spec['models'][0].update(id='local-replay',name='local-replay',
        samplingParams={'temperature':PLAN['pilot']['temperature']},cost=dict(input=0,output=0,cacheRead=0,cacheWrite=0))
    save(config/'models.json',dict(providers=dict(qe=spec)))
    save(config/'schema.json',dict(fields=list(PANEL_FIELDS),period='2009-2025',market='dynamic CSI500'))
    prompt=question+'\nUse /data/schema.json. Write factor.py with compute(data) returning a dates by securities DataFrame. Use python3 /evaluate.py --hypothesis TEXT and python3 /tools/backtest.py --label TEXT. Use +1 only. Encode the chosen sign in the code. Save notes.md, claims.json and report.md. Use historical data only.'
    if arm!='B0':
        prompt+='\n'+(D0/'base.md').read_text('utf8')
        for p in sorted((D0/'skills').glob('*.md')):
            prompt+='\n'+p.read_text('utf8')
        (config/'ext.ts').write_bytes((D0/'extensions/qe-harness-p05c.ts').read_bytes())
    (config/'prompt').write_text(prompt,encoding='utf8')
    atomic(root/'state.json',dict(run=name,arm=arm,question=question,status='ready',calls=0,
        limit=PLAN['pilot']['calls'],cny=0,remaining_cny=0,tools=[],config=snapshot_digest(config)))
    (root/'key').write_bytes(secrets.token_bytes(32))
    return root


def command(root):
    mounts = {'/config':root/'config','/trace':root/'trace','/workspace':root/'workspace',
              '/data/schema.json':root/'config/schema.json','/bridge.py':HERE/'bridge.py',
              '/evaluate.py':HERE/'tool.py','/tools/backtest.py':HERE/'tool.py','/tools/kb_query.py':HERE/'tool.py'}
    args=['docker','run','--rm','--pull=never','-i','--network','none','--read-only','--cap-drop','ALL',
          '--security-opt','no-new-privileges','--memory','1g','--pids-limit','96','--cpus','2',
          '--tmpfs','/tmp:size=160m','--log-driver','none','-e','HOME=/tmp/home','-e','QE_BASH_TIMEOUT_S=240',
          '-e','QE_CALL_BUDGET=24','-e','QE_WALL_BUDGET_S=1200']
    for dest,p in mounts.items():
        args+=['-v',str(p.resolve())+':'+dest+('' if dest in ('/trace','/workspace') else ':ro')]
    return args+[IMAGE,'python3','-u','/bridge.py']


def service(key,root):
    import pandas as pd
    sha=digest(PANEL)
    if sha!=read(ROOT/'experiments/p05a/finance-plan.json')['snapshot']:
        raise ValueError('panel drift')
    return TrustedResearchServiceB(pd.read_parquet(PANEL),sha,panel_kind='real_16y',
        secret_key=key,kb=DualMemoryStore(root/'memory'),receipt_ttl_s=7200)


def checkpoint(root,state):
    state['snapshot']=snapshot_digest(root/'workspace')
    state['history']=snapshot_digest(root/'trace')
    atomic(root/'state.json',state)


@contextmanager
def exclusive(root):
    # The OS releases the lock even after a crash.
    with (root/'lock').open('a+b') as f:
        f.seek(0)
        if os.name=='nt':
            import msvcrt
            msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield


def operate(root,fixture=None):
    with exclusive(root):
        return _operate(root,fixture)


def _operate(root,fixture):
    s=read(root/'state.json')
    if s['status'] not in ('ready','interrupted') or s['calls']>=s['limit']:
        raise ValueError('no fresh or resumable work')
    if s['config']!=snapshot_digest(root/'config'):
        raise ValueError('configuration changed')
    if 'snapshot' in s and (s['snapshot']!=snapshot_digest(root/'workspace') or s['history']!=snapshot_digest(root/'trace')):
        raise ValueError('workspace drift')
    key=(root/'key').read_bytes()
    issued={t['source']:t['code'] for t in s['tools'] if 'source' in t}
    seen={k:tuple(v) for k,v in s.get('nonces',{}).items()}
    svc=None
    s['status']='running'
    atomic(root/'state.json',s)
    start=time.monotonic()
    p=subprocess.Popen(command(root),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=(root/'stderr').open('ab'))
    try:
        for line in p.stdout:
            endpoint,body=json.loads(line)
            if endpoint=='/v1/chat/completions':
                if s['calls']>=s['limit'] or s.get('elapsed',0)+time.monotonic()-start>=PLAN['pilot']['seconds']:
                    s['status']='exhausted'
                    answer=dict(interrupt=True)
                else:
                    clean,evidence=project(body,key,s['run'],'open',seen,issued,digest=s['arm'] in ('B1','S'))
                    s['nonces']=seen
                    s['calls']+=1
                    n=s['calls']
                    req=root/'requests'/f'{n}.json'
                    atomic(req,clean)
                    received=read(req)
                    for ident,item in evidence.items():
                        message=next(m for m in received['messages'] if m.get('tool_call_id')==ident)
                        assert json.loads(message['content'])['verified_summary']==item
                    entry=dict(call=n,request=fingerprint(received),summaries=list(evidence.values()),
                               tools=[m.get('tool_call_id') for m in received['messages'] if m['role']=='tool'])
                    s.setdefault('delivery',[]).append(entry)
                    s['status']='awaiting_local_decision'
                    atomic(root/'state.json',s)
                    print('decision',n,'verified',len(evidence),flush=True)
                    dest=root/'answers'/f'{n}.json'
                    if fixture is not None:
                        answer=fixture(n,received)
                        atomic(dest,answer)
                    else:
                        while not dest.exists() and s.get('elapsed',0)+time.monotonic()-start<PLAN['pilot']['seconds']:
                            time.sleep(.35)
                        answer=read(dest) if dest.exists() else dict(interrupt=True)
                    s['status']='running'
                    if 'name' in answer:
                        answer['id']='localcall'+str(n)
                    entry['action']=answer.get('name','interrupt' if answer.get('interrupt') else 'response')
                    atomic(root/'state.json',s)
            elif endpoint=='/kb_query':
                if s['arm']=='B0':
                    answer=dict(error='memory not enabled')
                else:
                    answer=DualMemoryStore(root/'memory').search(body['query'],category='financial',top_k=2)
            elif endpoint=='/backtest' and fixture is not None and body.get('label')=='inject_failure':
                answer=dict(error='backtest unavailable in injected fault')
            elif endpoint in ('/evaluate','/backtest'):
                if len(s['tools'])>=16 or len(body['code'])>30000 or body['direction']!=1:
                    raise ValueError('tool scope')
                code=body['code'].encode()
                sha=hashlib.sha256(code).hexdigest()
                exp='exp'+str(len(s['tools'])+1)
                if not code.strip():
                    answer=dict(error='empty factor')
                else:
                    begin=time.monotonic()
                    if svc is None:
                        svc=service(key,root)
                        svc._query_counts[s['run']]=len(s['tools'])
                    fn=svc.evaluate_and_sign if endpoint=='/evaluate' else svc.backtest_and_sign
                    answer=fn(code_bytes=code,experiment_id=exp,run_id=s['run'],task_id='open',direction=body['direction'])
                    source=fingerprint(answer)
                    issued[source]=sha
                    save(root/'receipts'/(exp+'.json'),answer)
                    (root/'receipts'/(exp+'.py')).write_bytes(code)
                    s['tools'].append(dict(name=endpoint,experiment=exp,code=sha,status=answer['status'],
                        source=source,seconds=round(time.monotonic()-begin,3),hypothesis=body['hypothesis'],label=body['label'],
                        direction=body['direction']))
                    atomic(root/'state.json',s)
            else:
                raise PermissionError('unknown tool')
            p.stdin.write((json.dumps(answer)+'\n').encode())
            p.stdin.flush()
        rc=p.wait(timeout=20)
        if s['status']!='exhausted':
            s['status']='interrupted' if rc or not (root/'workspace/report.md').is_file() else 'report_available'
    finally:
        if p.poll() is None:
            p.stdin.close()
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                p.kill()
        if s['status'] in ('running','awaiting_local_decision'):
            s['status']='interrupted'
        s['elapsed']=s.get('elapsed',0)+round(time.monotonic()-start,2)
        checkpoint(root,s)
    print(s['status'],s['calls'],flush=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['start','resume','status','answer','assets','follow','report','request'])
    parser.add_argument('name')
    parser.add_argument('--question',default=PLAN['questions']['open'])
    parser.add_argument('--arm',choices=['B0','B1','B3','S'],default='B1')
    args=parser.parse_args()
    root=folder(args.name)
    if args.action=='start':
        return operate(prepare(args.name,args.question,args.arm))
    s=read(root/'state.json')
    if args.action=='request':
        if s['status']!='awaiting_local_decision':
            raise ValueError('no pending request')
        return print(json.dumps(read(root/'requests'/f"{s['calls']}.json")['messages'][-1],ensure_ascii=False))
    if args.action=='report':
        return print((root/'workspace/report.md').read_text('utf8'))
    if args.action=='follow':
        if s['status']!='report_available' or args.question==PLAN['questions']['open']:
            raise ValueError('provide a new question for a completed session')
        if snapshot_digest(root/'workspace')!=s['snapshot']:
            raise ValueError('workspace drift')
        follow=prepare(args.name+'-'+secrets.token_hex(3),args.question,s['arm'])
        print('follow-up:',follow.name,flush=True)
        prior=follow/'workspace/prior'
        prior.mkdir()
        for name in ['factor.py','notes.md','report.md','claims.json']:
            source=root/'workspace'/name
            if source.is_file() and not source.is_symlink():
                (prior/name).write_bytes(source.read_bytes())
        child=read(follow/'state.json')
        child.update(parent=args.name,prior=s['snapshot'])
        atomic(follow/'state.json',child)
        return operate(follow)
    if args.action=='resume':
        return operate(root)
    if args.action=='answer':
        import sys
        if s['status']!='awaiting_local_decision':
            raise ValueError('no pending request')
        path=root/'answers'/f"{s['calls']}.json"
        if path.exists():
            raise ValueError('already answered')
        return atomic(path,json.load(sys.stdin))
    if args.action=='assets':
        for path in sorted((root/'workspace').rglob('*')):
            if path.is_file():
                print(path.relative_to(root/'workspace'))
        return
    print(json.dumps({k:v for k,v in s.items() if k not in ('delivery','nonces')},ensure_ascii=False))
    notes=root/'workspace/notes.md'
    if notes.is_file() and not notes.is_symlink():
        print(notes.read_text('utf8')[-1600:])
    if s.get('delivery'):
        print(s['delivery'][-1])


if __name__=='__main__':
    main()
