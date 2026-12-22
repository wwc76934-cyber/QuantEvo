"""Post-run comparison. No access from the experimental process."""
from collections import Counter
import json
import sqlite3
from . import LAB, OUT, DESIGN, read, digest
from quantevo.p05i.audit import require
from quantevo.p05i.finalize import publish
from quantevo.p05n.history import traffic


def tool_counts(events):
    """Count a Pi invocation once, even when it emits multiple rejection objects."""
    counts=Counter()
    errors=Counter()
    for e in events:
        if e.get('type')!='tool_execution_end':continue
        name=e['toolName']
        counts[name]+=1
        result=e.get('result',{})
        reason=''
        for item in result.get('content',[]) if isinstance(result,dict) else []:
            for line in item.get('text','').splitlines():
                try:body=json.loads(line)
                except ValueError:continue
                if type(body)==dict and (body.get('error') or body.get('eligible') is False):
                    reason=str(body.get('error') or body.get('result') or 'ineligible')
                    break
            if reason:break
        if e.get('isError') or reason:errors[(name,reason or 'Pi execution error')]+=1
    return dict(tools=dict(counts),finished=sum(counts.values()),invalid=sum(errors.values()),
                repeated_invalid=sum(n-1 for n in errors.values()))


def case(task,summary,db):
    theme,arm=task.split('-')
    root=LAB/'runs'/('k-'+task)
    s=read(root/'state.json')
    out=OUT/'runs'/task
    audit=read(out/'audit.json')
    require(s['question']==DESIGN['questions'][theme] and s['task_id']==task
        and s['arm']==('O' if arm=='c' else 'N') and bool(s.get('pair_preview'))==(arm!='a')
        and s['model']==DESIGN['model'] and s['chain_cap']==1.5 and s['mode']=='semi-open'
        and s['strict_sample'] and s['inference_checks'] and s['j'] and s['metric_sign_guard']
        and s['limit']==24 and s['max_seconds']==1200 and s['workbench'],'protocol drift '+task)
    turns=traffic(root)
    publish(out/'context.json',turns)
    feedback=[]
    for turn in turns:
        req=read(root/f"requests/{turn['call']}.json")
        board=json.loads(req['messages'][-1]['content'].split('task. ',1)[1])
        step=board['remaining']['next']
        # Separate persistent blockers from errors returned by a tool. N uses
        # the next-action slot to display plan and discussion validation errors.
        regular=('Seal notes','Draft notes','eval --role','select ','bt ','Write discussion',
                 'Revise discussion','define_pair','measure_pair','portfolio','interpret:')
        message=board.get('corrections') or board.get('problem') or board.get('last_error')
        if not message and not step.startswith(regular):message=step
        if message:feedback.append((turn['call'],str(message)))
    counts_by_message=Counter(text for _,text in feedback)
    with (root/'trace/events.jsonl').open(encoding='utf8') as f:
        counts=tool_counts(json.loads(line) for line in f if line.strip())
    require(sum(t['actions'] for t in turns)>=counts['finished'],'unaccounted tool')
    if summary['paired']:
        roles=audit['roles']
        byid={t['experiment']:t for t in audit['experiments']}
        main=byid[roles['main']]
        require(main['mask']==byid[roles['challenge']]['mask'] and summary['sealed'],'mismatch')
        if summary['bt']:require(byid[roles['bt']]['code']==main['code'],'wrong portfolio')
    charges=db.execute("select run_id,role,state,charged_micro,prompt_tokens,completion_tokens,created_utc,settled_utc "
        "from tickets where run_id=? or run_id like ? order by rowid",(s['run'],s['run']+'-%')).fetchall()
    require(sum(row[3] for row in charges)==summary['micro'],'case cost drift')
    cost=Counter()
    for row in charges:cost[row[1]]+=row[3]
    stress=OUT/'stress'/(task+'.json')
    extra={}
    if stress.exists():
        replay=read(stress)
        require(replay['package']==s['submitted']['package'] and replay['reference']==digest(root/'reference.py'),'unbound stress')
        extra['stress']=all(replay['checks'][k]['match'] is True for k in ('main','challenge'))
    offline=LAB/('offline-'+task+'.json')
    if offline.exists():
        folder=LAB/'exports'/task
        manifest=read(folder/'manifest.json')
        require(all(digest(folder/k)==v for k,v in manifest.items()) and read(folder/'audit.json')==audit,'export drift')
        record=read(offline)
        require(record['reproduced'] and record['common_sample'],'unsuccessful replay')
        publish(out/'export_replay.json',record)
        extra['replayed']=True
    return dict(**counts,**extra,blocked_prompts=[n for n,_ in feedback],
        repeated_feedback=sum(n-1 for n in counts_by_message.values()),
        issued=sum(t['actions'] for t in turns),inputs=sum(t['inputs'] or 0 for t in turns),
        outputs=sum(t['outputs'] or 0 for t in turns),all_tokens=sum((r[4] or 0)+(r[5] or 0) for r in charges),
        costs=dict(cost),tickets=len(charges),panel=s['panel_sha256'],created=s['created_utc'],
        last_settlement=charges[-1][-1] if charges else None)


def run():
    data=read(OUT/'summary.json')
    require(data['micro']<=DESIGN['cap'] and data['cumulative_micro']<=20000000,'budget')
    with sqlite3.connect((LAB/'ledger/shared.sqlite3').resolve().as_uri()+'?mode=ro',uri=True) as db:
        charges=db.execute("select count(*),sum(charged_micro),sum(state='reserved') from tickets").fetchone()
        require(charges==(data['tickets'],data['micro'],0),'unsettled or stale score')
        rows={t:case(t,s,db) for t,s in data['cohort'].items()}
    require(len({r['panel'] for r in rows.values()})==1,'panel drift')
    arms={}
    for name in 'abc':
        group=[r for t,r in rows.items() if t.endswith('-'+name)]
        arms[name]={k:sum(r[k] for r in group) for k in ('issued','finished','invalid','repeated_invalid',
                                                        'inputs','outputs','all_tokens','tickets','repeated_feedback')}
    publish(OUT/'measurement.json',dict(cases=rows,arms=arms))
    print(arms)


if __name__=='__main__':run()
