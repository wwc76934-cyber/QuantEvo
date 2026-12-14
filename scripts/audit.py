"""Bounded subprocess. Adds new runs only. No secrets propagated to workers."""
from pathlib import Path
import os,subprocess,sys,time,datetime,json,re
root=Path(__file__).resolve().parents[1]
cfg=json.loads((root/'configs/protocol.json').read_text())
budget=cfg['experiment_budget']
mode=sys.argv[1] if len(sys.argv)>1 else 'compare'
assert mode in ('compare','probes','record','labtest','coverage')
records=root/'research/traces'
previous=[json.loads(p.read_text()) for p in records.glob('*.json')]
remaining=budget['total_run_wall_cap_seconds']-sum(r['seconds'] for r in previous)
assert remaining>0 and (mode!='compare' or sum(r['mode']==mode for r in previous)<budget['max_panel_runs'])
run=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+mode
work=root/'.lab'/run
work.mkdir(parents=True)
env={k:v for k,v in os.environ.items() if k.upper() in ('SYSTEMROOT','WINDIR','PATH','COMSPEC','PATHEXT','NUMBER_OF_PROCESSORS','SYSTEMDRIVE')}
env.update({k:str(work) for k in ('USERPROFILE','HOME','TEMP','TMP','APPDATA','LOCALAPPDATA')})
env.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1',PYTHONUTF8='1',PYTHONNOUSERSITE='1',PYTHONHASHSEED='0')
t=time.monotonic()
try:
    p=subprocess.run([sys.executable,'-u',str(root/'research/experiments'/(mode+'.py'))],cwd=work,env=env,
        stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=min(remaining,budget['max_single_run_seconds']))
    code,stdout=p.returncode,p.stdout
except subprocess.TimeoutExpired as e:
    code,stdout=124,e.stdout or b''
s=stdout.decode('utf8','replace').replace(str(root),'<ROOT>')
s=re.sub(r'(?i)C:[\\/]Users[\\/][^\\/ \n]+','<USER>',s)
info=dict(run=run,mode=mode,exit=code,seconds=round(time.monotonic()-t,3),llm_calls=0,tokens=0,charge_cny=0)
(records/(run+'.log')).write_text(s,encoding='utf8')
(records/(run+'.json')).write_text(json.dumps(info,indent=2))
print(info,s[-1300:])
if code==0:
    target=root/'research/results'/run
    target.mkdir()
    for name in ['components.json','feedback.json','daily.csv','diagnostic.csv','inputs.json','probes.json','qlib_res.csv','record.json','labtest.json','coverage.json']:
        if (work/name).exists(): (target/name).write_bytes((work/name).read_bytes())
sys.exit(code)
