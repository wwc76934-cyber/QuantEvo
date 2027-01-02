"""P05-Q Independent Deterministic Reference Oracle, 14-Check Reference Preflight & 7-State Verdict (Section 4).

Design guarantees:
1. Completely independent numerical engine (`IndependentOracleEngine`):
   - Evaluates expression ASTs directly on raw 2D `np.float64` arrays via explicit
     date/security/window loops (ZERO calls to `GraphQ` codegen, ZERO pandas `.rolling()`,
     `.rank()`, `.groupby()`, or `.shift()` calls!).
   - Enforces active membership, continuous/current history, joint finite mask, and
     `min_names` STRICTLY BEFORE any outermost cross-sectional transform (`rank`, `neutral`, `cs_zscore`).
2. Mandatory 14-check Reference Preflight (`preflight_reference_callable`):
   - Validates any free-Python / LLM-generated `reference(d)` on synthetic panels before
     touching the formal panel (including exact 15-date x 41-stock x 40-active inactive
     perturbation invariance reproducing `experiments/p05p/runs/overnight-b/reference.py`!).
3. Strict separation of evaluator failure vs researcher failure via 7-state verdict:
   VERIFIED | FORMULA_MISMATCH | INVALID_REFERENCE | METHOD_MISMATCH |
   INSUFFICIENT_SPECIFICATION | INFRASTRUCTURE_ERROR | UNKNOWN.
"""
from __future__ import annotations

import ast
from dataclasses import dataclass
from enum import Enum
import importlib.util
from pathlib import Path
from typing import Any, Callable

import numpy as np
import pandas as pd

from .grammar import (
    FIELD_DIMS,
    OUTER_CROSS_OPS,
    _norm_op,
    check_semantics_q,
    compile_graph_q,
    wrap_compiled_pair_as_compute,
)


class OracleVerdict(str, Enum):
    VERIFIED = "VERIFIED"
    FORMULA_MISMATCH = "FORMULA_MISMATCH"
    INVALID_REFERENCE = "INVALID_REFERENCE"
    METHOD_MISMATCH = "METHOD_MISMATCH"
    INSUFFICIENT_SPECIFICATION = "INSUFFICIENT_SPECIFICATION"
    INFRASTRUCTURE_ERROR = "INFRASTRUCTURE_ERROR"
    UNKNOWN = "UNKNOWN"


# ---------- Pure-NumPy Explicit-Loop Reference Primitives (Zero Pandas Ops!) ----------

def _avg_ranks_1d(vals: np.ndarray) -> np.ndarray:
    """Explicit mergesort average-tie ranks in 1..n (no scipy/pandas)."""
    n = len(vals)
    order = np.argsort(vals, kind="mergesort")
    sv = vals[order]
    ranks = np.empty(n, dtype=np.float64)
    k = 0
    while k < n:
        j = k
        while j + 1 < n and sv[j + 1] == sv[k]:
            j += 1
        avg_r = (k + j) / 2.0 + 1.0
        for idx in range(k, j + 1):
            ranks[order[idx]] = avg_r
        k = j + 1
    return ranks


def _explicit_lag(arr: np.ndarray, n: int) -> np.ndarray:
    t_n, s_n = arr.shape
    out = np.full((t_n, s_n), np.nan, dtype=np.float64)
    if n < t_n:
        for t in range(n, t_n):
            out[t, :] = arr[t - n, :]
    return out


def _explicit_rolling_sum(arr: np.ndarray, w: int) -> np.ndarray:
    t_n, s_n = arr.shape
    out = np.full((t_n, s_n), np.nan, dtype=np.float64)
    for t in range(w - 1, t_n):
        win = arr[t - w + 1 : t + 1, :]
        valid = np.all(np.isfinite(win), axis=0)
        acc = np.zeros(s_n, dtype=np.float64)
        for k in range(w):
            acc = acc + win[k, :]
        out[t, valid] = acc[valid]
    return out


def _explicit_rolling_std_ddof1(arr: np.ndarray, w: int) -> np.ndarray:
    """Two-pass exact float64 sample SD (ddof=1) without pandas rolling."""
    t_n, s_n = arr.shape
    out = np.full((t_n, s_n), np.nan, dtype=np.float64)
    if w < 2:
        return out
    for t in range(w - 1, t_n):
        win = arr[t - w + 1 : t + 1, :]
        valid = np.all(np.isfinite(win), axis=0)
        if not np.any(valid):
            continue
        sub = win[:, valid]
        mean = np.sum(sub, axis=0) / float(w)
        diff = sub - mean[None, :]
        var = np.sum(diff * diff, axis=0) / float(w - 1)
        out[t, valid] = np.sqrt(np.maximum(var, 0.0))
    return out


def _explicit_rolling_extrema(arr: np.ndarray, w: int, is_min: bool) -> np.ndarray:
    t_n, s_n = arr.shape
    out = np.full((t_n, s_n), np.nan, dtype=np.float64)
    for t in range(w - 1, t_n):
        win = arr[t - w + 1 : t + 1, :]
        valid = np.all(np.isfinite(win), axis=0)
        if not np.any(valid):
            continue
        sub = win[:, valid]
        out[t, valid] = np.min(sub, axis=0) if is_min else np.max(sub, axis=0)
    return out


