"""Read-only stage verification. Original research marks and post-study checks are separate."""
import json
import sqlite3
from datetime import datetime
from quantevo.p05i.audit import require
from quantevo.p05i.finalize import publish
from quantevo.p05l.design import meaning
from quantevo.p05j.facts import issues
from . import LAB,OUT,read,digest,fingerprint
from .metric_signs import check,exposure_text
from .review import facts
from .contract import validate


def run():
    plan=read(OUT/'protocol.json')
    result=read(OUT/'initial_results.json')
    expected={t for pair in plan['pairs'] for t in pair}|set(plan['additional'])
    require({a['task'] for a in result['attempts']}==expected,'cohort changed')
    records={}
    for row in result['attempts']:
        task=row['task']
        root=LAB/'runs'/('k-'+task)
        dst=OUT/'runs'/task
        audit=read(dst/'audit.json')
        s=read(root/'state.json')
        require(audit['summary']==row and s['workbench'] and s['arm']==task[-1].upper()
                and s['question']==plan['questions'][task.split('-')[0]] and s['mode']==plan['mode']
                and s['model']==plan['model'] and not s.get('metric_sign_guard'),'run drift')
        require(s['calls']<=plan['max_calls'] and len(s['tools'])<=plan['heavy']
                and s['elapsed']<=plan['max_seconds'] and s['cny']<=plan['cap_research'],'resource bound')
        require(digest(dst/'notes.md')==s['preregistration']['first_notes_sha256']
                and s['preregistration']['preregistered_before_first_eval'],'unsealed')
        if s['arm']=='M':
            require(not validate((dst/'notes.md').read_text('utf8'),s['question']),'method')
        sent=[]
        for attempt in audit['attempts']:
            i=attempt['call']
            path=root/f'requests/{i}.json'
            require(attempt['request']==digest(path) and attempt['answer']==digest(root/f'answers/{i}.json'),'history')
            if s['arm']!='M':continue
            packet=json.loads(read(path)['messages'][-1]['content'].split('task. ',1)[1])
            if packet['verified_metrics']:
                f=facts(packet['roles'],packet['verified_metrics'])
                require(packet['evidence_checks']==f,'direction feedback drift')
                sent.append(dict(call=i,hash=fingerprint(f)))
        end=root/('replication.json' if row['checks']['engineering'] else 'engineering.json')
        seconds=end.stat().st_mtime-datetime.fromisoformat(s['created_utc'].replace('Z','+00:00')).timestamp()
        rec=dict(audit=digest(dst/'audit.json'),elapsed_through_automatic_checks=round(seconds,1),
                 calls=s['calls'],operations=len(s['tools']),micro=row['total_micro'],valid=row['valid_complete'],
                 feedback=sent)
        b=read(root/'bound.json')
        if b.get('roles',{}).get('bt'):
            text=(dst/'raw.md').read_text('utf8')
            rec['post_study_only']=dict(before=meaning(text,b),adjusted_scope=meaning(exposure_text(text,b['roles']),b),
                metric_guard=check(text,b),retained_issues=issues(text,*[read(root/'receipts'/(b['roles'][k]+'.json'))
                    for k in ('main','challenge')],negation=True))
        if row['checks']['engineering']:
            require(audit['package']['package']==fingerprint(b)==read(dst/'source.json')['package'],'source verdict binding')
            exported=LAB/'exports'/task
            require(all(digest(exported/name)==sha for name,sha in read(exported/'manifest.json').items()),'export drift')
            require(read(exported/'audit.json')==audit,'unmatched export')
            rec['offline']=read(LAB/('offline-'+task+'.json'))
        records[task]=rec
    with sqlite3.connect((LAB/'ledger/shared.sqlite3').resolve().as_uri()+'?mode=ro',uri=True) as db:
        ids=[x['run_id'] for x in result['ledger']]
        query=('select role,state,count(*),sum(charged_micro),sum(prompt_tokens),sum(completion_tokens) '
               'from tickets where run_id in ('+','.join('?' for _ in ids)+') group by 1,2 order by 1,2')
        groups=[dict(role=r,state=s,count=n,micro=m,input_tokens=p,output_tokens=c)
            for r,s,n,m,p,c in db.execute(query,ids)]
    used=sum(r['micro'] for r in groups)
    prior=read(OUT.parent/'p05l/summary.json')['cumulative_micro']
    require(used==sum(r['micro'] for r in records.values())==result['micro']<=8000000 and prior+used<=20000000,'cost')
    publish(OUT/'verified.json',dict(micro=used,total_micro=prior+used,ledger=groups,runs=records))
    print(used,prior+used,groups)
    for t,r in records.items():
        print(t,r['elapsed_through_automatic_checks'],r.get('post_study_only'))


if __name__=='__main__':run()
