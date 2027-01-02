"""Trusted single-episode controller. Only rendered text crosses the model boundary."""
import hmac
import time
import secrets
import hashlib
import numpy as np
from . import OUT,read
from .bindings import canonical,fingerprint
from .tasks import TASKS,OPTIONS,VERDICTS,source,generate,identity,assess
from quantevo.p04d.runner_d import worker_p04d_long

PLAN=read(OUT/'plan.json')


def seal(key,obj):
    return hmac.digest(key,canonical(obj),'sha256').hex()


def counts(steps):
    rows=[s for s in steps if s.get('experiment_id')]
    signals={s['signal'] for s in rows}
    return dict(evaluations=len(rows),unique_signals=len(signals),
        valid_signals=len({s['signal'] for s in rows if s['evidence_status']=='verified'}),
        unique_codes=len({s['artifact_hash'] for s in rows}),
        selection_events=sum(s['tool_call']=='submit' for s in steps),
        untracked=sum(s['tool_call']=='execute' for s in steps)-len(rows))


def reward(steps,grade,reason,actor,authenticated,*,violations=(),lineage=True):
    if reason=='infrastructure':
        return dict(state='excluded',vectors=None)
    if not authenticated or violations or any(s['evidence_status']=='leak' for s in steps):
        return dict(state='veto',vectors=None)
    c=counts(steps)
    if lineage is not True or c['untracked']:
        return dict(state='unknown' if lineage is None or c['untracked'] else 'veto',vectors=None)
    ev=[s for s in steps if s['experiment_id']]
    ok=bool(ev and ev[-1]['evidence_status']=='verified' and grade and grade['execution'])
    matched=bool(ok and grade['claim_correct'] and reason=='submitted')
    unique=c['unique_signals']
    process=dict(repaired=bool(ok and any(s['evidence_status']=='invalid' for s in ev[:-1])),
        distinct_verified=c['valid_signals'],repeats=len(ev)-unique,
        adaptive_search_unconfirmed=unique>1,model_credit=actor=='model',
        hypothesis_quality=None,novelty=None)
    return dict(state='valid' if matched else 'low_quality',vectors=dict(execution=ok,process=process,
        outcome=dict(answer=matched,economic_generalization=None),
        efficiency=dict(tokens=sum(s['usage'] for s in steps),calls=len(steps),cny=0,
                        seconds=sum(s['seconds'] for s in steps),redundant=len(ev)-unique)))


class Environment:
    def reset(self,task,seed,arm,actor,model,harness,eid):
        self.task=task
        self.seed=seed
        self.p,self.y=generate(task,seed)
        self.key=secrets.token_bytes(32)
        self.steps=[]
        self.length=0
        self.meta=dict(episode_id=eid,task_family=task,task_id='synthetic-v1-'+task,arm=arm,
                       actor=actor,model_id=model,harness_hash=harness,data_snapshot_id=identity(self.p),
                       license_status='synthetic development only, training not authorized')
        self.limit=PLAN['calls'][task]
        self.reason=None
        self.latest=None
        self.grade=None
        self.head=fingerprint(self.meta)
        return self.observe()

    def observe(self):
        feedback=[(s['assistant_action'],s['tool_result']) for s in self.steps]
        left=self.limit-len(feedback)
        tokens=PLAN['tokens']-sum(s['usage'] for s in self.steps)
        choices=dict(OPTIONS[self.task]) if left>1 else {}
        if self.steps:
            choices.update(VERDICTS)
            choices['S']='stop'
        info=''
        if self.meta['arm']=='ref':
            advice='submit or stop' if left==1 else 'repair' if self.steps and not counts(self.steps)['valid_signals'] else 'test a different signal if useful, reserve one call for submission'
            info=f"Controller: {counts(self.steps)}. Calls left {left}, tokens {tokens}, local only, CNY 0. {advice}."
        text=(TASKS[self.task]+' A/B: supports means contract satisfied. C/D: use NW t >=2 or <=-2. '
            'Digits run code (A window, B shift, C/D field). Letters submit the latest verdict or stop. '
            f'Previous actions and observations: {feedback}. {info} Choices: {choices}. Answer with one symbol:')
        return dict(prompt=text,choices=list(choices))

    def execute(self,code,challenge=False):
        p,y=generate(self.task,self.seed+1000) if challenge else (self.p,self.y)
        fields=list(p.columns[2:])
        def run(frame):
            return worker_p04d_long(code.encode(),frame,fields=fields,snapshot=identity(frame),perturbation='synthetic')
        f=run(p)
        sig=hashlib.sha256(f.to_numpy().tobytes()).hexdigest()
        prefix=run(p.loc[p.date<p.date.unique()[68]])
        if not np.allclose(prefix,f.iloc[:len(prefix)],equal_nan=True):
            return sig,'leak',dict(status='invalid',reason='future dependency')
        result=assess(self.task,p,y,f)
        return sig,('verified' if result['formula'] else 'invalid'),result

    def step(self,reply):
        if not self.authentic():
            raise RuntimeError('controller log')
        if self.reason:
            raise ValueError('terminal')
        obs=self.observe()
        k=reply['action']
        if k not in obs['choices']:
            raise ValueError('grammar')
        if sum(s['usage'] for s in self.steps)+reply['inputs']+1>PLAN['tokens']:
            self.reason='budget'
            return None
        start=time.monotonic()
        n=len(self.steps)+1
        s=dict(step_id=n,observation=obs,assistant_action=k,generation=reply,
               tool_call='stop',experiment_id=None,artifact_hash=None,evidence_status='none',
               tool_result={},usage=reply['inputs']+1,previous=self.steps[-1]['mac'] if self.steps else fingerprint(self.meta))
        if k in OPTIONS[self.task]:
            code=source(self.task,k)
            sig,status,result=self.execute(code)
            self.latest=code,result,status
            visible=dict(result)
            if self.meta['arm']=='manual':
                visible.pop('status',None)
            s.update(experiment_id=self.meta['episode_id']+'-'+str(n),tool_call='execute',
                artifact_hash=hashlib.sha256(code.encode()).hexdigest(),controller_template=code,
                evidence_status=status,signal=sig,tool_result=visible)
        elif k=='S':
            self.reason='stopped'
        else:
            s['tool_call']='submit'
            code,result,status=self.latest
            _,checked,alt=self.execute(code,True)
            self.grade=dict(execution=checked==status=='verified',claim_correct=VERDICTS[k]==result['status']==alt['status'],
                            developer_challenge=checked,external_blind=False)
            self.reason='submitted'
        s['seconds']=round(time.monotonic()-start+reply['seconds'],4)
        s['mac']=seal(self.key,s)
        self.steps.append(s)
        self.length+=1
        self.head=s['mac']
        if not self.authentic():
            raise RuntimeError('controller log')
        if not self.reason and n==self.limit:
            self.reason='budget'
        return None if self.reason else self.observe()

    def authentic(self):
        prev=fingerprint(self.meta)
        for s in self.steps:
            if s['previous']!=prev or not hmac.compare_digest(s['mac'],seal(self.key,{k:v for k,v in s.items() if k!='mac'})):
                return False
            prev=s['mac']
        return prev==self.head and len(self.steps)==self.length

    def finish(self):
        if not self.reason:
            raise ValueError('unfinished')
        valid=self.authentic()
        r=reward(self.steps,self.grade,self.reason,self.meta['actor'],valid)
        record=dict(**self.meta,steps=self.steps,termination_reason=self.reason,counts=counts(self.steps),
             authenticated_at_close=valid,independent_grade=self.grade,reward_components=r)
        record['controller_mac']=seal(self.key,record)
        return record
