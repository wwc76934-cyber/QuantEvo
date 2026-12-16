"""Track D (T15): Minimal Strategy Research Bridge reusing TS-CSNet V2 Backtest Engine.

Directly reuses `D:/QuantProjects/tscs-alpha/tscs_alpha/v2/{panel,backtest,config}.py`
so QuantEvo does NOT reinvent a trading engine:
- Strict `<= signal_date` target weight generation (zero execution-day open lookahead)
- Exact open-only tradability (`can_buy_open`, `can_sell_open`) with historical A-share price limits
- Locked unsellable handling + unfilled buy cash accounting + permanent delisting safety
- Transaction costs (default 15 bps buy, 25 bps sell incl. stamp duty) + H00905 total-return benchmark
"""
from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from . import TSCS_ROOT


def _load_tscs_v2_modules() -> tuple[Any, Any, Any]:
    """Load pure-NumPy/Pandas `tscs_alpha.v2.{config,panel,backtest}` directly read-only without importing `trainer.py` (torch)."""
    pkg_name = "_qe_tscs_v2_ro"
    v2_dir = TSCS_ROOT / "tscs_alpha" / "v2"
    if f"{pkg_name}.backtest" not in sys.modules:
        pkg = types.ModuleType(pkg_name)
        pkg.__path__ = [str(v2_dir)]
        sys.modules[pkg_name] = pkg
        for mod_short in ("config", "panel", "backtest"):
            full_name = f"{pkg_name}.{mod_short}"
            spec = importlib.util.spec_from_file_location(full_name, v2_dir / f"{mod_short}.py")
            assert spec is not None and spec.loader is not None
            mod = importlib.util.module_from_spec(spec)
            sys.modules[full_name] = mod
            spec.loader.exec_module(mod)
    return (
        sys.modules[f"{pkg_name}.config"],
        sys.modules[f"{pkg_name}.panel"],
        sys.modules[f"{pkg_name}.backtest"],
    )


def load_v2_extended_panel():
    """Load the pre-verified TS-CSNet V2 2009-2025 panel (869 weekly snapshots, 4,130 trading days)."""
    _, panel_mod, _ = _load_tscs_v2_modules()
    npz_path = TSCS_ROOT / "outputs" / "v2_research" / "b_extended" / "panel_extended_2009_2025.npz"
    return panel_mod.load_v2_panel(npz_path)


def align_daily_factor_to_v2_schedule(factor_wide: pd.DataFrame, panel) -> np.ndarray:
    """Project a daily wide (date x code) factor DataFrame onto V2's `(K, M)` weekly signal_dates grid strictly at <= t."""
    K, M = panel.member_idx.shape
    scores = np.full((K, M), np.nan, dtype=np.float64)
    f_idx = pd.DatetimeIndex(factor_wide.index)
    code_to_col = {str(c): j for j, c in enumerate(factor_wide.columns)}
    arr = factor_wide.to_numpy(dtype=np.float64)
    stock_codes = [str(c) for c in panel.stock_codes]

    date_map = {str(d.date()): i for i, d in enumerate(f_idx)}
    for k in range(K):
        sdate = str(panel.signal_dates[k])
        di = date_map.get(sdate)
        if di is None:
            continue
        row = arr[di]
        for m in range(M):
            sid = int(panel.member_idx[k, m])
            if sid < 0 or not panel.valid_mask[k, m]:
                continue
            cj = code_to_col.get(stock_codes[sid])
            if cj is not None and np.isfinite(row[cj]):
                scores[k, m] = row[cj]
    return scores


