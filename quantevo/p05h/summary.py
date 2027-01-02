"""Deterministic table build from the frozen per-session assessment and delivery joins."""
from . import OUT,read,save

def cohort(rows):
    totals={k:sum(r[k] for r in rows) for k in (
        'engineering','assets','report','valid_complete','finance','matched','issued','authenticated',
        'available','delivered','subsequent_request','referenced','explicit_decisions','cited','typed_references',
        'resolved_references','negative','correct_negative','exhausted','experiments','cache_hits','repeats',
        'interventions','infrastructure_restarts','calls','dynamic_closed','fixed_closed','policy_disagreements','blocked')}
    totals.update(n=len(rows),semantic=sum(r['semantic'] is True for r in rows),
        reviewed=sum(type(r['semantic'])==bool for r in rows),
        gets=sum(len(r['get_calls']) for r in rows))
    for k in ('cny','seconds','model_seconds','tool_seconds'):
        totals[k]=round(sum(r[k] for r in rows),6)
    totals['cny_per_valid']=round(totals['cny']/totals['valid_complete'],6) if totals['valid_complete'] else None
    return totals


def main():
    rows=read(OUT/'comparison.json')
    groups={}
    for r in rows:
        num=int(r['run'].split('-')[1])
        label=('diagnostic' if r['arm']=='H1R' else 'development' if num<=2 else 'fresh')+'/'+r['arm']
        groups.setdefault(label,[]).append(r)
    out={k:cohort(v) for k,v in groups.items()}
    out['all']=cohort(rows)
    save(OUT/'totals.json',out)
    for k,v in out.items():
        print(k,*[v[x] for x in ['n','assets','matched','engineering','finance','semantic','valid_complete','available','delivered','cny','seconds']])


if __name__=='__main__':main()
