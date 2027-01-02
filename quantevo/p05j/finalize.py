"""Offline integrity and billing checks. No publication of model traffic or signing keys."""
import json
import re
import sqlite3
import sys
from quantevo.p05i.audit import research,ticket,require
from quantevo.p05i.replicate import check
from quantevo.p05i.control import evidence
from quantevo.p05i.verify import validate_replay,FIELDS
from quantevo.p05i.binding import metrics,bind
from quantevo.p05i.finalize import publish,complete
from . import LAB,RUNS,OUT,TASKS,CAP,read,save,digest,fingerprint
from .pilot import prior
from .review import request,decode,dossier
from .facts import add_periods,gate_audit


def reader(db,data,result,kind,uid):
    saved=read(LAB/'readers'/(uid+'.json'))
    req=request(data,kind)
    require(saved['request']==fingerprint(req),'reader input mismatch')
    ans=saved['answer']
    cost=ticket(db,uid,'j_'+kind,1,req,ans)
    require(result==decode(data,kind,uid,ans),'reader output mismatch')
    return cost


def drafts(db,root,s,b,dest,records):
    count=0
    cost=0
    accepted=[]
    index=[]
    for key,row in s.get('drafts',{}).items():
        d=root/'drafts'/key
        original=read(d/'original.json')
        norm=dict(text=re.sub(r'\s+','',original['raw']),claims=re.sub(r'\s+','',original['claims']))
        require(fingerprint(norm)==key,'draft drift')
        public=dest/'drafts'/str(row['after'])
        publish(public/'original.json',original)
        if 'review' in row:
            count+=1
            verdict=read(d/'review.json')
            payload=read(d/'dossier.json')
            require(fingerprint(verdict)==row['review'],'review history')
            roles=b['roles']
            report,_,err=bind(original['raw'],{i:records[i] for i in roles.values()},b['hashes'],roles,extended=True)
            proposal=b|dict(report=report,claims=json.loads(original['claims']))
            add_periods(proposal,records)
            require(not err and payload==dossier(root,s,proposal),'draft not bound')
            cost+=reader(db,payload,verdict,'draft',s['run']+'-draft-'+str(count))
            publish(public/'review.json',verdict)
            if verdict['passed']:
                accepted.append(key)
                require(not row['errors'] and proposal['report']==b['report'] and proposal['claims']==b['claims'],
                        'accepted draft differs from submission')
        index.append(dict(digest=key,**row))
    publish(dest/'drafts/index.json',index)
    sub=s.get('submitted',{})
    ok=(1<=count<=4 and accepted==[sub.get('draft')] and index[-1]['digest']==sub['draft']
        and index[-1]['review']==sub['review'] and index[-1]['after']==sub['after'])
    return ok,cost


def grade(db,task):
    root=RUNS/('j-'+task)
    dest=OUT/'runs'/task
    s,b,errors=check(root)
    require(s['run']=='j-'+task and s['question']==TASKS[task]+' 反证只剥离过去五日收盘收益 ret5 的线性影响。'
            and s['task_id']==task and s['strict_sample'] and s['j'] and s['inference_checks'],'wrong study')
    require((not errors)==read(root/'engineering.json')['engineering'],'engineering drift')
    cost=research(db,root,s)
    records=evidence(root,s,True)
    pre,pre_cost=drafts(db,root,s,b,dest,records)
    final_cost=0
    flags={'engineering':not errors}
    decisions=None
    if not errors:
        decisions=gate_audit(b)
        flags.update(validate_replay(root,s,b,lab=LAB))
        data=dossier(root,s,b)
        for role in ('finance','semantic'):
            verdict=read(root/(role+'.json'))
            final_cost+=reader(db,data,verdict,role,s['run']+'-final-'+role)
            flags[role]=verdict['passed']
            publish(dest/(role+'.json'),verdict)
        source=read(OUT/'source_audit.json').get(task,{})
        flags['source_audit']=source.get('package')==fingerprint(b) and source.get('pass') is True and bool(source.get('reason'))
        publish(dest/'report.md',b['report'])
        publish(dest/'bindings.json',b['citations'])
        publish(dest/'replication.json',read(root/'replication.json'))
    experiments=[]
    for t in s['tools']:
        i=t['experiment']
        r=records[i]
        publish(dest/(i+'.py'),(root/'receipts'/(i+'.py')).read_bytes())
        experiments.append(dict(**t,metrics=metrics(r),periods=r.get('statistics',{}).get('period_mean_rank_ic',{}),
            prefix=r.get('causality'),evidence=fingerprint({k:r.get(k) for k in FIELDS})))
    for name in ('notes.md','claims.json','report.md'):
        path=root/'workspace'/name
        if path.exists():publish(dest/('raw.md' if name=='report.md' else name),path.read_bytes())
    summary=dict(task=task,calls=s['calls'],status=s['status'],seconds=s['elapsed'],research_micro=cost,
        draft_micro=pre_cost,final_micro=final_cost,total_micro=cost+pre_cost+final_cost,
        checks=flags,draft_approved=pre,errors=errors,valid_complete=pre and complete(flags),
        verdict=b.get('claims',{}).get('verdict'),joint=b.get('checks'),financial_conditions=decisions)
    publish(dest/'audit.json',dict(summary=summary,question=s['question'],model=s['model'],panel_sha256=s['panel_sha256'],
        roles=b.get('roles'),package=s.get('submitted'),workspace=s['snapshot'],config=s['config'],history=s['history'],
        preregistration=s['preregistration'],experiments=experiments,denials=s.get('denials',[]),
        submission_checks=s.get('submission_checks',[])))
    print(task,summary['valid_complete'],flags,summary['total_micro'],flush=True)
    return summary


def run(tasks):
    uri=(LAB/'ledger/shared.sqlite3').resolve().as_uri()+'?mode=ro'
    with sqlite3.connect(uri,uri=True) as db:
        rows=[grade(db,t) for t in tasks]
        if set(tasks)!=set(TASKS):return
        from .repair import verify
        repair_cost=verify(db)
        n,used=db.execute('select count(*),sum(charged_micro) from tickets').fetchone()
        old=prior()
        require(used==sum(r['total_micro'] for r in rows)+repair_cost and used<=CAP and old+used<=20000000,'ledger drift')
        report=dict(attempts=rows,valid=sum(r['valid_complete'] for r in rows),repair_micro=repair_cost,
                    tickets=n,previous_micro=old,j_micro=used,total_micro=old+used)
        publish(OUT/'results.json',report)
        print('tickets',n,'J',used,'total',old+used)


if __name__=='__main__':run(sys.argv[1:] or sorted(TASKS))
