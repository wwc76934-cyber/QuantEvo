"""Separate pandas measurement and vector portfolio accounting. Development or bound, completed X receipts only."""
import json
import numpy as np
import pandas as pd

from quantevo.p05q.oracle import IndependentOracleEngine
from quantevo.p05q.holdout import MIN_CS
from quantevo.p05v.evaluation import receipt_valid
from quantevo.p05w.agent import Engine, assess_pair
from quantevo.p05v.intent import MATCH
from . import ROOT, OUT, LAB
from .tasks import TASKS


def portfolio(f, p, spec):
    years = {str(y) for y in spec["backtest_years"]}
    dates = np.array(p.cal_dates,dtype=str)
    slots = [k for k,s in enumerate(p.signal_dates) if str(s)[:4] in years and
             str(s)>=spec["eval_start_date"] and dates[p.exec_cal_idx[k]]<=spec["physical_end_date"]][::2]
    targets = {}
    n = len(p.stock_codes)
    for k in slots:
        day = p.exec_cal_idx[k]
        if str(p.signal_dates[k])>=dates[day]:
            raise ValueError("signal timing")
        ids = p.member_idx[k]
        vals = f.loc[str(p.signal_dates[k])].reindex(np.asarray(p.stock_codes)[ids]).to_numpy()
        take = np.flatnonzero(p.valid_mask[k] & p.sig_eligible[k] & (ids>=0) & np.isfinite(vals))
        if len(take)<25:
            raise ValueError("inadequate universe")
        order = take[np.argsort(-vals[take])[:50]]
        targets[day] = ids[order]
    start = min(targets)
    end = np.flatnonzero(np.char.startswith(dates,max(years)))[-1]
    cash = np.ones(3)
    holding = np.zeros((3,n))
    scale = np.arange(3)
    turnover = np.zeros(3)

    def mark(a,b):
        good = (a>0)&(b>0)&np.isfinite(a)&np.isfinite(b)
        holding[:,good] *= b[good]/a[good]
    for d in range(start,end+1):
        if d not in targets:
            mark(p.hfq_close[d-1],p.hfq_close[d])
            continue
        mark(p.hfq_close[d-1],p.hfq_open[d])
        nav = cash+holding.sum(axis=1)
        locked = (holding>1e-12)&~p.can_sell_open[d].astype(bool)
        wanted = np.zeros_like(holding)
        wanted[:,targets[d]] = 1
        wanted[locked] = 0
        free = nav-(holding*locked).sum(axis=1)
        wanted *= (free/np.maximum(wanted.sum(axis=1),1))[:,None]
        wanted[locked] = holding[locked]
        sell = np.maximum(holding-wanted,0)
        buy = np.maximum(wanted-holding,0)*p.can_buy_open[d].astype(bool)
        cash += sell.sum(axis=1)*(1-scale*(.002 if dates[d]<"2023-08-28" else .0015))
        gross = buy.sum(axis=1)*(1+.001*scale)
        fraction = np.minimum(1,cash/np.maximum(gross,1e-18))
        buy *= fraction[:,None]
        cash = np.maximum(0,cash-fraction*gross)
        holding += buy-sell
        turnover += (sell.sum(axis=1)+buy.sum(axis=1))/(2*nav)
        mark(p.hfq_open[d],p.hfq_close[d])
    yearly = 242/(end-start+1)
    relative = (cash+holding.sum(axis=1))*p.bench_h00905[start-1]/p.bench_h00905[end]
    return dict(turnover=turnover[1]*yearly,**{f"excess_{i}x":v for i,v in enumerate(relative**yearly-1)})


def verify(engine,task,e,main,control,history="current",min_names=40):
    if not receipt_valid(e) or assess_pair(task,main,control)!=MATCH:
        raise ValueError("invalid receipt")
    split = e["sample_split"]
    data,_,spec = engine.get_physical_split(split)
    x,y = [target.compute(data) for target in (task.contract.main,task.contract.competitor)]
    mask = data["tradable"].eq(1)&data["in_csi500"].eq(1)
    if history=="continuous":
        mask &= mask.rolling(e["lookback"]).min().eq(1)
    mask &= np.isfinite(x)&np.isfinite(y)&np.isfinite(data["industry_id"])
    mask.loc[mask.sum(axis=1)<min_names] = False
    ref,_,_ = IndependentOracleEngine(data).evaluate_pair(main_expr=main,challenge_expr=control,
                                                         history=history,min_names=min_names)
    f = x.where(mask)
    for i in np.flatnonzero(mask.any(axis=1)):
        line = f.iloc[i]
        f.iloc[i] = line-line.groupby(data["industry_id"].iloc[i]).transform("mean")
    np.testing.assert_allclose(f,ref,rtol=1e-7,atol=1e-10,equal_nan=True)
    prices = data["hfq_open"]
    future = prices.shift(-6)/prices.shift(-1)-1
    fwin = f.loc[slice(*e["eval_window"])]
    label = future.reindex(index=fwin.index)
    ok = np.isfinite(fwin)&np.isfinite(label)
    ranks = [z.where(ok).rank(axis=1) for z in (fwin,label)]
    ic = ranks[0].corrwith(ranks[1],axis=1).where(ok.sum(axis=1)>=MIN_CS).dropna()
    costs = portfolio(f,engine._get_truncated_v2_panel(split,spec),spec)
    if len(ic)!=e["main"]["days"] or abs(ic.mean()-e["main"]["mean_ic"])>5.1e-6:
        raise ValueError("RankIC mismatch")
    for k,v in costs.items():
        if not np.isfinite(v) or abs(v-e["backtest"][k])>5.51e-5:
            raise ValueError(f"{k} mismatch {v} vs {e['backtest'][k]}")
    return dict(task=task.name,receipt=e["receipt_fingerprint"],days=len(ic),ic=ic.mean(),
                reported_ic=e["main"]["mean_ic"],costs=costs,reported={k:e["backtest"][k] for k in costs})


def development():
    from .reachable import pair
    engine = Engine(vault_dir=LAB/"dev_check",repo_root=ROOT)
    task = TASKS[0]
    if task.split!="dev":
        raise ValueError("development only")
    engine.begin(task,True)
    a,b = pair(0)
    e = engine._execute_split(split_name="validation",question=task.question,hypothesis="开发数据计算一致性检查",
                              main_expr=a,challenge_expr=b,countertest_purpose="competition",
                              countertest_expected="positive",history="current",min_names=40,
                              run_backtest=True,full_universe_oracle=True)
    return verify(engine,task,e,a,b)


if __name__=="__main__":
    result = development()
    print(result)
    (OUT/"development.json").write_bytes((json.dumps(result,indent=2)+"\n").encode())