def _explicit_ts_rank(arr: np.ndarray, w: int) -> np.ndarray:
    t_n, s_n = arr.shape
    out = np.full((t_n, s_n), np.nan, dtype=np.float64)
    for t in range(w - 1, t_n):
        win = arr[t - w + 1 : t + 1, :]
        valid = np.all(np.isfinite(win), axis=0)
        for s in np.flatnonzero(valid):
            col = win[:, s]
            rks = _avg_ranks_1d(col)
            out[t, s] = rks[-1] / float(w)
    return out


def _explicit_rolling_corr(ax: np.ndarray, ay: np.ndarray, w: int, spearman: bool) -> np.ndarray:
    t_n, s_n = ax.shape
    out = np.full((t_n, s_n), np.nan, dtype=np.float64)
    for t in range(w - 1, t_n):
        wx = ax[t - w + 1 : t + 1, :]
        wy = ay[t - w + 1 : t + 1, :]
        valid = np.all(np.isfinite(wx), axis=0) & np.all(np.isfinite(wy), axis=0)
        for s in np.flatnonzero(valid):
            vx = wx[:, s]
            vy = wy[:, s]
            if np.max(vx) <= np.min(vx) or np.max(vy) <= np.min(vy):
                continue
            if spearman:
                vx = _avg_ranks_1d(vx)
                vy = _avg_ranks_1d(vy)
            dx = vx - (np.sum(vx) / float(w))
            dy = vy - (np.sum(vy) / float(w))
            den = np.sqrt(np.sum(dx * dx) * np.sum(dy * dy))
            if den > 0.0:
                out[t, s] = float(np.sum(dx * dy) / den)
    return out


def _explicit_cross_section(
    arr: np.ndarray,
    mask: np.ndarray,
    op: str,
    industry_arr: np.ndarray | None = None,
) -> np.ndarray:
    """Apply cross-sectional transform STRICTLY on masked active common sample."""
    t_n, s_n = arr.shape
    out = np.full((t_n, s_n), np.nan, dtype=np.float64)
    for t in range(t_n):
        idx = np.flatnonzero(mask[t, :])
        if len(idx) == 0:
            continue
        vals = arr[t, idx]
        if op == "rank":
            rks = _avg_ranks_1d(vals)
            out[t, idx] = rks / float(len(idx))
        elif op == "neutral":
            if industry_arr is None:
                continue
            inds = industry_arr[t, idx]
            for g in np.unique(inds[np.isfinite(inds)]):
                g_sel = idx[inds == g]
                g_vals = arr[t, g_sel]
                out[t, g_sel] = g_vals - (np.sum(g_vals) / float(len(g_vals)))
        elif op == "cs_zscore":
            if len(idx) < 2:
                continue
            mu = np.sum(vals) / float(len(vals))
            diff = vals - mu
            sd = np.sqrt(np.sum(diff * diff) / float(len(vals) - 1))
            if sd > 0.0:
                out[t, idx] = diff / sd
    return out


