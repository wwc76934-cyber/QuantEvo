"""Track D (T13 & T15): Deterministic 16-Year (2010-2025) Liquidity Instability Re-Verification & Strategy Bridge Verification.

Provides the exact, reproducible same-formula/same-sample baseline across:
  - Legacy 2022-2023 window (P03/P04-b/P04-c window)
  - Early Historical (2010-2016)
  - Mid Validation (2017-2021)
  - Late Robustness (2022-2025, previously exposed)
  - Full 16-Year Span (2010-2025)

Directly compares:
  1. 10d log-amount volatility (`log_amt_vol10`)
  2. 20d amount CV (`amt_cv20`)
  3. Standardized combination (`liq_instab_combo`)
  4. Combo residualized on `vol10` only
  5. Combo residualized on `ret5` only
  6. Combo residualized on `vol10 + ret5`
  7. Combo residualized on `vol10 + ret5 + log(float_mv) + PIT Shenwan L1 industry`

Also verifies `strategy_bridge.run_minimal_strategy_backtest` reusing `tscs_alpha.v2.backtest`.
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
from .strategy_bridge import run_minimal_strategy_backtest


def _xs_z(df: pd.DataFrame) -> pd.DataFrame:
    m = df.mean(axis=1)
    s = df.std(axis=1, ddof=1).replace(0, np.nan)
    z = df.sub(m, axis=0).div(s, axis=0)
    return z.where(np.isfinite(z))


def _ols_residualize(
    y_df: pd.DataFrame,
    x_dfs: list[pd.DataFrame],
    *,
    industry_df: pd.DataFrame | None = None,
    min_obs: int = 50,
) -> pd.DataFrame:
    idx, cols = y_df.index, y_df.columns
    Y = y_df.to_numpy(dtype=np.float64)
    Xs = [x.reindex(index=idx, columns=cols).to_numpy(dtype=np.float64) for x in x_dfs]
    IND = industry_df.reindex(index=idx, columns=cols).to_numpy(dtype=np.float64) if industry_df is not None else None
    out = np.full(Y.shape, np.nan, dtype=np.float64)

    for i in range(Y.shape[0]):
        m = np.isfinite(Y[i])
        for X in Xs:
            m &= np.isfinite(X[i])
        if IND is not None:
            m &= np.isfinite(IND[i]) & (IND[i] > 0)
        n_ok = int(m.sum())
        if n_ok < min_obs:
            continue
        cols_design = [np.ones(n_ok, dtype=np.float64)] + [X[i, m] for X in Xs]
        if IND is not None:
            inds = IND[i, m].astype(int)
            u_inds = np.unique(inds)
            if len(u_inds) > 1:
                for u in u_inds[1:]:
                    cols_design.append((inds == u).astype(np.float64))
        Xd = np.column_stack(cols_design)
        yd = Y[i, m]
        try:
            beta, *_ = np.linalg.lstsq(Xd, yd, rcond=None)
        except np.linalg.LinAlgError:
            continue
        resid = yd - Xd @ beta
        sd = resid.std(ddof=1)
        if np.isfinite(sd) and sd > 1e-12:
            out[i, m] = (resid - resid.mean()) / sd
    return pd.DataFrame(out, index=idx, columns=cols)


def _eval_rank_ic_splits(sig: pd.DataFrame, fwd5: pd.DataFrame, splits: dict[str, tuple[str, str]]) -> dict:
    # Align & compute daily Spearman RankIC strictly on valid pairs
    m = sig.notna() & fwd5.notna()
    ic_all = sig.where(m).rank(axis=1).corrwith(fwd5.where(m).rank(axis=1), axis=1).where(m.sum(axis=1) >= 30).dropna()
    out = {}
    for name, (d0, d1) in splits.items():
        s = ic_all.loc[(ic_all.index >= pd.Timestamp(d0)) & (ic_all.index <= pd.Timestamp(d1))]
        if len(s) < 20:
            out[name] = {"days": int(len(s)), "mean_rank_ic": None, "nw_t10": None, "p_two_sided": None}
            continue
        t10 = float(newey_west_t(s, 10))
        pval = float(2 * norm.sf(abs(t10))) if np.isfinite(t10) else None
        out[name] = {
            "days": int(len(s)),
            "mean_rank_ic": round(float(s.mean()), 5),
            "nw_t10": round(t10, 4),
            "p_two_sided": round(pval, 5) if pval is not None else None,
            "ic_win_rate_neg": round(float((s < 0).mean()), 4),
        }
    return out


def run_long_horizon_liquidity_and_strategy_audit() -> dict:
    w = load_long_wide(["hfq_open", "hfq_close", "amount", "turn", "float_mv", "industry_id"], member_only_mask=True)
    close = w["hfq_close"]
    opn = w["hfq_open"]
    amt = w["amount"]
    fmv = w["float_mv"]
    ind = w["industry_id"]
    mem = w["in_csi500"].eq(1)
    trad = w["tradable"].eq(1)

    # Exact forward 5-day open-to-open return: open(t+6)/open(t+1) - 1
    fwd5 = (opn.shift(-6) / opn.shift(-1) - 1.0).where(mem & trad)

    # Same-formula signals strictly masked to active tradable CSI 500 constituents
    ret1 = np.log(close / close.shift(1))
    log_amt = np.log(amt.where(amt > 0))
    f_log_amt_vol10 = _xs_z(log_amt.rolling(10, min_periods=10).std(ddof=1).where(mem & trad))
    m20 = amt.rolling(20, min_periods=20).mean()
    s20 = amt.rolling(20, min_periods=20).std(ddof=1)
    f_amt_cv20 = _xs_z((s20 / m20.where(m20 > 0)).where(mem & trad))
    f_combo = ((f_log_amt_vol10 + f_amt_cv20) / 2.0).where(f_log_amt_vol10.notna() & f_amt_cv20.notna())

    # Standard controls
    vol10 = _xs_z(ret1.rolling(10, min_periods=10).std(ddof=1).where(mem & trad))
    ret5 = _xs_z((close / close.shift(5) - 1.0).where(mem & trad))
    log_mv = _xs_z(np.log(fmv.where(fmv > 0)).where(mem & trad))

    # Residualized variants on exact same sample
    f_res_vol10 = _ols_residualize(f_combo, [vol10])
    f_res_ret5 = _ols_residualize(f_combo, [ret5])
    f_res_vol_ret = _ols_residualize(f_combo, [vol10, ret5])
    f_res_full = _ols_residualize(f_combo, [vol10, ret5, log_mv], industry_df=ind)

    splits = {
        "full_2010_2025": ("2010-01-04", "2025-12-31"),
        "early_2010_2016": FROZEN_SPLITS["early_research"],
        "mid_2017_2021": FROZEN_SPLITS["mid_validation"],
        "late_2022_2025_exposed": FROZEN_SPLITS["late_robustness_exposed"],
        "legacy_2022_2023_exposed": FROZEN_SPLITS["p03_legacy_window_exposed"],
    }

    factors = {
        "1_raw_log_amt_vol10": f_log_amt_vol10,
        "2_raw_amt_cv20": f_amt_cv20,
        "3_combo_raw": f_combo,
        "4_combo_resid_vol10": f_res_vol10,
        "5_combo_resid_ret5": f_res_ret5,
        "6_combo_resid_vol10_ret5": f_res_vol_ret,
        "7_combo_resid_vol10_ret5_size_ind": f_res_full,
    }
    ic_table = {name: _eval_rank_ic_splits(df, fwd5, splits) for name, df in factors.items()}

    # Baseline rank correlations over full 2010-2025
    def _mean_corr(a: pd.DataFrame, b: pd.DataFrame) -> float:
        mm = a.notna() & b.notna()
        c = a.where(mm).rank(axis=1).corrwith(b.where(mm).rank(axis=1), axis=1).where(mm.sum(axis=1) >= 30)
        c = c.loc[c.index >= pd.Timestamp("2010-01-04")]
        return round(float(c.mean()), 4)

    corrs = {
        "log_amt_vol10_vs_amt_cv20": _mean_corr(f_log_amt_vol10, f_amt_cv20),
        "combo_vs_vol10": _mean_corr(f_combo, vol10),
        "combo_vs_ret5": _mean_corr(f_combo, ret5),
        "combo_vs_log_mv": _mean_corr(f_combo, log_mv),
        "res_full_vs_vol10": _mean_corr(f_res_full, vol10),
        "res_full_vs_log_mv": _mean_corr(f_res_full, log_mv),
    }

    # T15 Strategy Bridge Verification: test `-f_combo` (low liquidity instability) vs `-f_res_full` (residualized) on 2017-2025 via TS-CSNet V2 backtest!
    bt_raw = run_minimal_strategy_backtest(
        -f_combo,
        name="LowLiqInstab_Raw_Top50",
        test_years=list(range(2017, 2026)),
        top_k=50,
        rebalance_stride=2,
    )
    bt_resid = run_minimal_strategy_backtest(
        -f_res_full,
        name="LowLiqInstab_Neutralized_Top50",
        test_years=list(range(2017, 2026)),
        top_k=50,
        rebalance_stride=2,
    )

    out = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "stage": "P04d",
        "kind": "deterministic_long_horizon_reverification_and_strategy_baseline",
        "assigned_direction": -1,
        "panel_span": "2009-01-05..2025-12-31 (2009 warmup; 2010-2025 evaluated)",
        "correlations_2010_2025": corrs,
        "rank_ic_by_split": ic_table,
        "minimal_strategy_backtests_2017_2025": {
            "raw_low_liq_instab": bt_raw,
            "neutralized_low_liq_instab": bt_resid,
        },
    }
    save(OUT / "long_horizon_liquidity_audit.json", out)
    return out


if __name__ == "__main__":
    res = run_long_horizon_liquidity_and_strategy_audit()
    print("=== CORRELATIONS (2010-2025) ===")
    print(json.dumps(res["correlations_2010_2025"], indent=2))
    print("=== RANK IC SUMMARY ===")
    for k, v in res["rank_ic_by_split"].items():
        f16 = v["full_2010_2025"]
        e = v["early_2010_2016"]
        m = v["mid_2017_2021"]
        l = v["late_2022_2025_exposed"]
        p3 = v["legacy_2022_2023_exposed"]
        print(f"{k:35s} | 16y={f16['mean_rank_ic']} (t={f16['nw_t10']}) | 10-16={e['mean_rank_ic']} | 17-21={m['mean_rank_ic']} | 22-25={l['mean_rank_ic']} | 22-23={p3['mean_rank_ic']}")
    print("=== STRATEGY BACKTESTS (2017-2025 vs H00905) ===")
    for k, bt in res["minimal_strategy_backtests_2017_2025"].items():
        print(k, "metrics:", bt["strategy_metrics"], "EW:", bt["equal_weight_baseline_metrics"])
