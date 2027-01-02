from collections import Counter
import hashlib
import json
import sqlite3
import numpy as np
from quantevo.p04.proposer import pack_harness_dir
from quantevo.p05b.harness_r0 import hash_harness_dir
from quantevo.p05c.evaluator_v2 import _number_cited_in_text
from . import OLD,OUT,LAB,BASE,read,save,digest,AGENTS_H0,R1,SHADOW,REF
from .evidence import fields,screen


def book(stage):
    dr=LAB.parent/stage/'ledger'
    db=sqlite3.connect(f"file:{(dr/(stage+'.db')).as_posix()}?mode=ro",uri=True)
    db.row_factory=sqlite3.Row
    rows=list(db.execute('select * from calls'))
    logs=[json.loads(l) for l in (dr/'ledger.jsonl').read_text('utf8').splitlines() if l.strip()]
    ids={r.get('ticket') for r in logs}
    models={}
    for model in sorted({r['model'] for r in rows}):
        a=[r for r in rows if r['model']==model]
        b=[r for r in logs if r.get('model')==model]
        models[model]=dict(attempts=len(a),states=Counter(r['state'] for r in a),charged_micro=sum(r['cost'] for r in a),
            bound_tokens=sum(r['tokens'] for r in a),settled_tokens=sum(r['tokens'] for r in a if r['state']=='settled'),
            log_events=len(b),logged_retries=sum((r.get('attempt') or 1)>1 for r in b),
            log_without_ticket=sum(not r.get('ticket') for r in b),missing=Counter(r['state'] for r in a if r['id'] not in ids))
    db.close()
    return dict(total_micro=sum(r['cost'] for r in rows),uncertain=sum(r['cost'] for r in rows if r['state']=='uncertain'),models=models)


def inventory():
    ledger={s:book(s) for s in ['p05b','p05c']}
    if sum(s['total_micro'] for s in ledger.values())!=34441003:
        raise ValueError('budget drift')
    versions={}
    for d in [AGENTS_H0,R1.parent/'r0_c',R1,REF]:
        h=hashlib.sha256()
        for f in sorted(d.rglob('*')):
            if f.is_file() and f.name!='manifest.json' and '__pycache__' not in f.parts:
                h.update(f.relative_to(d).as_posix().encode()+b'\0'+f.read_bytes()+b'\0')
        versions[d.name]=dict(bundle=pack_harness_dir(d)[1],all_files=hash_harness_dir(d),without_manifest=h.hexdigest())
    assert versions['r1_shadow']['bundle']==SHADOW
    save(OUT/'baseline.json',dict(ledger=ledger,versions=versions,parent=BASE))
    return versions


def read_optional(p,default):
    return read(p) if p.is_file() and p.stat().st_size else default


def retrospective():
    rows={}
    receipts=[]
    for f in sorted(OLD.glob('runs*/*/run.json')):
        d=f.parent
        run=read(f)
        use=read_optional(d/'usage.json',[])
        exp=read_optional(d/'archive.json',{}).get('tracked_experiments',[])
        bts=read_optional(d/'backtests.json',[])
        for e in exp:
            if not e.get('statistics'):
                continue
            bt=next((b for b in reversed(bts) if b.get('code_sha256')==e.get('code_sha256')),None)
            receipts.append([e,bt,fields(e,bt)])
        rec=read_optional(d/'final_receipt.json',{}) or {}
        code=d/'factor.py'
        sha=digest(code) if code.is_file() else None
        matches=bool(sha and rec.get('factor_code_sha256')==sha)
        prefix_match=bool(sha and rec.get('factor_code_sha256')==sha[:16])
        bt=next((b for b in reversed(bts) if b.get('code_sha256')==sha),None)
        vals=fields(rec,bt)
        report=(d/'report.md').read_text('utf8',errors='replace') if (d/'report.md').exists() else ''
        dims=run['eval']['dimensions']
        hits=screen(report,vals)
        old_hits=sum(_number_cited_in_text(v,report,allow_pct=True) for v in vals.values())
        lat=[r.get('latency_s') or 0 for r in use if r.get('ticket')]
        rt=read_optional(d/'bash_audit.json',[])
        # Tool times may overlap and are not added to wall time.
        rows[d.name]=dict(task=run['task'],arm=run['arm'],calls=len(lat),events=len(use),
            wait=sum(lat),wall=run['wall_s'],timeout=run['timed_out'],quality=run['eval']['quality_v2'],
            valid=run['eval']['valid_research_complete'],cost=run['cost_cny'],max_wait=max(lat,default=None),
            tool_s=sum((x.get('elapsed_ms') or 0)/1000 for x in rt),experiments=len(exp),
            unique_signals=len({e['result_fingerprint'] for e in exp if e.get('result_fingerprint')}),
            final_sha_match=matches,legacy_prefix_match=prefix_match,loose_hits=old_hits,labelled_exact=hits,
            v3_grade='unknown_authentication',notes_order=None,verified_memory=None,
            fatal=bool(run['eval']['fatal_violations']),v2_grounded=dims.get('evidence_utilization',{}).get('grounded_in_report'))
    save(OUT/'regrade.json',rows)
    save(LAB/'receipts.json',receipts)
    summary={}
    for key in ['round1','round2b_crossgen']:
        pairs=read(OLD/f'controlled_rsi_{key}.json')['pairs']
        diffs=[]
        for p in pairs:
            a,b=[rows[p[k]['run_id']] for k in ('parent','candidate')]
            diffs.append(dict(task=p['task_id'],repeat=p['repeat'],q=b['quality']-a['quality'],
                latency_delta=b['wait']/max(b['calls'],1)-a['wait']/max(a['calls'],1),
                hits_delta=len(b['labelled_exact'])-len(a['labelled_exact'])))
        q=np.array([x['q'] for x in diffs])
        lag=np.array([x['latency_delta'] for x in diffs])
        cl=[np.mean([r['q'] for r in diffs if r['task']==t]) for t in sorted({r['task'] for r in diffs})]
        summary[key]=dict(pairs=diffs,sd=float(q.std(ddof=1)),corr_wait=float(np.corrcoef(lag,q)[0,1]),
            n_for_delta_010_approx=int(np.ceil((2.8*q.std(ddof=1)/.1)**2)),
            cluster_ci=np.quantile(np.random.default_rng(51).choice(cl,(10000,len(cl))).mean(1),[.025,.975]).tolist())
    save(OUT/'noise.json',summary)
    print(len(rows),len(receipts),{k:(v['sd'],v['cluster_ci']) for k,v in summary.items()})


if __name__=='__main__':
    print(inventory())
    retrospective()
