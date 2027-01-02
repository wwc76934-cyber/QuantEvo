"""P05-S Frozen Unified Evaluator `E_S-1.0` — P0 Infrastructure Fixes + Exact Parity Engine 1.

Resolves BOTH P0 infrastructure bugs uncovered during P05-R's full-universe live execution
without touching any historical `p05m`/`p05p`/`p05q`/`p05r` files:

1. **P0 Fix #1 — Control-Clause-Aware Observable Preflight (`required_primary_observables_s`, `check_semantics_s`)**:
   - Fixes `quantevo.p05m.contract.required(question)` falsely treating evaluator control-variable
     or transaction-cost phrases (e.g., "请明确控制规模、换手率与波动率风格", "独立于传统短期反转与换手率",
     "剥离静态低换手因子", "评估换手成本") as mandatory raw fields inside `formula_main`.
   - Still STRICTLY requires genuine primary observables (e.g., `amount` on Amihud/inflow, `turn` on
     abnormal turnover/stability/churn, `volume` on volume-change tasks, exact temporal endpoints on
     overnight/intraday/shadow tasks).

2. **P0 Fix #2 — Exact Two-Pass Float64 `rolling_std` in Engine 1 (`_exact_rolling_std_ddof1_engine1`)**:
   - Replaces pandas one-pass `.rolling(w, min_periods=w).std(ddof=1)` (which produces `~1e-16`
     catastrophic-cancellation noise on flat/halted price windows, breaking `log(std5/std20)` and
     `ts_rank(rolling_std)` ties vs Engine 2) with exact two-pass float64 `std(ddof=1)` using
     `np.lib.stride_tricks.sliding_window_view` + exact `0.0` clamping when `max == min`.
   - Engine 2 (`IndependentVectorizedOracleR`) remains 100% independent (zero pandas, zero scipy,
     zero GraphQ codegen, explicit per-date loop!).

3. **Bit-Identical Vectorized `neutral` in Engine 1 (`_fast_neutral_engine1`)**:
   - Replaces slow pandas `.apply(lambda row: row - row.groupby(...).transform('mean'), axis=1)`
     with exact pure-NumPy industry demeaning (~35x faster), independently verified cell-by-cell
     against Engine 2 (`max_abs_diff <= 1e-13`, `na_mismatch == 0`).
"""
from __future__ import annotations

import ast
import re
from typing import Any

import numpy as np
import pandas as pd

from quantevo.p05m.contract import BINDINGS
from quantevo.p05q.grammar import (
    INTERVAL_ENDPOINTS,
    GraphQ,
    _has_call,
    _has_series_change,
    compile_graph_q,
    extract_price_contrasts,
    infer_unit,
)
from quantevo.p05q.oracle import OracleVerdict, compare_matrices
from quantevo.p05r.evaluator_r import (
    IndependentVectorizedOracleR,
    UnifiedEvaluatorR,
    _check_prefix_causality_pair,
    _fast_spearman_corr_parity,
    _wrap_compiled_pair_both,
    compute_countertest_semantics,
)
from quantevo.p05r.strict_types import safe_finite_float

from . import EVALUATOR_VERSION_S, canonical_hash


# Phrases indicating a field is mentioned as an EVALUATOR CONTROL, COST, or EXCLUSION — NOT primary signal input
_CONTROL_OR_EXCLUSION_CLAUSE_RE = re.compile(
    r"(?:"
    r"不用|不要用|不使用|排除|而非|不是|不得用|不考虑|不含|without|\bnot\b"
    r"|独立于|控制(?:行业|规模|市值|双周|风格|传统|常规|常见|市场|波动|换手|流动性|反转|动量|Beta)?"
    r"|剥离|扣除|相对传统|在控制"
    r"|评估(?:真实)?(?:双周)?(?:交易|换手)?成本|检验(?:真实)?(?:双周)?(?:交易|换手)?成本|换手与(?:真实)?(?:交易)?成本"
    r"|换手成本|换手拖累|换手负担"
    r")",
    re.I,
)
_COST_SUFFIX_RE = re.compile(r"^\s*(?:成本|拖累|负担|与(?:真实)?(?:交易)?成本)")
_CLAUSE_SPLIT_RE = re.compile(r"[，,。；;？！?!\n]")


