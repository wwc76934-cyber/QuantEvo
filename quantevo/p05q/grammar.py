"""P05-Q Expanded Quantitative Expression Grammar & Active Temporal Semantics Preflight (Section 5).

Fixes all P05-P expression & temporal failures:
1. Cleanly separates 4 operator classes:
   - Elementwise: emin / elementwise_min, emax / elementwise_max, where, safe_div,
     abs, sign, log, sqrt, positive, negative
   - Rolling time-series: rolling_min (ts_min/min), rolling_max (ts_max/max),
     rolling_mean (mean), rolling_sum (sum), rolling_std (std), lag, delta, ret,
     corr (Pearson), spearman_corr / rank_corr (time-series Spearman), ts_rank
   - Cross-sectional / Group (outermost, strictly post-mask): rank, neutral, cs_zscore
2. Actionable error messages (e.g. min(open, close) -> tells agent to use emin(open, close)).
3. Active temporal semantics preflight wired directly into define-time checks:
   - Overnight return: open(t) vs close(t-1)
   - Intraday return: close(t) vs open(t)
   - Close-to-close return: close(t) vs close(t-1)
   - Lower/upper shadow: emin(open, close) - low / high - emax(open, close)
   - Volume change vs volume level distinction
   - Pearson vs Spearman & rank vs raw consistency
"""
from __future__ import annotations

import ast
from dataclasses import dataclass
from fractions import Fraction
import re
from typing import Any

from quantevo.p05m.contract import FIELDS, required

# Dimensional vectors: (currency, shares, adjustment_basis, turnover_points)
FIELD_DIMS: dict[str, tuple[int, int, int, int]] = {
    "hfq_open": (1, -1, 1, 0),
    "hfq_close": (1, -1, 1, 0),
    "hfq_high": (1, -1, 1, 0),
    "hfq_low": (1, -1, 1, 0),
    "amount": (1, 0, 0, 0),
    "volume": (0, 1, 0, 0),
    "turn": (0, 0, 0, 1),
    "float_mv": (1, 0, 0, 0),
}
ZERO_DIM = (0, 0, 0, 0)

ELEMENTWISE_UNARY = frozenset(("abs", "log", "sign", "sqrt", "positive", "negative"))
ELEMENTWISE_BINARY = frozenset(("emin", "elementwise_min", "emax", "elementwise_max", "safe_div"))
ELEMENTWISE_TERNARY = frozenset(("where",))
ROLLING_UNARY = frozenset((
    "mean", "rolling_mean",
    "sum", "rolling_sum",
    "min", "rolling_min", "ts_min",
    "max", "rolling_max", "ts_max",
    "std", "rolling_std",
    "ts_rank",
))
LAG_OPS = frozenset(("lag", "delta", "ret"))
ROLLING_BINARY = frozenset(("corr", "spearman_corr", "rank_corr"))
OUTER_CROSS_OPS = frozenset(("rank", "neutral", "cs_zscore"))

OPERATOR_CATALOG: dict[str, dict[str, str]] = {
    "emin(x, y) / elementwise_min(x, y)": {
        "category": "elementwise",
        "signature": "emin(series_a, series_b)",
        "example": "(emin(hfq_open, hfq_close) - hfq_low) / (hfq_high - hfq_low)",
        "note": "逐元素取两序列当日较小值（计算下影线实体下沿等）。",
    },
    "emax(x, y) / elementwise_max(x, y)": {
        "category": "elementwise",
        "signature": "emax(series_a, series_b)",
        "example": "(hfq_high - emax(hfq_open, hfq_close)) / (hfq_high - hfq_low)",
        "note": "逐元素取两序列当日较大值（计算上影线实体上沿等）。",
    },
    "where(cond, x, y)": {
        "category": "elementwise",
        "signature": "where(a > b, x, y)",
        "example": "where(hfq_close > hfq_open, volume, 0)",
        "note": "逐元素条件筛选，cond 支持 <, <=, >, >=, ==, !=；任一输入缺失则结果缺失。",
    },
    "safe_div(x, y)": {
        "category": "elementwise",
        "signature": "safe_div(num, den)",
        "example": "safe_div(hfq_close - hfq_open, hfq_high - hfq_low)",
        "note": "安全除法：分母为 0 或 NaN 时输出 NaN（禁止加 epsilon 掩盖退化）。",
    },
    "rolling_min(x, n) / rolling_max(x, n)": {
        "category": "rolling_ts",
        "signature": "rolling_min(series, window_int)",
        "example": "(hfq_close - rolling_min(hfq_low, 20)) / (rolling_max(hfq_high, 20) - rolling_min(hfq_low, 20))",
        "note": "滚动时间窗口极值（含端点 t，完整窗口 min_periods=n）。",
    },
    "rolling_mean(x, n) / rolling_sum(x, n) / rolling_std(x, n)": {
        "category": "rolling_ts",
        "signature": "rolling_mean(series, window_int)",
        "example": "rolling_std(hfq_close / hfq_open - 1, 5)",
        "note": "滚动均值/求和（顺序累加）/样本标准差（ddof=1，n>=2）。",
    },
    "lag(x, n) / delta(x, n) / ret(x, n)": {
        "category": "rolling_ts",
        "signature": "lag(series, n) | delta(series, n) | ret(series, n)",
        "example": "hfq_open / lag(hfq_close, 1) - 1",
        "note": "滞后 n 期 / 差分 x(t)-x(t-n) / 简单收益 x(t)/x(t-n)-1。",
    },
    "corr(x, y, n) / spearman_corr(x, y, n)": {
        "category": "rolling_ts",
        "signature": "corr(x, y, n) | spearman_corr(x, y, n)",
        "example": "spearman_corr(ret(hfq_close, 1), ret(volume, 1), 20)",
        "note": "滚动 Pearson 相关与滚动时间序列 Spearman 秩相关（常值窗口返回 NaN）。",
    },
    "ts_rank(x, n)": {
        "category": "rolling_ts",
        "signature": "ts_rank(series, window_int)",
        "example": "ts_rank(turn, 20)",
        "note": "当前值 x(t) 在过去 n 日窗口中的平均并列百分位秩。",
    },
    "rank(x) / neutral(x) / cs_zscore(x)": {
        "category": "cross_section_outer",
        "signature": "rank(expr) | neutral(expr) | cs_zscore(expr)",
        "example": "rank(-rolling_mean(hfq_open / lag(hfq_close, 1) - 1, 10))",
        "note": "仅允许作为最外层算子，严格在活跃股票池与共同有效样本过滤之后执行。",
    },
}


