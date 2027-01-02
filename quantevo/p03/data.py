"""Build member-only panels. Prices outside the active set are for label settlement only."""
import pandas as pd
import numpy as np
from . import LAB, OUT, ROOT, digest, read, save

DATA = ROOT/'.lab/data/qe-csi500-v1'
HISTORY = ROOT/'.lab/sealed/qe-csi500-v1'
KEY = ['date','instrument']
FIELDS = ['hfq_open','hfq_close','volume','amount']
BAD = pd.Timestamp('2018-06-18')

def clean(p):
    p = p.loc[p.in_csi500.eq(1) & p.date.ne(BAD), KEY+FIELDS+['tradable','in_csi500']].copy()
    p.loc[p.tradable.ne(1),FIELDS] = np.nan
    return p.sort_values(KEY).reset_index(drop=True)

def source(folder):
    item = folder/'panel.parquet'
    if digest(item)!=read(folder/'manifest.json')['files'][item.name]:
        raise ValueError('snapshot changed')
    return pd.read_parquet(item, columns=KEY+FIELDS+['tradable','in_csi500'])

def build():
    dev, hist = source(DATA), source(HISTORY)
    active = clean(dev)
    full = clean(hist)
    pd.testing.assert_frame_equal(active,full.loc[full.date<=active.date.max()].reset_index(drop=True))
    extra = dev.loc[~dev.instrument.isin(active.instrument)]
    info = dict(future_symbols=extra.instrument.nunique(), future_rows=len(extra), inputs={s:digest(f/'panel.parquet') for s,f in [('visible',DATA),('exposed',HISTORY)]})
    for name,p,f in [('visible',active,DATA),('exposed',full,HISTORY)]:
        cal=pd.DatetimeIndex(pd.read_parquet(f/'calendar.parquet').date).difference([BAD])
        dates=pd.DatetimeIndex(p.date.unique())
        # No active universe before the first membership observation.
        assert dates.as_unit('ns').equals(cal[cal>=dates.min()].as_unit('ns')) and not dates.dayofweek.isin([5,6]).any()
        assert not p.duplicated(KEY).any() and p.groupby('date').tradable.sum().min()>200
        assert p.loc[p.tradable.eq(0),FIELDS].isna().all().all()
        target=LAB/'qe-csi500-v2'/name
        target.mkdir(exist_ok=True,parents=True)
        p.to_parquet(target/'panel.parquet',index=False)
        info[name]=dict(snapshot='qe-csi500-v2',part=name,start=str(dates[0].date()),end=str(dates[-1].date()),
              days=len(dates),symbols=p.instrument.nunique(),rows=len(p),inactive=int(p.tradable.ne(1).sum()),
              min_members=int(p.groupby('date').size().min()),fields=list(p.columns),sha256=digest(target/'panel.parquet'))
        save(target/'manifest.json', info[name])
    save(OUT/'data.json',info)
    print(info)

if __name__=='__main__':
    build()
