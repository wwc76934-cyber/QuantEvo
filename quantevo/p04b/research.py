"""One provider model per process. Isolated paired Pi sessions with shared probes."""
import concurrent.futures as cf
from contextlib import contextmanager
from contextlib import nullcontext
import secrets
import subprocess
import sys
from scripts.p04_rsi_loop import HostGatewayHandle,_start_docker_gateway
from quantevo.p04.adapter import run_pi_harness_session
from quantevo.p04.judge import BlockProbeStore
from quantevo.p04.proposer import pack_harness_dir
from quantevo.p04.nova_bridge import verify_upstream
from quantevo.secrets import load_llm_secret
from . import *


def freeze():
    verify_upstream()
    parent=pack_harness_dir(AGENTS_H0)[1]
    if parent!=CFG['parent']:
        raise ValueError('parent mismatch')
    paths=[ROOT/'configs/p04b.json',ROOT/'configs/p04.json',ROOT/'agents/pi/agent-dir/models.json',
           ROOT/'scripts/p04_rsi_loop.py',LAB_ROOT/'p03/slice/panel.parquet',ROOT/'quantevo/p03/worker.py',
           ROOT/'quantevo/p03/judge.py',ROOT/'quantevo/tools/research.py',ROOT/'quantevo/trace/normalize.py']
    for pkg,files in [('p04','gateway_book gateway_server adapter judge diagnostics trajectory'),
                      ('p04b','__init__ evidence research')]:
        paths.extend(ROOT/'quantevo'/pkg/(k+'.py') for k in files.split())
    obj=dict(parent=parent,hashes={p.relative_to(ROOT).as_posix():digest(p) for p in paths},
             plan='R3 minimized Pi output. H0 M1/M0 at 14. M1 at 24. M2 excluded by conservative reservation. Keep every draw.',
             admission='two complete randomized blocks minimum, improvement in target, no regression, <=1.25x cost, trigger required. No blind custody: shadow only.')
    p=OUT/'freeze-r3.json'
    if not p.exists():
        save(p,obj)
    if read(p)!=obj:
        raise ValueError('freeze mismatch')


@contextmanager
def gateway(c):
    secret=load_llm_secret()
    if secret['LLM_BASE_URL'].rstrip('/')!='https://api.siliconflow.cn/v1':
        raise ValueError('unexpected provider')
    name=_start_docker_gateway(c,BOOK,GRANTS,20,secret)
    try:
        gw=HostGatewayHandle('http://127.0.0.1:18085',BOOK,GRANTS)
        if gw.fatal_breaker():
            raise RuntimeError('fatal breaker')
        yield name,gw
    finally:
        subprocess.run(['docker','stop',name],check=True,stdout=subprocess.DEVNULL)


def launch(key,n,tasks,shared=None):
    freeze()
    c=config(key,n)
    if not any(read(f)['feedback_json'] and read(f)['function'] for f in (OUT/'smoke').glob('smoke-'+key+'*.json')):
        raise RuntimeError('missing smoke')
    with (nullcontext(shared) if shared else gateway(c)) as (name,gw):
        store=BlockProbeStore(LAB/'probes.json')
        import pandas as pd
        days=pd.read_parquet(LAB_ROOT/'p03/slice/panel.parquet',columns=['date']).date.nunique()
        for block,task,arm,hdir in tasks:
            store.get_or_create(block,int(days))
        def one(entry):
            block,task,arm,hdir=entry
            print('start',block,task,arm,flush=True)
            r=run_pi_harness_session(cfg=c,harness_dir=hdir,task=c['tasks'][task],block_id=block,arm_name=arm,
                 on_switches=[] if hdir==AGENTS_H0 else [hdir.parent.name],gateway_container=name,gateway_rt=gw,
                 out_runs_dir=OUT/'runs',lab_runs_dir=LAB/'runs',probe_store=store)
            print(r['run_id'],r['outcome_class']['category'],r['valid_complete'],r['cost_cny'],flush=True)
        with cf.ThreadPoolExecutor(1 if key=='M2' else 2) as ex:
            list(ex.map(one,tasks))


if __name__=='__main__':
    for arg in sys.argv[1:]:
        key,count=arg.split('-')
        launch(key,int(count),[('r3base'+count+'-'+task,task,key,AGENTS_H0) for task in ['amount_dev','open_pv_dev']])
