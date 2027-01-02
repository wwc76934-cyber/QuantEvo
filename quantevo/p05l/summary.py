"""Reconcile the matched study and expose only aggregate timing and approved evidence."""
from datetime import datetime
import difflib
import sqlite3

from quantevo.p05i.audit import require
from quantevo.p05i.finalize import publish
from . import LAB,OUT,read,digest


def run():
    result=read(OUT/'results.json')
    fixes=read(OUT/'pair_audit.json')
    plan=read(OUT/'freeze.json')
    old=read(OUT.parent/'p05k/results.json')
    require(old['micro']==6938352 and result['micro']<=10000000 and
            old['micro']+result['micro']<=20000000,'budget')
    require(len(fixes['rows'])==16 and len(result['attempts'])==4,'incomplete')
    with sqlite3.connect((LAB/'ledger/shared.sqlite3').resolve().as_uri()+'?mode=ro',uri=True) as db:
        groups=[dict(role=r,count=n,state=s,micro=m,prompt_tokens=p,completion_tokens=c)
            for r,s,n,m,p,c in db.execute('select role,state,count(*),sum(charged_micro),sum(prompt_tokens),sum(completion_tokens) from tickets group by 1,2 order by 1,2')]
        require(sum(r['micro'] for r in groups)==result['micro'],'ledger')
    units={}
    for row in result['attempts']:
        task=row['task']
        root=LAB/'runs'/('k-'+task)
        path=OUT/'runs'/task
        audit=read(path/'audit.json')
        s=read(root/'state.json')
        require(s['workbench'] and s['model']==plan['model'] and s['arm']==task[-1].upper()
            and s['question']==plan['questions'][int(task.startswith('amount'))],'assignment')
        require(audit['summary']==row and s['calls']<=24 and len(s['tools'])<=16 and s['elapsed']<=1200
            and row['research_micro']<=1500000,'run integrity')
        end=root/('replication.json' if row['checks']['engineering'] else 'engineering.json')
        seconds=end.stat().st_mtime-datetime.fromisoformat(s['created_utc'].replace('Z','+00:00')).timestamp()
        units[task]=dict(record=digest(path/'audit.json'),research_seconds=row['seconds'],
            through_automatic_checks_seconds=round(seconds,1),total_micro=row['total_micro'],
            tools=len(s['tools']),research_calls=s['calls'],valid=row['valid_complete'])
        if task=='range-k':
            error=s['failures'][0]
            before=root/'versions'/error['source']
            require(digest(before)==error['source'],'variant changed')
            after=root/'workspace/variant.py'
            require(after.read_text('utf8') in (path/'exp2.py').read_text('utf8'),'variant source')
            diff=list(difflib.unified_diff(before.read_text('utf8').splitlines(),after.read_text('utf8').splitlines(),lineterm=''))
            publish(OUT/'range_k_change.json',dict(call=error['after'],before=digest(before),after=digest(after),
                prior=before.read_text('utf8'),diff=diff,feedback=error['observed'],method_preserved=False))
    arms={}
    for arm in 'KL':
        pairs=[r for r in fixes['rows'] if r['arm']==arm]
        faults=[r for r in pairs if not r['control']]
        controls=[r for r in pairs if r['control']]
        studies=[r for r in result['attempts'] if r['arm']==arm]
        require(len(faults)==6 and len(controls)==2 and len(studies)==2,'missing pairs')
        arms[arm]=dict(first_verified=sum(r['first'] for r in faults),final_verified=sum(r['last'] for r in faults),
            controls_modified=sum(r['changed'] for r in controls),controls_correct=sum(r['last'] for r in controls),
            repair_micro=sum(r['micro'] for r in pairs),research_with_review_micro=sum(r['total_micro'] for r in studies),
            valid=sum(r['valid_complete'] for r in studies))
    require(sum(u['total_micro'] for u in units.values())+fixes['micro']==result['micro'],'totals')
    publish(OUT/'summary.json',dict(live_micro=result['micro'],cumulative_micro=old['micro']+result['micro'],
        stage_cap_micro=10000000,combined_cap_micro=20000000,arms=arms,studies=units,billing=groups))
    print(arms,units)


if __name__=='__main__':run()