class IndependentOracleEngine:
    """Completely independent AST-walking float64 numerical interpreter (Engine 2)."""

    def __init__(self, data: dict[str, pd.DataFrame]):
        ref = next(iter(data.values()))
        self.dates = ref.index
        self.codes = list(ref.columns)
        self.shape = (len(self.dates), len(self.codes))
        self.arrays: dict[str, np.ndarray] = {}
        for k, df in data.items():
            if not isinstance(df, pd.DataFrame) or not df.index.equals(self.dates) or list(df.columns) != self.codes:
                raise ValueError(f"Panel alignment error on field {k}")
            self.arrays[k] = df.to_numpy(dtype=np.float64, copy=True)

    def _as_arr(self, x: np.ndarray | float) -> np.ndarray:
        if isinstance(x, np.ndarray):
            return x
        return np.full(self.shape, float(x), dtype=np.float64)

    def _eval_node(self, node: ast.AST) -> tuple[np.ndarray | float, int, set[str]]:
        if isinstance(node, ast.Name):
            if node.id not in FIELD_DIMS:
                raise ValueError(f"Unsupported field in independent oracle: {node.id}")
            return self.arrays[node.id].copy(), 1, {node.id}
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return float(node.value), 0, set()
        if isinstance(node, ast.UnaryOp):
            v, h, f = self._eval_node(node.operand)
            if isinstance(node.op, ast.USub):
                return -v, h, f
            if isinstance(node.op, ast.UAdd):
                return +v, h, f
            raise ValueError(f"Unsupported unary op: {type(node.op).__name__}")
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and len(node.comparators) == 1:
            lv, lh, lf = self._eval_node(node.left)
            rv, rh, rf = self._eval_node(node.comparators[0])
            la, ra = self._as_arr(lv), self._as_arr(rv)
            both = np.isfinite(la) & np.isfinite(ra)
            op = node.ops[0]
            if isinstance(op, ast.Gt):
                res = la > ra
            elif isinstance(op, ast.GtE):
                res = la >= ra
            elif isinstance(op, ast.Lt):
                res = la < ra
            elif isinstance(op, ast.LtE):
                res = la <= ra
            elif isinstance(op, ast.Eq):
                res = la == ra
            elif isinstance(op, ast.NotEq):
                res = la != ra
            else:
                raise ValueError("Unsupported comparison operator")
            out = np.where(both, np.where(res, 1.0, 0.0), np.nan)
            return out, max(lh, rh), lf | rf
        if isinstance(node, ast.BinOp):
            lv, lh, lf = self._eval_node(node.left)
            rv, rh, rf = self._eval_node(node.right)
            la, ra = self._as_arr(lv), self._as_arr(rv)
            both = np.isfinite(la) & np.isfinite(ra)
            if isinstance(node.op, ast.Add):
                out = np.where(both, la + ra, np.nan)
            elif isinstance(node.op, ast.Sub):
                out = np.where(both, la - ra, np.nan)
            elif isinstance(node.op, ast.Mult):
                out = np.where(both, la * ra, np.nan)
            elif isinstance(node.op, ast.Div):
                ok = both & (ra != 0.0)
                with np.errstate(divide="ignore", invalid="ignore"):
                    out = np.where(ok, la / np.where(ok, ra, 1.0), np.nan)
            else:
                raise ValueError(f"Unsupported binary op: {type(node.op).__name__}")
            return out, max(lh, rh), lf | rf

        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            op = _norm_op(node.func.id)
            if op == "abs":
                v, h, f = self._eval_node(node.args[0])
                a = self._as_arr(v)
                return np.where(np.isfinite(a), np.abs(a), np.nan), h, f
            if op == "sign":
                v, h, f = self._eval_node(node.args[0])
                a = self._as_arr(v)
                return np.where(np.isfinite(a), np.sign(a), np.nan), h, f
            if op == "log":
                v, h, f = self._eval_node(node.args[0])
                a = self._as_arr(v)
                ok = np.isfinite(a) & (a > 0.0)
                return np.where(ok, np.log(np.where(ok, a, 1.0)), np.nan), h, f
            if op == "sqrt":
                v, h, f = self._eval_node(node.args[0])
                a = self._as_arr(v)
                ok = np.isfinite(a) & (a >= 0.0)
                return np.where(ok, np.sqrt(np.where(ok, a, 0.0)), np.nan), h, f
            if op == "positive":
                v, h, f = self._eval_node(node.args[0])
                a = self._as_arr(v)
                return np.where(np.isfinite(a), np.maximum(a, 0.0), np.nan), h, f
            if op == "negative":
                v, h, f = self._eval_node(node.args[0])
                a = self._as_arr(v)
                return np.where(np.isfinite(a), np.maximum(-a, 0.0), np.nan), h, f
            if op in ("emin", "emax", "safe_div"):
                lv, lh, lf = self._eval_node(node.args[0])
                rv, rh, rf = self._eval_node(node.args[1])
                la, ra = self._as_arr(lv), self._as_arr(rv)
                both = np.isfinite(la) & np.isfinite(ra)
                if op == "emin":
                    out = np.where(both, np.minimum(la, ra), np.nan)
                elif op == "emax":
                    out = np.where(both, np.maximum(la, ra), np.nan)
                else:
                    ok = both & (ra != 0.0)
                    out = np.where(ok, la / np.where(ok, ra, 1.0), np.nan)
                return out, max(lh, rh), lf | rf
            if op == "where":
                cv, ch, cf = self._eval_node(node.args[0])
                xv, xh, xf = self._eval_node(node.args[1])
                yv, yh, yf = self._eval_node(node.args[2])
                ca, xa, ya = self._as_arr(cv), self._as_arr(xv), self._as_arr(yv)
                chosen = np.where(ca == 1.0, xa, np.where(ca == 0.0, ya, np.nan))
                out = np.where(np.isfinite(ca) & np.isfinite(chosen), chosen, np.nan)
                return out, max(ch, xh, yh), cf | xf | yf
            if op in ("lag", "delta", "ret"):
                v, h, f = self._eval_node(node.args[0])
                w = int(node.args[1].value)  # type: ignore[attr-defined]
                a = self._as_arr(v)
                lg = _explicit_lag(a, w)
                if op == "lag":
                    return lg, h + w, f
                if op == "delta":
                    both = np.isfinite(a) & np.isfinite(lg)
                    return np.where(both, a - lg, np.nan), h + w, f
                ok = np.isfinite(a) & np.isfinite(lg) & (lg != 0.0)
                return np.where(ok, a / np.where(ok, lg, 1.0) - 1.0, np.nan), h + w, f
            if op in ("sum", "mean"):
                v, h, f = self._eval_node(node.args[0])
                w = int(node.args[1].value)  # type: ignore[attr-defined]
                s = _explicit_rolling_sum(self._as_arr(v), w)
                return (s / float(w) if op == "mean" else s), h + w - 1, f
            if op == "std":
                v, h, f = self._eval_node(node.args[0])
                w = int(node.args[1].value)  # type: ignore[attr-defined]
                return _explicit_rolling_std_ddof1(self._as_arr(v), w), h + w - 1, f
            if op in ("min", "max"):
                v, h, f = self._eval_node(node.args[0])
                w = int(node.args[1].value)  # type: ignore[attr-defined]
                return _explicit_rolling_extrema(self._as_arr(v), w, is_min=(op == "min")), h + w - 1, f
            if op == "ts_rank":
                v, h, f = self._eval_node(node.args[0])
                w = int(node.args[1].value)  # type: ignore[attr-defined]
                return _explicit_ts_rank(self._as_arr(v), w), h + w - 1, f
            if op in ("corr", "spearman_corr"):
                xv, xh, xf = self._eval_node(node.args[0])
                yv, yh, yf = self._eval_node(node.args[1])
                w = int(node.args[2].value)  # type: ignore[attr-defined]
                out = _explicit_rolling_corr(self._as_arr(xv), self._as_arr(yv), w, spearman=(op == "spearman_corr"))
                return out, max(xh, yh) + w - 1, xf | yf
            raise ValueError(f"Unsupported operator in independent oracle: {op}")

        raise ValueError(f"Unsupported AST node: {type(node).__name__}")

    def _parse_outer(self, expr: str) -> tuple[ast.AST, str]:
        body = ast.parse(expr.strip(), mode="eval").body
        if isinstance(body, ast.Call) and isinstance(body.func, ast.Name) and body.func.id in OUTER_CROSS_OPS:
            return body.args[0], body.func.id
        return body, ""

    def evaluate_pair(
        self,
        *,
        main_expr: str,
        challenge_expr: str,
        history: str = "current",
        min_names: int = 40,
    ) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
        m_inner, m_cross = self._parse_outer(main_expr)
        c_inner, c_cross = self._parse_outer(challenge_expr)
        m_raw_v, m_hist, m_fields = self._eval_node(m_inner)
        c_raw_v, c_hist, c_fields = self._eval_node(c_inner)
        m_arr = self._as_arr(m_raw_v)
        c_arr = self._as_arr(c_raw_v)
        lookback = max(m_hist, c_hist)

        active = (self.arrays["in_csi500"] == 1.0) & (self.arrays["tradable"] == 1.0)
        t_n, s_n = self.shape
        if history == "continuous":
            hist_ok = np.zeros((t_n, s_n), dtype=bool)
            for t in range(lookback - 1, t_n):
                hist_ok[t, :] = np.all(active[t - lookback + 1 : t + 1, :], axis=0)
        else:
            hist_ok = active.copy()

        need_ind = ("neutral" in (m_cross, c_cross))
        ind_arr = self.arrays.get("industry_id") if need_ind else None
        ind_ok = np.isfinite(ind_arr) if (need_ind and ind_arr is not None) else np.ones((t_n, s_n), dtype=bool)

        joint = active & hist_ok & ind_ok & np.isfinite(m_arr) & np.isfinite(c_arr)
        for t in range(t_n):
            if int(np.sum(joint[t, :])) < min_names:
                joint[t, :] = False

        # Cross-sectional ops applied STRICTLY AFTER joint active mask!
        m_final = _explicit_cross_section(m_arr, joint, m_cross, ind_arr) if m_cross else np.where(joint, m_arr, np.nan)
        c_final = _explicit_cross_section(c_arr, joint, c_cross, ind_arr) if c_cross else np.where(joint, c_arr, np.nan)

        joint2 = joint & np.isfinite(m_final) & np.isfinite(c_final)
        for t in range(t_n):
            if int(np.sum(joint2[t, :])) < min_names:
                joint2[t, :] = False

        m_df = pd.DataFrame(np.where(joint2, m_final, np.nan), index=self.dates, columns=self.codes, dtype="float64")
        c_df = pd.DataFrame(np.where(joint2, c_final, np.nan), index=self.dates, columns=self.codes, dtype="float64")
        meta = {
            "lookback": lookback,
            "fields": sorted(m_fields | c_fields | ({"industry_id"} if need_ind else set())),
            "cross": [m_cross, c_cross],
            "valid_cells": int(np.sum(joint2)),
            "valid_days": int(np.sum(np.any(joint2, axis=1))),
        }
        return m_df, c_df, meta


