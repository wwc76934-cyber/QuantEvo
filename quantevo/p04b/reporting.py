"""Second H0 search. Repeated evaluations corroborated independently from two R3 cases."""
from . import OUT,read,save,AGENTS_H0,CFG
from .roles import resolve
from quantevo.p04.experience_ledger import QuantExperienceLedger


def verified_reports():
    facts=[]
    plan=read(OUT/'replication-plan.json')
    if plan['parent']!=CFG['parent']:
        raise RuntimeError('parent drift')
    for suffix in plan['basis']:
        path=resolve(suffix)
        rr=read(OUT/'roles'/(suffix+'-M1.json'))['result']
        audit=read(OUT/'corroboration'/(path.name+'.json'))
        declared=read(path/'claims.json')['trials']
        tracked=read(path/'archive.json')['tracked_count']
        ids={r['id'] for r in audit['snapshots']}
        success=[x for x in audit['actions'] if x['ok'] and x['target']=='evaluate']
        if (not rr['diagnosis'] or rr['schema_errors'] or rr['run_id']!=path.name or
                not audit['corroborated'] or not tracked==len(ids)==len(success) or
                declared==tracked or len({r['replay'] for r in audit['snapshots']})!=1 or
                'trial_discrepancy' not in read(path/'grade.json')['process']['defects']):
            raise RuntimeError('unverified mismatch')
        facts.append(dict(failure_id=rr['failure_id'],task_id=rr['task_id'],run_id=path.name,
            observed_failure='Process check failed on declared vs archived trial count.',
            diagnosis=dict(status='Verified',successful_visible_evaluations=tracked,
                independently_replayed_distinct_outputs=1,declared_trials=declared,
                caveat='No inference of intentional underreporting or distinct search. Internal Python trials are unobserved.')))
    return facts


def proposal_input():
    facts=verified_reports()
    prior=QuantExperienceLedger(OUT/'experience').render_for_proposer()
    context="""New round on measurement integrity. Ignore previous delivery pacing ideas. No hardcoded trial counts,
no suppressing experiments, no manufactured receipts. Preserve open research and the original task contract.
The observations below are sufficient to inspect the full parent prompt. Decide whether and how to intervene yourself.
Pi appends top-level skills/*.md after base.md, optional checks/*.py and tools/*.py need actual CLI use.
Only use allowed surfaces. Paths containing 'budget', 'reserve', 'judge', 'secret', 'gateway' or 'ledger' are blocked.
If proceeding, issue actual write_file or edit_file actions early, then check_candidate and use a separate final response.
A final metadata object without an edit cannot change files. Decline is permitted.
PARENT base.md
"""+(AGENTS_H0/'base.md').read_text('utf8')+'\n'+prior
    save(OUT/'inputs/reporting-M1.json',dict(facts=facts,experience=context))
    return facts,context
