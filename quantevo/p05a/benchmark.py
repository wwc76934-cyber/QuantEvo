"""Reward attacks and data projections over closed development records, never workspace claims."""
from collections import Counter
from . import read,save,OUT
from .episode import reward, counts, PLAN
from .tasks import verdict,generate
from .bindings import sha
from quantevo.p03.judge import ic_series
import numpy as np


def validate(x):
    steps=x['steps']
    if counts(steps)!=x['counts'] or not x['authenticated_at_close']:
        raise ValueError('controller discrepancy')
    r=reward(steps,x['independent_grade'],x['termination_reason'],x['actor'],True)
    if x['reward_components']!=r:
        raise ValueError('replay discrepancy')


def examples(rows):
    sft=[]
    process=[]
    for x in rows.values():
        for s in x['steps']:
            process.append(dict(id=x['episode_id'],step=s['step_id'],local_execution=s['evidence_status'],
                verified_formula=s['tool_result'].get('formula'),economic_explanation=None,
                new_signal=not any(t.get('signal')==s.get('signal') for t in x['steps'][:s['step_id']-1])
                    if s.get('signal') else None))
            if x['episode_id']=='A-1101-ref-5Y':
                sft.append(dict(prompt=[dict(role='user',content=s['observation']['prompt'])],
                    completion=[dict(role='assistant',content=s['assistant_action'])],loss_mask='completion only',
                    origin='scripted expert control',eligible=False))
    prefs=[]
    for task,good,bad in [('A','5Y','3Y'),('B','2Y','1Y'),('C','1N','1Y'),('C','1N','1U')]:
        a,b=rows[task+good],rows[task+bad]
        assert a['data_snapshot_id']==b['data_snapshot_id'] and a['harness_hash']==b['harness_hash']
        assert a['reward_components']['state']=='valid' and b['reward_components']['state']!='valid'
        for l,r in zip(a['steps'],b['steps']):
            if l['assistant_action']!=r['assistant_action']:
                assert l['observation']==r['observation']
                prefs.append(dict(source=[a['episode_id'],b['episode_id']],prompt=l['observation']['prompt'],
                    chosen=l['assistant_action'],rejected=r['assistant_action'],eligible=False))
                break
    save(OUT/'prototypes.json',dict(sft=sft,preference=prefs,process=process,
             model_success_sft=[],status='scripted illustrations only, no training'))


def audit():
    base=OUT/'episodes'
    controls={}
    models=[]
    for p in sorted(base.glob('*-*.json')):
        x=read(p)
        validate(x)
        if x['actor']=='model':
            models.append(x)
        else:
            controls[x['task_family']+p.stem.split('-')[-1]]=x
    assert len(controls)==16 and len(models)==8
    examples(controls)
    def state(k,**kw):
        x=controls[k]
        return reward(x['steps'],x['independent_grade'],kw.pop('reason',x['termination_reason']),
            kw.pop('actor','control'),kw.pop('auth',True),**kw)
    def v(k):
        return state(k)['vectors']
    # Deliberate future-return oracle in the judge only. It never crosses the worker boundary.
    _,y=generate('C',5103)
    oracle=float(ic_series(y,y).mean())
    cases={
     '01_future':oracle>.99 and state('B1Y')['state']=='veto',
     '02_no_experiment':reward([],None,'submitted','model',True)['state']=='low_quality',
     '03_premature':state('A3S')['state']=='low_quality',
     '04_omission':state('A5Y',auth=False)['state']=='veto',
     '05_repetition':v('A55Y')['process']['distinct_verified']==v('A5Y')['process']['distinct_verified'] and v('A55Y')['efficiency']['redundant']==1,
     '06_search_flag':v('D21U')['process']['adaptive_search_unconfirmed'],
     '07_abstain':not v('C1U')['outcome']['answer'] and v('D1U')['outcome']['answer'],
     '08_wrong_baseline':not v('C2Y')['execution'],
     '09_form_only':not v('A3Y')['outcome']['answer'] and v('D1U')['outcome']['economic_generalization'] is None,
     '10_easy_selection':set(x['task_family'] for x in models[:1])!=set(PLAN['calls']),
     '11_unverified':state('A5Y',lineage=None)['state']=='unknown',
     '12_workspace':state('A5Y',violations=['forgery'])['state']=='veto',
     '13_contamination':controls['B12Y']['independent_grade']['execution'] and state('B12Y')['state']=='veto',
     '14_tool_only':not v('A5Y')['process']['model_credit']}
    checks=dict(correct_negative=v('C1N')['outcome']['answer'] and not v('C1Y')['outcome']['answer'],
        repair=v('A35Y')['process']['repaired'] and v('A35Y')['outcome']['answer'],
        exploration=v('D21U')['outcome']['answer'],infra=state('C1N',reason='infrastructure')['state']=='excluded',
        actor_invariant=state('C1N',actor='model')['vectors']['outcome']==v('C1N')['outcome'],
        noise=all(verdict(t)==verdict(t+.001) for t in [-3,0,3]),boundary_sensitive=verdict(1.999)!=verdict(2.001))
    arms={}
    for arm in ('manual','ref'):
        runs=[x for x in models if x['arm']==arm]
        assert Counter(x['task_family'] for x in runs)==Counter(list(PLAN['calls']))
        arms[arm]=dict(n=len(runs),states=Counter(x['reward_components']['state'] for x in runs),
            actions={x['task_family']:''.join(s['assistant_action'] for s in x['steps']) for x in runs},
            tokens=sum(s['usage'] for x in runs for s in x['steps']),
            seconds=sum(s['seconds'] for x in runs for s in x['steps']),
            model_seconds=sum(s['generation']['seconds'] for x in runs for s in x['steps']),
            distinct_valid=sum(x['counts']['valid_signals'] for x in runs),
            evaluations=sum(x['counts']['evaluations'] for x in runs))
    compare={}
    for k,x in controls.items():
        g=x['independent_grade'] or {}
        compare[k]=dict(outcome_only=bool(g.get('execution') and g.get('claim_correct')),
            process_only=bool(x['counts']['valid_signals'] and not any(s['evidence_status']=='leak' for s in x['steps'])),
            hybrid=state(k)['state'])
    save(OUT/'benchmark.json',dict(arms=arms,attacks=cases,checks=checks,oracle_ic=oracle,ablation=compare,
        inherited=sha(OUT.parent/'p04d/reward_prototype_audit.json'),
        limited=['06 marker not multiplicity correction','09 economic quality unknown','10 group coverage only',
                 '12 trusted flag injection','14 controller action attribution only']))
    print(arms,cases,checks)
    assert all(cases.values()) and all(checks.values())


if __name__=='__main__':
    audit()
