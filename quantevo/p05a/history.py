"""No replay or training of provider messages. Only read repository-level metadata."""
from collections import Counter
from . import OUT,read,save,ROOT
from .slices import sha
from quantevo.p04.pool_admission import evaluate_two_level_admission


def load(path,otherwise=None):
    return read(path) if path.is_file() else otherwise


def level2():
    base=OUT.parent/'p04d'
    l1=read(base/'e1_confirmatory_l1.json')
    l2=read(base/'e3_confirmatory_l2_and_admission.json')
    traces=[]
    for r in l2['cand_runs']:
        d=base/'runs'/r['run_id']
        events=read(d/'events.json')
        for x in read(d/'controller.json')['actions']:
            if x['target']!='/checks/':
                continue
            a,b=events[x['i']],events[x['result']]
            ok=(x['ok'] and a['tool']==b['tool']=='bash' and a['kind']=='tool_call'
                and b['kind']=='tool_result' and b['ok'] and a['id']==b['id'])
            traces.append(dict(run=r['run_id'],call=x['i'],result=x['result'],match=ok,
                used=r['used_check'],events=sha(d/'events.json')))
    def fails(k,arm):
        a=l1['paired_analysis'][arm]
        return a['trial_discrepancies']+a['verdict_errors']+sum(
            r['outcome_class']['category']=='agent_limit' for r in l1[k])
    def schedule(a):
        return sorted([r['block'],r['task']] for r in a['h0_runs'])
    rec=read(base/'candidates'/l2['candidate_id']/'candidate.json')
    rec.update(open_task='open_liquidity_dev',generation_tasks=['amount_dev'],independent_tasks=l2['plan']['tasks'],
        screen_schedule=schedule(l1),validation_schedule=schedule(l2),mechanism_observed=l1['cand_check_triggers']>0,
        target_improved=fails('cand_runs','arm_b')<fails('h0_runs','arm_a'),
        validation_mechanism_observed=bool(traces) and len({x['run'] for x in traces if x['match'] and x['used']})==len(l2['cand_runs']))
    new=evaluate_two_level_admission(candidate_record=rec,h0_screen_runs=l1['h0_runs'],cand_screen_runs=l1['cand_runs'],
        h0_val_runs=l2['h0_runs'],cand_val_runs=l2['cand_runs'])
    save(OUT/'level2.json',dict(traces=traces,before=l2['two_level_admission']['level2_validation']['checks'],
         counterfactual=new,decision='historical decision unchanged'))
    print(len(traces),new['level2_validation']['checks'],new['admission_status'])


def audit(d):
    r=read(d/'run.json')
    g=load(d/'grade.json',{})
    agent=r.get('agent',{})
    c=load(d/'controller.json',{})
    a=load(d/'archive.json',{})
    events=load(d/'events.json',[])
    if isinstance(events,dict):
        events=events.get('events',[])
    ev=Counter(x.get('kind') for x in events if isinstance(x,dict))
    outcome=r.get('outcome_class') or {}
    status=outcome.get('category',r.get('status'))
    tags=[]
    if d.parent.parent.name=='p04b':
        usage=load(d/'usage.json',[])
        if any(x.get('refused_reason') in ('task_budget_exhausted','block_budget_exhausted','global_budget_exhausted') for x in usage):
            status='infra_capacity'
    if d.name.endswith('dc423986'):
        status='infra_interrupted'
    if outcome.get('is_infra_failure') or 'infra' in d.parent.name or str(status).startswith('infra') or status=='environment_misconfiguration':
        tags.append('infra_or_gateway')
    if 'pre_fix' in d.parent.name:
        tags.append('harness_defect')
    if 'long16y' in d.parent.name:
        tags.append('physical_probe_defect')
    if (status in ('agent_limit','budget_exhausted','limit','agent_timeout') or r.get('timed_out')) and 'infra_or_gateway' not in tags:
        tags.append('limit')
    if status=='timeout':
        tags.append('timeout_unknown')
    ex=g.get('execution')
    proc=g.get('process') or {}
    if isinstance(ex,dict):
        if 'oracle' in ex.get('reasons',[]):
            tags.append('formula')
        ex=ex.get('passed')
    if not isinstance(proc,dict):
        proc={}
    if proc.get('verdict_ok') is False:
        tags.append('statistical_verdict')
    if proc.get('trials_consistent_with_archive') is False:
        tags.append('count')
    if any(x.get('ok') is False for x in c.get('actions',[])):
        tags.append('tool_error_observed')
    if ex is False:
        tags.append('execution_failed')
    if r.get('delivered') is False:
        tags.append('incomplete')
    if a.get('untracked_count'):
        tags.append('untracked')
    if not tags:
        tags.append('review_candidate' if ex and proc.get('passed') else 'unknown')
    files={f.name:sha(f) for f in d.iterdir() if f.suffix in ('.json','.py','.md')}
    return dict(path=d.relative_to(ROOT).as_posix(),run=d.name,
        model=c.get('model',agent.get('model')),harness=r.get('arm',agent.get('harness')),
        frozen=r.get('freeze'),task=r.get('task',r.get('task_id')),
        snapshot=(r.get('environment') or {}).get('data_manifest_sha256'),code=files.get('factor.py'),
        artifacts=files,calls=ev['tool_call'],results=ev['tool_result'],intermediates=a.get('tracked_count'),
        untracked=a.get('untracked_count'),delivered=r.get('delivered'),judge=bool(g),termination=status,
        execution=ex,process=proc.get('passed'),finance_present=bool(g.get('finance')),
        security='not independently cleared',financial_confirmation=None,flags=tags,
        data_rights='unconfirmed',output_rights='unconfirmed',train=False)


if __name__=='__main__':
    rows=[audit(p.parent) for p in sorted(OUT.parent.glob('p0*/runs*/*/run.json'))]
    counts=Counter(t for r in rows for t in r['flags'])
    print(len(rows),counts)
    save(OUT/'history.json',dict(counts=counts,records=rows))
    level2()
