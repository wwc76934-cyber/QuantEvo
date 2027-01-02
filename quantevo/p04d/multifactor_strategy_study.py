"""Track D (T14 & T15): Local Deterministic 16-Year Multi-Dimensional Factor & Minimal Strategy Study.

Reuses:
- Standardized 17-year CSI 500 panel (`panel_long_2009_2025.parquet`, 2009 warmup + 2010-2025)
- TS-CSNet V2 realistic execution backtest engine (`strategy_bridge.run_minimal_strategy_backtest`)

Explicitly tests (zero LLM cost, deterministic local benchmark — clearly labeled as non-LLM baseline):
1. Multi-dimensional factor families across 2010-2016 / 2017-2021 / 2022-2025:
   - Value: EP_TTM (`1/pe_ttm` for positive PE), BP_MRQ (`1/pb_mrq` for positive PB)
   - Volatility / Liquidity Stability: `-vol60` (low 60d return vol), `-turn_mean20` (low turnover), `-turn_cv20` (stable turnover)
   - Medium-Term Momentum: `mom_120_skip20`
   - Quality (2014-2025 PIT `pub_date <= date` only): `roe`
2. Strictly CAUSAL market-volatility regime split (rolling trailing 252-day median — NO full-sample median lookahead!).
3. Minimal Complete Strategy Comparison (2017-2025 vs H00905 Total Return, realistic A-share open-only tradability & fees):
   - Equal-Weight Low-Turnover 4-Factor Composite (`EP_TTM + BP_MRQ - vol60 - turn_mean20`)
   - Strictly Causal Rolling Ridge Multi-Factor (3-year rolling window, strict 10-trading-day purge/embargo!)
   - CSI 500 Equal-Weight Baseline
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from scipy.stats import norm

from quantevo.p04 import save
from quantevo.tools.research import newey_west_t

from . import OUT
from .long_panel import FROZEN_SPLITS, load_long_wide
from .strategy_bridge import load_v2_extended_panel, run_minimal_strategy_backtest


def _xs_rank_z(df: pd.DataFrame) -> pd.DataFrame:
    rk = df.rank(axis=1, pct=True)
    m = rk.mean(axis=1)
    s = rk.std(axis=1, ddof=1).replace(0, np.nan)
    return rk.sub(m, axis=0).div(s, axis=0).where(np.isfinite(rk))


def _eval_splits_and_causal_regimes(
    sig: pd.DataFrame,
    fwd5: pd.DataFrame,
    mkt_vol_high_causal: pd.Series,
) -> dict:
    m = sig.notna() & fwd5.notna()
    ic = sig.where(m).rank(axis=1).corrwith(fwd5.where(m).rank(axis=1), axis=1).where(m.sum(axis=1) >= 30).dropna()
    splits = {
        "full_2010_2025": ("2010-01-04", "2025-12-31"),
        "early_2010_2016": FROZEN_SPLITS["early_research"],
        "mid_2017_2021": FROZEN_SPLITS["mid_validation"],
        "late_2022_2025_exposed": FROZEN_SPLITS["late_robustness_exposed"],
    }
    res: dict = {}
    for name, (d0, d1) in splits.items():
        s = ic.loc[(ic.index >= pd.Timestamp(d0)) & (ic.index <= pd.Timestamp(d1))]
        if len(s) < 20:
            res[name] = {"days": int(len(s)), "mean_rank_ic": None, "nw_t10": None}
            continue
        t10 = float(newey_west_t(s, 10))
        res[name] = {
            "days": int(len(s)),
            "mean_rank_ic": round(float(s.mean()), 5),
            "nw_t10": round(t10, 4),
            "p_two_sided": round(float(2 * norm.sf(abs(t10))), 5) if np.isfinite(t10) else None,
        }
    # Strictly CAUSAL market-volatility regime split (2010-2025)
    ic16 = ic.loc[ic.index >= pd.Timestamp("2010-01-04")]
    hv = mkt_vol_high_causal.reindex(ic16.index)
    s_hi = ic16.loc[hv == True]  # noqa: E712
    s_lo = ic16.loc[hv == False]  # noqa: E712
    res["causal_market_vol_regimes_2010_2025"] = {
        "high_vol_days": int(len(s_hi)),
        "high_vol_mean_ic": round(float(s_hi.mean()), 5) if len(s_hi) >= 20 else None,
        "low_vol_days": int(len(s_lo)),
        "low_vol_mean_ic": round(float(s_lo.mean()), 5) if len(s_lo) >= 20 else None,
        "regime_definition": "strictly_causal_20d_mkt_vol_gt_trailing_252d_median",
    }
    return res


def _rolling_ridge_composite(
    feature_dfs: dict[str, pd.DataFrame],
    fwd5: pd.DataFrame,
    *,
    train_days: int = 756,
    purge_days: int = 10,
    rebalance_step: int = 20,
    ridge_alpha: float = 500.0,
) -> pd.DataFrame:
    """Strictly causal rolling Ridge multi-factor model with explicit purge/embargo (zero lookahead)."""
    names = list(feature_dfs.keys())
    idx = fwd5.index
    cols = fwd5.columns
    n_t, n_s = len(idx), len(cols)
    F = np.stack([feature_dfs[k].reindex(index=idx, columns=cols).to_numpy(dtype=np.float64) for k in names], axis=-1)
    Y = fwd5.to_numpy(dtype=np.float64)
    # Cross-sectionally standardize Y per day for stable Ridge regression
    y_m = np.nanmean(Y, axis=1, keepdims=True)
    y_s = np.nanstd(Y, axis=1, keepdims=True)
    Y_z = np.where(np.isfinite(Y) & (y_s > 1e-10), (Y - y_m) / np.where(y_s > 1e-10, y_s, 1.0), np.nan)

    p = len(names)
    pred = np.full((n_t, n_s), np.nan, dtype=np.float64)
    cur_beta = np.ones(p, dtype=np.float64) / p

    # Refit every `rebalance_step` trading days strictly using [t - purge - train_days, t - purge)
    for t in range(train_days + purge_days, n_t):
        if (t - (train_days + purge_days)) % rebalance_step == 0:
            t_end = t - purge_days  # strict embargo: no overlapping 5d forward labels!
            t_start = max(0, t_end - train_days)
            # Sample every 5th day inside training window to avoid overlapping-horizon serial correlation in OLS
            sub_t = np.arange(t_start, t_end, 5)
            XtX = np.eye(p, dtype=np.float64) * ridge_alpha
            Xty = np.zeros(p, dtype=np.float64)
            for ti in sub_t:
                X_day = F[ti]
                y_day = Y_z[ti]
                mask = np.isfinite(y_day) & np.all(np.isfinite(X_day), axis=1)
                if int(mask.sum()) < 40:
                    continue
                Xm = X_day[mask]
                ym = y_day[mask]
                XtX += Xm.T @ Xm
                Xty += Xm.T @ ym
            try:
                cur_beta = np.linalg.solve(XtX, Xty)
            except np.linalg.LinAlgError:
                pass
        X_now = F[t]
        valid = np.all(np.isfinite(X_now), axis=1)
        if int(valid.sum()) >= 30:
            sc = X_now[valid] @ cur_beta
            sd = sc.std()
            if np.isfinite(sd) and sd > 1e-12:
                pred[t, valid] = (sc - sc.mean()) / sd

    return pd.DataFrame(pred, index=idx, columns=cols)


def run_multifactor_and_strategy_study() -> dict:
    w = load_long_wide(
        ["hfq_open", "hfq_close", "amount", "turn", "pe_ttm", "pb_mrq", "float_mv", "industry_id", "roe"],
        member_only_mask=True,
    )
    close = w["hfq_close"]
    opn = w["hfq_open"]
    turn = w["turn"]
    pe = w["pe_ttm"]
    pb = w["pb_mrq"]
    roe = w["roe"]
    mem = w["in_csi500"].eq(1)
    trad = w["tradable"].eq(1)
    active = mem & trad

    fwd5 = (opn.shift(-6) / opn.shift(-1) - 1.0).where(active)
    ret1 = np.log(close / close.shift(1))

    # Strictly CAUSAL market-volatility regime (trailing 20d mkt vol vs trailing 252d median — NO full-sample median!)
    mkt_ret = (close / close.shift(1) - 1.0).where(active).mean(axis=1)
    mkt_vol20 = mkt_ret.rolling(20, min_periods=20).std(ddof=0)
    mkt_vol_med252 = mkt_vol20.rolling(252, min_periods=60).median()
    mkt_vol_high_causal = (mkt_vol20 >= mkt_vol_med252).where(mkt_vol_med252.notna())

    # Factor family (all signed direction +1: higher -> higher expected 5d return)
    ep_ttm = _xs_rank_z((1.0 / pe.where(pe > 0)).where(active))
    bp_mrq = _xs_rank_z((1.0 / pb.where(pb > 0)).where(active))
    low_vol60 = _xs_rank_z((-ret1.rolling(60, min_periods=60).std(ddof=1)).where(active))
    low_turn20 = _xs_rank_z((-np.log(turn.where(turn > 0)).rolling(20, min_periods=20).mean()).where(active))
    stable_turn20 = _xs_rank_z(
        (-(turn.rolling(20, min_periods=20).std(ddof=1) / turn.rolling(20, min_periods=20).mean().where(turn.rolling(20, min_periods=20).mean() > 0))).where(active)
    )
    mom_120_skip20 = _xs_rank_z((close.shift(20) / close.shift(120) - 1.0).where(active))
    pit_roe = _xs_rank_z(roe.where(active))  # 2014-2025 PIT pub_date <= date only

    # Simple equal-weight low-turnover 4-factor composite (available full 2010-2025!)
    ew_4f = _xs_rank_z(((ep_ttm + bp_mrq + low_vol60 + low_turn20) / 4.0).where(ep_ttm.notna() & bp_mrq.notna() & low_vol60.notna() & low_turn20.notna()))
    # Rolling Ridge over same 4 features + stable_turn20 + mom_120_skip20 (strictly causal 3y window + 10d purge)
    ridge_6f = _rolling_ridge_composite(
        {
            "ep_ttm": ep_ttm,
            "bp_mrq": bp_mrq,
            "low_vol60": low_vol60,
            "low_turn20": low_turn20,
            "stable_turn20": stable_turn20,
            "mom_120_skip20": mom_120_skip20,
        },
        fwd5,
        train_days=756,
        purge_days=10,
        rebalance_step=20,
        ridge_alpha=500.0,
    )

    factors = {
        "ep_ttm_value": ep_ttm,
        "bp_mrq_value": bp_mrq,
        "low_vol60": low_vol60,
        "low_turn20": low_turn20,
        "stable_turn20": stable_turn20,
        "mom_120_skip20": mom_120_skip20,
        "pit_roe_2014_2025": pit_roe,
        "ew_4f_low_turnover_composite": ew_4f,
        "rolling_ridge_6f_purged": ridge_6f,
    }
    ic_summary = {name: _eval_splits_and_causal_regimes(df, fwd5, mkt_vol_high_causal) for name, df in factors.items()}

    # Minimal complete strategy comparison on TS-CSNet V2 backtest engine (2017-2025 vs H00905 Total Return)
    v2_panel = load_v2_extended_panel()
    bt_ew4 = run_minimal_strategy_backtest(
        ew_4f,
        name="EW_4Factor_LowTurnover_Top50",
        test_years=list(range(2017, 2026)),
        top_k=50,
        rebalance_stride=2,
        panel=v2_panel,
    )
    bt_ridge = run_minimal_strategy_backtest(
        ridge_6f,
        name="RollingRidge_6Factor_Purged_Top50",
        test_years=list(range(2017, 2026)),
        top_k=50,
        rebalance_stride=2,
        panel=v2_panel,
    )
    bt_lowturn = run_minimal_strategy_backtest(
        low_turn20,
        name="LowTurn20_SingleFactor_Top50",
        test_years=list(range(2017, 2026)),
        top_k=50,
        rebalance_stride=2,
        panel=v2_panel,
    )

    out = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "stage": "P04d",
        "kind": "deterministic_local_multifactor_and_minimal_strategy_study",
        "llm_authored": False,
        "panel_span": "2009-01-05..2025-12-31 (2009 warmup; 2010-2025 evaluated)",
        "factor_ic_by_split_and_causal_regime": ic_summary,
        "minimal_strategy_backtests_2017_2025": {
            "ew_4f_low_turnover": bt_ew4,
            "rolling_ridge_6f_purged": bt_ridge,
            "low_turn20_single": bt_lowturn,
        },
    }
    save(OUT / "multifactor_strategy_study.json", out)
    return out


if __name__ == "__main__":
    res = run_multifactor_and_strategy_study()
    print("=== MULTI-DIMENSIONAL 16-YEAR FACTOR IC ===")
    for k, v in res["factor_ic_by_split_and_causal_regime"].items():
        f = v["full_2010_2025"]
        e = v["early_2010_2016"]
        m = v["mid_2017_2021"]
        l = v["late_2022_2025_exposed"]
        rg = v["causal_market_vol_regimes_2010_2025"]
        print(f"{k:30s} | 16y={f['mean_rank_ic']} (t={f['nw_t10']}) | 10-16={e['mean_rank_ic']} | 17-21={m['mean_rank_ic']} | 22-25={l['mean_rank_ic']} | HiVol={rg['high_vol_mean_ic']} LoVol={rg['low_vol_mean_ic']}")
    print("\n=== TS-CSNET V2 STRATEGY BACKTESTS (2017-2025 vs H00905) ===")
    for k, bt in res["minimal_strategy_backtests_2017_2025"].items():
        sm = bt["strategy_metrics"]
        print(f"{k:28s} | AnnRet={sm['Ann_Return']} Bench={sm['Bench_Ann_Return']} Excess={sm['Ann_Excess']} IR={sm['IR']} MaxDD={sm['MaxDD']} Turn={sm['Ann_OneWay_Turnover']} WinYr={sm['Yearly_Excess_WinRate']}")
