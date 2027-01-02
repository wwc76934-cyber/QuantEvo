"""Pandas measurements independent of the formula DSL and author fixtures."""
import ast
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from quantevo.p05q.grammar import compile_graph_q, infer_unit
from quantevo.p05q.oracle import IndependentOracleEngine, make_synthetic_panel

MATCH = "RESEARCH_INTENT_MATCHED"
WRONG = "METHOD_MISMATCH"
ALT = "VALID_ALTERNATIVE_HYPOTHESIS"
GAP = "EVAL_GAP"
MISSING = "UNVERIFIABLE"
ERROR = "EVALUATOR_ERROR"
INVALID = "INVALID_EXPRESSION"


@dataclass(frozen=True)
class Target:
    quantity: str
    days: int
    sign: int = 1

    def compute(self, p):
        n = self.days
        o, h, l, c, t, v, a = (p[k] for k in (
            "hfq_open", "hfq_high", "hfq_low", "hfq_close", "turn", "volume", "amount"))
        ret = c / c.shift() - 1
        intra = c / o - 1
        gap = o / c.shift() - 1
        span = (h - l) / o
        low = l.rolling(n).min()
        high = h.rolling(n).max()
        tail = ret.rolling(n).max() + ret.rolling(n).min()
        means = dict(position=(c - l) / (h - l), span=span, momentum=ret,
                     reversal3=c / c.shift(3) - 1, abs_return=ret.abs(), turnover=t,
                     gap=gap, session=intra, spread=intra - gap, shock=v / v.rolling(5).mean() * span,
                     lower=(o.where(o < c, c) - l) / o, upper=(h - o.where(o > c, c)) / o,
                     abs_gap=gap.abs(), abs_session=intra.abs(), signed_turn=t * intra,
                     signed_gap=t * gap, close_range=(h - l) / c, drift=t - t.shift())
        if self.quantity in means:
            result = means[self.quantity].rolling(n).mean()
        else:
            result = {
                "channel": lambda: (c - low) / (high - low),
                "tail": lambda: tail,
                "scaled_tail": lambda: tail * t / t.rolling(n).mean(),
                "volatility": lambda: ret.rolling(n).std(),
                "session_vol": lambda: intra.rolling(n).std(),
                "gap_vol": lambda: gap.rolling(n).std(),
                "span_vol": lambda: span.rolling(n).std(),
                "turn_cv": lambda: t.rolling(n).std() / t.rolling(n).mean(),
                "amount_ratio": lambda: a.rolling(5).mean() / a.rolling(n).mean(),
                "volume_ratio": lambda: v.rolling(5).mean() / v.rolling(n).mean(),
                "turn_ratio": lambda: t.rolling(5).mean() / t.rolling(n).mean(),
                "turn_std": lambda: t.rolling(n).std(),
                "gap_worst": lambda: gap.rolling(n).min(),
                "session_worst": lambda: intra.rolling(n).min(),
            }[self.quantity]()
        return result * self.sign


@dataclass(frozen=True)
class Contract:
    main: Target | None = None
    competitor: Target | None = None
    alternatives: tuple[Target, ...] = ()
    missing: tuple[str, ...] = ()
    outer: str = "neutral"
    exhaustive: bool = True


@lru_cache(maxsize=2)
def probe(seed):
    p = make_synthetic_panel(n_dates=108, n_stocks=12, active_stocks=11, seed=seed)
    if seed == 71:
        for k in ("hfq_close", "hfq_open", "hfq_high", "hfq_low"):
            p[k].iloc[:, 0] *= 13
            p[k].iloc[8:12, 1] = np.nan
        p["turn"].iloc[17:25, 2] = 0
        p["hfq_open"].iloc[32, 3] *= 1.15
        p["amount"].iloc[37:43, 4] *= 3
    return p


def inspect_pair(contract, main, challenge):
    if not isinstance(contract, Contract):
        return GAP
    if contract.missing:
        return MISSING if not (contract.main or contract.competitor) else GAP
    if not contract.main or not contract.competitor:
        return GAP
    try:
        compile_graph_q(main, challenge)
        inners = []
        for expr in (main, challenge):
            node = ast.parse(expr.strip(), mode="eval").body
            infer_unit(node)
            root = node.func.id if isinstance(node, ast.Call) else ""
            if contract.outer and root != contract.outer:
                return WRONG if contract.exhaustive else GAP
            if any(isinstance(x, ast.Compare) for x in ast.walk(node)):
                return GAP  # Dormant conditions cannot be certified on finite probes.
            inners.append(node.args[0] if root in {"neutral", "rank", "cs_zscore"} else node)
    except (ValueError, SyntaxError, TypeError, KeyError, RecursionError):
        return INVALID
    try:
        primary = True
        alternates = set(contract.alternatives)
        for seed in (19, 71):
            p = probe(seed)
            engine = IndependentOracleEngine(p)
            raw = [engine._eval_node(inner)[0] for inner in inners]

            def matches(value, target):
                expect = target.compute(p).to_numpy()
                if np.isfinite(expect).sum() < 100 or np.nanstd(expect) < 1e-10:
                    raise LookupError("insufficient probe coverage")
                return np.allclose(value, expect, equal_nan=True, rtol=1e-7, atol=1e-10)

            if not matches(raw[1], contract.competitor):
                return WRONG if contract.exhaustive else GAP
            primary &= matches(raw[0], contract.main)
            alternates = {t for t in alternates if matches(raw[0], t)}
        if primary:
            return MATCH
        if alternates:
            return ALT
        return WRONG if contract.exhaustive else GAP
    except (LookupError, NotImplementedError):
        return GAP
    except Exception:
        return ERROR
