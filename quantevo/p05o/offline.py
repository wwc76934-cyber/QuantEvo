"""Read-only failure replay on archived plans and synthetic panels."""
import json
import numpy as np
from . import OUT,read,digest,activate


def run():
    activate()
    from quantevo.p05m.method import execute,dense
    from quantevo.p05m.contract import validate
    from quantevo.p05n.workbench import compile_pair,preflight
    from quantevo.p05i.finalize import publish
    from .native import define,compile_graph
    rows={}
    d=dense()
    for task in ['path-n','activity-n','link-n','risk-n','activity-t']:
        root=OUT.parent/'p05n/runs'/task
        audit=read(root/'audit.json')
        path=root/('notes.md' if task=='link-n' else 'sealed.md')
        notes=path.read_text('utf8')
        row=rows[task]=dict(input=digest(path),audit=digest(root/'audit.json'))
        q=audit['question']
        if task=='link-n':
            row['validation']=validate(notes,q,strict=True)
            row['graph']=compile_graph('corr(ret(volume,1),ret(hfq_close,1),21)',
                'corr(ret(volume,1),lag(ret(hfq_close,1),1),21)')[1]
            assert row['validation'] and row['graph']['windows']==[22,23]
            continue
        src=(root/'signals.py.txt').read_text('utf8')
        a,b=compile_pair(src,json.loads(notes))
        if task in ('path-n','activity-n'):
            row['B']=preflight(a,None,notes,dict(question=q,arm='N'))['error']
            assert row['B']
            if task=='path-n':
                row['rows']=int(np.flatnonzero(np.isfinite(execute(a,d)).any(axis=1))[0])+1
                assert row['rows']==26
            else:assert 'volume' in row['B']
            continue
        doc=read(root/'last/discussion.json.txt')
        row['method_refs']=doc['method'][0]
        row['bad_reference_shape']=[k for k,v in doc.items() if type(v[0])!=list]
        row['portfolio']={k:v for k,v in audit['experiments'][-1]['metrics'].items()
            if k.startswith('excess_') or k=='beta'}
        assert row['portfolio']['excess_0x']<0 and row['portfolio']['excess_1x']<0
        if task=='risk-n':
            for k in ('hfq_low','hfq_high'):d[k][-20:,25]=5
            row['zero_range_finite']=bool(np.isfinite(execute(a,d)[-1,25]))
            assert row['zero_range_finite']
    source,raw,meta=define(dict(main='lag(std(ret(hfq_close,1),20),5)',challenge='ret(hfq_close,7)',
        hypothesis='synthetic only',rival='another example'),'')
    trial=preflight(compile_pair(source,json.loads(raw))[0],None,raw,dict(question='',arm='O'))
    assert not trial['error'],trial
    publish(OUT/'offline.json',dict(replay=rows,synthetic=trial,dependencies=meta))
    print(rows['path-n']['B'],rows['activity-n']['B'])


if __name__=='__main__':run()
