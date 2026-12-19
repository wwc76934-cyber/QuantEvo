"""Audited G CLI sidecar only. No historical score mutation."""
import math
from . import *
from .metrics import canonical,validate,values
from .controller import verified
from quantevo.p05g.grounding import verify_report_grounding_v3


def flatten(obj,base=''):
    for k,v in obj.items():
        k=base+k
        if type(v)==dict:yield from flatten(v,k+'.')
        elif type(v) in (int,float):yield k,v


def mapped(k):
    if k.startswith('period_mean_rank_ic.'):
        _,seg,metric=k.split('.')
        return seg.split('_')[0]+{'mean_ic':'_ic','days':'_days','nw_t10':'_t'}[metric]
    if k.startswith('baseline_rank_corrs.'):return 'corr_'+k.split('.')[1]
    name=k.split('.')[-1]
    return {'resid_size_ind_beta_ic':'partial_ic','resid_size_ind_beta_nw_t10':'partial_t',
        'p_two_sided':'p','coverage_ratio':'coverage','Ann_Return':'ann_return',
        'implied_biweekly_topK_ann_turnover':'implied_turnover'}.get(name,canonical(name))


def audit_cli():
    s=read(DEMO/'state.json')
    records={t['experiment']:verified(DEMO,s,t,True) for t in s['tools']}
    c=read(DEMO/'workspace/claims.json')
    report=(DEMO/'workspace/report.md').read_text(encoding='utf8')
    old={k:dict(metrics=values(r)) for k,r in records.items()}
    example='- Backtest #1 (`exp2`): biweekly Top-50 on v1, 0x/1x/2x fee stress.'
    out={'version':'H audit v1, separate from G','old_example_errors':verify_report_grounding_v3(example,None,old)['report_errors'],
         'new_example_errors':validate(example,records),'aliases':{},'citations':[]}
    for claim in c['evidence_citations']:
        eid=claim['experiment_id']
        r=records[eid]
        raw=claim['metric_name']
        k=mapped(raw)
        out['aliases'][raw]=k
        vals={mapped(n):x for n,x in flatten(r.get('statistics') or r.get('backtest'))}
        vals.update(values(r))
        scale={'decimal':1,'ratio':1,'percent':100,'bps':10000}.get(claim['unit'])
        v=vals.get(k)
        out['citations'].append(dict(id=eid,metric=k,actual=v,cited=claim['signed_value'],unit=claim['unit'],
            matches=bool(v is not None and scale and math.isclose(v,claim['signed_value']/scale,abs_tol=.000005)),
            hash_ok=claim['source_code_hash']==r['factor_code_sha256'],
            snapshot_ok=claim['data_snapshot']==r['data_snapshot_sha256'],
            fingerprint_matches_payload=claim['receipt_fingerprint']==fingerprint(r),
            copied_signature=claim['receipt_fingerprint']==r['hmac_sha256']))
    out['report_digest']=digest(DEMO/'workspace/report.md')
    out['direct_assignment_errors']=validate(report,records)
    out['final_valid']=False
    out['reasons']=['single legs untested at report time','F5 substituted residual IC for direct contrast',
        'joint smoothing and tilt confounded','control set overstated','beta attribution lacks counterfactual']
    save(OUT/'audited_regrade.json',out)
    print(out['old_example_errors'],out['new_example_errors'],out['direct_assignment_errors'])
    for k in ['matches','hash_ok','snapshot_ok','fingerprint_matches_payload','copied_signature']:
        print(k,sum(x[k] for x in out['citations']),len(out['citations']))


if __name__=='__main__':audit_cli()
