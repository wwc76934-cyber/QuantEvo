"""Round-trip a real Qlib run through RD-Agent's unmodified read_exp_res template."""
import shutil,subprocess
from compare import src,root,work,sys,json,pd,save,np,mod
import qlib
from qlib.workflow import R
first=next(iter(sorted((root/'research/results').glob('*-compare'))))
metrics=json.loads((first/'feedback.json').read_text())['input']
frame=pd.read_csv(first/'diagnostic.csv',index_col=0,parse_dates=True)
qlib.init()
with R.start(experiment_name='p01-diagnostic'):
    recorder=R.get_recorder()
    recorder.log_metrics(**metrics)
    recorder.save_objects(artifact_path='portfolio_analysis',**{'report_normal_1day.pkl':frame})
script=src/'RD-Agent/rdagent/scenarios/qlib/experiment/factor_template/read_exp_res.py'
shutil.copyfile(script,'read_exp_res.py')
subprocess.run([sys.executable,'read_exp_res.py'],check=True,timeout=75)
r=pd.read_csv('qlib_res.csv',index_col=0).iloc[:,0]
np.testing.assert_allclose(r.reindex(metrics).values,list(metrics.values()),atol=1e-12)
pd.testing.assert_frame_equal(pd.read_parquet('ret.parquet'),frame)
from types import SimpleNamespace
rd=mod('rd','RD-Agent/rdagent/scenarios/qlib/proposal/bandit.py')
result=rd.extract_metrics_from_experiment(SimpleNamespace(result=r))
save('record.json',dict(recorder=recorder.id,metrics=len(r),report_rows=len(frame),parsed=vars(result)))
