"""Reconcile every archived replay with signed originals, separately from grading."""
from quantevo.p04c.receipts import verify_receipt
from . import LAB,read,fingerprint
from .audit import require
from .control import required,evidence

FIELDS=('receipt_kind','status','causality','statistics','backtest','direction',
        'data_snapshot_sha256','factor_code_sha256','panel_kind','evaluator_version')


def compare(before,after):
    return all(before.get(k)==after.get(k) for k in FIELDS) and after['status']=='ok' and not after.get('reuse')


def gates(s,roles,replay):
    rows=replay['outcomes']
    require(set(rows)==set(roles.values()),'incomplete replay')
    ev=[rows[roles[k]] for k in required(s)]
    ok=all(v['exact'] and v['authenticated'] and not v['reuse'] and v['passed'] for v in rows.values())
    formulas=replay.get('formula_reference',{})
    return dict(reproduction=ok and all(v['ranks_match'] for v in ev),
        common_sample=all(v.get('mask') for v in ev) and len({v['mask'] for v in ev})==1,
        formula=set(formulas)==set(required(s)) and all(x['agrees'] and x['na_mismatch']==0 for x in formulas.values()))


def validate_replay(root,s,bound,*,lab=LAB):
    replay=read(root/'replication.json')
    require(replay['bound']==fingerprint(bound),'replay target')
    roles=bound['roles']
    task=s['task_id']
    dest=lab/'replicate'/task
    key=(dest/'key').read_bytes()
    originals=evidence(root,s,True)
    byid={t['experiment']:t for t in s['tools']}
    evals=[byid[roles[k]] for k in required(s)]
    require(all(t['eligible'] and t['status']=='ok' and not t['reuse'] for t in evals),'invalid evaluation')
    for k in ('code','signal_fp','ast_fp'):
        require(len({t[k] for t in evals})==len(evals),'duplicate '+k)
    for i in roles.values():
        record=read(dest/(i+'.json'))
        row=replay['outcomes'][i]
        ok,_=verify_receipt(record,key,expected_run_id=s['run']+'-reproduction',
                            expected_task_id=task,now=record['issued_at'])
        require(ok and record['experiment_id']==i and row['receipt']==fingerprint(record)
                and row['source']==bound['hashes'][i] and compare(originals[i],record),'unauthenticated replay')
        if i!=roles['bt']:
            c=record['causality']
            require(c['checked'] and c['passed'] and c['na_mismatch_cells']==0,'physical prefix failure')
            if s.get('strict_sample'):require(row['mask']==byid[i]['mask'],'mask drift')
        else:
            bt=record['backtest']
            require(record['direction']==1 and bt['engine']=='TS-CSNet_V2_biweekly_CSI500_2017_2025'
                    and bt['top_k']==50 and bt['rebalance_stride_weeks']==2,'wrong portfolio or direction')
    return gates(s,roles,replay)
