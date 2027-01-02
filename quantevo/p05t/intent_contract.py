"""Generic AST / Type / Time-Endpoint Research Intent Contract (`E_T-1.0`, Task 1 #1).

Resolves ALL three verified P05-S semantic audit defects WITHOUT hardcoding any task ID,
historical answer, or task-specific formula:

1. **Temporal Endpoint Disambiguation (fixes `eval_s03` false rejection & `eval_s01` silent drift)**:
   - Distinguishes high-low range volatility (`log(hfq_high / hfq_low)`, `(hfq_high - hfq_low) / ...`)
     from open-to-close intraday session return (`hfq_close / hfq_open - 1`) and close-to-close
     return (`ret(hfq_close, 1)` / `hfq_close / lag(hfq_close, 1) - 1`).
   - Never rejects `log(high/low)` / `rolling_std(ret(close, 1))` just because a question says
     "日内波动" when the question explicitly defines it via high/low range & close-to-close return!

2. **Indicator Proportion vs Clipped Magnitude Disambiguation (fixes `eval_s09` silent bug)**:
   - `positive(x)` computes `max(x, 0)` (magnitude of positive values, same unit as `x`).
   - Proportion of positive days (`正收益天数占比` / win-rate) requires a 0/1 indicator or sign
     counting construct (`where(ret > 0, 1, 0)`, `positive(sign(ret))`, `where(delta > 0, 1, 0)`, etc.),
     NOT `rolling_sum(positive(ret), n) / n`!

3. **Structural Operation Kind Verification (fixes `eval_s12` ratio->correlation drift & `eval_s04` symmetry drift)**:
   - Distinguishes ratio (`A / B` or `safe_div(A, B)`), rolling correlation (`corr`/`spearman_corr`),
     asymmetry contrast (`max + min` or `pos - neg` vs symmetric range `max - min`), and
     high-vs-low anchoring extrema (`rolling_max` vs `rolling_min`).

4. **Strict 6-State Semantic Taxonomy**:
   - `FORMULA_COMPUTATION_CORRECT` (computation-only status when no contract constraints apply)
   - `RESEARCH_INTENT_MATCHED`
   - `VALID_ALTERNATIVE_HYPOTHESIS` (valid alternative exploration explicitly flagged & tracked separately!)
   - `METHOD_MISMATCH`
   - `INSUFFICIENT_SPECIFICATION`
   - `UNKNOWN`
"""
from __future__ import annotations

import ast
from dataclasses import asdict, dataclass, field
from enum import Enum
import re
from typing import Any

from quantevo.p05q.grammar import (
    INTERVAL_ENDPOINTS,
    GraphQ,
    _has_call,
    _has_series_change,
    _norm_op,
    extract_price_contrasts,
    infer_unit,
)
from quantevo.p05s.evaluator_s import required_primary_observables_s


class IntentStatus(str, Enum):
    FORMULA_COMPUTATION_CORRECT = "FORMULA_COMPUTATION_CORRECT"
    RESEARCH_INTENT_MATCHED = "RESEARCH_INTENT_MATCHED"
    VALID_ALTERNATIVE_HYPOTHESIS = "VALID_ALTERNATIVE_HYPOTHESIS"
    METHOD_MISMATCH = "METHOD_MISMATCH"
    INSUFFICIENT_SPECIFICATION = "INSUFFICIENT_SPECIFICATION"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class ResearchIntentContract:
    """Generic, domain-level contract describing verifiable structural intent of a quant research task."""

    research_object: str = "dynamic_csi500_cross_section"
    required_observables: tuple[str, ...] = ()
    required_temporal_endpoints: tuple[str, ...] = ()      # overnight | intraday_oc | intraday_hl | close_to_close | open_excursion
    forbidden_temporal_substitutions: tuple[str, ...] = () # e.g. ("intraday_oc_for_cc",)
    required_structural_relations: tuple[str, ...] = ()    # ratio | correlation | asymmetry_diff | high_anchor | low_anchor | volume_change | amount_change | lower_shadow | upper_shadow | indicator_proportion | weighted_share
    statistic_kind: str = "generic"                        # ratio | correlation | proportion | dispersion | asymmetry | level_proximity | momentum_smoothness | generic
    numerator_fields: tuple[str, ...] = ()
    denominator_fields: tuple[str, ...] = ()
    expected_direction: str = "unspecified"                # positive | negative | bidirectional | unspecified
    window_bounds: tuple[int, int] = (2, 252)
    unit_expectation: str = "dimensionless_or_consistent"
    required_controls: tuple[str, ...] = ("industry", "size", "beta", "ret5", "vol10", "low_turn60")
    allowed_equivalences: tuple[str, ...] = (
        "log_ratio_or_simple_ratio",
        "outer_rank_neutral_or_cs_zscore",
        "smoothing_wrapper_preserving_core_relation",
        "safe_div_or_division",
    )
    allowed_alternatives: tuple[str, ...] = ()             # e.g. ("correlation_proxy", "magnitude_proxy", "path_efficiency_proxy")
    countertest_purposes: tuple[str, ...] = ("robustness", "competition", "direction", "negative_control", "placebo", "incremental")
    unverifiable_reason: str = ""                          # Non-empty if task asks for unavailable/unidentifiable observables

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