def compare_matrices(
    primary_df: pd.DataFrame,
    oracle_df: pd.DataFrame,
    *,
    atol: float = 1e-10,
    rtol: float = 1e-10,
) -> dict[str, Any]:
    if not primary_df.index.equals(oracle_df.index) or list(primary_df.columns) != list(oracle_df.columns):
        return {"agrees": False, "axis_mismatch": True, "na_mismatch": -1, "max_abs_diff": float("inf")}
    a = primary_df.to_numpy(dtype=np.float64)
    b = oracle_df.to_numpy(dtype=np.float64)
    if np.isinf(a).any() or np.isinf(b).any():
        return {"agrees": False, "axis_mismatch": False, "non_finite_inf": True, "na_mismatch": -1, "max_abs_diff": float("inf")}
    fa = np.isfinite(a)
    fb = np.isfinite(b)
    na_mismatch = int(np.count_nonzero(fa ^ fb))
    both = fa & fb
    max_diff = float(np.max(np.abs(a[both] - b[both]))) if np.any(both) else 0.0
    all_ok = (na_mismatch == 0) and (not np.any(both) or bool(np.allclose(a[both], b[both], atol=atol, rtol=rtol)))
    return {
        "agrees": all_ok,
        "axis_mismatch": False,
        "na_mismatch": na_mismatch,
        "compared_cells": int(np.count_nonzero(both)),
        "max_abs_diff": max_diff,
    }


