"""Offline retrospective replay, no ingestion of model-generated Python by the host."""
import re
import pandas as pd
import numpy as np
from . import LAB,OUT,PANEL,ROOT,read,save
from .slices import sha
from quantevo.p04d.runner_d import worker_p04d_long
from quantevo.p04d import OUT as OLD


def run():
    snapshot=sha(PANEL)
    if snapshot!=read(OLD/'long_panel_manifest.json')['panel_sha256']:
        raise ValueError('history drift')
    plan={'snapshot':snapshot,'ends':['2016-12-31','2021-12-31'],'top_k':[30,50,100],
          'stride':[1,2,4],'fee_multiples':[0,1,2],'test':[2017,2025],
          'controls':['vol10','ret5','log_float_mv','industry','beta60'],
          'observation_2026':'metadata only, no return evaluation'}
    f=OUT/'finance-plan.json'
    if f.exists() and read(f)!=plan:
        raise ValueError('plan changed')
    save(f,plan)
    results={}
    for d in sorted((OLD/'runs_long16y').iterdir()):
        label=d.name[-8:]
        sources=[d/'factor.py']
        if label=='b25ee50d':
            sources.extend(x for x in sorted(d.glob('*.txt')) if sha(x)!=sha(sources[0]))
        for src in sources:
            name=label if src.suffix=='.py' else 'intermediate-'+src.stem[:8]
            code=src.read_bytes()
            fields=sorted(set(re.findall(r"""data\[['"]([a-z0-9_]+)['"]\]""",code.decode())))
            p=pd.read_parquet(PANEL,columns=['date','instrument',*fields])
            def evaluate(frame,tag):
                return worker_p04d_long(code,frame,fields=fields,snapshot=snapshot,perturbation=tag)
            row=dict(source=src.relative_to(ROOT).as_posix(),sha=sha(src),fields=fields)
            try:
                full=evaluate(p,'baseline')
                row.update(non_null=int(full.count().sum()),prefix=[])
                for cut in plan['ends']:
                    frag=evaluate(p.loc[p.date<=pd.Timestamp(cut)],'cut-'+cut)
                    before=full.loc[:cut].reindex(columns=frag.columns)
                    row['prefix'].append(dict(cut=cut,shape=list(frag.shape),
                        mismatch=int((~np.isclose(before,frag,equal_nan=True,rtol=1e-7,atol=1e-9)).sum())))
                if src.suffix=='.py':
                    col='amount' if 'amount' in fields else 'hfq_close'
                    symbol=full.count().idxmax()
                    changed=p.instrument.eq(symbol)
                    p[col]=p[col].astype('float64')
                    p.loc[changed,col]=p.loc[changed,col].astype('float64')*np.linspace(1,2,int(changed.sum()))
                    alt=evaluate(p,'single-instrument-scale')
                    delta=~np.isclose(alt,full,equal_nan=True,atol=1e-9,rtol=1e-7)
                    k=full.columns.get_loc(symbol)
                    row.update(field=col,changed_own=int(delta[:,k].sum()),changed_peers=int(delta.sum()-delta[:,k].sum()))
                    path=LAB/(name+'.parquet')
                    full.to_parquet(path)
                    row['output']=sha(path)
            except ValueError as exc:
                row['failed']=str(exc)[:100]
            results[name]=row
            save(OUT/'long-replay.json',results)
            print(name,row,flush=True)


if __name__=='__main__':
    run()
