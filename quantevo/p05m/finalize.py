"""Verify the registered follow-up separately. Do not rescore a failed draft."""
import json
import sqlite3
from datetime import datetime
from quantevo.p05i.audit import require
from quantevo.p05i.finalize import publish
from quantevo.p05j.facts import issues
from . import LAB,OUT,read,digest,fingerprint
from .contract import validate
from .method import paired_inputs
from .metric_signs import check,stock_scope,portfolio
from .review import facts


def run():
    initial=read(OUT/'initial_results.json')
    result=read(OUT/'results.json')
    spec=read(OUT/'prospective.json')
    plan=read(OUT/'protocol.json')
    task=spec['id']
    dst=OUT/'runs'/task
    root=LAB/'runs'/('k-'+task)
    require([r for r in result['attempts'] if r['task']!=task]==initial['attempts']
            and spec['initial_micro']==initial['micro'],'prior result changed')
    follow=[r for r in result['attempts'] if r['task']==task]
    require(len(follow)==spec['limit']==1 and not result['ready_without_requests'],'attempt count')
    row=follow[0]
    s=read(root/'state.json')
    audit=read(dst/'audit.json')
    require(s['question']==spec['question']==audit['question'] and row==audit['summary']
            and s['arm']=='M' and s['mode']==plan['mode'] and s['workbench'] and s['metric_sign_guard']
            and not s.get('method_scope_v2') and s['model']==plan['model'],'study drift')
    require(s['calls']==len(audit['attempts'])<=plan['max_calls'] and len(s['tools'])<=plan['heavy']
            and s['elapsed']<=plan['max_seconds'] and s['cny']<=plan['cap_research'],'resources')
    notes=(dst/'notes.md').read_text('utf8')
    require(digest(dst/'notes.md')==s['preregistration']['first_notes_sha256']
            and s['preregistration']['preregistered_before_first_eval'] and not validate(notes,s['question']),'plan')
    sent=[]
    for a in audit['attempts']:
        i=a['call']
        p=root/f'requests/{i}.json'
        require(a['request']==digest(p) and a['answer']==digest(root/f'answers/{i}.json'),'history')
        board=json.loads(read(p)['messages'][-1]['content'].split('task. ',1)[1])
        m=board['verified_metrics']
        if not m:continue
        f=facts(board['roles'],m)
        require(f==board['evidence_checks'],'directions')
        bt=board['roles'].get('bt')
        signs={bt:portfolio(m[bt])} if bt else {}
        require(board.get('portfolio_signs',{})==signs,'portfolio')
        sent.append(dict(call=i,directions=fingerprint(f),portfolio=signs))
    require(any(t['portfolio'] for t in sent),'no portfolio feedback')
    require(not row['checks']['engineering'] and not row['valid_complete'] and not row['draft_micro']
            and not row['final_micro'] and not row['reference_micro'],'unexpected adjudication')
    with sqlite3.connect((LAB/'ledger/shared.sqlite3').resolve().as_uri()+'?mode=ro',uri=True) as db:
        groups=[dict(run_id=u,role=r,state=t,count=n,micro=m) for u,r,t,n,m in db.execute(
            'select run_id,role,state,count(*),sum(charged_micro) from tickets group by 1,2,3 order by 1,2,3')]
    prior=read(OUT.parent/'p05l/summary.json')['cumulative_micro']
    used=sum(g['micro'] for g in groups)
    require(all(g['state']=='settled' for g in groups) and groups==sorted(result['ledger'],key=lambda x:
            (x['run_id'],x['role'],x['state'])) and sum(g['count'] for g in groups)==result['tickets']
            and initial['micro']+row['total_micro']==used==result['micro']<=8000000
            and prior+used<=20000000,'ledger mismatch')
    raw=(dst/'raw.md').read_text('utf8')
    package=read(root/'bound.json')
    receipts=[read(root/f'receipts/exp{i}.json') for i in (1,2)]
    source=[(dst/f'exp{i}.py').read_text('utf8') for i in (1,2)]
    require(all(digest(dst/f'exp{i}.py')==digest(root/f'receipts/exp{i}.py') for i in (1,2,3)),'code drift')
    post=dict(field_contract=validate(notes,s['question'],strict=True),
              perturbations=paired_inputs(*source,json.loads(notes)),
              old_metric_check=check(raw,package),expanded_metric_check=check(raw,package,beta=True),
              old_issues=issues(raw,*receipts,negation=True),
              scoped_issues=issues(raw,*receipts,negation=True,stock_volatility=stock_scope(s['question'],notes)))
    seconds=(root/'engineering.json').stat().st_mtime-datetime.fromisoformat(s['created_utc'].replace('Z','+00:00')).timestamp()
    publish(OUT/'final.json',dict(initial_count=len(initial['attempts']),initial_micro=initial['micro'],
            initial_valid=initial['valid'],prospective=task,prospective_micro=row['total_micro'],
            prospective_valid=row['valid_complete'],elapsed_through_automatic_checks=round(seconds,1),
            audit=digest(dst/'audit.json'),attempts=s['calls'],feedback=sent,
            draft_stops=list(s['drafts'].values()),post_study_only=post,
            tickets=result['tickets'],micro=used,cumulative_micro=prior+used))
    print(result['tickets'],used,prior+used,post)


if __name__=='__main__':run()