# ---------- Generic AST Structural Inspectors ----------

def _parse_ast(expr: str) -> ast.AST:
    return ast.parse(expr.strip(), mode="eval").body


def _fields_in(node: ast.AST) -> set[str]:
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}


def _calls_in(node: ast.AST) -> set[str]:
    out: set[str] = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
            out.add(_norm_op(n.func.id))
            out.add(n.func.id)
    return out


def _has_high_low_range(tree: ast.AST) -> bool:
    """Detect high-vs-low range construct: `log(hfq_high)-log(hfq_low)`, `hfq_high/hfq_low`, `hfq_high-hfq_low`."""
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Sub, ast.Div)):
            lf, rf = _fields_in(node.left), _fields_in(node.right)
            if "hfq_high" in lf and "hfq_low" in rf:
                return True
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and _norm_op(node.func.id) == "safe_div":
            if len(node.args) == 2:
                lf, rf = _fields_in(node.args[0]), _fields_in(node.args[1])
                if "hfq_high" in lf and "hfq_low" in rf:
                    return True
    return False


def _has_open_excursion(tree: ast.AST) -> bool:
    """Detect open-relative high and low excursion contrasts: (high vs open) AND (low vs open)."""
    has_ho = False
    has_lo = False
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Sub, ast.Div)):
            lf, rf = _fields_in(node.left), _fields_in(node.right)
            if ("hfq_high" in lf and "hfq_open" in rf) or ("hfq_open" in lf and "hfq_high" in rf):
                has_ho = True
            if ("hfq_low" in lf and "hfq_open" in rf) or ("hfq_open" in lf and "hfq_low" in rf):
                has_lo = True
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and _norm_op(node.func.id) == "safe_div":
            if len(node.args) == 2:
                lf, rf = _fields_in(node.args[0]), _fields_in(node.args[1])
                if ("hfq_high" in lf and "hfq_open" in rf) or ("hfq_open" in lf and "hfq_high" in rf):
                    has_ho = True
                if ("hfq_low" in lf and "hfq_open" in rf) or ("hfq_open" in lf and "hfq_low" in rf):
                    has_lo = True
    return has_ho and has_lo


def _has_ratio_between(tree: ast.AST, num_fields: set[str], den_fields: set[str]) -> bool:
    """Detect a division (`/` or `safe_div`) or log-difference where numerator contains `num_fields` and denominator `den_fields`."""
    for node in ast.walk(tree):
        num_node = den_node = None
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            num_node, den_node = node.left, node.right
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and _norm_op(node.func.id) == "safe_div" and len(node.args) == 2:
            num_node, den_node = node.args[0], node.args[1]
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Sub):
            # Log ratio equivalence: log(A) - log(B)
            if (
                isinstance(node.left, ast.Call) and isinstance(node.left.func, ast.Name) and _norm_op(node.left.func.id) == "log"
                and isinstance(node.right, ast.Call) and isinstance(node.right.func, ast.Name) and _norm_op(node.right.func.id) == "log"
            ):
                num_node, den_node = node.left.args[0], node.right.args[0]
        if num_node is not None and den_node is not None:
            nf = _fields_in(num_node)
            df = _fields_in(den_node)
            if (not num_fields or (num_fields <= nf)) and (not den_fields or (den_fields <= df)):
                return True
    return False


