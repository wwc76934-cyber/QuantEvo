"""Same-host timings. Profile only the first complete measurement."""
import sys, time, psutil, secrets, gc, subprocess, cProfile, pstats, json
from . import *
from quantevo.p05g.runtime import _init_trusted_service_g,load_cfg
from quantevo.p03.judge import IMAGE


def bench(mode):
    root=LAB/('benchmark-'+mode)
    root.mkdir(exist_ok=True,parents=True)
    out={}
    proc=psutil.Process()
    def measure(label,fn,profile=False):
        start=time.perf_counter()
        pr=cProfile.Profile()
        value=pr.runcall(fn) if profile else fn()
        secs=time.perf_counter()-start
        entry=dict(seconds=round(secs,4),peak_host_mb=round(proc.memory_info().peak_wset/2**20,2))
        if profile:
            stats=pstats.Stats(pr).stats
            entry['cumulative_s']={f'{Path(k[0]).name}:{k[2]}:{k[1]}':round(v[3],4)
              for k,v in sorted(stats.items(),key=lambda kv:-kv[1][3]) if v[3]>.025 and k[2] in
              ('read_parquet','physical','_rank_ic_series','run_isolated_factor_worker','_cross_sectional_ols_residual',
               'run_minimal_strategy_backtest','run_v2_backtest','_sign','corrwith','rank','load_v2_extended_panel',
               'evaluate_signal_ic_v2','__init__','dumps','lstsq','decompress','_ols','load','worker','_rank')}
        out[label]=entry
        print(label,secs,flush=True)
        save(OUT/(mode+'.json'),out)
        return value
    from pathlib import Path
    for name,args in [('container',['true']),('python',['python','-IB','-c','pass']),('imports',['python','-IB','-c','import pandas,numpy'])]:
        measure(name,lambda:subprocess.run(['docker','run','--rm','--network','none','--read-only','--cap-drop','ALL',IMAGE,*args],check=True))
    state=read(DEMO/'state.json')
    init=_init_trusted_service_g
    if mode=='fast':
        from .speed import init
    svc=measure('init',lambda:init(secrets.token_bytes(32),root,load_cfg(),state),True)
    for i,p in enumerate([DEMO/'receipts/exp1.py',DEMO/'receipts/exp3.py',SHAM/'receipts/exp6.py',DEMO/'receipts/exp1.py']):
        code=p.read_bytes()
        for label,fn in [('eval',svc.evaluate_and_sign),('bt',svc.backtest_and_sign)]:
            if label=='bt' and i not in (0,3):continue
            r=measure(label+str(i),lambda:fn(code_bytes=code,experiment_id=label+str(i),run_id=root.name,task_id='bench'),i==0)
            out[label+str(i)].update(code=digest(p),result={k:r.get(k) for k in ('status','causality','statistics','backtest','error')},reuse=r.get('reuse',False))
            if r['status']!='ok':print(r.get('error','unknown')[:80],flush=True)
            measure('json_'+label+str(i),lambda:json.dumps(r))
            measure('gc_'+label+str(i),gc.collect)
            if hasattr(svc,'timings'):
                out['worker_breakdown']=svc.timings
                save(OUT/(mode+'.json'),out)
if __name__=='__main__':
    bench(sys.argv[1])