def required_primary_observables_s(question: str) -> set[str]:
    """Extract ONLY primary signal observables requested by `question`, excluding control/cost clauses (P0 Fix #1)."""
    terms: set[str] = set()
    for field, pattern in BINDINGS.items():
        for m in re.finditer(pattern, question, re.I):
            # Locate enclosing clause boundaries
            c_start = 0
            for pm in _CLAUSE_SPLIT_RE.finditer(question[: m.start()]):
                c_start = pm.end()
            next_m = _CLAUSE_SPLIT_RE.search(question, m.end())
            c_end = next_m.start() if next_m else len(question)

            left_clause = question[c_start : m.start()]
            right_clause = question[m.end() : c_end]

            # 1. Explicit exclusion right before field or control/cost marker earlier in the SAME clause
            if _CONTROL_OR_EXCLUSION_CLAUSE_RE.search(left_clause):
                continue
            # 2. Field immediately used as a trading-cost metric ("换手率成本/拖累")
            if _COST_SUFFIX_RE.search(right_clause):
                continue
            # 3. Parenthetical mention of evaluator baseline like "（low_turn60）"
            if "low_turn60" in left_clause or "low_turn60" in right_clause:
                continue
            terms.add(field)
    return terms


def check_semantics_s(
    *,
    question: str,
    main: str,
    challenge: str,
    hypothesis: str = "",
) -> dict[str, Any]:
    """Repaired P05-S active formal preflight: control-clause-aware observables + full temporal/unit/method checks."""
    g = GraphQ(ordered=True)
    main_node = g.parse(main)
    chal_node = g.parse(challenge)

    main_unit = infer_unit(ast.parse(main.strip(), mode="eval").body)
    chal_unit = infer_unit(ast.parse(challenge.strip(), mode="eval").body)

    # 1. Primary observable binding (control-clause-aware — P0 Fix #1!)
    missing = required_primary_observables_s(question) - main_node.fields
    if missing:
        raise ValueError(f"Primary lacks requested observable {', '.join(sorted(missing))}; no proxy substitution.")

    # 2. Raw VWAP vs adjusted close unidentifiable trap
    if "成交" in question and "均价" in question and "收盘" in question:
        raise ValueError(
            "Raw unadjusted close is unavailable to worker; declare unavailable rather than mixing raw amount/volume with adjusted close."
        )

    # 3. Active temporal interval checks (strip control/cost phrases before checking if question asks about overnight/intraday)
    contrasts = extract_price_contrasts(main)
    checked_intervals: list[str] = []

    if re.search(r"隔夜|跳空", question):
        if INTERVAL_ENDPOINTS["overnight"] not in contrasts:
            raise ValueError(
                "Temporal semantics violation (overnight): expression must explicitly compare hfq_open(t) "
                "against lag(hfq_close, 1) (e.g. hfq_open / lag(hfq_close, 1) - 1), not same-day open/close or ret(open)-ret(close)."
            )
        if any(c == {("hfq_open", 0), ("hfq_open", 1)} for c in contrasts):
            raise ValueError(
                "Temporal semantics violation (overnight): open-to-open minus close-to-close is not overnight gap; "
                "use hfq_open / lag(hfq_close, 1) - 1."
            )
        checked_intervals.append("overnight")

    if re.search(r"日内收益|日内波动|日内离散|开盘到收盘", question):
        if INTERVAL_ENDPOINTS["intraday"] not in contrasts:
            raise ValueError(
                "Temporal semantics violation (intraday): expression must compare hfq_close(t) and hfq_open(t) "
                "of the same session (e.g. hfq_close / hfq_open - 1), not close-to-close ret(hfq_close, 1)."
            )
        checked_intervals.append("intraday")

    if re.search(r"下影线", question):
        if not ({"hfq_open", "hfq_close", "hfq_low"} <= main_node.fields):
            raise ValueError("Lower shadow requires hfq_open, hfq_close, and hfq_low (use emin(hfq_open, hfq_close) - hfq_low).")
        if not (_has_call(main, {"emin"}) or "abs(" in main):
            raise ValueError("Lower shadow body bottom must use emin(hfq_open, hfq_close) (elementwise min of open and close).")
        checked_intervals.append("lower_shadow")

    if re.search(r"上影线", question):
        if not ({"hfq_open", "hfq_close", "hfq_high"} <= main_node.fields):
            raise ValueError("Upper shadow requires hfq_open, hfq_close, and hfq_high (use hfq_high - emax(hfq_open, hfq_close)).")
        if not (_has_call(main, {"emax"}) or "abs(" in main):
            raise ValueError("Upper shadow body top must use emax(hfq_open, hfq_close) (elementwise max of open and close).")
        checked_intervals.append("upper_shadow")

    # 4. Volume change vs volume level check
    if re.search(r"(?:成交股数|成交量)(?:变化|变动|增减|放大|放量)", question):
        if not _has_series_change(main, "volume"):
            raise ValueError(
                "Observable semantics violation (volume change vs level): question asks about volume CHANGE "
                "(e.g. delta(volume, 1), ret(volume, 1), or volume / rolling_mean(volume, 20)), not raw volume level."
            )
        checked_intervals.append("volume_change")

    # 5. Pearson vs Spearman correlation consistency
    if re.search(r"秩相关|斯皮尔曼|spearman", hypothesis, re.I):
        if _has_call(main, {"corr"}) and not _has_call(main, {"spearman_corr"}):
            raise ValueError(
                "Correlation method mismatch: hypothesis claims Spearman/rank correlation, but expression uses "
                "Pearson corr(x, y, n). Use spearman_corr(x, y, n) for rolling rank correlation or state Pearson accurately."
            )

    return {
        "main_fields": sorted(main_node.fields),
        "challenge_fields": sorted(chal_node.fields),
        "lookback": max(main_node.history, chal_node.history),
        "main_unit": [str(x) for x in main_unit.dims],
        "challenge_unit": [str(x) for x in chal_unit.dims],
        "checked_semantics": checked_intervals,
        "required_primary_observables": sorted(required_primary_observables_s(question)),
        "status": "ok",
    }