def run_minimal_strategy_backtest(
    factor_wide: pd.DataFrame,
    *,
    name: str,
    test_years: list[int],
    top_k: int = 50,
    rebalance_stride: int = 2,
    buy_fee_rate: float = 0.0010,
    sell_fee_before_stamp_cut: float = 0.0020,
    sell_fee_after_stamp_cut: float = 0.0015,
    max_single_weight: float = 0.05,
    panel=None,
    observer=None,
) -> dict[str, Any]:
    """Run a realistic long-only Top-K equal-weight strategy via TS-CSNet V2's backtest engine."""
    cfg_mod, _, bt_mod = _load_tscs_v2_modules()
    evaluate_signal_ic_v2 = bt_mod.evaluate_signal_ic_v2
    get_oos_rebalance_indices_v2 = bt_mod.get_oos_rebalance_indices_v2
    make_equal_weight_fn = bt_mod.make_equal_weight_fn
    run_v2_backtest = bt_mod.run_v2_backtest
    V2ResearchConfig = cfg_mod.V2ResearchConfig

    p = panel or load_v2_extended_panel()
    cfg = V2ResearchConfig(
        test_years=tuple(test_years),
        rebalance_stride=rebalance_stride,
        top_k=top_k,
        buy_fee_rate=buy_fee_rate,
        sell_fee_before_stamp_cut=sell_fee_before_stamp_cut,
        sell_fee_after_stamp_cut=sell_fee_after_stamp_cut,
    )
    oos_scores = align_daily_factor_to_v2_schedule(factor_wide, p)
    rebal_indices = get_oos_rebalance_indices_v2(p, cfg)

    # Strictly signal-date (<=t) Top-K weight function over sig_eligible constituents
    def _topk_weight_fn(k_sched: int, signal_date: str, pnl, prev_weights, state):
        elig = pnl.sig_eligible[k_sched] & np.isfinite(oos_scores[k_sched])
        idxs = np.where(elig)[0]
        if len(idxs) < max(10, top_k // 2):
            return {}
        sc = oos_scores[k_sched, idxs]
        order = idxs[np.argsort(-sc)[:top_k]]
        w = min(max_single_weight, 1.0 / len(order))
        tot = w * len(order)
        return {int(pnl.member_idx[k_sched, m]): float(w / tot) for m in order if int(pnl.member_idx[k_sched, m]) >= 0}

    ic_stats = evaluate_signal_ic_v2(p, oos_scores, rebal_indices, top_k=top_k)
    bt_strat = run_v2_backtest(name, p, _topk_weight_fn, cfg)
    if observer is not None:
        observer(p,bt_strat)
    bt_ew = run_v2_backtest("CSI500_EqualWeight_Baseline", p, make_equal_weight_fn(), cfg)

    return {
        "strategy_name": name,
        "engine": "tscs_alpha.v2.backtest.run_v2_backtest (reused read-only)",
        "test_years": list(test_years),
        "rebalance_stride_weeks": rebalance_stride,
        "top_k": top_k,
        "fees": {
            "buy_fee_rate": buy_fee_rate,
            "sell_fee_before_20230828": sell_fee_before_stamp_cut,
            "sell_fee_after_20230828": sell_fee_after_stamp_cut,
        },
        "benchmark": "H00905 (CSI 500 Total Return Index)",
        "signal_ic": {k: (round(float(v), 5) if np.isfinite(v) else None) for k, v in ic_stats.items()},
        "strategy_metrics": {k: (round(float(v), 5) if np.isfinite(v) else None) for k, v in bt_strat.metrics.items()},
        "strategy_diagnostics": {k: (round(float(v), 5) if np.isfinite(v) else None) for k, v in bt_strat.diagnostics.items()},
        "equal_weight_baseline_metrics": {k: (round(float(v), 5) if np.isfinite(v) else None) for k, v in bt_ew.metrics.items()},
        "yearly_table": bt_strat.yearly_table.to_dict(orient="records") if hasattr(bt_strat.yearly_table, "to_dict") else [],
        "caveats": [
            "Exploratory historical simulation on reused TS-CSNet V2 2009-2025 CSI 500 panel; NOT live trading performance.",
            "Membership follows weekly Friday constituent snapshots (not intra-week ad-hoc changes).",
            "Linear transaction cost model with historical A-share stamp-duty cut on 2023-08-28; does not model dynamic AUM market impact.",
            "Years 2022-2025 were previously exposed in TS-CSNet & QuantEvo P01-P04 and are NOT zero-exposure blind tests.",
        ],
    }
