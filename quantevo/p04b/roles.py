"""Role studies. Separate immutable trials, no automatic rollout of the result."""
import secrets
import sys
import time
import concurrent.futures
from contextlib import nullcontext
from .drill import drill
from quantevo.p04.gateway_server import GatewayTransport
from quantevo.p04.attribution import run_automated_diagnosis
from quantevo.p04.proposer import run_proposer_round,pack_harness_dir
from quantevo.p04.experience_ledger import QuantExperienceLedger
from .projection import premise,evidence
from .research import gateway,freeze
from . import LAB,OUT,ROOT,CFG,AGENTS_H0,save,read,config,rows,digest


def resolve(suffix):
    paths=[d for base in (ROOT/'experiments/p04',OUT) for d in (base/'runs').glob('*-'+suffix)]
    if len(paths)!=1 or not evidence(paths[0])['task'].endswith('_dev'):
        raise ValueError('development case required')
    return paths[0]


def diagnose(tr,model,folder,suffix):
    f=resolve(suffix)
    v=evidence(f)
    ref=resolve('6a16df22') if v['task']=='amount_dev' else resolve('eea2ca4a')
    problem='Investigate the first independently identifiable failure. Inspect the RUNNER RECEIPT and seek contrary evidence. Do not assume a root cause.'
    return run_automated_diagnosis(transport=tr,model=model,failure_id='audit-'+suffix,task_id=v['task'],
        run_id=f.name,observed_failure=problem,focal_run_dir=f,contrast_run_dir=ref,out_dir=folder,
        harness_source=pack_harness_dir(AGENTS_H0)[0],rounds=3,actions=4,max_new_calls=5)


def verified_inputs():
    # No free-form accusation, probe value or reference solution crosses the boundary.
    diagnoses=[]
    for item in read(OUT/'selection.json')['diagnoses']:
        r=read(OUT/'roles'/(item+'.json'))['result']
        d=resolve(r['run_id'][-8:])
        v=evidence(d)
        p=premise(d)
        independent=read(OUT/'d2-replay.json')[d.name[-8:]]
        if not (independent['matches_formula'] and independent['code']==digest(d/'factor.py')
                and independent['predicate']==p and independent['metered']==v['metered']):
            raise ValueError('independent replay missing or changed')
        if not r['diagnosis'] or r['run_id']!=d.name or r['schema_errors']:
            raise ValueError('missing diagnosis')
        if p['recorded_delivery_failure']=='Verified':
            fact=f"Independent execution passed, delivery incomplete. Runner stopped at {v['metered']} metered requests with run_budget_exhausted. Tracked evaluations: {v['archive_claims']['tracked']}. More calls as a cure remains unverified."
        elif p['wrong_verdict']=='Verified':
            fact='Declared statistical verdict contradicts the published decision rule. Cause unknown.'
        elif p['cap_reached']=='Verified' and v['status']['delivery']=='FAIL':
            fact=f"No complete delivery. Runner stopped at {v['metered']} metered requests with run_budget_exhausted. No inference about why or whether more requests suffice."
        else:
            raise ValueError('no verified predicate')
        diagnoses.append(dict(failure_id=r['failure_id'],task_id=r['task_id'],run_id=d.name,
                observed_failure=fact,diagnosis=dict(status='Verified',scope='observable symptom only',evidence=fact)))
    if not diagnoses:
        raise ValueError('no verified evidence')
    return diagnoses


def propose(tr,model,folder,label,repair):
    ledger=QuantExperienceLedger(OUT/'experience')
    prior=ledger.render_for_proposer()
    text="""Only the recorded observations are established. Choose a single failure mechanism or decline.
The Pi adapter appends top-level skills/*.md to base.md in sorted order; checks/*.py and tools/*.py are optional CLI mounts, not automatic hooks. Preserve all original task constraints and the ability to explore. New code needs independent semantic and runtime verification.
"""+prior
    if repair:
        feedback=read(OUT/'feedback'/(repair+'.json'))
        if feedback['model']!=model or feedback['parent']!=CFG['parent'] or repair.startswith('repair'):
            raise ValueError('repair out of scope')
        text='One repair on original H0. Actual prior diff and independent test feedback:\n'+feedback['feedback']+'\n'+text
    filtered=verified_inputs()
    if label=='reporting-M1':
        from .reporting import proposal_input
        filtered,text=proposal_input()
    save(OUT/'inputs'/(label+'.json'),dict(facts=filtered,experience=text))
    return run_proposer_round(transport=tr,model=model,round_id=label,parent_harness_dir=AGENTS_H0,
            diagnoses=filtered,experience_text=text,out_dir=folder,rounds=5,actions=3,
            max_new_calls=7,candidate_root=OUT/'candidates')


def run(spec,shared=None):
    key,case=spec.split(':')
    role='proposer' if case in ('propose','repair','reporting') else 'research' if case=='drill' else 'diagnosis'
    label=case+'-'+key
    c=config(key,8)
    freeze()
    folder=LAB/'roles'/label
    folder.mkdir(exist_ok=False,parents=True)
    run_id='role-'+label
    start=time.time()
    result=None
    error=None
    try:
        with (nullcontext(shared) if shared else gateway(c)) as (_,gw):
            token='qe-'+secrets.token_hex(32)
            gw.issue_grant(token,run=run_id,task=role,block=label,deadline=time.time()+500,role=role)
            try:
                tr=GatewayTransport(gw.gw_url,token,timeout_s=145,stream=True)
                tr.rates=CFG['models'][key][2:4]
                result=(drill(tr,c['model'],folder,label) if case=='drill' else
                    diagnose(tr,c['model'],folder,case) if role=='diagnosis' else
                    propose(tr,c['model'],folder,label,'propose-'+key if case=='repair' else None))
            finally:
                gw.revoke_grant(token)
    except Exception as exc:
        error=type(exc).__name__
        raise
    finally:
        u=rows(run_id)
        save(OUT/'roles'/(label+'.json'),dict(run=run_id,role=role,model=c['model'],wall=round(time.time()-start,2),
            cost=round(sum(x['cost_cny'] for x in u),6),error=error,usage=u,
            attachments={p.relative_to(folder).as_posix():digest(p) for p in folder.rglob('*') if p.name in ('request.json','output.txt')},
            result=result))
        print(label,len(u),error or result.get('outcome',result.get('schema_errors')),flush=True)


if __name__=='__main__':
    for spec in sys.argv[1:]:
        key,items=spec.split(':')
        if ',' not in items:
            run(spec)
            continue
        freeze()
        with gateway(config(key,8)) as shared:
            with concurrent.futures.ThreadPoolExecutor(1 if key=='M2' else 2) as pool:
                futures=[pool.submit(run,key+':'+case,shared) for case in items.split(',')]
                for future in futures:
                    future.result()
