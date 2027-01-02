"""Offline reconciliation of the fixed 12-start release, independently of the live batch."""
import json
import sqlite3
from . import DESIGN,LAB,OUT,read,digest
from .diagnostics import request,summarize
from .graph import compile_graph
from quantevo.p05i.audit import require
from quantevo.p05i.finalize import publish


def run():
    results=read(OUT/'results.json')
    cases=read(OUT/'summary.json')['cohort']
    costs={}
    for phase in 'klmno':
        path=LAB.parent/('p05'+phase)/'ledger/shared.sqlite3'
        with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as db:
            rows=db.execute('select state,count(*),sum(charged_micro) from tickets group by state').fetchall()
            costs[phase]={k:dict(calls=n,micro=c) for k,n,c in rows}
            require('reserved' not in costs[phase],'pending ticket')
            if phase=='o':
                tokens=db.execute('select role,count(*),sum(prompt_tokens),sum(completion_tokens),sum(reasoning_tokens),sum(charged_micro) from tickets group by role').fetchall()
                require(not db.execute('select tripped from breaker where id=1').fetchone()[0],'breaker')
    cumulative=sum(a['micro'] for phase in costs.values() for a in phase.values())
    require(cumulative==DESIGN['prior']+results['micro']<=20000000 and
        results['micro']<=DESIGN['cap'] and costs['o']=={'settled':dict(calls=results['tickets'],micro=results['micro'])},'ledger')
    checks={}
    for row in read(OUT/'diagnostics.json'):
        uid=row['id']
        stored=read(LAB/'readers'/(uid+'.json'))
        require(stored['request']==request() and summarize(uid,stored['answer'])==row,'response drift')
        a=row['answer']
        try:
            _,meta=compile_graph(a['main'],a['challenge'])
        except (KeyError,ValueError,SyntaxError):
            meta=None
        checks[uid]=dict(valid_call=bool(a),separate_window_correct=a.get('rows')==26,
            expression_pair_parses=bool(meta),dependencies=meta)
    require(set(cases)=={t for pair in DESIGN['sequence'] for t in pair},'cohort drift')
    recomputed={}
    for task,c in cases.items():
        folder=OUT/'runs'/task
        audit=read(folder/'audit.json')
        require(audit['summary']==next(r for r in results['attempts'] if r['task']==task),'grade drift')
        if c['sealed']:
            require(digest(folder/'sealed.md')==audit['preregistration']['first_notes_sha256'],'registration drift')
        if not c['bt']:continue
        for t in audit['experiments']:
            require(digest(folder/(t['experiment']+'.py'))==t['code'],'code drift')
        if not audit['summary']['checks']['engineering']:
            rec=read(folder/'recheck.json')
            require(rec['matched'] and not rec['independent_formula'] and set(rec['records'])==set(audit['roles'].values()),'missing recheck')
            recomputed[task]='same_source'
        else:
            require(audit['summary']['checks']['reproduction'] and audit['summary']['checks']['common_sample'],'failed replay')
            manifest=read(LAB/'exports'/task/'manifest.json')
            require(all(digest(LAB/'exports'/task/k)==v for k,v in manifest.items()),'manifest')
            require(read(LAB/'exports'/task/'audit.json')==audit,'export drift')
            recomputed[task]='submitted_replay'
    publish(OUT/'reconciliation.json',dict(phase_ledgers=costs,cumulative_micro=cumulative,
        by_role={k:dict(calls=n,input_tokens=i,completion_tokens=o,reasoning_tokens=r,micro=c) for k,n,i,o,r,c in tokens},
        same_source_checks=recomputed,short_checks=checks))
    print(cumulative,checks,recomputed)


if __name__=='__main__':run()
