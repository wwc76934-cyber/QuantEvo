"""Evaluate archived before/after implementations on both sides of the registered threshold."""
import numpy as np
from quantevo.p05i.audit import require
from quantevo.p05i.finalize import publish
from quantevo.p05l.isolation import execute,agrees
from . import OUT,read,digest,fingerprint
from .method import dense


def version(path,where):
    event,=read(path/'recovery.json')['roots'].values()
    sha=event[where]
    src=(path/'versions'/(sha+'.txt')).read_text('utf8')
    require(fingerprint(src)==sha,'archived version drift')
    return src


def run():
    path=OUT/'runs/shares-m'
    plan=read(path/'notes.md')
    audit=read(path/'audit.json')
    for t in audit['experiments']:
        require(t['code']==digest(path/(t['experiment']+'.py')),'experiment source drift')
    before=version(path,'first')
    main=version(path,'last')
    require(main==(path/'exp1.py').read_text('utf8'),'different repair')
    variant=(path/'exp2.py').read_text('utf8')
    ref=(path/'reference.py').read_text('utf8')
    require(digest(path/'reference.py')==read(path/'reference.json')['source'],'reference drift')
    results={}
    d=dense()
    d['in_csi500'][-4:]=0
    d['tradable'][-4:]=1
    n=plan['min_names']
    limits=[n-1,n,n+1,n]
    for j,count in enumerate(limits):d['in_csi500'][j-4,-count:]=1
    # One missing history cell on the last date brings the eligible total down to n-1.
    d['volume'][-1,-1]=np.nan
    def evaluate(code):return execute(code,d)[-4:]
    original=evaluate(before)
    counts=lambda mat:np.isfinite(mat).sum(axis=1).tolist()
    results['before']=counts(original)
    for i,(role,src) in enumerate((('main',main),('challenge',variant))):
        x=evaluate(src)
        y=evaluate(ref+f'\ndef compute(d):\n    return reference(d)[{i}]\n')
        results[role]=dict(valid=counts(x),matches=agrees(x,y,1e-7))
        require(counts(x)==[0,n,n+1,0] and agrees(x,y,1e-7),'threshold or reference mismatch')
        if i==0:require(agrees(original[1:3],x[1:3]),'changed valid-day values')
    result=execute(version(OUT/'runs/cash-m','last'),dense())
    rows=np.flatnonzero(np.isfinite(result).any(axis=1))
    results['cash_first_row_zero_based']=int(rows[0]) if rows.size else None
    publish(OUT/'boundaries.json',results)
    print(results)


if __name__=='__main__':run()
