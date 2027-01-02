"""Checkpoint the actual Pi session plan; crash experiment uses local research only."""
import json
import os
import sys
import subprocess
import tempfile
import time
from pathlib import Path
from . import OUT,LAB,REF,read,save,fingerprint,digest
from .arena import experiment
from quantevo.p05c.workspace_v2 import PersistentWorkspaceManager, snapshot_digest


def execute_plan(manager,plan,*,task,executor,authorization=None,**kwargs):
    """Use the manager's state rather than the task's ceiling when resuming."""
    target=plan['target_ws_dir']
    state=read(target/'workspace.json')
    mode=plan['mode']
    if mode not in ('resume','initial','retry','continue'):
        raise ValueError('invalid mode')
    if mode in ('resume','continue'):
        if plan['seed_workspace_dir']!=target/'state' or snapshot_digest(target/'state')!=state.get('snapshot_sha256'):
            raise ValueError('unverified checkpoint')
    if mode=='initial' and state['runs']:
        raise ValueError('not a fresh task')
    if mode!='resume' and plan['call_budget']!=state['original_call_budget']:
        raise ValueError('budget drift')
    family=state.get('family',state['workspace_id'])
    if mode in ('continue','retry'):
        if not authorization or authorization.get('calls')!=plan['call_budget'] or not authorization.get('id'):
            raise PermissionError('separate resource scope required')
        family=authorization['id']
    if mode=='resume' and (not state['remaining_calls'] or state['remaining_calls']!=plan['call_budget']):
        raise ValueError('stale plan')
    if task['id']!=state.get('bound_task',task['id']):
        raise ValueError('task drift')
    state.update(family=family,bound_task=task['id'])
    save(target/'workspace.json',state)
    meta=executor(**kwargs,task=dict(task,id=task['id'],goal=state['question'],direction=state['direction'],
        budget_family=family,call_budget=state['original_call_budget']),
        call_budget=plan['call_budget'],harness_dir=Path(state['harness_dir']),seed_workspace_dir=plan['seed_workspace_dir'],
        resume_if_exists=False,extra_context_prefix=plan['extra_context_prefix'])
    manager.snapshot_run_into_state(target,meta,mode=mode)
    return meta


def run_pi(manager,plan,**params):
    from quantevo.p05c.session_c5 import run_p05c_pi_session
    return execute_plan(manager,plan,executor=run_p05c_pi_session,**params)


def local(folder,mode):
    manager=PersistentWorkspaceManager(folder/'work')
    task=dict(id='open')
    if mode=='initial':
        path,state=manager.create('compare two signals',dataset='synthetic',call_budget=3,harness_dir=REF)
        plan=dict(target_ws_dir=path,call_budget=3,mode=mode,seed_workspace_dir=None,extra_context_prefix='')
        (folder/'id').write_text(state['workspace_id'])
    else:
        plan=manager.prepare_execution_plan((folder/'id').read_text(),mode=mode,
            follow_up_question='test value against prior',follow_up_calls=1)
    def executor(**params):
        ws=folder/('session-'+mode)
        archive=ws/'.qe_archive'
        archive.mkdir(parents=True)
        seed=params['seed_workspace_dir']
        prior=[]
        if seed:
            base=seed/'prior_state' if mode=='continue' else seed
            prior=[json.loads(l) for l in (base/'.qe_archive/experiments.jsonl').read_text('utf8').splitlines()]
            if fingerprint(prior)!=read(folder/'commitment.json')['sha'] or digest(base/'factor.py')!=prior[0]['code_sha256']:
                raise ValueError('checkpoint drift')
        keys=['momentum','interaction'] if mode=='retry' else [{'initial':'momentum','resume':'interaction','continue':'value'}[mode]]
        records=prior.copy()
        for key in keys:
            action=dict(signal=key,smooth=5,hypothesis='test incremental '+key)
            (ws/'factor.py').write_text('signal = '+repr(key)+'\nsmooth = 5\n',encoding='utf8')
            result=experiment(task['id'],9011,action)
            row=dict(result,code_sha256=digest(ws/'factor.py'),file='factor.py',hypothesis=action['hypothesis'],
                     next_decision='contrast alternative',parent=fingerprint(records))
            (archive/(row['code_sha256']+'.py')).write_bytes((ws/'factor.py').read_bytes())
            records.append(row)
        (archive/'experiments.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in records),encoding='utf8')
        (ws/'notes.md').write_text('Contrast if evidence survives controls.')
        if mode=='initial':
            save(folder/'commitment.json',dict(sha=fingerprint(records)))
        save(folder/(mode+'.json'),dict(mode=mode,quota=params['call_budget'],reused=len(prior),evaluations=len(keys),
             sequence=[r['experiment_id'] for r in records],valid=all('statistics' in r for r in records),
             t=[r['statistics']['incremental_ols']['resid_full_ctrl_nw_t10'] for r in records]))
        return dict(run_id=mode,workspace_dir=str(ws),calls_used=len(keys),eval=dict(valid_research_complete=False))
    execute_plan(manager,plan,task=task,executor=executor,authorization=dict(id=mode,calls=plan['call_budget']))
    if mode=='initial':
        os._exit(73)


def crash():
    LAB.mkdir(exist_ok=True,parents=True)
    summary={}
    for mode in ('resume','retry','continue'):
        with tempfile.TemporaryDirectory(dir=LAB) as tmp:
            for action in ('initial',mode):
                start=time.monotonic()
                p=subprocess.run([sys.executable,'-m','quantevo.p05d.recovery',tmp,action],timeout=60)
                if p.returncode!=(73 if action=='initial' else 0):
                    raise RuntimeError('experiment failed')
                summary[mode]=dict(read(Path(tmp)/(action+'.json')),seconds=time.monotonic()-start,interruption_exit=73)
    assert summary['retry']['sequence']==summary['resume']['sequence']
    save(OUT/'recovery.json',summary)
    print(summary)


if __name__=='__main__':
    if len(sys.argv)==3:
        local(Path(sys.argv[1]),sys.argv[2])
    else:
        crash()