def verify_expression_pair(
    *,
    data: dict[str, pd.DataFrame],
    question: str,
    main_expr: str,
    challenge_expr: str,
    hypothesis: str = "",
    history: str = "current",
    min_names: int = 40,
    engine1_override: tuple[pd.DataFrame, pd.DataFrame] | None = None,
) -> dict[str, Any]:
    """Four-axis independent verification producing an explicit 7-state OracleVerdict."""
    axes: dict[str, Any] = {
        "A_expression_contract": {"passed": False, "detail": None},
        "B_dual_engine_numerical": {"passed": False, "detail": None},
        "C_intent_alignment": {"passed": False, "detail": None},
        "D_empirical_evidence": {"status": "deferred_to_holdout_evaluator"},
    }

    # Axis A + C: grammar + units + active temporal/observable semantics
    try:
        pair_src, meta = compile_graph_q(main_expr, challenge_expr, ordered=True)
        axes["A_expression_contract"] = {"passed": True, "meta": meta}
    except Exception as exc:
        axes["A_expression_contract"] = {"passed": False, "error": str(exc)}
        return {"verdict": OracleVerdict.INSUFFICIENT_SPECIFICATION.value, "axes": axes}

    try:
        sem = check_semantics_q(question=question, main=main_expr, challenge=challenge_expr, hypothesis=hypothesis)
        axes["C_intent_alignment"] = {"passed": True, "semantics": sem}
    except Exception as exc:
        axes["C_intent_alignment"] = {"passed": False, "error": str(exc)}
        return {"verdict": OracleVerdict.METHOD_MISMATCH.value, "axes": axes}

    # Engine 1 (compiled pandas/numpy) vs Engine 2 (independent pure-NumPy explicit-loop oracle)
    try:
        if engine1_override is not None:
            e1_main, e1_chal = engine1_override
        else:
            ns_m: dict[str, Any] = {}
            ns_c: dict[str, Any] = {}
            exec(
                wrap_compiled_pair_as_compute(
                    pair_src, role="main", history=history, lookback=meta["lookback"], min_names=min_names
                ),
                ns_m,
            )
            exec(
                wrap_compiled_pair_as_compute(
                    pair_src, role="challenge", history=history, lookback=meta["lookback"], min_names=min_names
                ),
                ns_c,
            )
            e1_main = ns_m["compute"](data)
            e1_chal = ns_c["compute"](data)
    except Exception as exc:
        axes["B_dual_engine_numerical"] = {"passed": False, "engine": "compiled_engine1", "error": str(exc)}
        return {"verdict": OracleVerdict.INFRASTRUCTURE_ERROR.value, "axes": axes}

    try:
        oracle = IndependentOracleEngine(data)
        e2_main, e2_chal, o_meta = oracle.evaluate_pair(
            main_expr=main_expr, challenge_expr=challenge_expr, history=history, min_names=min_names
        )
    except Exception as exc:
        axes["B_dual_engine_numerical"] = {"passed": False, "engine": "independent_oracle", "error": str(exc)}
        return {"verdict": OracleVerdict.INVALID_REFERENCE.value, "axes": axes}

    cmp_m = compare_matrices(e1_main, e2_main)
    cmp_c = compare_matrices(e1_chal, e2_chal)
    both_ok = bool(cmp_m["agrees"] and cmp_c["agrees"])
    axes["B_dual_engine_numerical"] = {
        "passed": both_ok,
        "main": cmp_m,
        "challenge": cmp_c,
        "oracle_meta": o_meta,
    }

    verdict = OracleVerdict.VERIFIED if both_ok else OracleVerdict.FORMULA_MISMATCH
    return {"verdict": verdict.value, "axes": axes}


# ---------- 14-Check Mandatory Reference Preflight for Free-Python / LLM Oracles ----------

