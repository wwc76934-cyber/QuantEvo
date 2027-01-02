"""Unit tests for the research toolkit and contract helpers on a small synthetic snapshot."""
import json

import numpy as np
import pandas as pd
import pytest
from scipy import stats

from quantevo.tools import research as qe


@pytest.fixture()
def snap(tmp_path):
    rng = np.random.default_rng(0)
    dates = pd.bdate_range("2020-01-01", periods=120)
    inst = [f"SH60{i:04d}" for i in range(60)]
    rows = []
    for j, s in enumerate(inst):
        px = 10 * np.exp(np.cumsum(rng.normal(0, 0.02, len(dates))))
        for k, d in enumerate(dates):
            susp = (j == 3 and 50 <= k < 55)
            rows.append(dict(date=d, instrument=s, open=px[k], close=px[k], hfq_open=px[k] * 2, hfq_close=px[k] * 2,
                             volume=0.0 if susp else 1e6, turn=1.0, tradable=0 if susp else 1, in_csi500=0 if j >= 55 else 1,
                             tradestatus=0 if susp else 1))
    pd.DataFrame(rows).to_parquet(tmp_path / "panel.parquet", index=False)
    (tmp_path / "manifest.json").write_text(json.dumps({"end": str(dates[-1].date())}))
    qe.use_data(tmp_path)
    return dates, inst


def test_forward_return_alignment(snap):
    dates, inst = snap
    y = qe.forward_return(horizon=5)
    o = qe.wide("hfq_open")
    t = dates[10]
    expect = o.loc[dates[16], inst[0]] / o.loc[dates[11], inst[0]] - 1
    assert y.loc[t, inst[0]] == pytest.approx(expect)
    assert y.iloc[-6:].isna().all().all(), "labels needing future data beyond the end must be NaN"


def test_missing_is_not_zero(snap):
    dates, inst = snap
    y = qe.forward_return(horizon=1)
    # stock 3 is suspended on sessions 50..54: any label touching those sessions is NaN, never 0
    assert y.loc[dates[49:54], inst[3]].isna().all()


def test_lag_zero_rejected(snap):
    with pytest.raises(ValueError):
        qe.forward_return(horizon=5, lag=0)


def test_rank_ic_matches_scipy(snap):
    dates, inst = snap
    c = qe.wide("hfq_close")
    f = -(c / c.shift(5) - 1)
    rep = qe.evaluate(f, horizon=5, min_obs=10)
    s = rep["series"]["rank_ic"].dropna()
    y = qe.forward_return(5)
    u = qe.universe()
    for d in s.index[:5]:
        a, b = f.loc[d].where(u.loc[d]), y.loc[d]
        m = a.notna() & b.notna()
        assert s.loc[d] == pytest.approx(stats.spearmanr(a[m], b[m]).statistic, abs=1e-10)


def test_universe_applied(snap):
    dates, inst = snap
    c = qe.wide("hfq_close")
    f = c * 0 + np.arange(c.shape[1])  # values exist for all 60 stocks
    rep = qe.evaluate(f, horizon=5, min_obs=10)
    assert rep["median_pairs"] <= 55, "non-members must be excluded"


def test_newey_west_reduces_to_plain_t_without_lags():
    x = pd.Series(np.random.default_rng(1).normal(0.1, 1, 500))
    t0 = qe.newey_west_t(x, 0)
    plain = x.mean() / (x.std(ddof=0) / np.sqrt(len(x)))
    assert t0 == pytest.approx(plain, rel=1e-9)


def test_contract_ledger_usage_counts_failures(tmp_path, monkeypatch):
    from quantevo import contract
    led = tmp_path / "ledger.jsonl"
    rows = [{"run": "r1", "status": 200, "prompt_tokens": 10, "completion_tokens": 5, "cost_cny": 0.1, "latency_s": 1, "model": "m", "ts": 1},
            {"run": "r1", "status": 429, "refused": "cap", "cost_cny": 0.0, "latency_s": 0, "model": "m", "ts": 2},
            {"run": "r2", "status": 200, "cost_cny": 9.9, "latency_s": 1, "model": "m", "ts": 3}]
    led.write_text("".join(json.dumps(r) + "\n" for r in rows))
    monkeypatch.setattr(contract, "LEDGER", led)
    u = contract.ledger_usage("r1")
    assert u["calls"] == 2 and u["failed_calls"] == 1 and u["refused_by_budget"] == 1
    assert u["cost_cny_conservative"] == pytest.approx(0.1)
    assert contract.ledger_usage("nope")["calls"] == 0
