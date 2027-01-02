"""Offline interface comparison. Gold labels only enter summarize()."""
import re
from unittest.mock import patch
from quantevo.p05i.finalize import publish
from quantevo.p05j.facts import issues
from quantevo.p05l.design import meaning
from quantevo.p05m.metric_signs import check,exposure_text
from quantevo.p05m.review import issues as review
from .facts import compare
from . import OUT,read,digest


def old(text,b):
    r=b['roles']
    notes=(OUT.parent/'p05m/runs/shares-m/notes.md').read_text('utf8')
    # Synthetic metrics are already in the format AFTER receipt extraction.
    with patch('quantevo.p05j.facts.metrics',lambda x:x):
        errors=issues(text,b['metrics'][r['main']],b['metrics'][r['challenge']],negation=True)
    errors+=check(text,b,beta=True)+meaning(exposure_text(text,r),b)
    errors+=review(text,b,notes,'合成信号实验')
    if re.search('[高低]波动(?:率)?(?:的)?(?:股票|个股|证券)',text):errors.append('market regime')
    return 'flag' if errors else 'clear'


def structured(expr,b):
    if expr=='-':return 'unknown'
    try:return 'clear' if compare(expr,b['roles'],b['metrics']) else 'flag'
    except (KeyError,ValueError,TypeError):return 'unknown'


def summarize(cases,ratings):
    def ids(ok,label):
        return [x['id'] for x,y in zip(cases,ratings,strict=True) if x['ok']==ok and y==label]
    tp,fp,fn,tn=[ids(k,l) for k,l in [(False,'flag'),(True,'flag'),(False,'clear'),(True,'clear')]]
    up,un=ids(False,'unknown'),ids(True,'unknown')
    p=len(tp+fn+up)
    n=len(fp+tn+un)
    return dict(tp=tp,fp=fp,fn=fn,tn=tn,unknown_error=up,unknown_correct=un,
                precision=len(tp)/len(tp+fp) if tp+fp else None,recall=len(tp)/p,
                fpr=len(fp)/n,fnr=len(fn)/p,unknown=len(up+un)/(n+p),worst_miss=len(fn+up)/p)


def run():
    path=OUT/'blind.json'
    b=read(path)
    cases=b.pop('cases')
    m=[old(c['text'],b) for c in cases]
    n=[structured(c['expr'],b) for c in cases]
    # Retain legacy vetoes for free discussion, never infer approval from silence.
    hybrid=[x if x!='unknown' else ('flag' if y=='flag' else 'unknown') for x,y in zip(n,m)]
    out={k:summarize(cases,v) for k,v in [('M_text',m),('N_typed',n),('N_with_discussion',hybrid)]}
    publish(OUT/'evaluation.json',dict(frozen=digest(path),results=out))
    for k,x in out.items():print(k,x['precision'],x['recall'],x['fpr'],x['fnr'],x['unknown'],x['fp'],x['fn'])


if __name__=='__main__':run()