def make_synthetic_panel(
    *,
    n_dates: int = 35,
    n_stocks: int = 45,
    active_stocks: int = 42,
    seed: int = 42,
) -> dict[str, pd.DataFrame]:
    """Deterministic synthetic date x security panel matching QuantEvo's exact float64 field contract."""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2024-01-02", periods=n_dates)
    codes = [f"S{i:04d}" for i in range(n_stocks)]

    close = 10.0 * np.exp(np.cumsum(rng.normal(0.0005, 0.02, size=(n_dates, n_stocks)), axis=0))
    open_p = close * np.exp(rng.normal(0.0, 0.008, size=(n_dates, n_stocks)))
    high = np.maximum(open_p, close) * (1.0 + rng.uniform(0.001, 0.025, size=(n_dates, n_stocks)))
    low = np.minimum(open_p, close) * (1.0 - rng.uniform(0.001, 0.025, size=(n_dates, n_stocks)))
    volume = rng.uniform(1e5, 5e6, size=(n_dates, n_stocks))
    amount = volume * close * rng.uniform(0.98, 1.02, size=(n_dates, n_stocks))
    turn = rng.uniform(0.005, 0.08, size=(n_dates, n_stocks))
    float_mv = rng.uniform(2e9, 3e10, size=(n_dates, n_stocks))
    industry = np.broadcast_to((np.arange(n_stocks) % 6 + 1).astype(np.float64)[None, :], (n_dates, n_stocks)).copy()

    in_csi500 = np.zeros((n_dates, n_stocks), dtype=np.float64)
    in_csi500[:, :active_stocks] = 1.0
    tradable = np.ones((n_dates, n_stocks), dtype=np.float64)
    tradable[:, active_stocks:] = 0.0

    raw = {
        "hfq_open": open_p,
        "hfq_close": close,
        "hfq_high": high,
        "hfq_low": low,
        "volume": volume,
        "amount": amount,
        "turn": turn,
        "float_mv": float_mv,
        "industry_id": industry,
        "in_csi500": in_csi500,
        "tradable": tradable,
    }
    return {k: pd.DataFrame(v.astype(np.float64), index=dates, columns=codes) for k, v in raw.items()}


