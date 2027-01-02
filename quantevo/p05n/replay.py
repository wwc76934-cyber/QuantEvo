"""Recompute L2 receipts without creating a submission or a reference."""
import gc
import secrets
import tempfile
from pathlib import Path
from quantevo.p04c.receipts import verify_receipt
from quantevo.p05h.speed import init
from quantevo.p05i.control import evidence,signal_fp,sample_fp
from quantevo.p05i.finalize import publish
from quantevo.p05i.verify import compare
from quantevo.p05i.audit import require
from quantevo.p05i.pilot import config
from . import read,LAB,OUT,digest,fingerprint
from .facts import ledger


def run(task):
    root=LAB/'runs'/('k-'+task)
    dest=OUT/'runs'/task
    audit=read(dest/'audit.json')
    r=audit['roles']
    s=read(root/'state.json')
    old=evidence(root,s,True)
    hashes={x['experiment']:x['code'] for x in audit['experiments']}
    require(hashes[r['main']]==hashes[r['bt']] and digest(dest/'sealed.md')==s['preregistration']['first_notes_sha256'],'version drift')
    book=ledger(r,old,hashes)
    publish(dest/'observations.json',book)
    key=secrets.token_bytes(32)
    rows={}
    with tempfile.TemporaryDirectory(dir=LAB) as tmp:
        svc=init(key,Path(tmp),config(),s)
        for t in audit['experiments']:
            eid=t['experiment']
            if eid not in r.values():continue
            src=dest/(eid+'.py')
            require(digest(src)==t['code'],'changed artifact')
            svc.results.clear()
            svc._last_factor_cache.clear()
            gc.collect()
            fn=svc.evaluate_and_sign if t['name']=='eval' else svc.backtest_and_sign
            new=fn(code_bytes=src.read_bytes(),run_id='recheck',task_id=task,experiment_id=eid,direction=1)
            ok,_=verify_receipt(new,key,expected_run_id='recheck',expected_task_id=task)
            row=dict(source=t['code'],verified=ok,exact=compare(old[eid],new),receipt=fingerprint(old[eid]))
            if t['name']=='eval' and new['status']=='ok':
                data=svc._last_factor_cache[('recheck',t['code'])]
                row.update(mask=sample_fp(data,svc.active_mask)==t['mask'],ranks=signal_fp(data,svc.active_mask)==t['signal_fp'])
                del data
            rows[eid]=row
            print(task,eid,row['verified'],row['exact'],flush=True)
    passed=set(rows)==set(r.values()) and all(x['verified'] and x['exact'] and x.get('mask',True) and x.get('ranks',True) for x in rows.values())
    publish(dest/'recheck.json',dict(only_same_source=True,independent_formula=False,matched=passed,records=rows))
    require(passed,'recompute mismatch')


if __name__=='__main__':
    for x in read(OUT/'summary.json')['cases']:
        if x['level']==2:run(x['id'])
