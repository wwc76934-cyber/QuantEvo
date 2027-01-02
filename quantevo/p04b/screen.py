"""Registered alternative open question and paired, fail-closed L1 scheduling."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
import random
import sys
import pandas as pd
from quantevo.p04.adapter import run_pi_harness_session
from quantevo.p04.judge import BlockProbeStore
from quantevo.p04.proposer import pack_harness_dir
from .research import freeze,gateway
from .gates import preflight
from . import OUT,LAB,LAB_ROOT,ROOT,AGENTS_H0,CFG,config,read,save,digest

OPEN=dict(id='open_liquidity_dev',type='open',kind='open',split='development',independent=False,direction=-1,
    goal='Open research: design and test your own daily measure of instability in trading liquidity from the member panel. Higher instability is hypothesized to predict LOWER five-day returns. Choose your own proxy and horizon for the signal. Before each evaluation record the hypothesis, expected sign and falsifier in notes.md. Explain alternative mechanisms and check whether extreme signals actually correspond to your economic interpretation. No post-hoc sign flips. Negative evidence is useful.')
TASKS=['amount_dev',OPEN['id']]


def plan(key,cid):
    rng=random.Random(CFG['seed'])
    batches=[]
    for i in range(2):
        tasks=TASKS.copy()
        rng.shuffle(tasks)
        for t in tasks:
            arms=['H0','CAND']
            rng.shuffle(arms)
            batches.append([['l1b'+str(i),t,a] for a in arms])
    return dict(research=key,candidate=cid,limit=14,open=OPEN,queue=batches,
        comparison='Two blocks, same role configuration, shared block probes, randomized launch within task. Incomplete or infrastructure pair: hold, no replacement.',
        eligibility='More valid complete runs and fewer target failures, no task regression, no extra invalid or fatal, negatives retained, cost ratio <=1.25, evidence of use required. No independent custody.',
        selection=digest(OUT/('replication-plan.json' if cid.startswith('reporting-') else 'selection.json')),
        base=digest(OUT/'freeze-r3.json'),
        review=digest(OUT/'reviews'/(cid+'.json')),reach=digest(OUT/'reach'/(cid+'-'+key+'.json')),
        code={p.name:digest(p) for p in [ROOT/'quantevo/p04/pool_admission.py',ROOT/'quantevo/p04b/screen.py']})


def execute(key,limit,cid=None,shared=None):
    freeze()
    c=config(key,limit)
    c['tasks'][OPEN['id']]=OPEN
    roots={'H0':AGENTS_H0}
    if cid:
        trial=plan(key,cid)
        if read(OUT/'trial-plan.json')!=trial or limit!=14:
            raise ValueError('plan mismatch')
        rec=read(OUT/'candidates'/cid/'candidate.json')
        review=read(OUT/'reviews'/(cid+'.json'))
        reach=read(OUT/'reach'/(cid+'-'+key+'.json'))
        if (not reach['passed'] or not review['verified'] or not review['semantic_pass'] or
            review['hash']!=rec['candidate_harness_hash'] or not preflight(rec,True)['ready_for_runtime_probe']
            or {r['task'] for r in reach['requests']}!=set(TASKS)):
            raise ValueError('three gates required')
        roots['CAND']=ROOT/rec['candidate_dir']/'files'
        batches=trial['queue']
    else:
        batches=[[('r3variant'+str(limit),t,key) for t in TASKS if limit==24 or t==OPEN['id']]]
        roots[key]=AGENTS_H0
    tasks=[x for b in batches for x in b]
    if any(any((OUT/'runs').glob('p04-'+b+'-'+t+'-'+a+'-*')) for b,t,a in tasks):
        raise RuntimeError('no replacement')
    store=BlockProbeStore(LAB/'probes.json')
    days=pd.read_parquet(LAB_ROOT/'p03/slice/panel.parquet',columns=['date']).date.nunique()
    for b,t,a in tasks:
        store.get_or_create(b,int(days))
    with (nullcontext(shared) if shared else gateway(c)) as (name,gw):
        def one(job):
            b,t,a=job
            if pack_harness_dir(roots[a])[1]!=(rec['candidate_harness_hash'] if a=='CAND' else CFG['parent']):
                raise RuntimeError('bundle drift')
            r=run_pi_harness_session(cfg=c,harness_dir=roots[a],task=c['tasks'][t],block_id=b,arm_name=a,
                on_switches=[cid] if a=='CAND' else [],gateway_container=name,gateway_rt=gw,
                out_runs_dir=OUT/'runs',lab_runs_dir=LAB/'runs',probe_store=store)
            print(r['run_id'],r['valid_complete'],r['cost_cny'],flush=True)
            return r['outcome_class']['is_infra_failure']
        with ThreadPoolExecutor(2) as pool:
            for batch in batches:
                if any(list(pool.map(one,batch))) or gw.fatal_breaker():
                    break


if __name__=='__main__':
    for arg in sys.argv[1:]:
        key,item=arg.split(':')
        if item=='study':
            from .roles import run
            freeze()
            with gateway(config(key,14)) as shared, ThreadPoolExecutor(2) as workers:
                base=workers.submit(execute,key,14,shared=shared)
                prop=workers.submit(run,key+':propose',shared)
                base.result()
                prop.result()
        elif item.startswith('plan-'):
            f=OUT/'trial-plan.json'
            if f.exists():
                raise FileExistsError(f)
            save(f,plan(key,item[5:]))
        elif item.isdigit():
            execute(key,int(item))
        else:
            execute(key,14,item)