def preflight_reference_callable(
    ref_fn: Callable[[dict[str, pd.DataFrame]], Any],
    *,
    lookback: int = 10,
    min_names: int = 40,
    required_fields: list[str] | None = None,
) -> dict[str, Any]:
    """Run all 14 mandatory Section 4.2 preflight checks on a candidate `reference(d)` before formal use."""
    checks: dict[str, dict[str, Any]] = {}
    req_fields = required_fields or ["hfq_open", "hfq_close"]
    n_dates = max(25, lookback + 12)
    base = make_synthetic_panel(n_dates=n_dates, n_stocks=min_names + 5, active_stocks=min_names + 2, seed=101)
    dates = base["hfq_close"].index
    codes = list(base["hfq_close"].columns)

    # 1-6: Basic contract (input field mapping, return type, axes, shape, float64)
    try:
        res = ref_fn({k: v.copy() for k, v in base.items()})
        checks["1_input_field_mapping"] = {"passed": True}
    except Exception as exc:
        checks["1_input_field_mapping"] = {"passed": False, "error": f"{type(exc).__name__}: {exc}"}
        return {"passed": False, "verdict": OracleVerdict.INVALID_REFERENCE.value, "checks": checks}

    is_pair = isinstance(res, tuple) and len(res) == 2 and all(isinstance(x, pd.DataFrame) for x in res)
    checks["2_return_type"] = {"passed": is_pair, "error": None if is_pair else f"Expected (DataFrame, DataFrame), got {type(res).__name__}"}
    if not is_pair:
        return {"passed": False, "verdict": OracleVerdict.INVALID_REFERENCE.value, "checks": checks}

    m0, c0 = res
    date_ok = m0.index.equals(dates) and c0.index.equals(dates)
    code_ok = list(m0.columns) == codes and list(c0.columns) == codes
    shape_ok = m0.shape == (n_dates, len(codes)) and c0.shape == (n_dates, len(codes))
    f64_ok = (
        m0.to_numpy().dtype == np.float64
        and c0.to_numpy().dtype == np.float64
        and not np.isinf(m0.to_numpy()).any()
        and not np.isinf(c0.to_numpy()).any()
    )
    checks["3_date_axis"] = {"passed": date_ok, "error": None if date_ok else "Date index mismatch"}
    checks["4_security_axis"] = {"passed": code_ok, "error": None if code_ok else f"Security columns mismatch: got {list(m0.columns)[:5]}"}
    checks["5_shape"] = {"passed": shape_ok, "error": None if shape_ok else f"Shape mismatch: {m0.shape} vs {(n_dates, len(codes))}"}
    checks["6_float64_no_inf"] = {"passed": f64_ok}
    if not (date_ok and code_ok and shape_ok and f64_ok):
        return {"passed": False, "verdict": OracleVerdict.INVALID_REFERENCE.value, "checks": checks}

    # 7: min_names threshold (day with < min_names active MUST be all NaN)
    low_n = {k: v.copy() for k, v in base.items()}
    low_n["in_csi500"].iloc[-1, :] = 0.0
    low_n["in_csi500"].iloc[-1, : max(1, min_names - 2)] = 1.0
    m_ln, c_ln = ref_fn(low_n)
    min_ok = bool(m_ln.iloc[-1].isna().all() and c_ln.iloc[-1].isna().all())
    checks["7_min_names"] = {"passed": min_ok}

    # 8: NaN propagation on required input field
    nan_p = {k: v.copy() for k, v in base.items()}
    nan_field = req_fields[0] if req_fields[0] in nan_p else "hfq_close"
    nan_p[nan_field].iloc[-1, 0] = np.nan
    m_np, c_np = ref_fn(nan_p)
    nan_ok = bool(pd.isna(m_np.iloc[-1, 0]) and pd.isna(c_np.iloc[-1, 0]))
    checks["8_nan_propagation"] = {"passed": nan_ok}

    # 9: Lookback warmup (rows before lookback-1 must be NaN if lookback > 1)
    if lookback > 1:
        warm_ok = bool(m0.iloc[: lookback - 1].isna().all().all() and c0.iloc[: lookback - 1].isna().all().all())
    else:
        warm_ok = True
    checks["9_lookback_warmup"] = {"passed": warm_ok}

    # 10: Prefix causality (truncating tail dates leaves prefix bit-identical)
    cut = max(lookback + 2, n_dates - 5)
    pref_p = {k: v.iloc[:cut].copy() for k, v in base.items()}
    m_pr, c_pr = ref_fn(pref_p)
    pref_ok = compare_matrices(m_pr, m0.iloc[:cut])["agrees"] and compare_matrices(c_pr, c0.iloc[:cut])["agrees"]
    checks["10_prefix_causality"] = {"passed": bool(pref_ok)}

    # 11: Inactive security perturbation invariance (EXACT 15-date x 41-stock x 40-active test from Section 4!)
    p_inact = make_synthetic_panel(n_dates=max(15, lookback + 4), n_stocks=min_names + 1, active_stocks=min_names, seed=77)
    m_a, c_a = ref_fn({k: v.copy() for k, v in p_inact.items()})
    p_inact_mod = {k: v.copy() for k, v in p_inact.items()}
    for fld in ("hfq_open", "hfq_close", "hfq_high", "hfq_low", "volume", "amount", "turn"):
        p_inact_mod[fld].iloc[:, -1] = p_inact_mod[fld].iloc[:, -1] * 50.0 + 999.0
    m_b, c_b = ref_fn(p_inact_mod)
    inact_ok = compare_matrices(m_a.iloc[:, :min_names], m_b.iloc[:, :min_names])["agrees"] and compare_matrices(
        c_a.iloc[:, :min_names], c_b.iloc[:, :min_names]
    )["agrees"]
    checks["11_inactive_security_perturbation"] = {
        "passed": bool(inact_ok),
        "active_tested": min_names,
        "total_stocks": min_names + 1,
    }

    # 12: Security column order permutation invariance
    perm_cols = list(reversed(codes))
    p_perm = {k: v[perm_cols].copy() for k, v in base.items()}
    m_pm, c_pm = ref_fn(p_perm)
    perm_ok = compare_matrices(m_pm[codes], m0)["agrees"] and compare_matrices(c_pm[codes], c0)["agrees"]
    checks["12_security_order_permutation"] = {"passed": bool(perm_ok)}

    # 13: Tie handling (two active stocks with identical histories must receive identical output)
    p_tie = {k: v.copy() for k, v in base.items()}
    for fld in p_tie:
        p_tie[fld].iloc[:, 1] = p_tie[fld].iloc[:, 0]
    m_t, c_t = ref_fn(p_tie)
    s0, s1 = m_t.iloc[:, 0].to_numpy(), m_t.iloc[:, 1].to_numpy()
    both_t = np.isfinite(s0) & np.isfinite(s1)
    tie_ok = bool((np.isfinite(s0) == np.isfinite(s1)).all() and (not np.any(both_t) or np.allclose(s0[both_t], s1[both_t])))
    checks["13_tie_ranking_symmetry"] = {"passed": tie_ok}

    # 14: Zero variance & zero denominator safety (no inf, no uncaught crash)
    p_deg = {k: v.copy() for k, v in base.items()}
    for fld in ("hfq_open", "hfq_close", "hfq_high", "hfq_low"):
        p_deg[fld].iloc[:, 2] = 10.0  # constant price -> zero range & zero variance
    p_deg["hfq_close"].iloc[:, 3] = 0.0  # zero denominator
    try:
        m_d, c_d = ref_fn(p_deg)
        deg_ok = (not np.isinf(m_d.to_numpy()).any()) and (not np.isinf(c_d.to_numpy()).any())
    except Exception as exc:
        deg_ok = False
        checks["14_zero_variance_zero_denominator"] = {"passed": False, "error": str(exc)}
    else:
        checks["14_zero_variance_zero_denominator"] = {"passed": deg_ok}

    all_passed = all(c["passed"] for c in checks.values())
    return {
        "passed": all_passed,
        "verdict": OracleVerdict.VERIFIED.value if all_passed else OracleVerdict.INVALID_REFERENCE.value,
        "passed_count": sum(1 for c in checks.values() if c["passed"]),
        "total_checks": len(checks),
        "checks": checks,
    }