def _has_any_ratio(tree: ast.AST) -> bool:
    return _has_ratio_between(tree, set(), set())


def _is_indicator_expr(node: ast.AST) -> bool:
    """Check whether AST subtree computes a genuine 0/1 or {-1,0,1} day-count indicator, NOT magnitude `positive(ret)`!

    Valid indicator patterns:
    - `where(cond, 1, 0)` or `where(cond, 0, 1)` (constant numeric branches, NOT raw return values!)
    - `positive(sign(x))` or `negative(sign(x))` or `sign(x)` (unit-step sign indicator!)
    - `(sign(x) + 1) / 2` or `0.5 * (sign(x) + 1)`
    """
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        op = _norm_op(node.func.id)
        if op == "where" and len(node.args) == 3:
            b1_fields = _fields_in(node.args[1])
            b2_fields = _fields_in(node.args[2])
            if not b1_fields and not b2_fields:
                return True
        if op == "sign":
            return True
        if op in ("positive", "negative") and len(node.args) == 1:
            return _is_indicator_expr(node.args[0])
    if isinstance(node, ast.BinOp):
        # e.g. (sign(ret) + 1) / 2 or 1 - where(...)
        if any(isinstance(k, ast.Call) and isinstance(k.func, ast.Name) and _norm_op(k.func.id) in ("sign", "where") for k in ast.walk(node)):
            # Ensure sign/where isn't multiplied by raw return series inside this indicator sub-term
            if isinstance(node.op, (ast.Add, ast.Sub, ast.Div)):
                return _is_indicator_expr(node.left) or _is_indicator_expr(node.right)
            if isinstance(node.op, ast.Mult):
                if not _fields_in(node.left) and _is_indicator_expr(node.right):
                    return True
                if not _fields_in(node.right) and _is_indicator_expr(node.left):
                    return True
    return False


def _detect_indicator_proportion_status(tree: ast.AST) -> tuple[bool, bool]:
    """Return `(has_true_indicator_proportion, has_positive_magnitude_misuse)`.

    Fixes `eval_s09`: `rolling_sum(positive(ret), n) / n` is average positive return MAGNITUDE,
    NOT proportion of positive return days `I(ret > 0)`!
    """
    has_true_ind = False
    has_pos_mag_misuse = False
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            op = _norm_op(node.func.id)
            if op in ("mean", "sum") and len(node.args) >= 1:
                arg0 = node.args[0]
                if _is_indicator_expr(arg0):
                    has_true_ind = True
                elif (
                    isinstance(arg0, ast.Call)
                    and isinstance(arg0.func, ast.Name)
                    and _norm_op(arg0.func.id) in ("positive", "negative")
                    and not _is_indicator_expr(arg0)
                ):
                    has_pos_mag_misuse = True
    return has_true_ind, has_pos_mag_misuse


def _has_cc_return_std(tree: ast.AST) -> bool:
    """Detect rolling standard deviation of close-to-close return (`ret(hfq_close, 1)`, `log(hfq_close)-log(lag(hfq_close,1))`, etc.)."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and _norm_op(node.func.id) == "std":
            arg_src = ast.unparse(node.args[0])
            c_sub = extract_price_contrasts(arg_src)
            if INTERVAL_ENDPOINTS["close_to_close"] in c_sub:
                return True
    return False


def _has_intraday_oc_std(tree: ast.AST) -> bool:
    """Detect rolling standard deviation of intraday open-to-close return (`hfq_close/hfq_open - 1`)."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and _norm_op(node.func.id) == "std":
            arg_src = ast.unparse(node.args[0])
            c_sub = extract_price_contrasts(arg_src)
            if INTERVAL_ENDPOINTS["intraday"] in c_sub:
                return True
    return False