@dataclass(frozen=True)
class CompiledNode:
    code: str
    history: int
    fields: frozenset[str]
    cross: str = ""


@dataclass(frozen=True)
class Unit:
    dims: tuple[Any, ...] = ZERO_DIM
    log: bool = False
    scalar: bool = False
    boolean: bool = False

    def is_price(self) -> bool:
        return self.dims[:2] == (1, -1)


def _combine_dims(a: tuple[Any, ...], b: tuple[Any, ...], sign: int) -> tuple[Any, ...]:
    return tuple(x + sign * y for x, y in zip(a, b))


def _check_price_basis(x: Unit, y: Unit) -> None:
    if x.is_price() and y.is_price() and x.dims[2] != y.dims[2]:
        raise ValueError(
            "Incompatible price adjustment bases: raw transaction price (amount/volume) cannot be "
            "combined with adjusted quotes (hfq_*). Use same-basis fields or declare unavailable."
        )


def _norm_op(op: str) -> str:
    aliases = {
        "elementwise_min": "emin",
        "elementwise_max": "emax",
        "rolling_mean": "mean",
        "rolling_sum": "sum",
        "rolling_min": "min",
        "ts_min": "min",
        "rolling_max": "max",
        "ts_max": "max",
        "rolling_std": "std",
        "rank_corr": "spearman_corr",
    }
    return aliases.get(op, op)


