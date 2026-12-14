"""Read local development data only. Emit a private Qlib provider and a hash ledger."""
from pathlib import Path
import hashlib,json
import pandas as pd
import numpy as np
root=Path(__file__).resolve().parents[2]
cfg=json.loads((root/'configs/protocol.json').read_text())
def sha(b): return hashlib.sha256(b).hexdigest()
def load(work):
    raw=root/cfg['data_root']
    hashes={}
    def read(rel):
        f=raw/rel
        hashes[rel]=sha(f.read_bytes())
        return pd.read_parquet(f)
    def time_series(f):
        d=read(f)
        d.index=pd.DatetimeIndex(pd.to_datetime(d.date),name='datetime')
        assert d.index.is_unique and d.index.is_monotonic_increasing
        return d.loc[cfg['warmup']:cfg['end']]
    m=read('members/'+cfg['universe_asof']+'.parquet')
    assert m.code.nunique()==len(m)==500
    assert pd.to_datetime(m.snapshot_date).eq(cfg['universe_asof']).all()
    assert pd.to_datetime(m.updateDate).le(cfg['universe_asof']).all()
    sample=sorted(m.code,key=lambda t:sha(t.encode()))[:cfg['n']]
    panel={}
    for s in sample:
        if not all((raw/k/(s+'.parquet')).exists() for k in ('bars_raw','bars_hfq')):
            print('excluded missing pair',s);continue
        r=time_series('bars_raw/'+s+'.parquet')
        h=time_series('bars_hfq/'+s+'.parquet')
        assert r.code.eq(s).all() and h.code.eq(s).all()
        a=r[['tradestatus','is_st','volume','close']].astype(float).rename(columns={'close':'raw'})
        a=a.join(h[['open','close']].astype(float),how='outer')
        a['factor']=a.close/a.raw
        a=a.where(np.isfinite(a))
        a.loc[~((a.tradestatus==1)&(a.volume>0)&(a.raw>0)&(a.close>0)&(a.open>0)),['open','close','volume','factor']]=np.nan
        panel[s.replace('.','').upper()]=a
    idx=time_series('000905.parquet').close.astype(float)
    p=pd.concat(panel,axis=1)
    calendar=time_series('calendar.parquet').index
    assert idx.index.equals(calendar)
    diff=calendar.symmetric_difference(p.index)
    assert not len(diff),str(diff)
    assert (calendar.dayofweek<5).all()
    def wide(col):
        x=p.xs(col,axis=1,level=1).sort_index()
        x.columns.name='instrument'
        return x
    c,o=wide('close'),wide('open')
    assert c.notna().sum(axis=1).min()>=len(panel)*.75
    data=work/'data'
    for f in ['features','instruments','calendars']: (data/f).mkdir(parents=True,exist_ok=True)
    (data/'calendars/day.txt').write_text(''.join(f'{d:%Y-%m-%d}\n' for d in calendar),encoding='ascii')
    (data/'instruments/all.txt').write_text(''.join(f'{s}\t{calendar[0]:%Y-%m-%d}\t{calendar[-1]:%Y-%m-%d}\n' for s in c),encoding='ascii')
    for sym in c:
        folder=data/'features'/sym.lower()
        folder.mkdir(exist_ok=True)
        for col in ['close','open','factor','volume']:
            np.r_[0,p[sym][col]].astype('<f4').tofile(folder/f'{col}.day.bin')
    audit=dict(files=hashes,selected=sample,used=len(panel),calendar_rows=len(calendar),
               suspended=int(wide('tradestatus').eq(0).sum().sum()),st=int(wide('is_st').eq(1).sum().sum()),
               missing_close=int(c.isna().sum().sum()),cells=int(c.size),
               index_weekend_rows_full_file=int((pd.to_datetime(pd.read_parquet(raw/'000905.parquet').date).dt.dayofweek>=5).sum()))
    (work/'inputs.json').write_text(json.dumps(audit,indent=2))
    print('input', {k:v for k,v in audit.items() if k not in ('files','selected')},flush=True)
    return c,o,idx.pct_change(fill_method=None),data