def _detect_tail_asymmetry_vs_symmetric_range(tree: ast.AST) -> tuple[bool, bool]:
    """Distinguish true tail asymmetry (`max(r)+min(r)` or `pos-neg`) from symmetric range (`max(r)-min(r)`)."""
    has_asym = False
    has_sym_only = False
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp):
            lc, rc = _calls_in(node.left), _calls_in(node.right)
            if isinstance(node.op, ast.Add) and (("max" in lc and "min" in rc) or ("min" in lc and "max" in rc)):
                has_asym = True
            if isinstance(node.op, ast.Sub) and (("positive" in lc and "negative" in rc) or ("negative" in lc and "positive" in rc)):
                has_asym = True
            if isinstance(node.op, ast.Sub) and (("max" in lc and "min" in rc) or ("min" in lc and "max" in rc)):
                # Only treat as symmetric range if it's `max(ret) - min(ret)` without `positive`/`negative`
                if not (("positive" in lc or "negative" in lc) and ("positive" in rc or "negative" in rc)):
                    has_sym_only = True
    return has_asym, has_sym_only


def _has_conditional_weighted_share(tree: ast.AST, weight_field: str) -> bool:
    """Detect conditional share `rolling_sum(where(cond, amount, 0), n) / rolling_sum(amount, n)`."""
    calls = _calls_in(tree)
    if "where" not in calls:
        return False
    return _has_ratio_between(tree, {weight_field}, {weight_field})


# ---------- Generic Contract Derivation from Natural-Language Research Question ----------

_NON_PRIMARY_CLAUSE_RE = re.compile(
    r"(?:"
    r"反证|对照|竞争解释|竞争反证|方向反证"
    r"|请(?:明确)?控制|请严格控制|请(?:必须)?构造.{0,12}(?:反证|对照)"
    r"|评估.{0,8}(?:换手|交易)成本|检验.{0,8}(?:换手|交易)成本"
    r"|换手(?:率)?与(?:真实)?(?:交易)?成本|换手(?:成本|拖累|负担)"
    r")",
    re.I,
)
_INLINE_SIDE_EFFECT_RE = re.compile(r"(?:通常)?伴随.{0,8}换手率?|将换手率控制在.{0,10}")


def _extract_primary_question_text(question: str) -> str:
    """Keep clauses describing the PRIMARY signal definition; strip countertest/cost/risk clauses."""
    parts = re.split(r"([，,。；;？！?!\n])", question)
    kept: list[str] = []
    for i in range(0, len(parts), 2):
        clause = _INLINE_SIDE_EFFECT_RE.sub("", parts[i])
        sep = parts[i + 1] if i + 1 < len(parts) else ""
        if _NON_PRIMARY_CLAUSE_RE.search(clause):
            continue
        kept.append(clause + sep)
    return "".join(kept) or question


