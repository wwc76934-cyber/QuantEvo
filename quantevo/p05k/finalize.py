"""Offline integrity and billing checks. No publication of model traffic or signing keys."""
import json
import re
import sqlite3
import sys
from quantevo.p05i.audit import ticket as parent_ticket,require
from quantevo.p05i.replicate import check
from quantevo.p05i.control import evidence
from quantevo.p05i.verify import validate_replay,FIELDS
from quantevo.p05i.binding import metrics,bind
from quantevo.p05i.finalize import publish,complete
from . import LAB,RUNS,OUT,DB,CAP,read,save,digest,fingerprint
from .pilot import prompt as study_prompt
from .review import prompt,decode,dossier
from quantevo.p05j.facts import add_periods,gate_audit


def ticket(db,uid,role,n,req,ans):
    if OUT.name in ('p05n','p05o','p05p'):
        if OUT.name=='p05p':from quantevo.p05p import DESIGN
        elif OUT.name=='p05o':from quantevo.p05o import DESIGN
        else:from quantevo.p05n import DESIGN
        thinking=OUT.name=='p05o' and role=='n_design' and uid=='o-short-thinking'
        model=DESIGN['strong' if OUT.name!='p05p' and uid.endswith('-pro') else 'model']
        if OUT.name=='p05p':
            thinking=role=='n_design' and uid.endswith('-on')
            if role=='research':
                log=read(RUNS/uid/'reasoning.json')
                step=log[n-1]
                from quantevo.p05p import route
                thinking=route(read(RUNS/uid/'state.json')['reasoning'],req,log[:n-1])
                require(step['request']==fingerprint(req) and step['thinking']==thinking,'reasoning drift')
        if not ans.get('fault'):
            return parent_ticket(db,uid,role,n,req,ans,expected_model=model,thinking=thinking)
        from quantevo.p05n.diagnostics import failed_ticket
        return failed_ticket(db,uid,role,n,req,ans,model,thinking=thinking)
    if ans.get('fault')!=402:return parent_ticket(db,uid,role,n,req,ans)
    require(set(ans)=={'fault','model_wait_s','settlement','reservation'},'nonempty payment failure')
    model='deepseek-ai/DeepSeek-V4.1-Flash'
    payload=dict(model=model,messages=req['messages'],temperature=.4,
        max_tokens=min(req.get('max_tokens') or 4096,4096),stream=True,
        stream_options={'include_usage':True},enable_thinking=False)
    if req.get('tools'):payload['tools']=req['tools']
    row=db.execute('select request_fp,role,model,observed_model,state,charged_micro,reserved_micro from tickets '
                   'where run_id=? and attempt_index=?',(uid,n)).fetchone()
    a,b=ans['reservation'],ans['settlement']
    amount=a['reserved_micro']
    require(row==(fingerprint(payload),role,model,'','uncertain_http_402',amount,amount)
            and not b['observed_models'] and a['request_fp']==row[0] and b['run_id']==uid and b['attempt_index']==n
            and b['state']==row[4] and b['charged_micro']==b['reserved_micro']==amount,'payment failure ticket')
    return amount


def research(db,root,s):
    require(s['run_mode']=='autonomous_cloud_model' and s['panel_kind']=='real_16y'
            and s['egress_scope']=='signed_aggregate_only' and s['run']==root.name,'run context')
    cost=0
    for n in range(1,s['calls']+1):
        req=read(root/f'requests/{n}.json')
        ans=read(root/f'answers/{n}.json')
        if OUT.name not in ('p05n','p05o','p05p') and ans.get('fault') in (502,504) and ans['settlement']['observed_models']==[s['model']]:
            # An interrupted stream may identify its model before returning no usable answer.
            require(set(ans)=={'fault','model_wait_s','settlement','reservation'},'nonempty fault')
            payload=dict(model=s['model'],messages=req['messages'],temperature=.4,
                max_tokens=min(req.get('max_tokens') or 4096,4096),stream=True,
                stream_options={'include_usage':True},enable_thinking=False)
            if req.get('tools'):payload['tools']=req['tools']
            row=db.execute('select request_fp,role,model,observed_model,state,charged_micro,reserved_micro from tickets '
                 'where run_id=? and attempt_index=?',(s['run'],n)).fetchone()
            a,b=ans['reservation'],ans['settlement']
            amount=a['reserved_micro']
            require(s['model']=='deepseek-ai/DeepSeek-V4.1-Flash' and row==(fingerprint(payload),'research',
                s['model'],s['model'],'uncertain_interrupted',amount,amount) and a['request_fp']==row[0]
                and b['run_id']==s['run'] and b['attempt_index']==n and b['state']==row[4]
                and b['charged_micro']==b['reserved_micro']==amount and not b['breaker_tripped'],'interrupt')
            cost+=amount
        else:cost+=ticket(db,s['run'],'research',n,req,ans)
    require(cost==round(s['cny']*1e6),'incorrect research total')
    return cost