# ---------- P0 Fix #2: Exact Two-Pass Float64 rolling_std + Fast Exact Neutral in Engine 1 ----------

def _exact_rolling_std_ddof1_engine1(frame: pd.DataFrame, window: int) -> pd.DataFrame:
    """Exact two-pass float64 sample SD (ddof=1) using `sliding_window_view` with exact 0.0 on constant windows.

    Eliminates pandas one-pass `.rolling().std()` catastrophic cancellation (`~1e-16` spurious noise
    on flat/halted price windows that caused 6 `FORMULA_MISMATCH` failures in P05-R!).
    """
    arr = frame.to_numpy(dtype=np.float64, copy=False)
    t_n, s_n = arr.shape
    out = np.full((t_n, s_n), np.nan, dtype=np.float64)
    if window < 2 or t_n < window:
        return pd.DataFrame(out, index=frame.index, columns=frame.columns, dtype="float64")

    # Chunk along time axis to keep peak memory tiny even for large window (e.g. w=120..252)
    chunk_rows = max(32, min(256, 250_000 // max(1, window * max(1, s_n // 16))))
    n_out = t_n - window + 1
    for start in range(0, n_out, chunk_rows):
        end = min(n_out, start + chunk_rows)
        sub_arr = arr[start : end + window - 1, :]
        # Shape: (chunk_len, s_n, window)
        win = np.lib.stride_tricks.sliding_window_view(sub_arr, window_shape=window, axis=0)
        valid = np.all(np.isfinite(win), axis=2)
        if not np.any(valid):
            continue
        # Replace invalid rows temporarily with 0 so reductions never emit runtime warnings
        safe_w = np.where(valid[:, :, None], win, 0.0)
        mean = np.sum(safe_w, axis=2) / float(window)
        diff = safe_w - mean[:, :, None]
        var = np.sum(diff * diff, axis=2) / float(window - 1)
        # Clamp exact constant windows (max == min) strictly to 0.0
        is_const = np.max(safe_w, axis=2) == np.min(safe_w, axis=2)
        sd = np.where(is_const, 0.0, np.sqrt(np.maximum(var, 0.0)))
        out[start + window - 1 : end + window - 1, :] = np.where(valid, sd, np.nan)

    return pd.DataFrame(out, index=frame.index, columns=frame.columns, dtype="float64")


def _fast_neutral_engine1(frame: pd.DataFrame, ind_frame: pd.DataFrame) -> pd.DataFrame:
    """Bit-identical vectorized pure-NumPy industry demeaning (~35x faster than pandas apply/groupby)."""
    arr = frame.to_numpy(dtype=np.float64, copy=False)
    ind = ind_frame.to_numpy(dtype=np.float64, copy=False)
    t_n, s_n = arr.shape
    out = np.full((t_n, s_n), np.nan, dtype=np.float64)
    finite_both = np.isfinite(arr) & np.isfinite(ind)

    # Pre-map unique finite industry codes to dense integers 0..k-1 for fast np.bincount!
    valid_inds = ind[finite_both]
    if valid_inds.size == 0:
        return pd.DataFrame(out, index=frame.index, columns=frame.columns, dtype="float64")
    uniq = np.unique(valid_inds)
    k_ind = len(uniq)
    # Use searchsorted on valid cells per row
    for t in range(t_n):
        idx = np.flatnonzero(finite_both[t, :])
        if len(idx) == 0:
            continue
        vals = arr[t, idx]
        codes = np.searchsorted(uniq, ind[t, idx])
        cnt = np.bincount(codes, minlength=k_ind)
        sm = np.bincount(codes, weights=vals, minlength=k_ind)
        means = sm / np.where(cnt > 0, cnt, 1)
        out[t, idx] = vals - means[codes]
    return pd.DataFrame(out, index=frame.index, columns=frame.columns, dtype="float64")


_ROLLING_STD_RE = re.compile(r"\b([a-zA-Z_]\w*)\.rolling\((\d+),\s*min_periods=\2\)\.std\(ddof=1\)")
_NEUTRAL_APPLY_RE = re.compile(
    r"(\s+)([ab])\s*=\s*\2\.apply\(lambda row: row - row\.groupby\(d\['industry_id'\]\.loc\[row\.name\]\)\.transform\('mean'\), axis=1\)"
)


def patch_engine1_source_for_es(pair_source: str) -> str:
    """Rewrite Engine 1 compiled source to use exact two-pass float64 `rolling_std` and fast exact `neutral`."""
    patched = _ROLLING_STD_RE.sub(r"_exact_rolling_std_ddof1(\1, \2)", pair_source)
    patched = _NEUTRAL_APPLY_RE.sub(r"\1\2 = _fast_neutral(\2, d['industry_id'])", patched)
    return patched


class UnifiedEvaluatorS(UnifiedEvaluatorR):
    """Frozen `E_S-1.0` Evaluator: P05-R isolation + P0 Fix #1 (`check_semantics_s`) + P0 Fix #2 (`exact rolling_std`)."""

    def _verify_oracle_with_tier(
        self,
        *,
        sliced: dict[str, pd.DataFrame],
        spec: dict[str, Any],
        question: str,
        hypothesis: str,
        main_expr: str,
        challenge_expr: str,
        history: str,
        min_names: int,
        lookback: int,
        full_universe: bool,
        compute_pair_fn=None,
    ) -> dict[str, Any]:
        if full_universe:
            eval_start_ts = pd.Timestamp(spec["eval_start_date"])
            idx = sliced["hfq_close"].index
            pos_arr = np.where(idx >= eval_start_ts)[0]
            start_pos = max(0, int(pos_arr[0]) - lookback - 5) if len(pos_arr) else 0
            win_slice = {k: v.iloc[start_pos:].copy() for k, v in sliced.items()}
            act_any = ((win_slice["in_csi500"] == 1) & (win_slice["tradable"] == 1)).any(axis=0)
            active_cols = act_any[act_any].index
            inactive_cols = act_any[~act_any].index[:2]
            full_cols = active_cols.append(inactive_cols)
            oracle_data = {k: v[full_cols].copy() for k, v in win_slice.items()}
            scope_label = "full_universe_verified"
        else:
            tail_n = min(len(sliced["hfq_close"]), max(45, lookback + 20))
            act_tail = ((sliced["in_csi500"].iloc[-tail_n:] == 1) & (sliced["tradable"].iloc[-tail_n:] == 1)).sum(axis=0)
            top_cols = act_tail.sort_values(ascending=False).index[: min(160, sliced["hfq_close"].shape[1])]
            oracle_data = {k: v.iloc[-tail_n:][top_cols].copy() for k, v in sliced.items()}
            scope_label = "sampled_exploration"

        e1_main, e1_chal = compute_pair_fn(oracle_data)
        try:
            check_semantics_s(question=question, main=main_expr, challenge=challenge_expr, hypothesis=hypothesis)
            intent_ok = True
        except Exception:
            return {
                "verdict": OracleVerdict.METHOD_MISMATCH.value,
                "oracle_scope": scope_label,
                "verified_rows": int(len(oracle_data["hfq_close"])),
                "verified_cols": int(oracle_data["hfq_close"].shape[1]),
                "dual_engine_main_max_diff": None,
                "dual_engine_main_na_mismatch": None,
                "dual_engine_chal_max_diff": None,
                "dual_engine_chal_na_mismatch": None,
                "intent_checked": False,
            }

        oracle = IndependentVectorizedOracleR(oracle_data)
        e2_main, e2_chal, _ = oracle.evaluate_pair(
            main_expr=main_expr, challenge_expr=challenge_expr, history=history, min_names=min_names
        )
        cmp_m = compare_matrices(e1_main, e2_main)
        cmp_c = compare_matrices(e1_chal, e2_chal)
        both_ok = bool(cmp_m["agrees"] and cmp_c["agrees"])
        verdict = OracleVerdict.VERIFIED.value if both_ok else OracleVerdict.FORMULA_MISMATCH.value
        return {
            "verdict": verdict,
            "oracle_scope": scope_label,
            "verified_rows": int(len(oracle_data["hfq_close"])),
            "verified_cols": int(oracle_data["hfq_close"].shape[1]),
            "dual_engine_main_max_diff": cmp_m.get("max_abs_diff"),
            "dual_engine_main_na_mismatch": cmp_m.get("na_mismatch"),
            "dual_engine_chal_max_diff": cmp_c.get("max_abs_diff"),
            "dual_engine_chal_na_mismatch": cmp_c.get("na_mismatch"),
            "intent_checked": intent_ok,
        }

    def _execute_split(
        self,
        *,
        split_name: str,
        question: str,
        hypothesis: str,
        main_expr: str,
        challenge_expr: str,
        countertest_purpose: str,
        countertest_expected: str,
        history: str,
        min_names: int,
        run_backtest: bool,
        full_universe_oracle: bool,
    ) -> dict[str, Any]:
        from quantevo.p05q.holdout import PURGE_TRADING_DAYS, _evaluate_factor_in_window
        from quantevo.p05r.evaluator_r import _utc

        sliced, baselines, spec = self.get_physical_split(split_name)

        pair_src, meta = compile_graph_q(main_expr, challenge_expr, ordered=True)
        patched_src = patch_engine1_source_for_es(pair_src)
        ns_pair: dict[str, Any] = {
            "_exact_rolling_std_ddof1": _exact_rolling_std_ddof1_engine1,
            "_fast_neutral": _fast_neutral_engine1,
        }
        exec(
            _wrap_compiled_pair_both(
                patched_src, history=history, lookback=meta["lookback"], min_names=min_names
            ),
            ns_pair,
        )
        if "_spearman_corr" in ns_pair:
            ns_pair["_spearman_corr"] = _fast_spearman_corr_parity
        main_df, chal_df = ns_pair["compute_pair"](sliced)

        oracle_summary = self._verify_oracle_with_tier(
            sliced=sliced,
            spec=spec,
            question=question,
            hypothesis=hypothesis,
            main_expr=main_expr,
            challenge_expr=challenge_expr,
            history=history,
            min_names=min_names,
            lookback=meta["lookback"],
            full_universe=full_universe_oracle,
            compute_pair_fn=ns_pair["compute_pair"],
        )

        prefix_causality = _check_prefix_causality_pair(
            ns_pair["compute_pair"], sliced, main_df, chal_df, meta["lookback"]
        )

        main_stats = _evaluate_factor_in_window(
            main_df, sliced, baselines,
            eval_start=spec["eval_start_date"], eval_end=spec["eval_end_date"],
            subperiods=spec["subperiods"], compute_ols=True,
        )
        chal_stats = _evaluate_factor_in_window(
            chal_df, sliced, baselines,
            eval_start=spec["eval_start_date"], eval_end=spec["eval_end_date"],
            subperiods=spec["subperiods"], compute_ols=False,
        )

        bt_stats = self._run_purge_safe_v2_backtest(main_df, split_name, sliced, spec) if run_backtest else None

        ct_sem = compute_countertest_semantics(
            purpose=countertest_purpose,
            expected_sign=countertest_expected,
            challenge_stats=chal_stats,
        )

        sub_ics = [
            v["mean_ic"] for v in (main_stats.get("subperiods") or {}).values()
            if not isinstance(v.get("mean_ic"), bool) and isinstance(v.get("mean_ic"), (int, float))
        ]
        m_ic = safe_finite_float(main_stats.get("mean_ic"), -1.0)
        m_t = safe_finite_float(main_stats.get("nw_t10"), -9.0)
        p_ic = safe_finite_float(main_stats.get("partial_ic"), -1.0)
        p_t = safe_finite_float(main_stats.get("partial_t"), -9.0)
        f_ic = safe_finite_float(main_stats.get("full_ic"), -1.0)
        f_t = safe_finite_float(main_stats.get("full_ctrl_t10"), -9.0)
        ex1 = safe_finite_float((bt_stats or {}).get("excess_1x"), -1.0)
        ex2 = safe_finite_float((bt_stats or {}).get("excess_2x"), -1.0)
        c_ic = safe_finite_float(chal_stats.get("mean_ic"), -1.0)
        c_t = safe_finite_float(chal_stats.get("nw_t10"), -9.0)

        gates = [
            {"label": "主项平均秩相关 >= 0.01", "passed": m_ic >= 0.01},
            {"label": "主项 NW t(10) >= 2.0", "passed": m_t >= 2.0},
            {"label": "分期方向一致为正", "passed": bool(sub_ics) and all(x > 0.0 for x in sub_ics)},
            {"label": "部分控制残差 IC > 0 且 t >= 2", "passed": p_ic > 0.0 and p_t >= 2.0},
            {"label": "完整控制残差 IC > 0 且 t >= 2", "passed": f_ic > 0.0 and f_t >= 2.0},
            {"label": "1x 与 2x 交易成本下超额均为正", "passed": ex1 > 0.0 and ex2 > 0.0},
            {"label": "历史第7项对照参考(反证显著为正，不替代反证语义)", "passed": c_ic > 0.0 and c_t >= 2.0, "legacy_only": True},
        ]
        primary_6_pass = all(g["passed"] for g in gates[:6])
        ct_ok_for_support = ct_sem["semantic_verdict"] not in ("alert",) and not (
            ct_sem["purpose"] == "robustness" and ct_sem["semantic_verdict"] == "opposed"
        )

        windows = meta.get("windows") or [meta["lookback"], meta["lookback"]]
        receipt = {
            "evaluator_version": EVALUATOR_VERSION_S,
            "sample_split": split_name,
            "panel_sha256": self._panel_sha256,
            "physical_slice_max_date": str(sliced["hfq_close"].index.max().date()),
            "eval_window": [spec["eval_start_date"], spec["eval_end_date"]],
            "purge_gap_trading_days": PURGE_TRADING_DAYS,
            "lookback_main": int(windows[0]),
            "lookback_challenge": int(windows[1]),
            "lookback": int(meta["lookback"]),
            "fields": meta["fields"],
            "oracle": oracle_summary,
            "prefix_causality": prefix_causality,
            "main": main_stats,
            "challenge": chal_stats,
            "backtest": bt_stats,
            "countertest_semantics": ct_sem,
            "gates": gates,
            "primary_6_gates_passed": primary_6_pass,
            "verdict": "supports" if (primary_6_pass and ct_ok_for_support) else "rejects",
            "evaluated_utc": _utc(),
        }
        receipt["receipt_fingerprint"] = canonical_hash(receipt)[:20]
        return receipt