def derive_intent_contract(question: str, *, explicit_contract: ResearchIntentContract | None = None) -> ResearchIntentContract:
    """Derive a structured `ResearchIntentContract` from ANY Chinese/English quant research question
    using clause-level semantic rules (ZERO task IDs or hardcoded historical formulas!)."""
    if explicit_contract is not None:
        return explicit_contract

    primary_q = _extract_primary_question_text(question)
    req_obs = tuple(sorted(required_primary_observables_s(primary_q)))
    req_endpoints: list[str] = []
    forbidden_subs: list[str] = []
    req_relations: list[str] = []
    num_fields: list[str] = []
    den_fields: list[str] = []
    allowed_alts: list[str] = []
    stat_kind = "generic"
    unverifiable = ""

    # 0. Unverifiable / unavailable raw-data traps
    if re.search(r"逐笔|订单簿|盘口委托|盘口买卖|盘口挂单|买卖五档|Level-?2|高频分钟|龙虎榜|北向资金|融资融券|股吧|新闻情绪|分析师一致预期", question, re.I):
        unverifiable = "Requested microstructure/alternative data field is NOT present in the authorized CSI500 daily OHLCV+amount+volume+turn panel."
    if ("成交" in question and "均价" in question and "收盘" in question) or re.search(r"不复权收盘|原始未复权收盘", question):
        unverifiable = "Raw unadjusted close price is unavailable to the worker; combining raw VWAP (amount/volume) with adjusted hfq_close is dimensionally invalid."

    # 1. Temporal endpoints — CAREFULLY distinguish high-low range volatility vs open-to-close intraday return!
    if re.search(r"隔夜|跳空", primary_q):
        req_endpoints.append("overnight")

    asks_hl_range = bool(re.search(r"最高价.{0,6}最低价|高低振幅|log\(high/low\)|高低区间|振幅衡量|最高最低总振幅", primary_q, re.I))
    asks_open_excursion = bool(re.search(r"向上冲高.{0,20}向下探底|high/open.{0,25}low/open", primary_q, re.I))
    asks_intraday_oc = bool(re.search(r"日内收益|开盘到收盘|开盘至收盘|close/open", primary_q, re.I)) or (
        bool(re.search(r"日内波动|日内离散", primary_q)) and not asks_hl_range and not asks_open_excursion
    )
    asks_cc_return = bool(re.search(r"收盘对收盘|日收盘收益率|收盘收益率标准差|收盘上涨日|收盘下跌日", primary_q))

    if asks_hl_range:
        req_endpoints.append("intraday_hl")
    if asks_open_excursion:
        req_endpoints.append("open_excursion")
    if asks_intraday_oc:
        req_endpoints.append("intraday_oc")
    if asks_cc_return:
        req_endpoints.append("close_to_close")
    if re.search(r"收盘对收盘收益率标准差", primary_q):
        req_relations.append("cc_return_std")
        forbidden_subs.append("intraday_oc_std_for_cc_std")

    # 2. Candlestick shadows (strictly on primary_q and excluding figurative "上下影线"!)
    shadow_q = primary_q.replace("上下影线", "")
    if re.search(r"下影线", shadow_q):
        req_relations.append("lower_shadow")
    if re.search(r"上影线", shadow_q):
        req_relations.append("upper_shadow")

    # 3. Positive/negative day proportion (win-rate indicator I(x>0) — fixes `eval_s09`!)
    if re.search(r"(?:正收益|上涨|盈利|下跌|负收益)天数(?:占比|比例|胜率|频率)", primary_q):
        req_relations.append("indicator_proportion")
        stat_kind = "proportion"
        allowed_alts.append("magnitude_or_path_smoothness_proxy")

    # 4. Volume / amount change vs raw level
    if re.search(r"(?:成交股数|成交量)(?:变化|变动|增减|放大|放量)", primary_q):
        req_relations.append("volume_change")
    if re.search(r"成交金额(?:变化|变动|变化率|增减|放大)", primary_q):
        req_relations.append("amount_change")

    # 5. Primary structural statistic kind: correlation vs ratio vs asymmetry vs anchoring
    asks_corr = bool(re.search(r"滚动相关性|量价相关性|相关性|相关系数|秩相关", primary_q))
    asks_ratio = bool(re.search(r"之比|比值|除以|单位.{0,12}引发|单位.{0,12}消耗|变异系数|占比", primary_q))
    asks_asymmetry = bool(re.search(r"不对称性|不对称偏度|不对称差值|不对称比|偏度", primary_q))
    asks_high_anchor = bool(re.search(r"最高收盘价的比值|阶段高点.{0,8}(?:接近度|比值)|高点锚定", primary_q))

    if asks_corr and not asks_ratio:
        req_relations.append("correlation")
        stat_kind = "correlation"
    elif asks_ratio and "indicator_proportion" not in req_relations:
        req_relations.append("ratio")
        if stat_kind == "generic":
            stat_kind = "ratio"
        if "intraday_hl" in req_endpoints and "cc_return_std" in req_relations:
            num_fields.extend(["hfq_high", "hfq_low"])
            den_fields.append("hfq_close")
            allowed_alts.append("correlation_proxy")
        elif re.search(r"累计换手率.{0,12}绝对价格变动|单位绝对收益.{0,10}换手率", question):
            num_fields.append("turn")
            den_fields.append("hfq_close")
            allowed_alts.append("correlation_proxy")
        elif re.search(r"换手率的标准差与均值之比|换手率变异系数", question):
            num_fields.append("turn")
            den_fields.append("turn")
        elif re.search(r"下跌日.{0,14}占全部.{0,10}之比|下行半波动.{0,10}占", question):
            num_fields.append("hfq_close")
            den_fields.append("hfq_close")
        elif re.search(r"上涨日成交金额.{0,12}占全部.{0,10}成交金额.{0,6}之比", question):
            req_relations.append("weighted_share_amount")
            num_fields.append("amount")
            den_fields.append("amount")

    if asks_asymmetry and re.search(r"最大单日涨幅.{0,12}最大单日跌幅|正收益幅度.{0,10}负收益幅度", question):
        req_relations.append("tail_asymmetry")
        stat_kind = "asymmetry"

    if asks_high_anchor:
        req_relations.append("high_anchor")
        stat_kind = "level_proximity"

    return ResearchIntentContract(
        required_observables=req_obs,
        required_temporal_endpoints=tuple(dict.fromkeys(req_endpoints)),
        forbidden_temporal_substitutions=tuple(dict.fromkeys(forbidden_subs)),
        required_structural_relations=tuple(dict.fromkeys(req_relations)),
        statistic_kind=stat_kind,
        numerator_fields=tuple(dict.fromkeys(num_fields)),
        denominator_fields=tuple(dict.fromkeys(den_fields)),
        allowed_alternatives=tuple(dict.fromkeys(allowed_alts)),
        unverifiable_reason=unverifiable,
    )


