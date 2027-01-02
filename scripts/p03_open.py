"""Follow the two real discovery trials, including the abandoned program."""
import json
import numpy as np
import pandas as pd
from quantevo.p03 import OUT,LAB,save,digest
from quantevo.p03.judge import worker,wide,label,ic_series,numbers,same
from scripts.p03_replay import differences


def archive(folder):
    src=next((LAB/'runs'/folder.name).glob('trace/sessions/*.jsonl'))
    for line in src.read_text('utf8').splitlines():
        msg=json.loads(line).get('message',{})
        if msg.get('role')!='assistant':
            continue
        for event in msg['content']:
            a=event.get('arguments',{})
            if event.get('name')=='write' and a.get('path')=='/workspace/factor.py':
                code=a['content']
                assert 'volume_avg.std()' in code and 'price_momentum' in code
                (folder/'trial1.py.txt').write_bytes(code.encode())
                return
    raise ValueError('source missing')


def main():
    d=next((OUT/'runs').glob('r2-discovery-*'))
    trial=d/'trial1.py.txt'
    if not trial.exists():
        archive(d)
    p=pd.read_parquet(LAB/'slice/panel.parquet')
    short=p.loc[p.date<'2023-01-01']
    out={}
    for k,path in [('first',trial),('second',d/'factor.py')]:
        f=worker(path.read_bytes(),p)
        prefix=worker(path.read_bytes(),short)
        ic=ic_series(f,label(p))
        out[k]=dict(sha=digest(path),full=numbers(ic),by_year={str(i):numbers(x) for i,x in ic.groupby(ic.index.year)},
                    prefix=differences(f.loc[prefix.index],prefix),stable=same(f.loc[prefix.index],prefix.reindex(columns=f.columns)))
    # Which observations actually receive a high signal?
    pm=wide(p,'hfq_close').pct_change(5,fill_method=None)
    vt=-np.log(wide(p,'volume').replace(0,np.nan)).diff(5)
    def z(x):
        x=x.where(pm.notna() & vt.notna())
        return x.sub(x.mean(axis=1),axis=0).div(x.std(axis=1),axis=0)
    assert same(f,z(pm)*z(vt))
    top=f.rank(axis=1,pct=True).gt(.9)
    out['top_decile']={'n':int(top.sum().sum()),'up_down':int((top & pm.gt(0) & vt.gt(0)).sum().sum()),
                       'down_up':int((top & pm.lt(0) & vt.lt(0)).sum().sum())}
    save(OUT/'open-review.json',out)
    print(out)


if __name__=='__main__':
    main()
