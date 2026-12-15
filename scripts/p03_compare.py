"""Summarize all sessions without replacing a failed draw. No model calls."""
import itertools
import json
import sys
from statistics import mean
import numpy as np
from scipy.stats import binomtest
from quantevo.p03 import OUT, ROOT, read, save, digest
from scripts.p03_nova import PIN

ON={'H0':[], 'H2':['H2'], 'H3':['H3'], 'H23':['H2','H3']}


def session(d):
    m=read(d/'run.json')
    g=read(d/'grade.json')
    a=read(d/'actions.json')
    rows=read(d/'usage.json')
    if 'sha' in g:
        assert digest(d/'factor.py')==g['sha']
    process=g['process']
    complete=m['delivered'] and g['execution'] and len(process)==4 and all(process.values())
    evaluation=[x['i'] for x in a if x.get('evaluation')]
    notes=[x['i'] for x in a if x['tool']=='write' and x['path'].endswith('notes.md')]
    # Post-hoc trace audit only. This does not change the frozen endpoint.
    runs=[x for x in a if x.get('evaluation') and x.get('ok')]
    writes=[x['i'] for x in a if x['path'].endswith('factor.py') and x['tool'] in ('edit','write')]
    versions={max([i for i in writes if i<x['i']],default=-1) for x in runs}
    try:
        claimed=read(d/'claims.json')['trials']
    except (ValueError,OSError,KeyError,TypeError):
        claimed=None
    return dict(run=d.name,freeze=m['freeze'],q=m['block'],arm=m['arm'],on=ON[m['arm']],task=m['task'],
                status=m['status'],cost=round(m['cost'],6),wall=m['wall'],tokens=m['tokens'],
                forwarded=sum('ticket' in x for x in rows),refused=sum('refused' in x for x in rows),
                delivery=int(m['delivered']),execution=int(g['execution']),valid=int(complete),
                invalid=int((d/'factor.py').exists() and not g['execution']),reasons=g['reasons'],
                correct_verdict=int(process.get('verdict',False)),numbers_agree=int(process.get('reconciliation',False)),
                check=int(any(s.get('selfcheck') for s in a)),
                check_ok=int(any(s.get('selfcheck') and s['ok'] for s in a)),
                evaluated=len(evaluation),versions=len(versions),reported_trials=claimed,
                repeats=len(runs)-len(versions),early_note=int(bool(notes and evaluation and notes[0]<evaluation[0])),
                tool_errors=m['trace']['failed_tool_results'],finance=g['finance'])


def summary(rows):
    out={}
    for arm in ON:
        xs=[x for x in rows if x['arm']==arm]
        n=len(xs)
        if not n:
            continue
        counts={k:sum(r[k] for r in xs) for k in ['valid','delivery','execution','invalid','correct_verdict',
                                              'numbers_agree','check','check_ok','early_note','evaluated','repeats','tool_errors']}
        lo,hi=binomtest(counts['valid'],n).proportion_ci(method='wilson')
        out[arm]=dict(n=n,**counts,wilson95=[round(lo,4),round(hi,4)],
              means={k:round(mean(r[k] for r in xs),6) for k in ['cost','wall','tokens','forwarded']})
    return out


def paired(rows, arm):
    base={r['q']:r for r in rows if r['arm']=='H0'}
    diffs=[r['valid']-base[r['q']]['valid'] for r in rows if r['arm']==arm and r['q'] in base]
    discordant=diffs.count(1)+diffs.count(-1)
    return dict(deltas=diffs,delta=mean(diffs) if diffs else None,
                exact_p=binomtest(diffs.count(1),discordant).pvalue if discordant else 1.)


def compare(rows):
    groups=summary(rows)
    base=groups['H0']
    out={}
    for arm,x in groups.items():
        if arm=='H0':
            continue
        diff=paired(rows,arm)
        ok=(x['n']==base['n']==3 and diff['delta']>0 and x['invalid']<=base['invalid']
            and x['means']['cost']<=1.25*base['means']['cost'])
        out[arm]=dict(**diff,cost_ratio=x['means']['cost']/base['means']['cost'],gate=ok)
    return dict(groups=groups,paired=out)


def main():
    import subprocess
    repo=ROOT/'.lab/src/NovaHarness'
    assert subprocess.check_output(['git','-C',repo,'rev-parse','HEAD'],text=True).strip()==PIN
    sys.path.insert(0,str(repo/'src/rsi'))
    import factorial_fit
    sessions=[session(d) for d in sorted((OUT/'runs').iterdir())]
    freeze=digest(OUT/'freeze.json')
    formal=[r for r in sessions if r['freeze']==freeze]
    screen=[r for r in formal if r['task']=='vol']
    validation=[r for r in formal if r['task']=='amount']
    counts={k:sum(r[k] for r in sessions) for k in ['wall','tokens','cost','forwarded','refused']}
    result=dict(totals=counts,runs=sessions,screen=compare(screen),validation=compare(validation))
    matrix=np.array([[int(x['q']=='screen'+str(n)) for n in range(3)]+
                     [int(c in x['on']) for c in ['H2','H3']]+[int(len(x['on'])==2)] for x in screen])
    result['design']=dict(rank=int(np.linalg.matrix_rank(matrix)),columns=6,
                    counts={k:int(v) for k,v in zip(['H2','H3','interaction'],matrix[:,3:].sum(axis=0))})
    if result['design']['rank']==6 and len(screen)==12:
        result['nova_fit_descriptive']={k:factorial_fit.fit(screen,['H2','H3'],[('H2','H3')],
             [x[k] for x in screen],digits=6) for k in ['valid','delivery','cost','tokens']}
    save(OUT/'comparison.json',result)
    print(counts,result['design'])
    for k in ['screen','validation']:
        print(k,result[k])


if __name__=='__main__':
    main()