def reader(db,data,result,kind,uid):
    saved=read(LAB/'readers'/(uid+'.json'))
    req=dict(messages=[dict(role="user",content=prompt(data,kind))])
    require(saved['request']==req,'reader input mismatch')
    ans=saved['answer']
    cost=ticket(db,uid,'k_'+kind,1,req,ans)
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


def grade(db,task,output=OUT):
    root=RUNS/('k-'+task)
    dest=output/'runs'/task
    if OUT.name=='p05p' and not (root/'engineering.json').exists():
        from quantevo.p05p.interrupted import design_failure
        return design_failure(db,root,dest)
    s,b,errors=check(root)
    require(s['run']=='k-'+task and s['task_id']==task and s['strict_sample'] and s['j'] and s['inference_checks'],'wrong study')
    require((root/'config/prompt').read_text('utf8')==study_prompt(s['question'],s['arm'],s['mode'],s['chain_cap'],
        preview=s.get('pair_preview',False),p=s.get('protocol_p',False)),'prompt drift')
    require(s['cny']<=s['chain_cap']<=1.5,'budget')
    require((not errors)==read(root/'engineering.json')['engineering'],'engineering drift')
    if OUT.name in ('p05n','p05o','p05p'):
        from quantevo.p05n.diagnostics import denied_last
        denied=denied_last(db,root,s)
        if denied:
            require(errors and not s.get('submitted'),'cannot promote halted job')
            publish(dest/'denied.json',denied)
            s=dict(s,calls=s['calls']-1)
    cost=research(db,root,s)
    records=evidence(root,s,True)
    if s['arm'] in ('N','T','O'):
        from quantevo.p05n.workbench import artifacts
        for name in ('discussion.json','signals.py'):
            file=root/'workspace'/name
            if file.is_file() and not file.is_symlink():
                publish(dest/(name+'.txt'),file.read_bytes())
        if not errors:publish(dest/'evidence.json',artifacts(root,s,records)[2])
    pre,pre_cost=drafts(db,root,s,b,dest,records)
    if s['arm']=='B0':pre=not errors
    ref_cost=0
    final_cost=0
    flags={'engineering':not errors}
    decisions=None
    if not errors:
        decisions=gate_audit(b)
        if (root/'replication.json').exists():
            flags.update(validate_replay(root,s,b,lab=LAB))
            ref_cost=reference_audit(db,root,s,dest)
            if not read(root/'replication.json').get('formula_reference'):flags['formula']=None
            publish(dest/'replication.json',read(root/'replication.json'))
        data=dossier(root,s,b)
        for role in ('finance','semantic'):
            verdict=read(root/(role+'.json'))
            final_cost+=reader(db,data,verdict,role,s['run']+'-final-'+role)
            flags[role]=None if OUT.name in ('p05l','p05m','p05n','p05o','p05p') and verdict.get('fault') else verdict['passed']
            publish(dest/(role+'.json'),verdict)
        source=read(OUT/'source_audit.json').get(task,{}) if (OUT/'source_audit.json').exists() else {}
        flags['source_audit']=source.get('package')==fingerprint(b) and source.get('pass') is True and bool(source.get('reason'))
        if OUT.name in ('p05l','p05m','p05n','p05o','p05p'):
            if not source:flags['source_audit']=None
            path=OUT/'stress'/(task+'.json')
            stress=read(path) if path.exists() else {}
            if flags['source_audit']:
                require(stress.get('package')==fingerprint(b) and stress['reference']==digest(root/'reference.py') and
                    all(stress['checks'][k]['match'] is True for k in ('main','challenge')),'missing method stress check')
        publish(dest/'report.md',b['report'])
        publish(dest/'bindings.json',b['citations'])
    experiments=[]
    for t in s['tools']:
        i=t['experiment']
        r=records[i]
        publish(dest/(i+'.py'),(root/'receipts'/(i+'.py')).read_bytes())
        experiments.append(dict(**t,metrics=metrics(r),periods=r.get('statistics',{}).get('period_mean_rank_ic',{}),
            prefix=r.get('causality'),evidence=fingerprint({k:r.get(k) for k in FIELDS})))
    for name in ('notes.md','claims.json','report.md'):
        path=root/'workspace'/name
        if path.is_file() and not path.is_symlink():publish(dest/('raw.md' if name=='report.md' else name),path.read_bytes())
    summary=dict(task=task,arm=s['arm'],mode=s['mode'],process=process(root,s),reference_micro=ref_cost,calls=s['calls'],status=s['status'],seconds=s['elapsed'],research_micro=cost,
        draft_micro=pre_cost,final_micro=final_cost,total_micro=cost+pre_cost+final_cost+ref_cost,
        checks=flags,draft_approved=pre,errors=errors,valid_complete=pre and complete(flags),
        verdict=b.get('claims',{}).get('verdict'),joint=b.get('checks'),financial_conditions=decisions)
    if OUT.name in ('p05l','p05m','p05n','p05o','p05p'):
        from quantevo.p05l.audit import extend
        extend(root,s,summary,dest)
    publish(dest/'audit.json',dict(summary=summary,question=s['question'],model=s['model'],panel_sha256=s['panel_sha256'],
        roles=b.get('roles'),package=s.get('submitted'),workspace=s['snapshot'],config=s['config'],history=s['history'],
        preregistration=s['preregistration'],experiments=experiments,denials=s.get('denials',[]),
        submission_checks=s.get('submission_checks',[]),failures=s.get('failures',[]),probes=s.get('synthetic',[]),
        attempts=[dict(call=i,request=digest(root/f'requests/{i}.json'),answer=digest(root/f'answers/{i}.json'),
            fault=read(root/f'answers/{i}.json').get('fault')) for i in range(1,s['calls']+1)]))
    print(task,summary['valid_complete'],flags,summary['total_micro'],flush=True)
    return summary


