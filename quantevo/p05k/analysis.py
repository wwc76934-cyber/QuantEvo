"""Descriptive summaries. Never pool reruns, product demonstrations or candidate holdouts."""
from statistics import median
from . import OUT,RUNS,read,save


def statistics(rows):
    def total(k):return sum(r['process'][k] for r in rows)
    def count(k):return sum(r['checks'].get(k) is True for r in rows)
    delays=[v for r in rows for v in r['process']['delays']]
    valid=sum(r['valid_complete'] for r in rows)
    micro=sum(r['total_micro'] for r in rows)
    return dict(starts=len(rows),files=total('full_files'),engineering=count('engineering'),
        final=valid,valid_negative=sum(r['valid_complete'] and r['verdict']=='rejects' for r in rows),
        finance=count('finance'),semantic=count('semantic'),reference=count('formula'),exact=count('reproduction'),
        errors=total('errors'),resolved=total('resolved'),median_delay=median(delays) if delays else None,
        repeats=total('repeated_actions'),requests=sum(r['calls'] for r in rows),failed_ops=total('failed_ops'),
        failed_seconds=round(total('failed_seconds'),3),seconds=round(sum(r['seconds'] for r in rows),3),
        tools=round(total('tool_seconds')+total('synthetic_seconds'),3),remaining_calls=total('calls_left'),
        cost=micro/1e6,unit_cost=micro/1e6/valid if valid else None)


def run():
    data=read(OUT/'results.json')
    main=[r for r in data['attempts'] if r['task'].split('-')[0] in {'a1','a2','b1','b2','c1','c2'} and r['task'].count('-')==1]
    results={}
    for phase in ('a','b','ab','c','abc'):
        for arm in ('all','B0','J','K'):
            rows=[r for r in main if r['task'][0] in phase and arm in ('all',r['arm'])]
            if rows:results[phase+'-'+arm]=statistics(rows)
    save(OUT/'comparison.json',results)
    failures=[]
    for r in main:
        t=r['task']
        root=RUNS/('k-'+t)
        audit=read(OUT/'runs'/t/'audit.json')
        events=audit['failures']
        bad={e['after'] for e in events}
        micro=sum(read(root/f'answers/{i}.json')['settlement']['charged_micro'] for i in bad)
        failures.append(dict(task=t,flagged_turn_micro=micro,flagged_calls=sorted(bad),
            recovery_delays=r['process']['delays'],remaining_calls=r['process']['calls_left'],
            remaining_cny=r['process']['remaining'],technical_recoveries_without_final_acceptance=
            r['process']['resolved'] if not r['valid_complete'] else 0))
    save(OUT/'failure_costs.json',failures)
    print('flagged micro',sum(r['flagged_turn_micro'] for r in failures))
    for key in ['a-all','b-all','ab-all','ab-B0','ab-J','ab-K','c-all','c-B0','c-K','abc-all']:
        print(key,*results[key].values())


if __name__=='__main__':run()
