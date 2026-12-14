"""Component tests and numerical attribution. No evaluator modifications or scored submissions."""
import sys,subprocess,time,traceback,os
from compare import root,src,mod,work,save,np,pd,json,cfg
from panel import load
first=next(iter(sorted((root/'research/results').glob('*-compare'))))
meta=json.loads((first/'components.json').read_text())
res={'source_run':first.name}
def check(key,fn):
    try: res[key]=fn()
    except Exception as exc:
        traceback.print_exc()
        res[key]={'error':type(exc).__name__}
def tests(files):
    t=time.monotonic()
    cmd=[sys.executable,'-m','pytest','-p','no:cacheprovider','-q','--tb=short',*[str(src/f) for f in files]]
    proc=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60)
    msg=proc.stdout.decode('utf8','replace')
    print(msg,flush=True)
    return dict(exit=proc.returncode,files=files,result=msg.strip().splitlines()[-1],seconds=round(time.monotonic()-t,3))
def design():
    sys.path.insert(0,str(src/'NovaHarness/src/rsi'))
    from minibatch import pool
    ids=['date','clock','memory','retry']
    rows=[sorted(pool.sample_quad(cfg['seed'],i,ids,[])) for i in range(32)]
    def matrix(r):return np.array([[int(k in x) for k in ids] for x in r])
    a=matrix(rows)
    assert (a.reshape(-1,4,4).sum(axis=1)==2).all()
    b=matrix([pool.sample_quad(cfg['seed'],i,ids,[],{'retry':['clock']}) for i in range(32)])
    assert (b[:,3]<=b[:,1]).all()
    return dict(members=ids,rows=rows,free_counts=a.sum(axis=0).tolist(),required_counts=b.sum(axis=0).tolist(),
                rank_intercept_and_main=int(np.linalg.matrix_rank(np.c_[np.ones(len(a)),a])))
def trajectory():
    sys.path[:0]=[str(root/'.lab/qa-pin'),str(src/'QuantaAlpha')]
    tr=mod('qa_trajectory','QuantaAlpha/quantaalpha/pipeline/evolution/trajectory.py')
    p=tr.TrajectoryPool(work/'trajectory.json')
    for year,b in meta['blocks'].items():
        p.add(tr.StrategyTrajectory('P01-'+year,0,int(year)-2023,tr.RoundPhase.ORIGINAL,
            hypothesis='5-session momentum, descriptive block '+year,backtest_metrics={'RankIC':b['rank_ic']}))
    q=tr.TrajectoryPool(work/'trajectory.json',fresh_start=False)
    assert len(q.get_all())==2
    return {t.trajectory_id:[t.get_primary_metric(),t.is_successful()] for t in q.get_all()}
def precision():
    c,o,_,_=load(work)
    ref=pd.read_csv(first/'daily.csv',index_col=0,parse_dates=True)
    v=mod('v2','Vibe-Trading/agent/src/factors/factor_analysis_core.py')
    def vals(dtype):
        a=c.astype(dtype);b=o.astype(dtype)
        return ((a/a.shift(5)-1).where(c.rolling(6,min_periods=6).count()==6).loc[ref.index],
                (b.shift(-2)/b.shift(-1)-1).loc[ref.index])
    x,y=vals('float64'); l,r=vals('float32')
    def count(a,b):return int(((a-b).abs()>1e-12).sum())
    assert (work/'inputs.json').read_bytes()==(first/'inputs.json').read_bytes()
    f=v.compute_ic_series(l,r)
    a,b=v.compute_ic_series(l,y),v.compute_ic_series(x,r)
    return {'float32_mismatch_vs_qlib':count(f,ref.qlib_rank),
            'float32_signal_only_vs_oracle':count(a,ref.oracle),'float32_label_only_vs_oracle':count(b,ref.oracle),
            'both_vs_oracle':count(f,ref.oracle),'last_valid_before_end':int((c.apply(lambda s:s.last_valid_index())<c.index[-1]).sum()),
            'missing_over20':int((c.isna().sum()>20).sum())}
check('nova',design)
check('trajectory',trajectory)
check('precision',precision)
check('qbench',lambda:tests(['QBench/tests/test_evaluators.py','QBench/tests/test_orchestrator_gates.py']))
check('vibe',lambda:tests(['Vibe-Trading/agent/tests/factors/test_factor_analysis_core.py']))
save('probes.json',res)
if any('error' in v or v.get('exit') for v in res.values() if isinstance(v,dict)):sys.exit(1)
