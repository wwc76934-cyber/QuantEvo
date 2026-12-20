"""Reproduce exported complete submissions offline without the original ledger or HMAC keys."""
import secrets,sys,tempfile
from pathlib import Path
from quantevo.p04c.receipts import verify_receipt
from quantevo.p05h.speed import init
from . import OUT,LAB,read,digest,save,fingerprint
from .pilot import config,TASKS,UNIT_TASKS
from .audit import require
from .control import sample_fp,signal_fp
from .replicate import reference
from .verify import FIELDS
from .binding import metrics,bind


def reproduce(task):
    require(task in TASKS,'unknown question')
    dest=OUT/'runs'/task
    data=read(dest/'audit.json')
    roles=data['roles']
    require(roles and data['summary']['checks']['engineering'],'no submitted case')
    require(digest(dest/'notes.md')==data['preregistration']['first_notes_sha256'],'preregistration drift')
    LAB.mkdir(parents=True,exist_ok=True)
    key=secrets.token_bytes(32)
    signals={}
    receipts={}
    hashes={}
    masks={}
    with tempfile.TemporaryDirectory(dir=LAB) as tmp:
        root=Path(tmp)
        svc=init(key,root,config(),dict(panel_sha256=data['panel_sha256']))
        for t in data['experiments']:
            i=t['experiment']
            if i not in roles.values():continue
            src=dest/(i+'.py')
            require(digest(src)==t['code'],'code drift')
            svc.results.clear()
            svc._last_factor_cache.clear()
            fn=svc.evaluate_and_sign if t['name']=='eval' else svc.backtest_and_sign
            r=fn(run_id='offline',task_id=task,experiment_id=i,code_bytes=src.read_bytes(),direction=1)
            ok,_=verify_receipt(r,key,expected_run_id='offline',expected_task_id=task)
            require(ok and r['status']=='ok' and not r.get('reuse') and metrics(r)==t['metrics'] and
                    t['evidence']==fingerprint({k:r.get(k) for k in FIELDS}),'result drift '+i)
            receipts[i]=r
            hashes[i]=t['code']
            if t['name']=='eval':
                mat=svc._last_factor_cache[('offline',t['code'])]
                signals[t['role']]=mat
                masks[i]=sample_fp(mat,svc.active_mask)
                require(signal_fp(mat,svc.active_mask)==t['signal_fp'],'rank drift')
            print(i,'matched',flush=True)
        require(hashes[roles['main']]==hashes[roles['bt']],'backtest mismatch')
        report,_,errors=bind((dest/'raw.md').read_text('utf8'),receipts,hashes,roles,extended=task in UNIT_TASKS)
        require(not errors and report==(dest/'report.md').read_text('utf8'),'report drift')
        ref=reference(task,svc,signals)
        baseline=read(dest/'replication.json')
        require(set(ref)==set(signals) and all(r['agrees'] for r in ref.values()),'formula mismatch')
        require(all(baseline['outcomes'][i]['mask']==m for i,m in masks.items()),'mask drift')
        common=len(set(masks.values()))==1
        require(common==data['summary']['checks']['common_sample'],'sample decision drift')
        result=dict(reproduced=True,common_sample=common,reference=ref,
                    original_grade=data['summary']['valid_complete'])
        save(LAB/('offline-'+task+'.json'),result)
        print(result)


if __name__=='__main__':
    for task in sys.argv[1:]:reproduce(task)
