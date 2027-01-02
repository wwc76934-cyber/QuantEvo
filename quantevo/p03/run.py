"""P03 only: freeze, run Pi via private Docker networks, then grade outside each session."""
import concurrent.futures as cf
import hashlib
import json
import os
import random
import secrets
import shutil
import subprocess
import sys
import time
from . import ROOT,OUT,LAB,HERE,save,read,digest
from .judge import grade,VISIBLE
from quantevo.runners.common import hardening,run_container,utc
from quantevo.trace.normalize import pi_steps,pi_summary
from quantevo.secrets import load_llm_secret

C=read(ROOT/'configs/p03.json')
PI=ROOT/'agents/pi'
H=ROOT/'agents/p03'
GW='qe-p03-gateway'
BOOK=LAB/'ledger'
TICKETS=LAB/'tickets'
FREEZE=OUT/'freeze.json'
SLICE=LAB/'slice'
def docker(*args,env=None):
    return subprocess.check_output(['docker',*args],env=env,text=True).strip()

def schedule():
    rng=random.Random(C['seed'])
    plan=[('smoke','surge','H0'),('discovery','open','H0')]
    for n in range(3):
        block=[(f'screen{n}', 'vol', arm) for arm in ['H0','H2','H3','H23']]
        rng.shuffle(block)
        plan.extend(block)
    for n in range(3):
        block=[(f'check{n}','amount',arm) for arm in ['H0','H3']]
        rng.shuffle(block)
        plan.extend(block)
    return plan

def manifest():
    paths=[ROOT/'configs/p03.json',ROOT/'configs/gateway.json',PI/'extensions/qe-harness.ts',
           ROOT/'quantevo/tools/research.py',ROOT/'quantevo/runners/common.py',OUT/'data.json',
           ROOT/'quantevo/trace/normalize.py',VISIBLE/'panel.parquet',SLICE/'panel.parquet']
    for folder in [PI/'agent-dir',H,HERE,ROOT/'quantevo/gateway']:
        paths.extend(x for x in folder.iterdir() if x.is_file())
    return {'revision':'R2','files':{p.relative_to(ROOT).as_posix():digest(p) for p in sorted(paths)},
            'model':C['model'],'images':[C['pi'],C['gateway']], 'schedule':[list(x) for x in schedule()],
            'provider':'SiliconFlow','pi':'1.10.0','memory':'fresh','tools':['bash','read','edit','write'],
            'skills':[],'system':'image default','temperature':0.5,'cutoffs':'3 fresh host random draws without replacement from [75,n-2] per execution',
            'p02':'026ef276fce70debb1bec4702fcf29ba4a67a859'}

def freeze():
    import pandas as pd
    if FREEZE.exists():raise RuntimeError('already frozen')
    SLICE.mkdir(exist_ok=True,parents=True)
    p=pd.read_parquet(VISIBLE/'panel.parquet')
    p.loc[p.date>='2022-01-01'].reset_index(drop=True).to_parquet(SLICE/'panel.parquet',index=False)
    save(FREEZE,manifest())

def start():
    if manifest()!=read(FREEZE):raise RuntimeError('freeze mismatch')
    BOOK.mkdir(exist_ok=True,parents=True)
    TICKETS.mkdir(exist_ok=True,parents=True)
    prior=sum(json.loads(x)['cost_cny'] for x in (ROOT/'.lab/ledger/ledger.jsonl').read_text().splitlines())
    cfg=read(ROOT/'configs/gateway.json')
    cfg.update(prior=prior,global_cap_cny=min(20,40-prior),allowed_models=[C['model']],strict=C['strict'],
               max_tokens_cap=C['strict']['output'],upstream_timeout_s=110,
               per_run_default=C['strict']['run'],per_run_overrides={})
    save(LAB/'gateway.json',cfg)
    env=dict(os.environ,**load_llm_secret())
    docker('run','-d','--rm','--name',GW,'--memory','256m','--cpus','1',
           '-e','LLM_API_KEY','-e','LLM_BASE_URL','-v',f'{ROOT/"quantevo/gateway"}:/app:ro',
           '-v',f'{TICKETS}:/tickets:ro','-v',f'{LAB/"gateway.json"}:/config/gateway.json:ro',
           '-v',f'{BOOK}:/ledger',C['gateway'],'python','/app/server.py',env=env)
    time.sleep(2)
    print(docker('logs',GW),flush=True)

