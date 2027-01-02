"""Reconcile frozen starts, levels, token usage and reporting evidence."""
from datetime import datetime
from collections import defaultdict
from . import DESIGN,OUT,LAB,read,digest,fingerprint
from .history import traffic
from quantevo.p05i.audit import require
from quantevo.p05i.finalize import publish
from quantevo.p05i.control import roles


def verify_export(task):
    dest=LAB/'exports'/task
    replay=LAB/f'offline-{task}.json'
    if not (dest/'manifest.json').exists() or not replay.exists():return False
    manifest=read(dest/'manifest.json')
    require(all(digest(dest/name)==sha for name,sha in manifest.items()),'manifest')
    require(read(dest/'audit.json')==read(OUT/'runs'/task/'audit.json'),'export drift')
    return read(replay)['reproduced'] and read(replay)['common_sample']


def case(row):
    task=row['task']
    root=LAB/'runs'/('k-'+task)
    s=read(root/'state.json')
    audit=read(OUT/'runs'/task/'audit.json')
    theme,arm,*suffix=task.split('-')
    require(DESIGN['questions'][theme]==s['question'] and s['arm']==arm.upper() and s['mode']=='semi-open'
        and s['workbench'] and s['model']==DESIGN['strong' if suffix else 'model'] and s['calls']<=24
        and len(s['tools'])<=16 and s['elapsed']<=1200 and s['chain_cap']==1.5 and audit['summary']==row,'design')
    turns=traffic(root)
    flags=row['checks']
    r=roles(s)
    tools={t['experiment']:t for t in s['tools']}
    l1=bool(turns and s['status'] in ('exhausted','report_available','completed','partial') and
            any(t['actions'] for t in turns) and (root/'engineering.json').exists())
    l2=bool(l1 and set(r)=={'main','challenge','bt'} and
        tools[r['main']]['mask']==tools[r['challenge']]['mask'] and tools[r['main']]['code']==tools[r['bt']]['code'])
    stress=OUT/'stress'/(task+'.json')
    l3=l2 and all(flags.get(k) for k in ('engineering','reproduction','common_sample','formula')) and stress.exists()
    if l3:
        tests=read(stress)
        l3=(tests['package']==audit['package']['package'] and tests['reference']==digest(root/'reference.py') and
            all(tests['checks'][k]['match'] is True for k in ('main','challenge')))
    l4=l3 and (read(OUT/'runs'/task/'source.json').get('method_verified') is True
               if (OUT/'runs'/task/'source.json').is_file() else False)
    l5=bool(l4 and row['valid_complete'] and verify_export(task))
    require(not row['valid_complete'] or l5,'pending final export or method review')
    levels=[l1,l2,l3,l4,l5]
    end=root/('replication.json' if (root/'replication.json').exists() else 'engineering.json')
    if stress.exists():end=stress
    seconds=end.stat().st_mtime-datetime.fromisoformat(s['created_utc'].replace('Z','+00:00')).timestamp()
    require(seconds>=0,'time')
    last=next((t['experiment'] for t in reversed(s['tools']) if t['experiment'] in r.values()),None)
    total=lambda k:sum(x.get(k) or 0 for x in turns)
    draft=(root/'workspace/discussion.json').exists() or (root/'workspace/report.md').exists()
    errors=(s.get('corrections') or [s.get('discussion_error') or s.get('plan_error') or
            s.get('notice',{}).get('error') or s.get('stop_reason','')])
    record=dict(id=task,group=arm+('-pro' if suffix else ''),level=sum(levels),submitted=flags['engineering'],
        calls=len(turns),local_denials=s['calls']-len(turns),inputs=total('inputs'),outputs=total('outputs'),seconds=round(seconds,1),
        research_seconds=s['elapsed'],waiting=s['model_wait_s'],micro=row['total_micro'],
        repeats=row['process']['repeated_actions'],rejected_repeats=row['process']['rejected_repeats'],
        preflight=len(s.get('synthetic',[])),preflight_ok=sum(not x['error'] for x in s.get('synthetic',[])),
        heavy=len(tools),eligible=len(r),last=last,draft=draft,draft_approved=row['draft_approved'],
        finance=flags.get('finance'),semantic=flags.get('semantic'),errors=errors,stop=s.get('stop_reason'),
        ledger_notes_match=bool(s['preregistration'].get('first_notes_sha256') and
            digest(root/'workspace/notes.md')==s['preregistration']['first_notes_sha256']))
    publish(OUT/'runs'/task/'context.json',turns)
    print(task,record['level'],record['inputs'],record['seconds'],record['errors'][:1])
    return record


def run():
    result=read(OUT/'results.json')
    attempts={row['task']:row for row in result['attempts']}
    order=sum(DESIGN['sequence'],[])
    require(set(order[:len(attempts)])==set(attempts) and not result['ready_without_requests'],'roster')
    cases=[case(attempts[k]) for k in order if k in attempts]
    groups=defaultdict(list)
    for c in cases:groups[c['group']].append(c)
    totals={}
    for group,rows in groups.items():
        nums=('inputs','outputs','calls','waiting','seconds','research_seconds','micro','repeats','rejected_repeats',
              'preflight','preflight_ok','heavy','eligible','draft','draft_approved','submitted')
        total={k:round(sum(x[k] or 0 for x in rows),3) for k in nums}
        totals[group]=dict(**total,n=len(rows),levels=[sum(c['level']>=i for c in rows) for i in range(1,6)])
    extra=sum(r['micro'] for r in read(OUT/'diagnostics.json'))
    used=sum(x['micro'] for x in cases)+extra
    prior=read(OUT.parent/'p05m/final.json')['cumulative_micro']
    require(used==result['micro']<=8000000 and prior+used<=20000000,'cost')
    publish(OUT/'summary.json',dict(cases=cases,totals=totals,tickets=result['tickets'],micro=used,
        diagnostic_micro=extra,cumulative_micro=prior+used,unstarted=order[len(attempts):]))
    print(totals,used,prior+used)


if __name__=='__main__':run()