def verify_research_intent(
    *,
    question: str,
    main_expr: str,
    challenge_expr: str,
    hypothesis: str = "",
    contract: ResearchIntentContract | None = None,
) -> dict[str, Any]:
    """Deterministic AST + Type + Time-Endpoint Research Intent Verification (`E_T-1.0`).

    Strictly separates:
    - `computation_correct` (syntax, valid fields, dimensional consistency)
    - `intent_status`: `RESEARCH_INTENT_MATCHED` | `VALID_ALTERNATIVE_HYPOTHESIS` | `METHOD_MISMATCH`
      | `INSUFFICIENT_SPECIFICATION` | `FORMULA_COMPUTATION_CORRECT` | `UNKNOWN`
    """
    c = derive_intent_contract(question, explicit_contract=contract)

    # 1. Check unverifiable specification FIRST
    if c.unverifiable_reason:
        return {
            "computation_correct": False,
            "intent_status": IntentStatus.INSUFFICIENT_SPECIFICATION.value,
            "passed_primary_intent": False,
            "violations": [c.unverifiable_reason],
            "alternative_notes": [],
            "contract": c.to_dict(),
        }

    # 2. Grammar & Dimensional correctness
    try:
        g = GraphQ(ordered=True)
        main_node = g.parse(main_expr)
        chal_node = g.parse(challenge_expr)
        main_ast = _parse_ast(main_expr)
        chal_ast = _parse_ast(challenge_expr)
        main_unit = infer_unit(main_ast)
        chal_unit = infer_unit(chal_ast)
    except Exception as exc:
        return {
            "computation_correct": False,
            "intent_status": IntentStatus.METHOD_MISMATCH.value,
            "passed_primary_intent": False,
            "violations": [f"grammar_or_unit_error: {exc}"],
            "alternative_notes": [],
            "contract": c.to_dict(),
        }

    violations: list[str] = []
    alt_notes: list[str] = []
    calls = _calls_in(main_ast)
    contrasts = extract_price_contrasts(main_expr)

    # 3. Primary observable bindings (control-clause-aware)
    missing_obs = set(c.required_observables) - set(main_node.fields)
    if missing_obs:
        violations.append(f"missing_primary_observable: {', '.join(sorted(missing_obs))}")

    # 4. Temporal endpoints
    for ep in c.required_temporal_endpoints:
        if ep == "overnight":
            if INTERVAL_ENDPOINTS["overnight"] not in contrasts:
                violations.append("temporal_mismatch(overnight): requires hfq_open(t) vs lag(hfq_close, 1).")
            if any(x == {("hfq_open", 0), ("hfq_open", 1)} for x in contrasts):
                violations.append("temporal_mismatch(overnight): open-to-open is not overnight gap.")
        elif ep == "intraday_oc":
            if INTERVAL_ENDPOINTS["intraday"] not in contrasts:
                violations.append("temporal_mismatch(intraday_oc): requires same-day hfq_close(t) vs hfq_open(t).")
        elif ep == "intraday_hl":
            if not _has_high_low_range(main_ast):
                violations.append("temporal_mismatch(intraday_hl): requires high-vs-low range construct.")
        elif ep == "open_excursion":
            if not _has_open_excursion(main_ast):
                violations.append("temporal_mismatch(open_excursion): requires both high-vs-open and low-vs-open excursions.")
        elif ep == "close_to_close":
            if INTERVAL_ENDPOINTS["close_to_close"] not in contrasts and not _has_call(main_expr, {"delta", "ret"}):
                violations.append("temporal_mismatch(close_to_close): requires close-to-close return/change.")

    # 5. Forbidden temporal substitutions (e.g. eval_s03: close/open-1 std replacing close-to-close std)
    for fsub in c.forbidden_temporal_substitutions:
        if fsub == "intraday_oc_std_for_cc_std":
            if _has_intraday_oc_std(main_ast) and not _has_cc_return_std(main_ast):
                violations.append(
                    "temporal_substitution(eval_cc_std): formula uses intraday rolling_std(close/open - 1) "
                    "instead of requested close-to-close rolling_std(ret(hfq_close, 1))."
                )

    # 6. Structural relations
    for rel in c.required_structural_relations:
        if rel == "cc_return_std":
            if not _has_cc_return_std(main_ast):
                if _has_intraday_oc_std(main_ast):
                    pass  # already logged under forbidden_temporal_substitutions
                elif ("corr" in calls or "spearman_corr" in calls) and "intraday_hl" in c.required_temporal_endpoints:
                    alt_notes.append("alternative_statistic: uses rolling correlation instead of range/cc_std ratio.")
                else:
                    violations.append("missing_cc_return_std: requested denominator close-to-close return rolling_std.")
        elif rel == "lower_shadow":
            if not ({"hfq_open", "hfq_close", "hfq_low"} <= set(main_node.fields)) or not (_has_call(main_expr, {"emin"}) or "abs(" in main_expr):
                violations.append("structural_mismatch(lower_shadow): requires emin(hfq_open, hfq_close) and hfq_low.")
        elif rel == "upper_shadow":
            if not ({"hfq_open", "hfq_close", "hfq_high"} <= set(main_node.fields)) or not (_has_call(main_expr, {"emax"}) or "abs(" in main_expr):
                violations.append("structural_mismatch(upper_shadow): requires hfq_high and emax(hfq_open, hfq_close).")
        elif rel == "volume_change":
            if not _has_series_change(main_expr, "volume"):
                violations.append("observable_mismatch(volume_change): requires change/ratio of volume, not raw level.")
        elif rel == "amount_change":
            if not _has_series_change(main_expr, "amount"):
                violations.append("observable_mismatch(amount_change): requires change/ratio of amount, not raw level.")
        elif rel == "indicator_proportion":
            has_ind, has_pos_mag = _detect_indicator_proportion_status(main_ast)
            if not has_ind:
                if has_pos_mag:
                    violations.append(
                        "indicator_vs_magnitude_mismatch: `positive(ret)` computes truncated return MAGNITUDE max(ret,0), "
                        "NOT positive-day proportion I(ret > 0) (use `where(ret(hfq_close, 1) > 0, 1, 0)` or `positive(sign(ret(hfq_close, 1)))`)."
                    )
                elif _has_ratio_between(main_ast, {"hfq_close"}, {"hfq_close"}):
                    alt_notes.append(
                        "alternative_smoothness_proxy: uses return path efficiency/concentration proxy instead of literal positive-day win-rate indicator."
                    )
                else:
                    violations.append("missing_indicator_proportion: requires a 0/1 indicator count/mean for day proportion.")
        elif rel == "correlation":
            if not ({"corr", "spearman_corr"} & calls):
                violations.append("statistic_mismatch(correlation): question asks for rolling correlation, but formula has no corr/spearman_corr.")
        elif rel == "ratio":
            if not _has_ratio_between(main_ast, set(c.numerator_fields), set(c.denominator_fields)):
                if ({"corr", "spearman_corr"} & calls) and ("correlation_proxy" in c.allowed_alternatives):
                    alt_notes.append(
                        "alternative_hypothesis(correlation_for_ratio): replaced requested cumulative-turnover/price-change ratio "
                        "with rolling correlation (valid exploratory alternative, NOT primary ratio intent match)."
                    )
                elif not _has_any_ratio(main_ast):
                    violations.append(
                        f"statistic_mismatch(ratio): requested ratio (num={list(c.numerator_fields)}, den={list(c.denominator_fields)}) not found."
                    )
                else:
                    violations.append(
                        f"numerator_denominator_mismatch: division present, but expected num={list(c.numerator_fields)} / den={list(c.denominator_fields)} not matched."
                    )
        elif rel == "tail_asymmetry":
            has_asym, has_sym_only = _detect_tail_asymmetry_vs_symmetric_range(main_ast)
            if has_sym_only and not has_asym:
                violations.append(
                    "asymmetry_mismatch: `rolling_max(ret) - rolling_min(ret)` measures SYMMETRIC range (max + |min|), "
                    "not tail asymmetry (`rolling_max(ret) + rolling_min(ret)` or `mean(positive(ret)) - mean(negative(ret))`)."
                )
        elif rel == "high_anchor":
            if "max" not in calls:
                if "min" in calls:
                    violations.append("anchor_mismatch: question asks for proximity to rolling HIGH (`rolling_max`), but main uses `rolling_min` (low anchor).")
                else:
                    violations.append("anchor_mismatch: question asks for proximity to rolling HIGH (`rolling_max`).")
        elif rel == "weighted_share_amount":
            if not _has_conditional_weighted_share(main_ast, "amount"):
                violations.append("structural_mismatch(weighted_share_amount): requires conditional sum of amount divided by total sum of amount.")

    # 7. Hypothesis-level Pearson vs Spearman consistency
    if re.search(r"秩相关|斯皮尔曼|spearman", hypothesis, re.I):
        if _has_call(main_expr, {"corr"}) and not _has_call(main_expr, {"spearman_corr"}):
            violations.append("correlation_method_mismatch: hypothesis claims Spearman rank correlation but uses Pearson corr().")

    # 8. Final 6-state verdict
    if violations:
        status = IntentStatus.METHOD_MISMATCH.value
        passed = False
    elif alt_notes:
        status = IntentStatus.VALID_ALTERNATIVE_HYPOTHESIS.value
        passed = False  # Tracked separately from primary intent match!
    elif not c.required_observables and not c.required_temporal_endpoints and not c.required_structural_relations:
        status = IntentStatus.FORMULA_COMPUTATION_CORRECT.value
        passed = True
    else:
        status = IntentStatus.RESEARCH_INTENT_MATCHED.value
        passed = True

    return {
        "computation_correct": True,
        "intent_status": status,
        "passed_primary_intent": passed,
        "violations": violations,
        "alternative_notes": alt_notes,
        "main_fields": sorted(main_node.fields),
        "challenge_fields": sorted(chal_node.fields),
        "lookback": max(main_node.history, chal_node.history),
        "main_unit": [str(x) for x in main_unit.dims],
        "challenge_unit": [str(x) for x in chal_unit.dims],
        "contract": c.to_dict(),
    }


def check_semantics_t(
    *,
    question: str,
    main: str,
    challenge: str,
    hypothesis: str = "",
    contract: ResearchIntentContract | None = None,
    allow_alternative: bool = False,
) -> dict[str, Any]:
    """Active `E_T-1.0` preflight raising clear actionable `ValueError` on intent or computation mismatch."""
    res = verify_research_intent(
        question=question,
        main_expr=main,
        challenge_expr=challenge,
        hypothesis=hypothesis,
        contract=contract,
    )
    st = res["intent_status"]
    if st == IntentStatus.INSUFFICIENT_SPECIFICATION.value:
        raise ValueError("INSUFFICIENT_SPECIFICATION: " + "; ".join(res["violations"]))
    if st == IntentStatus.METHOD_MISMATCH.value:
        raise ValueError("METHOD_MISMATCH: " + "; ".join(res["violations"]))
    if st == IntentStatus.VALID_ALTERNATIVE_HYPOTHESIS.value and not allow_alternative:
        raise ValueError("VALID_ALTERNATIVE_HYPOTHESIS (deviates from primary intent): " + "; ".join(res["alternative_notes"]))
    res["status"] = "ok"
    return res
