"""Paired reporting only. No candidate generation or model requests here."""
import collections
import json
import sqlite3
import numpy as np
from . import OUT,LAB,read,save,fingerprint
from .arena import PLAN,experiment,grade
from .provider import DB,CAP,PRICES
from quantevo.p04.nova_bridge import ensure_nova_on_path


def aggregate(rows):
    hist=[s for r in rows for s in r['history']]
    total=sum(h['micro'] for h in hist)/1e6
    score={}
    for endpoint in ('decision','user'):
        d=[x[endpoint] for x in rows]
        valid=sum(bool(a['valid']) for a in d)
        score[endpoint]=dict(quality=float(np.mean([a['quality'] for a in d])),valid=valid,
            fatal=sum(bool(a['fatal']) for a in d),cost_per_valid=total/valid if valid else None,
            dimensions={k:sum(a['tests'][k] for a in d) for k in d[0]['tests']})
    return dict(n=len(rows),**score,cost=total,attempts=len(hist),wall=sum(r['history'][-1]['end'] for r in rows),
        visible_ttft=sum(h['ttft'] or 0 for h in hist),generation=sum(h['generation'] or 0 for h in hist),
        provider=sum(h['call_s'] for h in hist),tool=sum(h['tool_s'] for h in hist),
        overhead=sum(r['history'][-1]['end'] for r in rows)-sum(h['call_s']+h['tool_s'] for h in hist),
        triggers=sum(bool(h['advice']) for h in hist),
        first_executable=sum('error' not in r['results'][0] for r in rows),
        successful_measurements=sum('error' not in s for r in rows for s in r['results']),
        distinct=sum(r['decision']['distinct'] for r in rows),
        final_id_matches=sum(not r['decision']['fatal'] and bool(r['actions'][-1].get('id')) for r in rows),
        deadlines_missed=sum(r['history'][-1]['end']>90 for r in rows))


def paired(rows,arm,ref,endpoint):
    a={(r['task'],r['seed']):r[endpoint] for r in rows if r['arm']==arm}
    b={(r['task'],r['seed']):r[endpoint] for r in rows if r['arm']==ref}
    if a.keys()!=b.keys():
        raise ValueError('unbalanced')
    d=collections.defaultdict(list)
    for key in a:
        d[key[0]].append(a[key]['quality']-b[key]['quality'])
    t={k:float(np.mean(x)) for k,x in d.items()}
    samples=np.random.default_rng(PLAN['seed']).choice(list(t.values()),(10000,len(t))).mean(axis=1)
    return dict(delta=float(np.mean(list(t.values()))),by_task=t,ci=np.quantile(samples,[.025,.975]).tolist(),
        losses=[k for k,v in t.items() if v<0],raw=dict(d))


def statement():
    from .transfer import EXTRA
    PRICES.update(EXTRA)
    rows=[]
    for p in sorted((OUT/'online').glob('*/*.json')):
        r=read(p)
        assert (r['state'] not in ('settled','bound') or r['observed']==[r['model']]) and r['model'] in PRICES
        if r['state'] in ('settled','bound'):
            import math
            a,b=PRICES[r['model']]
            assert math.ceil(r['usage']['prompt_tokens']*a+r['usage']['completion_tokens']*b)==r['conservative_micro']
            assert (r['state']=='bound')==(r['conservative_micro']>r['upper'])
        rows.append(dict(run=r['run'],turn=r['turn'],stage=r['stage'],model=r['model'],
            state=r['state'],tokens=r['usage'].get('total_tokens'),micro=r['conservative_micro'],req=fingerprint(r['request'])))
    if DB.is_file():
        db=sqlite3.connect(DB.resolve().as_uri()+'?mode=ro',uri=True)
        db.row_factory=sqlite3.Row
        logs=[dict(x) for x in db.execute("select * from attempts order by stamp")]
        db.close()
    else:
        print('Replay using published ledger export only')
        logs=read(OUT/'accounting.json')['calls']
    assert len(rows)==len(logs)
    ids={(r['run'],r['turn']):r for r in rows}
    for x in logs:
        r=ids[x['run'],x['turn']]
        assert (r['req'],r['micro'],r['state'],r['tokens'],r['model'],r['stage'])==(
            x['request_hash'],x['cost'],x['state'],x['tokens'],x['model'],x['stage'])
    total=sum(x['cost'] for x in logs)
    assert total<=CAP
    assert not any(x['state'] in ('402','bound','identity','reserved') for x in logs[:-1])
    save(OUT/'accounting.json',dict(attempts=len(logs),micro=total,combined_micro=34441003+total,
        calls=logs,stages={k:sum(x['cost'] for x in logs if x['stage']==k) for k in sorted({x['stage'] for x in logs})}))


def report():
    ensure_nova_on_path(verify=False)
    import factorial_fit as ff
    records=[read(p) for p in sorted((OUT/'trials').glob('*.json'))]
    for r in records:
        steps=[experiment(r['task'],r['seed'],a) for a in r['actions'][:2]]
        assert steps==r['results'] and grade(r['actions'],steps)==r['decision']
        early=[a for a,h in zip(r['actions'],r['history']) if h['end']<=PLAN['deadline_s']]
        assert grade(early,steps[:len(early)])==r['user']
        for i,(h,a) in enumerate(zip(r['history'],r['actions']),1):
            raw=read(OUT/'online'/r['run']/f'{i}.json')
            from .arena import parse
            assert a==parse(raw['content']) and h['micro']==raw['conservative_micro']
            assert raw['model']==r['model'] and raw['request']['temperature']==PLAN['temperature']
            assert raw['request']['max_tokens']==PLAN['output']
            assert raw['request']['messages'][-1]['content']==json.dumps(h['state'])+' '+h['advice']
            assert read(OUT/'checkpoints'/r['run']/f'{i}.json')['actions']==r['actions'][:i]
    result={}
    for stage,arms in [('model',['GLM','DS']),('selection',['P','C','S']),('memory',['off','recipe','counter'])]:
        group=[r for r in records if r['stage']==stage]
        assert len(group)=={'model':10,'selection':24,'memory':3}[stage]
        table={arm:aggregate([r for r in group if r['arm']==arm]) for arm in arms}
        if stage!='memory':
            for arm in arms[1:]:
                for endpoint in ('decision','user'):
                    table[arm+'_'+endpoint]=paired(group,arm,arms[0],endpoint)
        if stage=='selection':
            design=[dict(q=r['task'],on=[] if r['arm']=='P' else [r['arm']]) for r in group]
            table['nova']=ff.fit(design,['C','S'],[],[r['decision']['quality'] for r in group],se='cluster_question')
            table['level2']=bool(table['C_decision']['delta']>abs(table['S_decision']['delta']) and
                                   table['C']['decision']['fatal']<=table['P']['decision']['fatal'])
            table['level3']=False
        result[stage]=table
    transfer=[r for r in records if r['stage']=='transfer']
    if len(transfer)==8:
        result['transfer']={k:aggregate([r for r in transfer if r['arm']==k]) for k in ['GP','GC','DP','DC']}
        for endpoint in ('user','decision'):
            d=paired(transfer,'DC','DP',endpoint)
            g=paired(transfer,'GC','GP',endpoint)
            result['transfer'][endpoint]=dict(ds=d,glm=g,interaction=d['delta']-g['delta'])
    statement()
    save(OUT/'result.json',result)


if __name__=='__main__':
    report()