def one(entry):
    block,key,arm=entry
    run='-'.join(['r2',block,key,arm,secrets.token_hex(4)])
    print('begin',run,utc(),flush=True)
    base=LAB/'runs'/run
    out=OUT/'runs'/run
    ws,trace,ad=base/'workspace',base/'trace',base/'agent'
    for d in (ws,trace): d.mkdir(parents=True)
    shutil.copytree(PI/'agent-dir',ad)
    task=C['tasks'][key]
    prompt=task['goal']+'\nAssigned direction: '+str(task['direction'])+'\n'+(H/'base.md').read_text('utf8')
    extra=[]
    if arm in ('H2','H23'):
        prompt+='\nOptional tool: python /check.py tests your factor.py for index and prefix consistency before submission.'
        extra=['-v',f'{H/"H2.py"}:/check.py:ro']
    if arm in ('H3','H23'): prompt+='\n'+(H/'H3.md').read_text()
    meta=dict(id=run,block=block,task=key,arm=arm,start=utc(),freeze=digest(FREEZE),prompt=prompt,status='starting')
    save(out/'run.json',meta)
    token='qe-'+secrets.token_hex(32)
    ticket=TICKETS/hashlib.sha256(('Bearer '+token).encode()).hexdigest()
    net='qep-'+run.lower()
    docker('network','create','--internal',net)
    try:
        docker('network','connect','--alias','qe-gateway',net,GW)
        save(ticket,dict(run=run,task=key,deadline=time.time()+C['wall']))
        args=['--network',net,*hardening(),'-e','QE_RUN_KEY='+token,'-e','QE_DATA=/data','-e','HOME=/home/agent',
              '-e',f'QE_WALL_BUDGET_S={C["wall"]}','-e',f'QE_BASH_TIMEOUT_S={C["bash"]}',
              '-v',f'{H/"evaluate.py"}:/evaluate.py:ro',
              '-v',f'{SLICE}:/data:ro','-v',f'{ROOT/"quantevo/tools"}:/opt/quantevo/quantevo/tools:ro',
              '-v',f'{PI/"extensions"}:/opt/ext:ro','-v',f'{ws}:/workspace','-v',f'{trace}:/trace',
              '-v',f'{ad}:/home/agent/.pi/agent',*extra,C['pi'],'pi','--mode','json','--session-dir','/trace/sessions',
              '--provider','qe','--model',C['model'],'--tools','read,bash,edit,write','-ns','-nc','--no-mcp',
              '--offline','-e','/opt/ext/qe-harness.ts',prompt]
        rc,timeout,seconds=run_container(args,net,trace/'events.jsonl',trace/'stderr.log',C['wall'])
    finally:
        ticket.unlink(missing_ok=True)
        docker('network','disconnect',net,GW)
        docker('network','rm',net)
    time.sleep(1)
    rows=[json.loads(x) for x in (BOOK/'ledger.jsonl').read_text().splitlines() if json.loads(x)['run']==run] if (BOOK/'ledger.jsonl').exists() else []
    status='timeout' if timeout else 'infra' if not rows or any(r['status']!=200 and 'refused' not in r for r in rows) else 'agent_error' if rc else 'finished'
    sessions=list(trace.rglob('*.jsonl'))
    sess=next((s for s in sessions if s.name!='events.jsonl'),None)
    steps=pi_steps(sess) if sess else []
    errors=pi_summary(steps)['errors']
    if status=='finished' and any('circuit breaker' in e for e in errors):status='infra'
    if status=='finished' and any('budget' in e or 'cap reached' in e for e in errors):status='limit'
    meta.update(status=status,end=utc(),wall=seconds,rc=rc,calls=len(rows),cost=sum(r['cost_cny'] for r in rows),
                tokens=sum(r['total_tokens'] for r in rows),trace=pi_summary(steps),delivered=all((ws/f).is_file() for f in ['factor.py','report.md','claims.json']))
    save(out/'run.json',meta)
    save(out/'usage.json',rows)
    # Keep full untrusted sessions and bodies local. Publish only event metadata and reviewed text.
    save(out/'events.json',[{k:v for k,v in s.items() if k in ('i','ts','kind','tool','id','ok')} for s in steps])
    for f in ['factor.py','claims.json','report.md','notes.md']:
        x=ws/f
        if x.is_file() and not x.is_symlink() and x.stat().st_size<50000 and token.encode() not in x.read_bytes():
            (out/f).write_bytes(x.read_bytes())
    print(run,status,seconds,meta['cost'],meta['delivered'],flush=True)
    return status

def main():
    op=sys.argv[1]
    if op=='freeze':return freeze()
    if op=='grade':
        if manifest()!=read(FREEZE):raise RuntimeError('freeze mismatch')
        for d in sorted((OUT/'runs').iterdir()):
            if read(d/'run.json')['freeze']!=digest(FREEZE):continue
            if (d/'grade.json').exists() or read(d/'run.json')['status']=='starting':continue
            g=grade(d,C['tasks'][read(d/'run.json')['task']])
            save(d/'grade.json',g)
            print(d.name,g,flush=True)
        return
    start()
    try:
        with cf.ThreadPoolExecutor(4) as pool:
            items=iter(schedule()[int(op):int(sys.argv[2])])
            pending={pool.submit(one,x) for x in [next(items,None) for _ in range(4)] if x}
            while pending:
                done,pending=cf.wait(pending,return_when=cf.FIRST_COMPLETED)
                if 'infra' in [x.result() for x in done]:break
                for _ in done:
                    if x:=next(items,None):pending.add(pool.submit(one,x))
    finally:
        docker('stop',GW)

if __name__=='__main__': main()
