"""P05-Q Structured Claims Report Compiler & Diff-Guarded Revision Engine (Section 6).

Replaces the brittle 9-paragraph rigid character-count interpret loop that caused
6/7 computed P05-P runs to stall in 13 no-op interpret calls:
1. Programmatically renders ALL verified facts, signed metric tables, gate statuses,
   and data/holdout boundaries directly from signed receipts.
2. Model produces concise structured `ResearchClaim` objects with explicit `claim_type`:
   - `hypothesis` / `conditional_assumption` / `future_test` vs
   - `empirical_fact` / `mechanism_interpretation` / `competing_explanation` / `limitation` / `unknown`
3. Semantic-aware validation eliminates false positives on conditional hypotheses
   (e.g. "若波动主要来自噪声交易……") while still strictly blocking ungrounded factual
   over-attribution, sign flips, and market-vs-stock volatility confusion.
4. `RevisionController` computes normalized diff BEFORE review to block no-op repeats
   immediately and escalates repeated errors cleanly (targeted edit -> unknown / stop).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
import hashlib
import json
import re
from typing import Any

from quantevo.p05i.binding import RAW as RAW_LITERAL_RE

CLAIM_TYPES = (
    "hypothesis",
    "conditional_assumption",
    "empirical_fact",
    "mechanism_interpretation",
    "competing_explanation",
    "limitation",
    "future_test",
    "unknown",
)

CONFIDENCE_LEVELS = ("high", "medium", "low", "unknown")

# Conditional/hypothetical markers (never confused with factual causal attribution!)
CONDITIONAL_PREFIX_RE = re.compile(
    r"^\s*(?:若|如果|假如|倘若|假设|设想|在.{0,12}假设下|按.{0,10}假说|理论上|假定)"
)
FUTURE_PROPOSAL_RE = re.compile(r"(?:后续|未来|下一步|拟检验|进一步检验|计划检验|值得进一步)")
NEGATION_QUALIFIER_RE = re.compile(
    r"(?:不能|无法|不足以|不能据此|并不|不可|未能|不意味着|不代表|不等于|不支持|尚无|未证实|并未)"
)
OVER_ATTRIBUTION_RE = re.compile(
    r"(?:几乎|基本|完全|全部|大部分|主要).{0,12}(?:来自|解释|驱动|归因|所致)"
    r"|(?:不依赖|独立于|排除了|并非仅?由).{0,18}(?:反转|ret5|暴露|所致)"
    r"|(?:证明|证实|确立).{0,15}(?:唯一|独立性|因果|完全消失|毫无预测力)",
    re.I,
)
MARKET_VS_STOCK_VOL_RE = re.compile(r"高波动(?:率)?(?:的)?(?:股票|个股|证券)")
MARKET_CONTEXT_RE = re.compile(r"市场|大盘|指数|状态|分期|日期|时段|时期|regime", re.I)
LOW_TURN_SIGN_FLIP_RE = re.compile(r"(?:low_?turn60|低换手).{0,18}负相关.{0,22}(?:偏向|暴露于|指向).{0,10}低换手", re.I)


@dataclass
class ResearchClaim:
    claim_id: str
    claim_type: str
    statement: str
    evidence_refs: list[str] = field(default_factory=list)
    confidence: str = "medium"
    scope: str = ""
    limitations: str = ""

    def canonical_digest(self) -> str:
        norm = {
            "claim_id": self.claim_id.strip(),
            "claim_type": self.claim_type.strip(),
            "statement": re.sub(r"\s+", "", self.statement.strip()),
            "evidence_refs": sorted(x.strip() for x in self.evidence_refs),
            "confidence": self.confidence.strip(),
            "scope": re.sub(r"\s+", "", self.scope.strip()),
            "limitations": re.sub(r"\s+", "", self.limitations.strip()),
        }
        return hashlib.sha256(json.dumps(norm, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def _is_conditional_or_hypothetical(claim: ResearchClaim, sentence: str) -> bool:
    """True when sentence is explicitly conditional, hypothetical, or a proposed future test."""
    if claim.claim_type in ("hypothesis", "conditional_assumption", "future_test"):
        return True
    if CONDITIONAL_PREFIX_RE.search(sentence):
        return True
    if FUTURE_PROPOSAL_RE.search(sentence) and ("是否" in sentence or "可检验" in sentence or "有待" in sentence):
        return True
    return False


def validate_structured_claims(
    claims: list[ResearchClaim],
    *,
    available_refs: set[str],
    signed_facts: dict[str, float] | None = None,
    stock_volatility_factor: bool = False,
) -> dict[str, Any]:
    """Validate structured claims with exact per-claim error localization and zero conditional false positives."""
    errors: list[dict[str, Any]] = []
    if not claims:
        return {
            "passed": False,
            "errors": [{"claim_id": "_global", "code": "EMPTY_CLAIMS", "message": "At least one structured claim is required."}],
        }

    seen_ids: set[str] = set()
    for c in claims:
        if c.claim_id in seen_ids:
            errors.append({"claim_id": c.claim_id, "code": "DUPLICATE_CLAIM_ID", "message": f"Duplicate claim_id {c.claim_id}."})
        seen_ids.add(c.claim_id)

        if c.claim_type not in CLAIM_TYPES:
            errors.append({
                "claim_id": c.claim_id,
                "code": "INVALID_CLAIM_TYPE",
                "message": f"claim_type '{c.claim_type}' not in {CLAIM_TYPES}.",
            })
        if c.confidence not in CONFIDENCE_LEVELS:
            errors.append({
                "claim_id": c.claim_id,
                "code": "INVALID_CONFIDENCE",
                "message": f"confidence '{c.confidence}' not in {CONFIDENCE_LEVELS}.",
            })
        text = c.statement.strip()
        if len(text) < 8:
            errors.append({
                "claim_id": c.claim_id,
                "code": "TOO_SHORT",
                "message": "Claim statement must be a clear complete thought (>= 8 chars); no rigid word-count padding required.",
            })
            continue

        # Evidence refs check (empirical/interpretation claims must cite valid receipt keys)
        bad_refs = [r for r in c.evidence_refs if r not in available_refs]
        if bad_refs:
            errors.append({
                "claim_id": c.claim_id,
                "code": "UNKNOWN_EVIDENCE_REF",
                "message": f"Unknown evidence_refs: {bad_refs}. Cite exact verified metric keys.",
            })
        if c.claim_type in ("empirical_fact", "mechanism_interpretation") and not c.evidence_refs:
            errors.append({
                "claim_id": c.claim_id,
                "code": "MISSING_EVIDENCE_REF",
                "message": f"{c.claim_type} must reference at least one verified evidence key (or downgrade to 'unknown'/'hypothesis').",
            })

        # Disallow hand-written ungrounded decimals/percentages in factual/interpretation prose
        plain = re.sub(r"[*_`]", "", text)
        if c.claim_type in ("empirical_fact", "mechanism_interpretation") and RAW_LITERAL_RE.search(plain):
            errors.append({
                "claim_id": c.claim_id,
                "code": "UNBOUND_NUMERIC_LITERAL",
                "message": "Do not hand-type decimals/percentages in claim prose; cite keys in evidence_refs so the report compiler inserts verified values.",
            })

        # Sentence-level semantic checks
        for sent in [s.strip() for s in re.split(r"[。！？；\n]+", plain) if s.strip()]:
            # 1. Over-attribution check: NEVER fires on conditional assumptions, hypotheses, future tests, or negated qualifiers!
            if not _is_conditional_or_hypothetical(c, sent) and not NEGATION_QUALIFIER_RE.search(sent):
                if OVER_ATTRIBUTION_RE.search(sent):
                    errors.append({
                        "claim_id": c.claim_id,
                        "code": "OVER_ATTRIBUTION",
                        "excerpt": sent[:80],
                        "message": "Residual comparisons cannot establish unique causal drivers or attribution shares; qualify uncertainty or tag as 'conditional_assumption'/'competing_explanation'.",
                    })

            # 2. Market volatility regime vs stock volatility confusion
            if MARKET_VS_STOCK_VOL_RE.search(sent) and (not stock_volatility_factor or MARKET_CONTEXT_RE.search(sent)):
                if not NEGATION_QUALIFIER_RE.search(sent):
                    errors.append({
                        "claim_id": c.claim_id,
                        "code": "REGIME_SCOPE_CONFUSION",
                        "excerpt": sent[:80],
                        "message": "Causal market volatility regimes partition trading DATES, not individual stocks.",
                    })

            # 3. low_turn60 sign inversion check
            if LOW_TURN_SIGN_FLIP_RE.search(sent) and not NEGATION_QUALIFIER_RE.search(sent):
                errors.append({
                    "claim_id": c.claim_id,
                    "code": "SIGN_INVERSION_LOW_TURN",
                    "excerpt": sent[:80],
                    "message": "Negative correlation with low_turn60 (-mean turnover) means higher factor scores correspond to HIGHER raw turnover, not lower.",
                })

            # 4. Contradictory claim of positive net return when signed 1x excess is negative
            if signed_facts and c.claim_type == "empirical_fact":
                ex1 = signed_facts.get("bt.excess_1x")
                if ex1 is not None and ex1 < 0 and re.search(r"费后.*(?:正超额|盈利|跑赢基准)|七项.*全(?:部)?通过", sent):
                    if not NEGATION_QUALIFIER_RE.search(sent):
                        errors.append({
                            "claim_id": c.claim_id,
                            "code": "FACT_CONTRADICTION",
                            "excerpt": sent[:80],
                            "message": f"Statement contradicts signed bt.excess_1x ({ex1:.4f} < 0).",
                        })

    # Require minimum coverage: at least one empirical_fact or unknown, and at least one limitation/competing_explanation
    types_present = {c.claim_type for c in claims}
    if not (types_present & {"empirical_fact", "unknown"}):
        errors.append({
            "claim_id": "_global",
            "code": "MISSING_EMPIRICAL_OR_UNKNOWN",
            "message": "Include at least one 'empirical_fact' (or 'unknown' if evidence is insufficient).",
        })
    if not (types_present & {"limitation", "competing_explanation", "unknown"}):
        errors.append({
            "claim_id": "_global",
            "code": "MISSING_CRITICAL_REFLECTION",
            "message": "Include at least one 'limitation', 'competing_explanation', or 'unknown' claim.",
        })

    return {
        "passed": len(errors) == 0,
        "error_count": len(errors),
        "affected_claim_ids": sorted({e["claim_id"] for e in errors}),
        "errors": errors,
    }


def compile_structured_report(
    *,
    title: str,
    question: str,
    method_summary: dict[str, Any],
    signed_facts: dict[str, float],
    gates: list[dict[str, Any]],
    claims: list[ResearchClaim],
    sample_protocol: str = "Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025",
    oracle_verdict: str = "VERIFIED",
) -> str:
    """Programmatically assemble final Markdown report: facts/tables by code, reasoning by claims."""
    passed_all = bool(gates) and all(g.get("passed") for g in gates)
    verdict_zh = "支持历史联合筛选条件" if passed_all else "拒绝历史联合筛选条件"

    lines = [
        f"# {title}",
        "",
        f"> **研究问题**：{question}",
        f"> **程序化判定**：{verdict_zh} · **独立公式核验**：`{oracle_verdict}` · **样本协议**：{sample_protocol}",
        "",
        "## 一、程序生成的封存方法与签名指标",
        "",
        f"- **主因子表达式**：`{method_summary.get('main_expr', '—')}`",
        f"- **反证表达式**：`{method_summary.get('challenge_expr', '—')}`",
        f"- **回看窗口 / 最小截面 / 成员口径**：{method_summary.get('lookback', '—')} 日 / {method_summary.get('min_names', '—')} 只 / {method_summary.get('history', 'current')}",
        "",
        "| 指标键 | 签名实测值 |",
        "|---|---:|",
    ]
    for k in sorted(signed_facts):
        v = signed_facts[k]
        disp = f"{v * 100:.2f}%" if any(tok in k for tok in ("excess_", "ann_return", "drawdown")) else f"{v:.5f}"
        lines.append(f"| `{k}` | {disp} |")

    if gates:
        lines.extend(["", "### 事前联合筛选门禁（程序核对）", ""])
        for g in gates:
            mark = "通过" if g.get("passed") else "未通过"
            rule_s = f"（`{g['rule']}`）" if g.get("rule") else ""
            lines.append(f"- **{g.get('label')}**：{mark}{rule_s}")

    # Dynamically render only claim categories actually present
    group_order = [
        ("hypothesis", "核心经济假设"),
        ("conditional_assumption", "条件性前提与机制设想"),
        ("empirical_fact", "实证观察（绑定签名证据）"),
        ("mechanism_interpretation", "经济机制解读"),
        ("competing_explanation", "竞争解释与反证分析"),
        ("limitation", "研究局限与风险边界"),
        ("unknown", "证据不足 / 明确标记未知项"),
        ("future_test", "下一步可证伪检验建议"),
    ]
    lines.extend(["", "## 二、结构化研究论断与经济分析", ""])
    for ctype, heading in group_order:
        subset = [c for c in claims if c.claim_type == ctype]
        if not subset:
            continue
        lines.append(f"### {heading}")
        lines.append("")
        for c in subset:
            refs = "、".join(f"`{r}`" for r in c.evidence_refs) if c.evidence_refs else "无直接数值绑定"
            lines.append(f"- **[{c.claim_id}]**（置信度：`{c.confidence}`）{c.statement}")
            meta_bits = [f"依据：{refs}"]
            if c.scope:
                meta_bits.append(f"适用范围：{c.scope}")
            if c.limitations:
                meta_bits.append(f"边界限制：{c.limitations}")
            lines.append(f"  - {' · '.join(meta_bits)}")
        lines.append("")

    return "\n".join(lines).strip() + "\n"


class RevisionController:
    """Diff-guarded claim revision controller preventing P05-P no-op interpret loops."""

    def __init__(self, *, max_revisions: int = 3):
        self.max_revisions = max_revisions
        self.prev_digests: dict[str, str] = {}
        self.error_repeat_counts: dict[tuple[str, str], int] = {}
        self.history: list[dict[str, Any]] = []

    def submit_patch(
        self,
        current_claims: dict[str, ResearchClaim],
        patch_claims: list[ResearchClaim],
        *,
        available_refs: set[str],
        signed_facts: dict[str, float] | None = None,
        stock_volatility_factor: bool = False,
    ) -> dict[str, Any]:
        # 1. Pre-review diff guard: compute exact changed claim IDs BEFORE burning a review cycle!
        changed_ids: list[str] = []
        updated = dict(current_claims)
        for c in patch_claims:
            d = c.canonical_digest()
            if self.prev_digests.get(c.claim_id) != d:
                changed_ids.append(c.claim_id)
                updated[c.claim_id] = c

        if not changed_ids and self.history:
            rec = {
                "round": len(self.history) + 1,
                "blocked_noop": True,
                "changed_ids": [],
                "strategy": "reject_noop_locally",
                "message": "No claim content changed relative to previous submission; blocked locally before review (0 LLM review cost).",
            }
            self.history.append(rec)
            return {
                "accepted": False,
                "blocked_noop": True,
                "changed_ids": [],
                "claims": updated,
                "strategy": "force_targeted_rewrite_or_mark_unknown",
                "validation": None,
            }

        # Commit new digests
        for cid in changed_ids:
            self.prev_digests[cid] = updated[cid].canonical_digest()

        val = validate_structured_claims(
            list(updated.values()),
            available_refs=available_refs,
            signed_facts=signed_facts,
            stock_volatility_factor=stock_volatility_factor,
        )

        # Escalation strategy when the same (claim_id, error_code) repeats
        escalations: list[dict[str, Any]] = []
        for err in val["errors"]:
            key = (err["claim_id"], err["code"])
            self.error_repeat_counts[key] = self.error_repeat_counts.get(key, 0) + 1
            cnt = self.error_repeat_counts[key]
            if cnt >= 2:
                escalations.append({
                    "claim_id": err["claim_id"],
                    "code": err["code"],
                    "repeats": cnt,
                    "action": "downgrade_claim_to_unknown_or_conditional" if cnt == 2 else "halt_revision_and_flag_unresolved",
                })

        exhausted = (not val["passed"]) and (len(self.history) + 1 >= self.max_revisions)
        rec = {
            "round": len(self.history) + 1,
            "blocked_noop": False,
            "changed_ids": sorted(changed_ids),
            "passed": val["passed"],
            "error_count": val["error_count"],
            "escalations": escalations,
            "exhausted": exhausted,
        }
        self.history.append(rec)
        return {
            "accepted": val["passed"],
            "blocked_noop": False,
            "changed_ids": sorted(changed_ids),
            "claims": updated,
            "validation": val,
            "escalations": escalations,
            "exhausted": exhausted,
        }


def benchmark_revision_engine() -> dict[str, Any]:
    """Independent offline revision benchmark (Section 6) comparing P05-P regex vs P05-Q structured claims."""
    available = {
        "main.mean_ic", "main.nw_t10", "main.partial_ic", "main.full_ic",
        "main.corr_low_turn60", "main.corr_vol10", "challenge.mean_ic", "challenge.nw_t10",
        "bt.excess_0x", "bt.excess_1x", "bt.excess_2x", "bt.turnover", "bt.ir",
    }
    signed = {
        "main.mean_ic": 0.03215, "main.nw_t10": 6.885, "main.full_ic": -0.00195,
        "main.corr_low_turn60": -0.0474, "bt.excess_0x": 0.012, "bt.excess_1x": -0.042, "bt.excess_2x": -0.0931,
    }

    # Test cases spanning P05-P failure modes + true positives (must catch) + true negatives (must NOT false-positive)
    cases = [
        {
            "id": "p05p_dispersion_conditional",
            "expect_first_pass": True,
            "description": "P05-P dispersion-p conditional hypothesis ('若波动主要来自噪声交易……') — P05-P false-positived 7 times!",
            "claims": [
                ResearchClaim("c1", "conditional_assumption", "若日内波动主要来自噪声交易与流动性冲击，则高离散个股更易出现过度反应与随后五日反转。", ["main.mean_ic"], "low", "经济假设前提"),
                ResearchClaim("c2", "empirical_fact", "主因子在全期展现正向截面预测能力，但在完整控制后残差信号转负且费后组合超额收益为负。", ["main.mean_ic", "main.full_ic", "bt.excess_1x"], "high", "历史样本"),
                ResearchClaim("c3", "limitation", "当前检验仅覆盖历史双周多头组合，未验证双向对冲与冲击成本。", ["bt.excess_1x", "bt.turnover"], "high", "组合实施"),
            ],
        },
        {
            "id": "p05p_over_attribution_factual",
            "expect_first_pass": False,
            "expected_error_code": "OVER_ATTRIBUTION",
            "expected_claim_id": "c2",
            "description": "Genuine factual over-attribution ('超额收益主要来自短期反转驱动') — MUST catch accurately and localize to c2.",
            "claims": [
                ResearchClaim("c1", "hypothesis", "预期高换手放大短期反转效应。", ["main.mean_ic"], "medium"),
                ResearchClaim("c2", "empirical_fact", "完整控制残差结果说明主因子预测能力主要来自短期反转驱动。", ["main.full_ic"], "high"),
                ResearchClaim("c3", "limitation", "未覆盖极端停牌冲击成本。", ["bt.excess_1x"], "high"),
            ],
            "repair_patch": [
                ResearchClaim("c2", "empirical_fact", "加入完整控制变量后主因子残差信号显著减弱，但不能据此归因或确立单一驱动机制。", ["main.full_ic"], "high"),
            ],
        },
        {
            "id": "p05p_overnight_contradiction",
            "expect_first_pass": False,
            "expected_error_code": "FACT_CONTRADICTION",
            "expected_claim_id": "c1",
            "description": "P05-P overnight-p style contradiction claiming 7 gates passed when bt.excess_1x < 0.",
            "claims": [
                ResearchClaim("c1", "empirical_fact", "该因子七项全部通过且费后获得显著正超额。", ["main.mean_ic", "bt.excess_1x"], "high"),
                ResearchClaim("c2", "limitation", "样本外稳健性仍待验证。", ["bt.excess_2x"], "medium"),
            ],
            "repair_patch": [
                ResearchClaim("c1", "empirical_fact", "该因子在标准及压力费率下年化超额均为负，未通过联合交易成本门禁。", ["main.mean_ic", "bt.excess_1x", "bt.excess_2x"], "high"),
            ],
        },
        {
            "id": "p05p_low_turn_sign_flip",
            "expect_first_pass": False,
            "expected_error_code": "SIGN_INVERSION_LOW_TURN",
            "expected_claim_id": "c1",
            "description": "P05-P/O recurring bug: misreading negative corr_low_turn60 as low-turnover tilt.",
            "claims": [
                ResearchClaim("c1", "empirical_fact", "主因子与 low_turn60 呈负相关，说明高分组合偏向低换手股票。", ["main.corr_low_turn60"], "high"),
                ResearchClaim("c2", "limitation", "未区分大盘与小盘风格差异。", ["bt.turnover"], "medium"),
            ],
            "repair_patch": [
                ResearchClaim("c1", "empirical_fact", "主因子与 low_turn60 呈负相关，意味着高分组合对应更高原始换手倾向。", ["main.corr_low_turn60"], "high"),
            ],
        },
        {
            "id": "p05p_unbound_decimal",
            "expect_first_pass": False,
            "expected_error_code": "UNBOUND_NUMERIC_LITERAL",
            "expected_claim_id": "c1",
            "description": "Hand-typed literal decimal in factual prose.",
            "claims": [
                ResearchClaim("c1", "empirical_fact", "主因子全期秩相关达到 0.03215 且表现稳定。", ["main.mean_ic"], "high"),
                ResearchClaim("c2", "limitation", "未检验高频交易成本。", ["bt.excess_1x"], "medium"),
            ],
            "repair_patch": [
                ResearchClaim("c1", "empirical_fact", "主因子全期秩相关显著为正，具体数值见程序绑定签名表。", ["main.mean_ic", "main.nw_t10"], "high"),
            ],
        },
        {
            "id": "p05p_unknown_allowed",
            "expect_first_pass": True,
            "description": "Explicit unknown claim with honest scope — MUST pass cleanly without false penalty.",
            "claims": [
                ResearchClaim("c1", "unknown", "由于缺乏盘口高频委托簿数据，当前无法区分日内离散源自私有信息吸收还是散户噪声。", [], "unknown", "机制识别边界"),
                ResearchClaim("c2", "future_test", "后续拟检验在排除涨跌停与公告日后该日内离散信号是否仍然保持方向一致。", ["main.mean_ic"], "low", "后续研究计划"),
            ],
        },
    ]

    first_pass_hits = 0
    true_neg_total = 0
    false_positives_on_valid = 0
    error_cases_total = 0
    localized_accurately = 0
    repairs_succeeded = 0
    noop_blocked_count = 0
    total_revision_attempts = 0
    effective_edits = 0

    case_results = []
    for tc in cases:
        ctrl = RevisionController(max_revisions=3)
        r1 = ctrl.submit_patch({}, tc["claims"], available_refs=available, signed_facts=signed)
        first_ok = r1["accepted"]
        if tc["expect_first_pass"]:
            true_neg_total += 1
            if first_ok:
                first_pass_hits += 1
            else:
                false_positives_on_valid += 1
            case_results.append({"id": tc["id"], "first_pass": first_ok, "expected": True, "errors": r1["validation"]["errors"]})
            continue

        error_cases_total += 1
        val_errs = r1["validation"]["errors"]
        hit_code = any(e["code"] == tc["expected_error_code"] and e["claim_id"] == tc["expected_claim_id"] for e in val_errs)
        if hit_code:
            localized_accurately += 1

        # Simulate P05-P no-op resend first -> must be blocked locally at 0 LLM cost!
        noop_res = ctrl.submit_patch(r1["claims"], [tc["claims"][0]], available_refs=available, signed_facts=signed)
        if noop_res["blocked_noop"]:
            noop_blocked_count += 1

        # Now submit targeted single-claim repair patch (other claims untouched!)
        total_revision_attempts += 1
        r2 = ctrl.submit_patch(r1["claims"], tc["repair_patch"], available_refs=available, signed_facts=signed)
        if r2["changed_ids"]:
            effective_edits += 1
        if r2["accepted"]:
            repairs_succeeded += 1

        case_results.append({
            "id": tc["id"],
            "first_pass": first_ok,
            "localized_accurately": hit_code,
            "noop_blocked_locally": noop_res["blocked_noop"],
            "repaired_pass": r2["accepted"],
            "changed_claim_ids": r2["changed_ids"],
        })

    return {
        "benchmark": "p05q_offline_revision_benchmark",
        "total_cases": len(cases),
        "metrics": {
            "valid_draft_first_pass_rate": round(first_pass_hits / max(1, true_neg_total), 4),
            "false_positive_damage_rate": round(false_positives_on_valid / max(1, true_neg_total), 4),
            "error_localization_accuracy": round(localized_accurately / max(1, error_cases_total), 4),
            "effective_edit_rate": round(effective_edits / max(1, total_revision_attempts), 4),
            "repair_success_rate": round(repairs_succeeded / max(1, error_cases_total), 4),
            "noop_resend_leak_rate": round(1.0 - noop_blocked_count / max(1, error_cases_total), 4),
            "offline_revision_cost_cny": 0.0,
        },
        "p05p_historical_comparison": {
            "p05p_normal_interpret_calls": 21,
            "p05p_effective_drafts": 8,
            "p05p_noop_calls": 13,
            "p05p_noop_rate": round(13 / 21, 4),
            "p05p_revision_completion_rate": 0.0,
        },
        "cases": case_results,
    }