class GraphQ:
    """Expanded deterministic expression compiler (engine 1: vectorized pandas/numpy codegen)."""

    def __init__(self, ordered: bool = True):
        self.ordered = ordered
        self.steps: list[str] = []
        self.nodes: dict[str, CompiledNode] = {}
        self.used_helpers: set[str] = set()

    def emit(self, code: str, history: int, fields: frozenset[str]) -> CompiledNode:
        if history > 252:
            raise ValueError(f"Minimum required observations ({history}) exceeds 252; shorten rolling/lag windows.")
        if code not in self.nodes:
            var = f"x{len(self.steps)}"
            self.steps.append(f"{var} = {code}")
            self.nodes[code] = CompiledNode(var, history, fields)
        return self.nodes[code]

    def parse(self, raw: str) -> CompiledNode:
        if not isinstance(raw, str) or not 0 < len(raw.strip()) <= 800:
            raise ValueError("Formula must be a single expression with 1..800 characters.")
        if "#" in raw or "\n" in raw:
            raise ValueError("Formula must be a single line without comments.")
        try:
            tree = ast.parse(raw.strip(), mode="eval")
        except SyntaxError as exc:
            raise ValueError(f"Formula syntax error at column {exc.offset}: {exc.msg}") from exc
        if len(list(ast.walk(tree))) > 140:
            raise ValueError("Expression exceeds 140 AST nodes; simplify into a cleaner economic formulation.")
        node = self.walk(tree.body, outer=True)
        if not node.fields:
            raise ValueError("Formula must evaluate to a date x security matrix referencing at least one data field.")
        return node

    def _walk_cond(self, node: ast.AST) -> CompiledNode:
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and len(node.comparators) == 1:
            op_map = {
                ast.Gt: ">",
                ast.GtE: ">=",
                ast.Lt: "<",
                ast.LtE: "<=",
                ast.Eq: "==",
                ast.NotEq: "!=",
            }
            sym = op_map.get(type(node.ops[0]))
            if not sym:
                raise ValueError("where() condition supports only >, >=, <, <=, ==, !=.")
            a = self.walk(node.left, outer=False)
            b = self.walk(node.comparators[0], outer=False)
            if not (a.fields or b.fields):
                raise ValueError("where() condition must depend on at least one series.")
            self.used_helpers.add("_cond")
            return self.emit(
                f"_cond({a.code}, {b.code}, {repr(sym)})",
                max(a.history, b.history),
                a.fields | b.fields,
            )
        raise ValueError("First argument to where(cond, x, y) must be a comparison like (hfq_close > hfq_open).")

    def walk(self, t: ast.AST, outer: bool = False) -> CompiledNode:
        if isinstance(t, ast.Name) and t.id in FIELDS and t.id != "industry_id":
            return self.emit(f"d[{t.id!r}].astype('float64')", 1, frozenset([t.id]))
        if isinstance(t, ast.Constant) and type(t.value) in (int, float) and abs(t.value) <= 1e8:
            return CompiledNode(repr(float(t.value) if isinstance(t.value, float) else t.value), 0, frozenset())
        if isinstance(t, ast.UnaryOp) and isinstance(t.op, (ast.USub, ast.UAdd)):
            a = self.walk(t.operand, outer=False)
            if not a.fields:
                val = -float(a.code) if isinstance(t.op, ast.USub) else float(a.code)
                return CompiledNode(repr(val), 0, frozenset())
            prefix = "-" if isinstance(t.op, ast.USub) else "+"
            return self.emit(f"{prefix}{a.code}", a.history, a.fields)
        if isinstance(t, ast.BinOp) and isinstance(t.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
            a, b = self.walk(t.left, outer=False), self.walk(t.right, outer=False)
            sym = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/"}[type(t.op)]
            if not (a.fields or b.fields):
                raise ValueError("Fold scalar constants into a single literal number.")
            den = b.code
            if sym == "/":
                if not b.fields:
                    if float(b.code) == 0.0:
                        raise ValueError("Division by zero scalar constant.")
                else:
                    den = f"{den}.where({den} != 0)"
            return self.emit(f"({a.code} {sym} {den})", max(a.history, b.history), a.fields | b.fields)

        if not isinstance(t, ast.Call) or not isinstance(t.func, ast.Name) or t.keywords or not t.args:
            raise ValueError("Use supported positional operators and field names only (no keyword arguments).")

        raw_op = t.func.id
        op = _norm_op(raw_op)

        # Outermost cross-sectional operators
        if raw_op in OUTER_CROSS_OPS:
            if not outer:
                raise ValueError(f"{raw_op}(x) is only allowed as the outermost cross-sectional transform.")
            if len(t.args) != 1:
                raise ValueError(f"{raw_op}(x) expects exactly 1 argument.")
            a = self.walk(t.args[0], outer=False)
            if not a.fields:
                raise ValueError(f"{raw_op}(x) requires a time x security matrix.")
            extra = frozenset(["industry_id"]) if raw_op == "neutral" else frozenset()
            return CompiledNode(a.code, a.history, a.fields | extra, raw_op)

        # Elementwise unary
        if op in ELEMENTWISE_UNARY:
            if len(t.args) != 1:
                raise ValueError(f"{raw_op}(x) expects exactly 1 argument.")
            a = self.walk(t.args[0], outer=False)
            if not a.fields:
                raise ValueError(f"{raw_op}(x) requires a series argument.")
            x = a.code
            code_map = {
                "abs": f"{x}.abs()",
                "log": f"np.log({x}.where({x} > 0))",
                "sign": f"np.sign({x})",
                "sqrt": f"np.sqrt({x}.where({x} >= 0))",
                "positive": f"{x}.clip(lower=0.0)",
                "negative": f"(-{x}).clip(lower=0.0)",
            }
            return self.emit(code_map[op], a.history, a.fields)

        # Elementwise binary (emin, emax, safe_div)
        if op in ("emin", "emax", "safe_div"):
            if len(t.args) != 2:
                raise ValueError(f"{raw_op}(x, y) expects exactly 2 arguments.")
            a, b = self.walk(t.args[0], outer=False), self.walk(t.args[1], outer=False)
            if not (a.fields or b.fields):
                raise ValueError(f"{raw_op}(x, y) requires at least one series argument.")
            if op == "safe_div":
                if not b.fields:
                    if float(b.code) == 0.0:
                        raise ValueError("safe_div denominator scalar cannot be 0.")
                    return self.emit(f"({a.code} / {b.code})", max(a.history, b.history), a.fields | b.fields)
                return self.emit(
                    f"({a.code} / {b.code}.where({b.code} != 0))",
                    max(a.history, b.history),
                    a.fields | b.fields,
                )
            helper = "_emin" if op == "emin" else "_emax"
            self.used_helpers.add(helper)
            return self.emit(f"{helper}({a.code}, {b.code})", max(a.history, b.history), a.fields | b.fields)

        # Elementwise ternary: where(cond, x, y)
        if op == "where":
            if len(t.args) != 3:
                raise ValueError("where(cond, x, y) expects exactly 3 arguments.")
            cond = self._walk_cond(t.args[0])
            x_n = self.walk(t.args[1], outer=False)
            y_n = self.walk(t.args[2], outer=False)
            self.used_helpers.add("_where")
            return self.emit(
                f"_where({cond.code}, {x_n.code}, {y_n.code})",
                max(cond.history, x_n.history, y_n.history),
                cond.fields | x_n.fields | y_n.fields,
            )

        # Rolling unary & lag ops
        if raw_op in ROLLING_UNARY or op in LAG_OPS:
            if len(t.args) != 2:
                raise ValueError(f"{raw_op}(x, n) expects 2 arguments: (series, integer_window).")
            # Actionable P05-P fix: explicitly catch min(open, close) / max(open, close)!
            if raw_op in ("min", "max") and not isinstance(t.args[1], ast.Constant):
                target = "emin" if raw_op == "min" else "emax"
                raise ValueError(
                    f"{raw_op}(x, n) is a ROLLING time-series operator requiring an integer window n. "
                    f"For elementwise {raw_op} of two series (e.g. open and close), use {target}(x, y) "
                    f"or elementwise_{raw_op}(x, y)."
                )
            a = self.walk(t.args[0], outer=False)
            if not a.fields:
                raise ValueError(f"First argument of {raw_op} must be a series.")
            w = getattr(t.args[1], "value", None)
            if type(w) is not int or not 1 <= w <= 252:
                raise ValueError(f"{raw_op}(x, n) requires an integer window/lag 1..252; got {w!r}.")
            x = a.code
            if op in LAG_OPS:
                y = f"{x}.shift({w})"
                code_map = {
                    "lag": y,
                    "delta": f"({x} - {y})",
                    "ret": f"({x} / {y}.where({y} != 0) - 1.0)",
                }
                return self.emit(code_map[op], a.history + w, a.fields)

            if op == "ts_rank":
                if w < 2:
                    raise ValueError("ts_rank(x, n) requires window n >= 2.")
                self.used_helpers.add("_ts_rank")
                return self.emit(f"_ts_rank({x}, {w})", a.history + w - 1, a.fields)

            if op == "std" and w < 2:
                raise ValueError("rolling_std / std requires window >= 2 (sample SD ddof=1).")

            if self.ordered and op in ("mean", "sum"):
                self.used_helpers.add("_ordered_sum")
                suffix = f" / {float(w)}" if op == "mean" else ""
                return self.emit(f"(_ordered_sum({x}, {w}){suffix})", a.history + w - 1, a.fields)

            roll = f"{x}.rolling({w}, min_periods={w})"
            call_args = "ddof=1" if op == "std" else ""
            return self.emit(f"{roll}.{op}({call_args})", a.history + w - 1, a.fields)

        # Rolling binary correlations: corr (Pearson) & spearman_corr / rank_corr (Spearman)
        if op in ("corr", "spearman_corr"):
            if len(t.args) != 3:
                raise ValueError(f"{raw_op}(x, y, n) expects 3 arguments: (series_x, series_y, window_int).")
            a = self.walk(t.args[0], outer=False)
            b = self.walk(t.args[1], outer=False)
            w = getattr(t.args[2], "value", None)
            if not a.fields or not b.fields:
                raise ValueError(f"{raw_op} requires two series arguments.")
            if type(w) is not int or not 2 <= w <= 252:
                raise ValueError(f"{raw_op} requires integer window 2..252; got {w!r}.")
            if op == "spearman_corr":
                self.used_helpers.add("_spearman_corr")
                return self.emit(
                    f"_spearman_corr({a.code}, {b.code}, {w})",
                    max(a.history, b.history) + w - 1,
                    a.fields | b.fields,
                )
            rx = f"{a.code}.rolling({w}, min_periods={w})"
            ry = f"{b.code}.rolling({w}, min_periods={w})"
            code = f"{rx}.corr({b.code}).where(({rx}.max() > {rx}.min()) & ({ry}.max() > {ry}.min()))"
            return self.emit(code, max(a.history, b.history) + w - 1, a.fields | b.fields)

        raise ValueError(
            f"Unknown operator '{raw_op}'. Supported operators: "
            "elementwise(emin, emax, where, safe_div, abs, log, sign, sqrt, positive, negative), "
            "rolling(rolling_mean/mean, rolling_sum/sum, rolling_min/min, rolling_max/max, "
            "rolling_std/std, lag, delta, ret, corr, spearman_corr, ts_rank), "
            "outermost(rank, neutral, cs_zscore)."
        )


_HELPERS: dict[str, list[str]] = {
    "_ordered_sum": [
        "def _ordered_sum(frame, window):",
        "    data = frame.to_numpy(dtype='float64')",
        "    out = np.full(data.shape, np.nan, dtype='float64')",
        "    n = len(data) - window + 1",
        "    if n > 0:",
        "        acc = data[:n].copy()",
        "        for i in range(1, window):",
        "            acc = acc + data[i:i+n]",
        "        out[window-1:] = acc",
        "    return pd.DataFrame(out, index=frame.index, columns=frame.columns)",
    ],
    "_emin": [
        "def _emin(a, b):",
        "    ref = a if isinstance(a, pd.DataFrame) else b",
        "    ax = a.to_numpy(dtype='float64') if isinstance(a, pd.DataFrame) else float(a)",
        "    bx = b.to_numpy(dtype='float64') if isinstance(b, pd.DataFrame) else float(b)",
        "    both = np.isfinite(ax) & np.isfinite(bx)",
        "    out = np.where(both, np.minimum(ax, bx), np.nan)",
        "    return pd.DataFrame(out, index=ref.index, columns=ref.columns, dtype='float64')",
    ],
    "_emax": [
        "def _emax(a, b):",
        "    ref = a if isinstance(a, pd.DataFrame) else b",
        "    ax = a.to_numpy(dtype='float64') if isinstance(a, pd.DataFrame) else float(a)",
        "    bx = b.to_numpy(dtype='float64') if isinstance(b, pd.DataFrame) else float(b)",
        "    both = np.isfinite(ax) & np.isfinite(bx)",
        "    out = np.where(both, np.maximum(ax, bx), np.nan)",
        "    return pd.DataFrame(out, index=ref.index, columns=ref.columns, dtype='float64')",
    ],
    "_cond": [
        "def _cond(a, b, sym):",
        "    ref = a if isinstance(a, pd.DataFrame) else b",
        "    ax = a.to_numpy(dtype='float64') if isinstance(a, pd.DataFrame) else float(a)",
        "    bx = b.to_numpy(dtype='float64') if isinstance(b, pd.DataFrame) else float(b)",
        "    both = np.isfinite(ax) & np.isfinite(bx)",
        "    ops = {'>': ax > bx, '>=': ax >= bx, '<': ax < bx, '<=': ax <= bx, '==': ax == bx, '!=': ax != bx}",
        "    out = np.where(both, np.where(ops[sym], 1.0, 0.0), np.nan)",
        "    return pd.DataFrame(out, index=ref.index, columns=ref.columns, dtype='float64')",
    ],
    "_where": [
        "def _where(cond, x, y):",
        "    c = cond.to_numpy(dtype='float64')",
        "    xv = x.to_numpy(dtype='float64') if isinstance(x, pd.DataFrame) else np.full(c.shape, float(x))",
        "    yv = y.to_numpy(dtype='float64') if isinstance(y, pd.DataFrame) else np.full(c.shape, float(y))",
        "    chosen = np.where(c == 1.0, xv, np.where(c == 0.0, yv, np.nan))",
        "    valid = np.isfinite(c) & np.isfinite(chosen)",
        "    return pd.DataFrame(np.where(valid, chosen, np.nan), index=cond.index, columns=cond.columns, dtype='float64')",
    ],
    "_ts_rank": [
        "def _ts_rank(frame, window):",
        "    arr = frame.to_numpy(dtype='float64')",
        "    t_n, s_n = arr.shape",
        "    out = np.full((t_n, s_n), np.nan, dtype='float64')",
        "    for i in range(window - 1, t_n):",
        "        win = arr[i - window + 1:i + 1, :]",
        "        ok = np.all(np.isfinite(win), axis=0)",
        "        cur = win[-1, :]",
        "        less = np.sum(win < cur[None, :], axis=0)",
        "        eq = np.sum(win == cur[None, :], axis=0)",
        "        rk = (less + (eq + 1.0) / 2.0) / float(window)",
        "        out[i, ok] = rk[ok]",
        "    return pd.DataFrame(out, index=frame.index, columns=frame.columns, dtype='float64')",
    ],
    "_spearman_corr": [
        "def _spearman_corr(fx, fy, window):",
        "    ax = fx.to_numpy(dtype='float64')",
        "    ay = fy.to_numpy(dtype='float64')",
        "    t_n, s_n = ax.shape",
        "    out = np.full((t_n, s_n), np.nan, dtype='float64')",
        "    def _avg_ranks(v):",
        "        order = np.argsort(v, kind='mergesort')",
        "        sv = v[order]",
        "        rk = np.empty(len(v), dtype='float64')",
        "        k = 0",
        "        while k < len(v):",
        "            j = k",
        "            while j + 1 < len(v) and sv[j + 1] == sv[k]:",
        "                j += 1",
        "            rk[order[k:j+1]] = (k + j) / 2.0 + 1.0",
        "            k = j + 1",
        "        return rk",
        "    for i in range(window - 1, t_n):",
        "        wx = ax[i - window + 1:i + 1, :]",
        "        wy = ay[i - window + 1:i + 1, :]",
        "        ok = np.all(np.isfinite(wx), axis=0) & np.all(np.isfinite(wy), axis=0)",
        "        for j in np.flatnonzero(ok):",
        "            vx, vy = wx[:, j], wy[:, j]",
        "            if np.max(vx) == np.min(vx) or np.max(vy) == np.min(vy):",
        "                continue",
        "            rx, ry = _avg_ranks(vx), _avg_ranks(vy)",
        "            dx, dy = rx - rx.mean(), ry - ry.mean()",
        "            den = np.sqrt(np.dot(dx, dx) * np.dot(dy, dy))",
        "            if den > 0:",
        "                out[i, j] = np.dot(dx, dy) / den",
        "    return pd.DataFrame(out, index=fx.index, columns=fx.columns, dtype='float64')",
    ],
}


def compile_graph_q(main: str, challenge: str, *, ordered: bool = True) -> tuple[str, dict[str, Any]]:
    """Compile a main + challenge expression pair into clean float64 Python module source."""
    g = GraphQ(ordered=ordered)
    a, b = g.parse(main), g.parse(challenge)
    if a == b:
        raise ValueError("Identical main and challenge expressions; choose a genuinely distinct countertest.")
    fields = sorted(a.fields | b.fields)
    lines = ["import numpy as np", "import pandas as pd", ""]
    for hname in sorted(g.used_helpers):
        lines.extend(_HELPERS[hname])
        lines.append("")
    lines.append("def signals(d):")
    lines.extend(["    " + s for s in g.steps])
    if "industry_id" in fields:
        lines.append("    valid = np.isfinite(d['industry_id'].to_numpy(dtype='float64'))")
        lines.append(f"    return {a.code}.where(valid), {b.code}.where(valid)")
    else:
        lines.append(f"    return {a.code}, {b.code}")
    if a.cross or b.cross:
        lines.extend(["", "def transform(a, b, d):"])
        for var, node in (("a", a), ("b", b)):
            if node.cross == "rank":
                lines.append(f"    {var} = {var}.rank(axis=1, method='average', pct=True)")
            elif node.cross == "neutral":
                lines.append(
                    f"    {var} = {var}.apply(lambda row: row - row.groupby(d['industry_id'].loc[row.name]).transform('mean'), axis=1)"
                )
            elif node.cross == "cs_zscore":
                lines.append(
                    f"    {var} = {var}.sub({var}.mean(axis=1), axis=0).div({var}.std(axis=1, ddof=1).replace(0, np.nan), axis=0)"
                )
        lines.append("    return a, b")
    meta = {
        "fields": fields,
        "windows": [a.history, b.history],
        "lookback": max(a.history, b.history),
        "cross": [a.cross, b.cross],
        "grammar_version": "p05q-v1",
    }
    return "\n".join(lines) + "\n", meta


def wrap_compiled_pair_as_compute(
    pair_source: str,
    *,
    role: str = "main",
    history: str = "current",
    lookback: int = 1,
    min_names: int = 40,
) -> str:
    """Wrap `signals(d)` + optional `transform(a, b, d)` into standard `compute(d)` enforcing joint mask BEFORE transform."""
    if role not in ("main", "challenge"):
        raise ValueError(f"role must be main or challenge, got {role}")
    if history not in ("current", "continuous"):
        raise ValueError(f"history must be current or continuous, got {history}")
    pick = "a" if role == "main" else "b"
    hist_code = (
        f"    hist_ok = active.rolling({lookback}, min_periods={lookback}).min().eq(1.0)\n"
        if history == "continuous"
        else "    hist_ok = active\n"
    )
    wrapper = (
        "\n\ndef compute(d):\n"
        "    a, b = signals(d)\n"
        "    active = (d['in_csi500'] == 1) & (d['tradable'] == 1)\n"
        + hist_code
        + "    joint = active & hist_ok & np.isfinite(a) & np.isfinite(b)\n"
        + f"    enough = joint.sum(axis=1) >= {int(min_names)}\n"
        + "    joint = joint.where(enough, False, axis=0)\n"
        + "    a, b = a.where(joint), b.where(joint)\n"
        + "    if 'transform' in globals():\n"
        + "        a, b = transform(a, b, d)\n"
        + "        joint = joint & np.isfinite(a) & np.isfinite(b)\n"
        + f"        enough2 = joint.sum(axis=1) >= {int(min_names)}\n"
        + "        joint = joint.where(enough2, False, axis=0)\n"
        + f"    return {pick}.where(joint).astype('float64')\n"
    )
    return pair_source + wrapper


# ---------- Dimensional Analysis (Extended to P05-Q Operators) ----------

def infer_unit(node: ast.AST) -> Unit:
    if isinstance(node, ast.Constant):
        return Unit(scalar=True)
    if isinstance(node, ast.Name):
        return Unit(FIELD_DIMS[node.id])
    if isinstance(node, ast.UnaryOp):
        return infer_unit(node.operand)
    if isinstance(node, ast.Compare):
        a = infer_unit(node.left)
        b = infer_unit(node.comparators[0])
        _check_price_basis(a, b)
        if not a.scalar and not b.scalar and (a.dims, a.log) != (b.dims, b.log):
            raise ValueError(f"Cannot compare unlike units {a.dims} and {b.dims} in where().")
        return Unit(boolean=True)
    if isinstance(node, ast.BinOp):
        a, b = infer_unit(node.left), infer_unit(node.right)
        _check_price_basis(a, b)
        if isinstance(node.op, (ast.Add, ast.Sub)):
            if not a.scalar and not b.scalar and (a.dims, a.log) != (b.dims, b.log):
                raise ValueError(f"Cannot add/subtract unlike units {a.dims} and {b.dims}.")
            if a.log and isinstance(node.op, ast.Sub):
                return Unit()
            return b if a.scalar else a
        if a.scalar and isinstance(node.op, ast.Mult):
            return b
        if b.scalar:
            return a
        if a.log or b.log:
            raise ValueError("Take log differences before multiplying or dividing log series.")
        dims = _combine_dims(a.dims, b.dims, -1 if isinstance(node.op, ast.Div) else 1)
        if dims[2] and (dims[0] == 0 or dims[2] != dims[0]):
            raise ValueError("Unmatched price adjustment basis (e.g. amount divided by adjusted hfq price).")
        return Unit(dims)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        op = _norm_op(node.func.id)
        if op == "where":
            infer_unit(node.args[0])
            x, y = infer_unit(node.args[1]), infer_unit(node.args[2])
            _check_price_basis(x, y)
            if not x.scalar and not y.scalar and (x.dims, x.log) != (y.dims, y.log):
                raise ValueError(f"where() branches must have compatible units: {x.dims} vs {y.dims}.")
            return y if x.scalar else x
        if op in ("emin", "emax"):
            x, y = infer_unit(node.args[0]), infer_unit(node.args[1])
            _check_price_basis(x, y)
            if not x.scalar and not y.scalar and (x.dims, x.log) != (y.dims, y.log):
                raise ValueError(f"{op}() arguments must share units: {x.dims} vs {y.dims}.")
            return y if x.scalar else x
        if op == "safe_div":
            a, b = infer_unit(node.args[0]), infer_unit(node.args[1])
            _check_price_basis(a, b)
            if b.scalar:
                return a
            if a.log or b.log:
                raise ValueError("Take log differences before safe_div().")
            dims = _combine_dims(a.dims, b.dims, -1)
            if dims[2] and (dims[0] == 0 or dims[2] != dims[0]):
                raise ValueError("Unmatched price adjustment basis in safe_div().")
            return Unit(dims)
        a = infer_unit(node.args[0])
        if op in ("corr", "spearman_corr"):
            _check_price_basis(a, infer_unit(node.args[1]))
            return Unit()
        if op in ("rank", "sign", "ret", "ts_rank", "cs_zscore"):
            return Unit()
        if op in ("delta", "std", "neutral") and a.log:
            return Unit()
        if op == "log":
            if a.log:
                raise ValueError("Nested log() is unsupported.")
            return Unit(a.dims, log=True)
        if op == "sqrt":
            return Unit(tuple(Fraction(x, 2) for x in a.dims))
        return a
    raise ValueError("Unsupported AST node in dimensional analysis.")


# ---------- Active Temporal & Financial Semantics Preflight ----------

INTERVAL_ENDPOINTS: dict[str, set[tuple[str, int]]] = {
    "overnight": {("hfq_open", 0), ("hfq_close", 1)},
    "intraday": {("hfq_open", 0), ("hfq_close", 0)},
    "close_to_close": {("hfq_close", 0), ("hfq_close", 1)},
}


def _price_endpoint(node: ast.AST) -> tuple[str, int] | None:
    age = 0
    while isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        op = _norm_op(node.func.id)
        if op == "lag" and len(node.args) == 2 and type(getattr(node.args[1], "value", None)) is int:
            age += int(node.args[1].value)
            node = node.args[0]
        elif op == "log" and len(node.args) == 1:
            node = node.args[0]
        else:
            return None
    if isinstance(node, ast.Name) and node.id in ("hfq_open", "hfq_close", "hfq_high", "hfq_low"):
        return node.id, age
    return None


def extract_price_contrasts(expr: str) -> list[set[tuple[str, int]]]:
    """Extract normalized (field, relative_lag) endpoint pairs for all price returns/differences."""
    tree = ast.parse(expr.strip(), mode="eval")
    found: list[set[tuple[str, int]]] = []
    for node in ast.walk(tree):
        a = b = None
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Div, ast.Sub)):
            a, b = _price_endpoint(node.left), _price_endpoint(node.right)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            op = _norm_op(node.func.id)
            if op == "safe_div" and len(node.args) == 2:
                a, b = _price_endpoint(node.args[0]), _price_endpoint(node.args[1])
            elif op in ("ret", "delta") and len(node.args) == 2 and type(getattr(node.args[1], "value", None)) is int:
                a = _price_endpoint(node.args[0])
                if a is not None:
                    b = (a[0], a[1] + int(node.args[1].value))
        if a and b:
            offset = min(a[1], b[1])
            found.append({(f, age - offset) for f, age in (a, b)})
    return found


