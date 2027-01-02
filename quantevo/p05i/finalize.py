"""Rebuild grades and export only research code, text, aggregates and audit metadata."""
import re,json,sys
from . import LAB,RUNS,OUT,read,digest,fingerprint,CAP_MICRO
from .audit import database,require,research,blind
from .pilot import previous,TASKS
from .precheck import QUESTIONS
from .control import evidence
from .replicate import check
from .referee import dossier,RUBRICS
from .verify import validate_replay,FIELDS
from .binding import metrics
from quantevo.p05b.egress_b import scan_json_for_egress

REQUIRED={'engineering','reproduction','common_sample','formula','finance','semantic','source_audit'}


def complete(flags):
    return set(flags)==REQUIRED and all(v is True for v in flags.values())


def publish(path,x):
    path.parent.mkdir(parents=True,exist_ok=True)
    if isinstance(x,bytes):
        raw=x.decode('utf8')
    else:
        raw=json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n' if not isinstance(x,str) else x
    # In serialized JSON a newline after "else:" is not a drive path.
    # A literal backslash remains doubled. Scan every original string as well.
    def unsafe(value):
        if isinstance(value,dict):return any(unsafe(k) or unsafe(v) for k,v in value.items())
        if isinstance(value,(list,tuple)):return any(unsafe(v) for v in value)
        return isinstance(value,str) and re.search(r'(?i)sk-[a-z0-9]{16}|[a-z]:\\|\b\d{6}\.(?:SZ|SH)\b',value)
    if scan_json_for_egress(raw,'case',allow_synthetic_ids=False) or unsafe(raw if isinstance(x,(str,bytes)) else x):
        raise PermissionError(path.name)
    path.write_bytes(raw.encode('utf8'))


def grade(db,task):
    root=RUNS/('i-'+task)
    dest=OUT/'runs'/task
    s,bound,errors=check(root)
    require(s['question']==TASKS[task] and task==s['task_id'],'question drift')
    cost=research(db,root,s)
    reviews=0
    flags={'engineering':not errors}
    original=read(root/'engineering.json')
    require(flags['engineering']==original['engineering'],'engineering drift')
    if not flags['engineering']:errors=original['errors']
    if not errors:
        flags.update(validate_replay(root,s,bound))
        data=dossier(root)
        for role in RUBRICS:
            flags[role],amount=blind(db,root,data,role)
            reviews+=amount
            publish(dest/(role+'.json'),read(root/(role+'.json')))
        audit=read(OUT/'source_audit.json').get(task,{})
        flags['source_audit']=audit.get('package')==fingerprint(bound) and audit.get('pass') is True and bool(audit.get('reason'))
        publish(dest/'replication.json',read(root/'replication.json'))
        publish(dest/'report.md',bound['report'])
        publish(dest/'bindings.json',bound['citations'])
    records=evidence(root,s,True)
    experiments=[]
    for t in s['tools']:
        i=t['experiment']
        record=records[i]
        code=(root/'receipts'/(i+'.py')).read_bytes()
        publish(dest/(i+'.py'),code)
        periods=record.get('statistics',{}).get('period_mean_rank_ic',{})
        experiments.append(dict(**t,metrics=metrics(record),periods=periods,evidence=fingerprint({k:record.get(k) for k in FIELDS}),
                                prefix=record.get('causality')))
    for file in ('notes.md','claims.json','report.md'):
        p=root/'workspace'/file
        if p.exists():publish(dest/('raw.md' if file=='report.md' else file),p.read_bytes())
    if not experiments and (root/'workspace/factor.py').exists():
        publish(dest/'rejected_source.txt',(root/'workspace/factor.py').read_bytes())
    summary=dict(task=task,status=s['status'],calls=s['calls'],seconds=s['elapsed'],research_micro=cost,
                 review_micro=reviews,checks=flags,valid_complete=complete(flags),errors=errors,
                 verdict=bound.get('claims',{}).get('verdict'),joint=bound.get('checks'))
    publish(dest/'audit.json',dict(summary=summary,question=s['question'],model=s['model'],panel_sha256=s['panel_sha256'],
        roles=bound.get('roles'),package=s.get('submitted'),workspace=s['snapshot'],config=s['config'],history=s['history'],
        preregistration=s['preregistration'],experiments=experiments,denials=s.get('denials',[]),
        submission_checks=s.get('submission_checks',[])))
    print(task,flags,cost,reviews,flush=True)
    return summary


def run(tasks):
    with database() as db:
        rows=[grade(db,t) for t in tasks]
        if set(tasks)!=set(TASKS):return
        n,bad,cost=db.execute("select count(*),sum(state not in ('settled','uncertain_interrupted')),sum(charged_micro) from tickets").fetchone()
        faults=db.execute("select run_id,attempt_index,charged_micro from tickets where state='uncertain_interrupted' order by run_id,attempt_index").fetchall()
        old=previous()
        require(not bad and cost==sum(r['research_micro']+r['review_micro'] for r in rows)
                and cost<=CAP_MICRO and old+cost<=20000000,'unreconciled charges')
        study=read(OUT/'study11.json')
        require(study['attempts']==[r for r in rows if r['task'] not in QUESTIONS],'study drift')
        validation=[r for r in rows if r['task'] in QUESTIONS]
        require(len(validation)==2 and set(QUESTIONS)=={r['task'] for r in validation},'missing validation')
        result=dict(study_file='study11.json',study_valid=study['valid'],validation=validation,
                    validation_valid=sum(r['valid_complete'] for r in validation),
                    validation_micro=cost-study['i_micro'],tickets=n,fully_reserved_interruptions=faults,
                    h_micro=old,i_micro=cost,total_micro=old+cost)
        publish(OUT/'results.json',result)
        print(result['study_valid'],result['validation_valid'],n,cost,old+cost)


if __name__=='__main__':
    run(sys.argv[1:] or sorted(TASKS))
