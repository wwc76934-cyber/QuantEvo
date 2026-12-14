"""Post-hoc missingness attribution on the development window. Never used for selection."""
from panel import cfg,root,sha,pd,json
raw=root/cfg['data_root']
run=next(iter(sorted((root/'research/results').glob('*-compare'))))
audit=json.loads((run/'inputs.json').read_text())
end=pd.Timestamp(cfg['end'])
snapshots={}
hashes={}
for year in ['2023','2024']:
    for file in sorted((raw/'members').glob(year+'-*.parquet')):
        date=pd.Timestamp(file.stem)
        m=pd.read_parquet(file)
        assert pd.to_datetime(m.snapshot_date).eq(date).all()
        snapshots[date]=set(m.code)
        hashes[file.name]=sha(file.read_bytes())
rows=[]
for code in audit['selected']:
    f='bars_raw/'+code+'.parquet'
    assert sha((raw/f).read_bytes())==audit['files'][f]
    x=pd.read_parquet(raw/f)
    last=pd.to_datetime(x.date).max()
    if last>=end:continue
    future=[t for t in snapshots if t>last]
    rows.append(dict(code=code,last_raw=str(last.date()),next_snapshot=str(future[0].date()) if future else None,
                     in_next=code in snapshots[future[0]] if future else None,ever_after=any(code in snapshots[t] for t in future)))
stats=dict(early_end=len(rows),absent_next=sum(r['in_next'] is False for r in rows),later_seen=sum(r['ever_after'] for r in rows),snapshots=len(snapshots),
           sizes=sorted(set(map(len,snapshots.values()))))
print(stats,flush=True)
open('coverage.json','w').write(json.dumps(dict(stats=stats,rows=rows,snapshot_hash=hashes),indent=2))