def _has_series_change(expr: str, field: str) -> bool:
    """Verify expression actually measures a change/ratio/deviation of `field`, not just raw level."""
    tree = ast.parse(expr.strip(), mode="eval")

    def uses_field(n: ast.AST) -> bool:
        return any(isinstance(k, ast.Name) and k.id == field for k in ast.walk(n))

    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            op = _norm_op(node.func.id)
            if op in ("delta", "ret", "ts_rank") and uses_field(node.args[0]):
                return True
            if op == "safe_div" and len(node.args) == 2 and uses_field(node.args[0]) and uses_field(node.args[1]):
                return True
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Sub, ast.Div)):
            if uses_field(node.left) and uses_field(node.right):
                return True
    return False


def _has_call(expr: str, op_names: set[str]) -> bool:
    tree = ast.parse(expr.strip(), mode="eval")
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if _norm_op(node.func.id) in op_names or node.func.id in op_names:
                return True
    return False


def check_semantics_q(
    *,
    question: str,
    main: str,
    challenge: str,
    hypothesis: str = "",
) -> dict[str, Any]:
    """Active formal preflight combining grammar, units, temporal intervals, volume-change, and correlation checks."""
    g = GraphQ(ordered=True)
    main_node = g.parse(main)
    chal_node = g.parse(challenge)

    main_unit = infer_unit(ast.parse(main.strip(), mode="eval").body)
    chal_unit = infer_unit(ast.parse(challenge.strip(), mode="eval").body)

    # 1. Required observable field binding (no silent proxy substitution)
    missing = required(question) - main_node.fields
    if missing:
        raise ValueError(f"Primary lacks requested observable {', '.join(sorted(missing))}; no proxy substitution.")

    # 2. Raw VWAP vs adjusted close unidentifiable trap
    if "成交" in question and "均价" in question and "收盘" in question:
        raise ValueError("Raw unadjusted close is unavailable to worker; declare unavailable rather than mixing raw amount/volume with adjusted close.")

    # 3. Active temporal interval checks (wired into formal preflight — fixes P05-P overnight-o/p & dispersion-o!)
    contrasts = extract_price_contrasts(main)
    checked_intervals: list[str] = []

    if re.search(r"隔夜|跳空", question):
        if INTERVAL_ENDPOINTS["overnight"] not in contrasts:
            raise ValueError(
                "Temporal semantics violation (overnight): expression must explicitly compare hfq_open(t) "
                "against lag(hfq_close, 1) (e.g. hfq_open / lag(hfq_close, 1) - 1), not same-day open/close or ret(open)-ret(close)."
            )
        # Reject spurious close-to-close mixing when question asks specifically for overnight return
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

    # 4. Volume change vs volume level check (fixes P05-P flow-p!)
    if re.search(r"(?:成交股数|成交量)(?:变化|变动|增减|放大|放量)", question):
        if not _has_series_change(main, "volume"):
            raise ValueError(
                "Observable semantics violation (volume change vs level): question asks about volume CHANGE "
                "(e.g. delta(volume, 1), ret(volume, 1), or volume / rolling_mean(volume, 20)), not raw volume level."
            )
        checked_intervals.append("volume_change")

    # 5. Pearson vs Spearman correlation consistency (fixes P05-P flow-o!)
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
        "status": "ok",
    }