def run_reference_with_bounded_repair(
    generator_fn: Callable[[int, dict[str, Any] | None], Callable[[dict[str, pd.DataFrame]], Any]],
    *,
    max_repairs: int = 2,
    lookback: int = 10,
    min_names: int = 40,
    required_fields: list[str] | None = None,
) -> dict[str, Any]:
    """Run candidate reference generator through mandatory synthetic preflight with bounded repair.

    Records initial failure honestly and passes ONLY generic contract check failures (never
    researcher code, real data, or target outputs).
    """
    attempts: list[dict[str, Any]] = []
    last_report: dict[str, Any] | None = None
    final_fn = None

    for attempt in range(max_repairs + 1):
        fn = generator_fn(attempt, last_report)
        rep = preflight_reference_callable(
            fn,
            lookback=lookback,
            min_names=min_names,
            required_fields=required_fields,
        )
        attempts.append({
            "attempt": attempt,
            "passed": rep["passed"],
            "passed_count": rep.get("passed_count", 0),
            "failed_checks": [k for k, v in rep["checks"].items() if not v["passed"]],
        })
        last_report = rep
        if rep["passed"]:
            final_fn = fn
            break

    return {
        "passed": final_fn is not None,
        "verdict": OracleVerdict.VERIFIED.value if final_fn is not None else OracleVerdict.INVALID_REFERENCE.value,
        "first_attempt_failed": not attempts[0]["passed"],
        "repairs_used": len(attempts) - 1,
        "max_repairs": max_repairs,
        "attempts": attempts,
        "final_preflight": last_report,
        "callable": final_fn,
    }


def reproduce_overnight_b_reference_bugs(repo_root: Path) -> dict[str, Any]:
    """Independently reproduce BOTH bugs in `experiments/p05p/runs/overnight-b/reference.py` (Section 4)."""
    ref_path = Path(repo_root) / "experiments" / "p05p" / "runs" / "overnight-b" / "reference.py"
    if not ref_path.is_file():
        return {"found": False, "error": f"Missing {ref_path}"}

    spec = importlib.util.spec_from_file_location("_p05p_overnight_b_ref", ref_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    # Bug 1: direct contract failure (field -> date x security mapping misread as security -> fields)
    preflight_raw = preflight_reference_callable(mod.reference, lookback=11, min_names=40)

    # Bug 2: exact 15 dates, 41 securities, 40 active securities synthetic reproduction after adapting input
    panel = make_synthetic_panel(n_dates=15, n_stocks=41, active_stocks=40, seed=2025)
    dates = panel["hfq_close"].index
    codes = list(panel["hfq_close"].columns)

    def _adapt_to_buggy_stock_dict(p: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
        return {
            c: pd.DataFrame({fld: p[fld][c] for fld in ("hfq_open", "hfq_close", "tradable", "in_csi500")}, index=dates)
            for c in codes
        }

    # Set inactive stock 40 to extreme high -mean_gap before perturbation (rank 41/41)
    # and extreme low -mean_gap after perturbation (rank 1/41) so ALL 40 active ranks shift!
    panel["hfq_open"].iloc[:, 40] = panel["hfq_close"].iloc[:, 40] * 0.45
    panel_mod = {k: v.copy() for k, v in panel.items()}
    panel_mod["hfq_open"].iloc[:, 40] = panel_mod["hfq_close"].iloc[:, 40] * 2.50

    # Independent Oracle (correct post-mask ranking) -> all 40 active ranks unchanged
    expr_main = "rank(-rolling_mean(hfq_open / lag(hfq_close, 1) - 1, 10))"
    expr_chal = "rank(-abs(rolling_mean(hfq_open / lag(hfq_close, 1) - 1, 10)))"
    om1, _, _ = IndependentOracleEngine(panel).evaluate_pair(
        main_expr=expr_main, challenge_expr=expr_chal, history="continuous", min_names=40
    )
    om2, _, _ = IndependentOracleEngine(panel_mod).evaluate_pair(
        main_expr=expr_main, challenge_expr=expr_chal, history="continuous", min_names=40
    )
    oracle_changed_active = int(
        np.sum(np.abs(om1.iloc[-1, :40].to_numpy() - om2.iloc[-1, :40].to_numpy()) > 1e-12)
    )

    # Adapted overnight-b reference.py (ranks BEFORE active mask!) -> all 40 active ranks change!
    rm1, _ = mod.reference(_adapt_to_buggy_stock_dict(panel))
    rm2, _ = mod.reference(_adapt_to_buggy_stock_dict(panel_mod))
    ref_changed_active = int(
        np.sum(np.abs(rm1.iloc[-1, :40].to_numpy() - rm2.iloc[-1, :40].to_numpy()) > 1e-12)
    )

    return {
        "found": True,
        "bug1_field_vs_security_dict_reproduced": not preflight_raw["checks"]["4_security_axis"]["passed"],
        "bug1_raw_preflight_verdict": preflight_raw["verdict"],
        "bug1_failed_checks": [k for k, v in preflight_raw["checks"].items() if not v["passed"]],
        "bug2_pre_mask_ranking_reproduced": (oracle_changed_active == 0) and (ref_changed_active == 40),
        "bug2_setup": {"dates": 15, "total_stocks": 41, "active_stocks": 40, "perturbed_stock": codes[40]},
        "bug2_oracle_active_stocks_changed": oracle_changed_active,
        "bug2_adapted_reference_active_stocks_changed": ref_changed_active,
        "correct_p05q_classification": OracleVerdict.INVALID_REFERENCE.value,
    }
