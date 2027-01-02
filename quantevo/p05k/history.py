"""Read-only forensic replay. Execute archived code only in the isolated worker."""
import hashlib,json,sqlite3,tempfile
import numpy as np
import pandas as pd
from quantevo.p05j import LAB as J,OUT as PUBLIC
from quantevo.p05j.replicate import reference
from quantevo.p05i.audit import research,require
from quantevo.p05i.control import evidence,sample_fp
from quantevo.p05h.speed import init
from quantevo.p05j.pilot import config
from . import LAB,OUT,read,save,digest,fingerprint


def trace():
    root=J/'runs/j-drawdown'
    s=read(root/'state.json')
    audit=read(PUBLIC/'runs/drawdown/audit.json')
    rows=evidence(root,s,True)
    with sqlite3.connect((J/'ledger/shared.sqlite3').resolve().as_uri()+'?mode=ro',uri=True) as db:
        require(research(db,root,s)==audit['summary']['research_micro'],'ledger')
    require(s['denials']==audit['denials'],'changed denials')
    actions=[]
    for n in range(5,25):
        call=read(root/f'answers/{n}.json')['tool_calls'][0]
        command=json.loads(call['function']['arguments'])['command']
        source=command.split("<<'EOF'\n")[1].split('\nEOF')[0]+'\n'
        sha=hashlib.sha256(source.encode()).hexdigest()
        eid='exp2' if n==5 else 'exp3'
        require(sha==digest(root/f'receipts/{eid}.py') and sha.startswith(rows[eid]['factor_code_sha256']),'heredoc')
        expected=('valid sample differs' if n==5 else rows[eid]['error'] if n==6 else
                  'identical source' if n<19 else 'reserve for complete delivery')
        board={}
        if n<24:
            m=read(root/f'requests/{n+1}.json')['messages']
            require(expected in m[-2]['content'] and m[-2]['tool_call_id']==call['id'],'tool delivery')
            board=json.loads(m[-1]['content'].split('task. ',1)[1])
        actions.append(dict(call=n,command=fingerprint(command),written=sha,feedback=expected,
            next_request_verified=bool(board),stale_error=board.get('last_error'),plan=board.get('remaining',{}).get('next'),
            allow=board.get('remaining',{}).get('allow_eval')))
    require(len({x['command'] for x in actions[1:]})==1 and sha==digest(root/'workspace/factor.py'),'workspace')
    return actions


def boundaries():
    cases=dict(positive=np.linspace(.01,.02,20),negative=np.linspace(-.02,-.01,20),
        nearly_constant=-.01+np.arange(20)*1e-7,zero=np.zeros(20),constant=np.full(20,-.01),
        gaps=[-.02,np.nan,-.01,.01]*5,consecutive=[np.nan]*6+[-.01,.01]*7,
        reopen=np.log(pd.Series([100,99,101,102]*4+[np.nan,103,104,94])).diff(),
        extreme=[10,-10]+[.001]*18,tiny=np.arange(-10,10)*1e-13)
    out={}
    for k,v in cases.items():
        r=pd.Series(v)
        den=r.rolling(20,min_periods=15).std(ddof=1).iloc[-1]
        def ratio(x):
            return float(np.sqrt(x.pow(2).rolling(20,min_periods=15).mean().iloc[-1])/den) if den>0 else None
        a=r.where(r<0,0)
        b=r.clip(upper=0)
        out[k]=dict(valid=int(r.count()),where_n=int(a.count()),clip_n=int(b.count()),
            where=ratio(a),clip=ratio(b),sd1=float(den) if np.isfinite(den) else None,sd0=float(r.std(ddof=0)))
    return out


def replay():
    LAB.mkdir(exist_ok=True,parents=True)
    log=dict(trace=trace(),boundaries=boundaries())
    save(OUT/'forensics.json',log)
    with tempfile.TemporaryDirectory(dir=LAB) as td:
        from pathlib import Path
        import secrets
        root=J/'runs/j-drawdown'
        svc=init(secrets.token_bytes(32),Path(td),config(),read(root/'state.json'))
        for task in ('drawdown','downside'):
            p=J/('runs/j-'+task)
            s=read(p/'state.json')
            evidence(p,s,True)
            mats={}
            for i in range(1,4 if task=='drawdown' else 3):
                code=(p/f'receipts/exp{i}.py').read_bytes()
                try:
                    mat=svc.worker(code,svc.full_npz,svc.dates,svc.codes)
                except ValueError as e:
                    if (task,i)!=('drawdown',3):raise
                    log['failure']=str(e)[:180]
                    print(log['failure'])
                    continue
                mask=sample_fp(mat,svc.active_mask)
                require(mask==s['tools'][i-1]['mask'],'sample mismatch vs archive')
                mats['main' if i==1 else 'challenge']=mat
                print(task,i,mask[:10],flush=True)
            log[task]=reference(task,svc,mats)
            save(OUT/'forensics.json',log)


if __name__=='__main__':replay()