def reference_audit(db,root,s,dest):
    from .reference import request,extract
    uid=s['run']+'-reference'
    path=root/'preregistered.md'
    meta=read(root/'reference.json')
    item=read(LAB/'readers'/(uid+'.json'))
    ans=item['answer']
    require(item['request']==dict(messages=[dict(role='user',content=request(path.read_bytes().decode()))])
            and meta['response']==fingerprint(ans) and meta['notes']==digest(path),'reference exposure')
    code=extract(ans)
    if code:
        require((root/'reference.py').read_bytes()==code.encode() and digest(root/'reference.py')==meta['source'],'changed reference')
        publish(dest/'reference.py',code)
    else:require(not meta['source'],'reference unavailable')
    publish(dest/'reference.json',meta)
    return ticket(db,uid,'independent_reference',1,item['request'],ans)


def process(root,s):
    events=s.get('failures',[])
    repeat=0
    last=None
    streak=peak=0
    for i in range(1,s['calls']+1):
        ans=read(root/f'answers/{i}.json')
        action=[t['function'] for t in ans.get('tool_calls',[])]
        if action and action==last:
            repeat+=1
            streak+=1
        else:streak=int(bool(action))
        peak=max(peak,streak)
        last=action
    durations=[e['resolved']-e['after'] for e in events if e.get('resolved')]
    tools=s['tools']
    failed=[t for t in tools if not t['eligible'] or t.get('duplicate_of') or t.get('different_sample')]
    return dict(errors=len(events),resolved=len(durations),delays=durations,repeated_actions=repeat,max_streak=peak,
                rejected_repeats=sum(e['repeat']>0 for e in events),failed_ops=len(failed),
                failed_seconds=round(sum(t['seconds'] for t in failed),3),
                tool_seconds=round(sum(t['seconds'] for t in tools),3),
                synthetic_seconds=round(sum(t['seconds'] for t in s.get('synthetic',[])),3),
                calls_left=s['limit']-s['calls'],remaining=s['remaining_cny'],
                model_seconds=s['model_wait_s'],derived=any('_k_primary = compute' in
                    (root/'receipts'/(t['experiment']+'.py')).read_text('utf8') for t in tools),
                full_files=all((root/'workspace'/name).is_file() for name in ['notes.md','factor.py','claims.json','report.md']))


def database():
    return sqlite3.connect(DB.resolve().as_uri()+'?mode=ro',uri=True)


def run(tasks):
    with database() as db:
        pending=[t for t in tasks if read(RUNS/('k-'+t)/'state.json')['status']=='ready']
        rows=[grade(db,t) for t in tasks if t not in pending]
        cost=sum(r['total_micro'] for r in rows)
        ledger=[dict(run_id=k,role=r,state=s,count=n,micro=c) for k,r,s,n,c in db.execute(
            'select run_id,role,state,count(*),sum(charged_micro) from tickets group by 1,2,3 order by 1,2,3')]
        used=sum(x['micro'] for x in ledger)
        for x in ledger:
            if x['role'] in ('proposer','behavior','contrast','synthetic_repair','availability','n_probe','n_design'):
                saved=read(LAB/'readers'/(x['run_id']+'.json'))
                cost+=ticket(db,x['run_id'],x['role'],1,saved['request'],saved['answer'])
        require(cost==used<=CAP*1000000 and not any(x['state']=='reserved' for x in ledger),'unreconciled tickets')
        publish(OUT/'results.json',dict(attempts=rows,ready_without_requests=pending,valid=sum(r['valid_complete'] for r in rows),
            tickets=sum(x['count'] for x in ledger),micro=used,ledger=ledger))


if __name__=='__main__':
    with database() as db:
        for task in sys.argv[1:]:grade(db,task)
