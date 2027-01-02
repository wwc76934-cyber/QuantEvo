"""Post-hoc descriptive checks only. No change to frozen outcome or eligibility."""
import json
import sqlite3
from collections import defaultdict,Counter
from . import LAB,OUT,read,save


def paired_smoothing(actions, results):
    return (len(results)==2 and all('net_daily' in r for r in results)
            and actions[0].get('signal')==actions[1].get('signal')
            and {a.get('smooth') for a in actions[:2]}=={1,5})


def audit():
    ledger=LAB.parent/'p05c/ledger'
    logs=defaultdict(list)
    for line in (ledger/'ledger.jsonl').read_text('utf8').splitlines():
        row=json.loads(line)
        if row.get('block','').startswith('custody'):
            logs[row['run']].append(row)
    c=max(logs.values(),key=len)
    db=sqlite3.connect((ledger/'p05c.db').resolve().as_uri()+'?mode=ro',uri=True)
    tickets=db.execute('select count(*) from calls where run=?',(c[0]['run'],)).fetchone()[0]
    db.close()
    excess=dict(gateway_events=len(c),tickets=tickets,denied=[x.get('refused_reason') for x in c if not x.get('ticket')])
    distribution={}
    for p in sorted((OUT/'trials').glob('*.json')):
        r=read(p)
        final=r['actions'][-1]
        trace=r['history']
        signals=[str(a.get('signal'))+'-'+str(a.get('smooth')) for a in r['actions'][:2]]
        exact=[]
        for receipt in r['results']:
            if 'error' not in receipt:
                t=receipt['statistics']['incremental_ols']['resid_full_ctrl_nw_t10']
                exact.append(str(t) in str(final.get('finding','')))
        distribution[p.stem]=dict(signals=signals,exact_t_strings=exact,
            matched_smoothing=paired_smoothing(r['actions'],r['results']) if r['task']=='cost_flip' else None,
            received_hints=sum(bool(x['advice']) for x in trace),first_failed='error' in r['results'][0],
            second_success=len(r['results'])==2 and 'error' not in r['results'][1],
            delivered=bool(final.get('id')),comparative_text=bool(final.get('finding')))
    mechanism=Counter()
    for k,x in distribution.items():
        if not k.startswith('sel-') or not k.endswith('-C'):
            continue
        mechanism['emissions']+=x['received_hints']
        mechanism['failure_exposures']+=x['first_failed']
        mechanism['recovered']+=x['first_failed'] and x['second_success']
        mechanism['normal_second_executions']+=(not x['first_failed']) and x['second_success']
        mechanism['delivered']+=x['delivered']
    save(OUT/'supplement.json',dict(custody_counts=excess,mechanism=mechanism,projection=distribution))
    print(excess,mechanism)


if __name__=='__main__':
    audit()
