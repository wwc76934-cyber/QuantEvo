"""Reconcile SQLite including orphan reservations. Compare at the run and block level."""
from collections import Counter,defaultdict
import sqlite3
from quantevo.p04.pool_admission import summarize_arm_runs,evaluate_two_level_admission
from . import BOOK,CFG,OUT,LAB,read,save,rows
from .projection import evidence
from .screen import OPEN


def receipts():
    signed={x['ticket']:x for x in rows() if 'ticket' in x}
    with sqlite3.connect((BOOK/'p04.db').as_uri()+'?mode=ro',uri=True) as db:
        keys='id run task block cost tokens state fault_type status'
        records=[dict(zip(keys.split(),r)) for r in db.execute('select '+keys.replace(' ',',')+' from calls order by id')]
    counts=Counter()
    sums=Counter()
    runs=Counter()
    for r in records:
        receipt=signed.pop(r['id'],None)
        if receipt:
            if (r['run']!=receipt['run'] or r['state']!=receipt['book_state'] or
                r['cost']!=round(receipt['cost_cny']*1e6)):
                raise ValueError('unreconciled ticket')
        elif r['state']!='uncertain':
            raise ValueError('unclosed ticket')
        r['has_gateway_receipt']=receipt is not None
        counts[r['state']]+=1
        sums[r['state']]+=r['cost']
        runs[r['run']]+=r['cost']
    if signed or counts['pending'] or sum(sums.values())>CFG['cap']*1e6:
        raise ValueError('book mismatch')
    save(OUT/'cost.json',dict(cap=20,unit='micro-CNY',count=counts,cost=sums,total_cny=sum(sums.values())/1e6,
         reservations_included=True,denied=[r for r in rows() if r.get('refused_reason')],calls=records))
    return runs


def row(d,costs):
    v=evidence(d)
    m=read(d/'run.json')
    c=read(d/'controller.json')
    g=read(d/'grade.json')
    a=read(d/'archive.json')
    review=read(OUT/'corroboration'/(d.name+'.json'))
    valid=m['delivered'] and g['execution']['passed'] and g['process'].get('passed') is True
    infra=v['termination'].startswith('infra')
    return dict(run_id=d.name,task=m['task'],arm=m['arm'],block=m['block'],model=c['model'],budget=c['cap'],
        on=m['on'],status=v['termination'],outcome_class=dict(is_infra_failure=infra),grade=g,
        invalid_impl='factor.py' in v['artifacts'] and v['status']['execution']=='FAIL',
        valid_complete=bool(valid and not infra),delivered=m['delivered'],metered=v['metered'],
        tokens=m['tokens'],wall_s=m['wall'],cost_cny=costs[d.name]/1e6,
        tracked=a['tracked_count'],untracked=a['untracked_count'],repeated=review['repeated_outputs'],
        independent_match=review['corroborated'],states=v['status'],manual=g['process'].get('manual_review',[]))


def report():
    costs=receipts()
    rr=[row(d,costs) for d in sorted((OUT/'runs').iterdir())]
    groups=defaultdict(list)
    for r in rr:
        name=r['block'].split('-')[0]
        if name.startswith('l1'):
            name='L1'
        elif name=='r3base14' and r['task']=='open_pv_dev':
            name='capacity'
        elif name=='r3variant14':
            name='r3base14'
        groups[name+'-'+r['arm']].append(r)
    rollup={}
    for k,group in groups.items():
        s=summarize_arm_runs(group,exclude_infra=True)
        s['cost_per_valid']=round(s['total_cost_cny']/s['valid_complete'],6) if s['valid_complete'] else None
        s['attempts_including_infra']=len(group)
        rollup[k]=s
    def compact(r):
        return {k:v for k,v in r.items() if k not in ('grade','outcome_class')}
    save(OUT/'comparison.json',dict(rows=list(map(compact,rr)),non_infra=rollup))
    for k,s in rollup.items():
        print(k,s['valid_complete'],s['n'],s['total_cost_cny'],s['mean_wall_s'])
    if 'L1-H0' in groups:
        trial=read(OUT/'trial-plan.json')
        cid=trial['candidate']
        rec=read(OUT/'candidates'/cid/'candidate.json')
        evaluation=read(OUT/'observations.json')
        if evaluation['candidate']!=cid:
            raise ValueError('observation mismatch')
        left=groups['L1-H0']
        right=groups.get('L1-CAND',[])
        def failures(arm):
            if cid.startswith('reporting-'):
                return sum('trial_discrepancy' in r['grade']['process'].get('defects',[]) for r in arm)
            return sum(r['status']=='agent_limit' and not r['delivered'] for r in arm)
        def depth(arm):
            return sum(r['tracked']-r['repeated'] for r in arm if r['independent_match'])
        rec.update(mechanism_observed=bool(evaluation['observed_in']) and
                  set(evaluation['observed_in'])<={x['run_id'] for x in right},
                  target_improved=failures(right)<failures(left) and depth(right)>=depth(left)
                    and sum(r['independent_match'] for r in right)>=sum(r['independent_match'] for r in left),
                  screen_schedule=[b[0][:2] for b in trial['queue']],open_task=OPEN['id'])
        result=evaluate_two_level_admission(candidate_record=rec,h0_screen_runs=left,cand_screen_runs=right)
        result.update(target_failures=[failures(left),failures(right)],distinct_replays=[depth(left),depth(right)],
            differences=[dict(block=l['block'],task=l['task'],delta=int(r['valid_complete'])-int(l['valid_complete']))
               for l in left for r in right if (l['block'],l['task'])==(r['block'],r['task']) and
               not any(x['outcome_class']['is_infra_failure'] for x in [l,r])])
        save(OUT/'admission.json',result)
        print(result['admission_status'])


if __name__=='__main__':
    report()
