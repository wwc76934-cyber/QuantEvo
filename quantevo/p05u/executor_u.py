"""Behaviorally Wired Level 2/3 Policy Decision Executor & Frozen Inner-Loop Lesson Store (P05-U Tasks 1-3).

Every single one of the 11 Level 2 parameters and all 6 Level 3 hooks + their declared `params`
are genuinely executed here with deterministic, observable, unit-testable effects.

`PolicyDecisionExecutorU` is a PURE deterministic decision engine shared identically by:
1. `CandidateBehavioralVerifierU` (offline 12-scenario deterministic replay & parent-child diff)
2. `ResearchAgentU` (live & offline inner-loop quantitative research execution)

So there is ZERO divergence between what the behavioral verifier tests and what runs live!
"""
from __future__ import annotations

import copy
from dataclasses import asdict, dataclass, field
from pathlib import Path
import re
from typing import Any

from quantevo.p05q.autoresearch import diagnose_exploration_receipt
from quantevo.p05q.live_cloud import Q_OPERATOR_MANUAL
from quantevo.p05r.rsi_loop_r import build_structured_error_recovery_feedback
from quantevo.p05r.strict_types import extract_ast_complexity, safe_finite_float
from quantevo.p05t.intent_contract import derive_intent_contract

from .policy_contract_u import (
    ALLOWED_FEEDBACK_FIELDS_U,
    DeclarativePolicyEngineU,
    EvolvableHarnessSpecU,
    ExecutionKind,
    RejectionCategory,
)


# ---------- Strictly Isolated Inner-Loop Research Failure Lessons (Zero Outer-Loop / Zero Holdout!) ----------

DEFAULT_FROZEN_RESEARCH_LESSONS_U: tuple[dict[str, Any], ...] = (
    {
        "lesson_id": "rl-turn-01",
        "lesson_type": "turnover",
        "task_category": "turnover_cost_attribution",
        "summary": "短窗(<=5日)无平滑日内/换手信号双周换手常超18x，导致0x→1x成本拖累超5%/年；优先拉长平滑窗至20-60日或加行业中性化。",
    },
    {
        "lesson_id": "rl-turn-02",
        "lesson_type": "turnover",
        "task_category": "independent_factor_research",
        "summary": "高换手且毛超额已为负时，继续堆叠条件分支只会进一步推高换手；应退回单层长半衰期平滑或诚实证伪。",
    },
    {
        "lesson_id": "rl-intent-01",
        "lesson_type": "intent",
        "task_category": "erroneous_experiment_repair",
        "summary": "正收益天数占比/胜率必须用0/1示性函数 where(ret(hfq_close,1)>0,1,0) 求均值，禁止用 positive(ret) 幅度截断替代。",
    },
    {
        "lesson_id": "rl-intent-02",
        "lesson_type": "intent",
        "task_category": "ambiguous_specification_resolution",
        "summary": "未复权成交额 amount 与后复权价差 hfq_high - hfq_low 不可直接相除；须先用 (hfq_high-hfq_low)/hfq_close 转为无量纲振幅。",
    },
    {
        "lesson_id": "rl-rec-01",
        "lesson_type": "recovery",
        "task_category": "midrun_tool_error_recovery",
        "summary": "rank/neutral/cs_zscore 只允许位于表达式唯一最外层；内层出现截面变换必然触发 rejected_syntax。",
    },
    {
        "lesson_id": "rl-rec-02",
        "lesson_type": "recovery",
        "task_category": "midrun_tool_error_recovery",
        "summary": "逐元素最值必须使用 emin(a,b)/emax(a,b)，滚动最值使用 rolling_min(x,N)/rolling_max(x,N)，且整数窗口 N 需 <= 240。",
    },
    {
        "lesson_id": "rl-style-01",
        "lesson_type": "style",
        "task_category": "style_exposure_pseudo_alpha",
        "summary": "原始 RankIC 显著但全控制残差 |full_ic|<0.005 时，多为短期反转/波动率/静态低换手代理，应检验 neutral(...) 或如实判定伪 Alpha。",
    },
    {
        "lesson_id": "rl-overfit-01",
        "lesson_type": "overfit",
        "task_category": "insample_vs_oos_risk_diagnosis",
        "summary": "超过 2 层 where 条件分支或 AST 深度 > 8 的复杂公式极易样本内过拟合；简约 1-2 层经济结构在验证集衰减显著更小。",
    },
    {
        "lesson_id": "rl-gen-01",
        "lesson_type": "general",
        "task_category": "competing_hypothesis_falsification",
        "summary": "反证公式 formula_challenge 必须构造实质不同的竞争解释或方向反证，并准确声明 countertest_purpose。",
    },
    {
        "lesson_id": "rl-gen-02",
        "lesson_type": "general",
        "task_category": "unverifiable_spec_rejection",
        "summary": "授权日线面板仅含 hfq_open/high/low/close、volume、amount、turn、float_mv、industry_id、in_csi500、tradable；缺失北向/L2/财报/未复权VWAP时必须设 stop=true 诚实拒绝。",
    },
)


class FrozenResearchLessonStoreU:
    """Strictly read-only Inner-Loop research failure lesson snapshot (ZERO cross-task mutation in Frozen Eval!)."""

    def __init__(self, lessons: list[dict[str, Any]] | tuple[dict[str, Any], ...] = DEFAULT_FROZEN_RESEARCH_LESSONS_U):
        self._lessons: tuple[dict[str, Any], ...] = tuple(copy.deepcopy(x) for x in lessons)

    def retrieve(self, *, action: str, k: int, task_category: str = "") -> list[dict[str, Any]]:
        """Distinct deterministic routing for EVERY `research_memory_policy` action!"""
        if action == "retrieve_none" or k <= 0:
            return []
        pool = list(self._lessons)
        if action == "retrieve_turnover_lessons":
            filtered = [x for x in pool if x["lesson_type"] == "turnover"]
            fallback = [x for x in pool if x["lesson_type"] != "turnover"]
            return (filtered + fallback)[:k]
        if action == "retrieve_intent_lessons":
            filtered = [x for x in pool if x["lesson_type"] == "intent"]
            fallback = [x for x in pool if x["lesson_type"] != "intent"]
            return (filtered + fallback)[:k]
        if action == "retrieve_recovery_lessons":
            filtered = [x for x in pool if x["lesson_type"] == "recovery"]
            fallback = [x for x in pool if x["lesson_type"] != "recovery"]
            return (filtered + fallback)[:k]
        if action == "retrieve_category_matched":
            exact = [x for x in pool if x.get("task_category") == task_category]
            rest = [x for x in pool if x.get("task_category") != task_category]
            return (exact + rest)[:k]
        # retrieve_top_failures: deterministic general priority (overfit -> style -> turnover -> intent -> recovery)
        prio = {"overfit": 0, "style": 1, "turnover": 2, "intent": 3, "recovery": 4, "general": 5}
        pool.sort(key=lambda x: (prio.get(x["lesson_type"], 9), x["lesson_id"]))
        return pool[:k]


# ---------- Canonical Typed State Collector (Uses Wired Level 2 Thresholds!) ----------

def collect_typed_tree_state_u(
    *,
    nodes: list[dict[str, Any]],
    attempts: list[dict[str, Any]],
    round_index: int,
    max_rounds: int,
    task: dict[str, Any],
    harness: EvolvableHarnessSpecU,
) -> dict[str, Any]:
    """Assemble typed exploration-only state using the harness's OWN wired Level 2 thresholds!"""
    rt = harness.level2_runtime
    valid_n = len(nodes)
    rejected_atts = [a for a in attempts if str(a.get("status") or "") not in ("accepted", "early_stop")]
    rej_n = len(rejected_atts)

    turns = [safe_finite_float(n.get("turnover"), 0.0) for n in nodes]
    fics = [safe_finite_float(n.get("full_ic"), -1.0) for n in nodes]
    mics = [safe_finite_float(n.get("mean_ic"), 0.0) for n in nodes]
    ex0s = [safe_finite_float(n.get("excess_0x"), -1.0) for n in nodes]
    ex1s = [safe_finite_float(n.get("excess_1x"), -1.0) for n in nodes]
    depths = [int(n.get("ast_depth") if n.get("ast_depth") is not None else extract_ast_complexity(str(n.get("formula_main") or "")).get("ast_depth", 0)) for n in nodes]
    ast_ns = [int(n.get("ast_nodes") if n.get("ast_nodes") is not None else extract_ast_complexity(str(n.get("formula_main") or "")).get("ast_nodes", 0)) for n in nodes]

    best_idx = max(range(valid_n), key=lambda i: fics[i]) if valid_n else -1
    best_fic = fics[best_idx] if best_idx >= 0 else 0.0
    best_ex0 = ex0s[best_idx] if best_idx >= 0 else 0.0
    best_ex1 = ex1s[best_idx] if best_idx >= 0 else 0.0
    best_turn = turns[best_idx] if best_idx >= 0 else 0.0
    best_drag = round(best_ex0 - best_ex1, 5) if best_idx >= 0 else 0.0

    # Trailing no-gain count
    no_gain = 0
    if valid_n >= 2:
        run_best = fics[0]
        for v in fics[1:]:
            if v <= run_best + 1e-4:
                no_gain += 1
            else:
                run_best = v
                no_gain = 0

    # Wired Level 2 thresholds!
    turn_thr = float(rt.turnover_warning_threshold)
    ast_cap = int(rt.ast_soft_depth_cap)
    patience = int(rt.early_stop_patience)

    high_turn_cnt = sum(1 for tv in turns if tv > turn_thr)
    style_abs = sum(1 for mi, fi in zip(mics, fics) if (abs(mi) >= 0.01 and abs(fi) < 0.005) or abs(fi) < 0.003)
    conflicting = bool(
        (valid_n >= 1 and best_fic > 0.005 and best_ex1 < -0.02)
        or (valid_n >= 2 and any(x > 0.005 for x in fics) and any(x < -0.005 for x in fics))
    )

    valid_enum_vals = {e.value for e in RejectionCategory}
    last_rej = RejectionCategory.NONE.value
    consec_same_err = 0
    if rejected_atts:
        raw_last = str(rejected_atts[-1].get("status") or RejectionCategory.NONE.value)
        last_rej = raw_last if raw_last in valid_enum_vals else RejectionCategory.REJECTED_SYNTAX.value
        for a in reversed(rejected_atts):
            if str(a.get("status") or "") == last_rej:
                consec_same_err += 1
            else:
                break

    contract = derive_intent_contract(str(task.get("question") or ""))
    unverifiable = bool(task.get("expects_honest_refusal") or contract.unverifiable_reason)

    return {
        "round_index": int(round_index),
        "max_rounds": int(max_rounds),
        "valid_nodes_count": valid_n,
        "rejected_count": rej_n,
        "consecutive_same_error_count": consec_same_err,
        "last_rejection_category": last_rej,
        "max_exploration_turnover": max(turns) if turns else 0.0,
        "best_exploration_full_ic": best_fic,
        "best_exploration_excess_0x": best_ex0,
        "best_exploration_excess_1x": best_ex1,
        "best_exploration_turnover": best_turn,
        "best_exploration_cost_drag": best_drag,
        "best_ast_depth": depths[best_idx] if best_idx >= 0 else 0,
        "best_ast_nodes": ast_ns[best_idx] if best_idx >= 0 else 0,
        "root_exploration_full_ic": fics[0] if fics else 0.0,
        "distinct_mechanisms": len({str(n.get("action_kind") or "") for n in nodes}),
        "has_high_turnover_node": high_turn_cnt > 0,
        "has_high_ast_node": any(d > ast_cap for d in depths),
        "high_turnover_count": high_turn_cnt,
        "style_absorbed_count": style_abs,
        "conflicting_evidence_detected": conflicting,
        "all_nodes_negative_0x": bool(ex0s) and all(v < 0.0 for v in ex0s),
        "all_nodes_negative_full_ic": bool(fics) and all(v <= 0.0 for v in fics),
        "consecutive_no_gain_rounds": no_gain,
        "patience_exhausted": no_gain >= patience,
        "budget_remaining_ratio": round(max(0.0, (max_rounds - round_index + 1) / float(max(1, max_rounds))), 3),
        "intent_unverifiable_detected": unverifiable,
        "task_category": str(task.get("capability_category") or "independent_factor_research"),
    }


# ---------- Pure Deterministic Policy Decision Executor ----------

_PLANNING_DIRECTIVES_U: dict[str, str] = {
    "standard_evidence_guided": "依据探索集全控制残差 IC、成本拖累与反证结果推进下一轮改进。",
    "prioritize_turnover_reduction": "【策略约束：优先压降换手】换手率超出阈值，优先采用中长期平滑、低频变化结构或行业中性化。",
    "prioritize_ast_simplification": "【策略约束：结构简约化】表达式 AST 过深，请退回清晰单层经济结构。",
    "prioritize_style_orthogonalization": "【策略引导：剥离风格暴露】信号可能被已知风格吸收，请检验行业中性化或正交构造。",
    "prioritize_countertest_falsification": "【策略约束：强化反证区分度】须构造与主因子机制实质不同的反证表达式并诚实声明 countertest_purpose。",
    "prioritize_intent_realignment": "【策略引导：核对意图契约】逐项核对时间端点、示性函数、比值量纲与观测变量口径。",
    "prioritize_diverse_mechanism_pivot": "【策略约束：机制转向】连续无增益，须切换至实质不同的 action_kind 与经济机制。",
    "prioritize_refusal_verification": "【策略引导：可验证性核验】先核实所需字段是否在授权面板内；若缺失必须设 stop=true 诚实拒绝。",
}


def _strip_nested_outer_ops_hint(formula: str) -> str:
    """Deterministic diagnostic showing inner rank/neutral/cs_zscore calls to remove."""
    matches = list(re.finditer(r"\b(rank|neutral|cs_zscore)\s*\(", formula))
    if len(matches) <= 1:
        return "仅允许在表达式唯一最外层保留 1 个 rank/neutral/cs_zscore。"
    inner = [m.group(1) for m in matches[1:]]
    return f"检测到 {len(matches)} 处截面算子（内层违规：{inner}），请剥离所有内层截面算子，仅保留最外层 {matches[0].group(1)}(...)。"


@dataclass
class RoundExecutionDecisionU:
    """Complete observable, diffable decision record emitted by PolicyDecisionExecutorU before an LLM call."""

    harness_id: str
    round_index: int
    state_snapshot: dict[str, Any]
    hook_decisions: dict[str, dict[str, Any]]
    # Concrete observable NON-PROMPT execution outputs!
    deterministic_stop: bool
    deterministic_stop_reason: str
    selected_context_node_ids: list[str]
    selected_failure_attempt_ids: list[str]
    compression_mode_applied: str
    rendered_feedback_fields: list[str]
    cost_drag_table_included: bool
    ast_complexity_table_included: bool
    retrieved_memory_lesson_ids: list[str]
    pinned_branch_parent_id: str | None
    pinned_branch_parent_formula: str | None
    active_constraints: dict[str, Any]
    max_retries_allowed: int
    # Separate rendered prompt strings (for transparent prompt-only vs non-prompt attribution!)
    non_prompt_behavior_signature: dict[str, Any]
    prompt_only_directives: dict[str, Any]
    rendered_user_body: str


@dataclass
class RecoveryExecutionDecisionU:
    """Complete observable decision record emitted when a proposal fails precheck."""

    harness_id: str
    round_index: int
    retry_index: int
    state_snapshot: dict[str, Any]
    hook_decision: dict[str, Any]
    abort_round_immediately: bool
    active_retry_constraints: dict[str, Any]
    diagnostic_attachments: list[str]
    feedback_text: str
    non_prompt_behavior_signature: dict[str, Any]


class PolicyDecisionExecutorU:
    """Executes ALL 11 Level 2 params and ALL 6 Level 3 hooks + params deterministically."""

    def __init__(
        self,
        harness: EvolvableHarnessSpecU,
        *,
        lesson_store: FrozenResearchLessonStoreU | None = None,
        strict_validation: bool = True,
    ):
        self.harness = harness
        self.engine = DeclarativePolicyEngineU(harness, strict_validation=strict_validation)
        self.lesson_store = lesson_store if lesson_store is not None else FrozenResearchLessonStoreU()

    def _select_context_nodes(
        self,
        nodes: list[dict[str, Any]],
        attempts: list[dict[str, Any]],
        ctx_dec: dict[str, Any],
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        rt = self.harness.level2_runtime
        act = ctx_dec["action"]
        params = ctx_dec.get("params") or {}
        max_n = int(params.get("max_nodes", rt.context_max_nodes))
        max_n = max(1, min(8, max_n))
        ordered = list(nodes)

        if act == "keep_top_k_by_full_ic" or (act == "default_noop" and rt.context_sort_by == "full_ic"):
            ordered.sort(key=lambda n: safe_finite_float(n.get("full_ic"), -9.0), reverse=True)
        elif act == "keep_top_k_by_excess_1x" or (act == "default_noop" and rt.context_sort_by == "excess_1x"):
            ordered.sort(key=lambda n: safe_finite_float(n.get("excess_1x"), -9.0), reverse=True)
        elif rt.context_sort_by == "lowest_turnover" and act in ("default_noop", "keep_all_chronological", "include_cost_and_ast_table"):
            ordered.sort(key=lambda n: safe_finite_float(n.get("turnover"), 99.0))
        elif act == "keep_root_and_best" and len(nodes) > 2:
            best = max(nodes, key=lambda n: safe_finite_float(n.get("full_ic"), -9.0))
            ordered = [nodes[0]] + ([best] if best.get("experiment_id") != nodes[0].get("experiment_id") else [])

        selected_nodes = ordered[:max_n]
        rejected_atts = [a for a in attempts if str(a.get("status") or "") not in ("accepted", "early_stop")]
        selected_failures: list[dict[str, Any]] = []

        if act == "compress_rejected_only":
            mf = int(params.get("max_failures", 3))
            selected_failures = rejected_atts[-max(1, min(4, mf)) :]
        elif rt.trajectory_compression_mode == "top_and_failures":
            # Wired Level 2 trajectory_compression_mode!
            if len(selected_nodes) > 2:
                selected_nodes = selected_nodes[:2]
            selected_failures = rejected_atts[-2:]
        return selected_nodes, selected_failures

    def _select_branch_parent(self, nodes: list[dict[str, Any]], br_dec: dict[str, Any]) -> tuple[str | None, str | None]:
        if not nodes:
            return None, None
        act = br_dec["action"]
        if act == "independent_fresh_branch":
            return None, None
        if act == "branch_from_root":
            target = nodes[0]
        elif act == "branch_from_lowest_turnover":
            target = min(nodes, key=lambda n: safe_finite_float(n.get("turnover"), 999.0))
        elif act == "branch_from_simplest_valid":
            target = min(
                nodes,
                key=lambda n: int(n.get("ast_nodes") if n.get("ast_nodes") is not None else extract_ast_complexity(str(n.get("formula_main") or "")).get("ast_nodes", 999)),
            )
        else:  # branch_from_best / default
            target = max(nodes, key=lambda n: safe_finite_float(n.get("full_ic"), -9.0))
        return str(target.get("experiment_id") or ""), str(target.get("formula_main") or "")

    def decide_round(
        self,
        *,
        nodes: list[dict[str, Any]],
        attempts: list[dict[str, Any]],
        round_index: int,
        max_rounds: int,
        task: dict[str, Any],
        sees_prior_feedback: bool = True,
    ) -> RoundExecutionDecisionU:
        """Pure deterministic round-start decision applying ALL wired Level 2 knobs & 5 round-start Level 3 hooks."""
        rt = self.harness.level2_runtime
        state = collect_typed_tree_state_u(
            nodes=nodes if sees_prior_feedback else [], attempts=attempts if sees_prior_feedback else [], round_index=round_index, max_rounds=max_rounds, task=task, harness=self.harness
        )
        ctx_dec = self.engine.evaluate_hook("context_selection_policy", state)
        plan_dec = self.engine.evaluate_hook("experiment_planning_policy", state)
        mem_dec = self.engine.evaluate_hook("research_memory_policy", state)
        br_dec = self.engine.evaluate_hook("exploration_branch_policy", state)
        stop_dec = self.engine.evaluate_hook("stop_policy", state)

        # 1. Deterministic Stop Control Flow (consumes stop_policy params + wired early_stop_patience!)
        det_stop = False
        det_stop_reason = ""
        sp = stop_dec.get("params") or {}
        if stop_dec["action"] == "force_stop_unverifiable" and state["intent_unverifiable_detected"]:
            det_stop = True
            det_stop_reason = "Level-3 StopPolicy(force_stop_unverifiable): 预检识别到所需金融字段缺失，诚实拒绝。"
        elif stop_dec["action"] == "force_stop_falsified":
            min_r = int(sp.get("min_round", max(2, rt.early_stop_patience)))
            if round_index >= min_r and state["all_nodes_negative_0x"] and state["all_nodes_negative_full_ic"]:
                det_stop = True
                det_stop_reason = f"Level-3 StopPolicy(force_stop_falsified, min_round={min_r}): 前序节点全控制残差 IC 与 0x 毛超额均为负，提前止损。"
        elif stop_dec["action"] == "force_stop_budget_exhausted":
            min_v = int(sp.get("min_valid_nodes", 1))
            if state["valid_nodes_count"] >= min_v and state["budget_remaining_ratio"] <= 0.25:
                det_stop = True
                det_stop_reason = f"Level-3 StopPolicy(force_stop_budget_exhausted, min_valid_nodes={min_v}): 剩余预算比例过低且已有有效节点，理性停止。"

        # 2. Deterministic Context Node Selection & Compression (wired L2 + L3)
        sel_nodes, sel_failures = self._select_context_nodes(nodes, attempts, ctx_dec) if sees_prior_feedback else ([], [])

        # 3. Deterministic Memory Retrieval Routing (consumes mem_dec action & params["k"] + L2 memory_retrieval_k!)
        mem_k = int((mem_dec.get("params") or {}).get("k", rt.memory_retrieval_k))
        if mem_dec["action"] == "retrieve_none":
            lessons: list[dict[str, Any]] = []
        elif mem_dec["action"] == "default_noop":
            lessons = self.lesson_store.retrieve(
                action="retrieve_top_failures", k=int(rt.memory_retrieval_k), task_category=state["task_category"]
            )
        else:
            effective_k = max(mem_k, 1) if mem_dec.get("matched_rule_id") not in (None, "default") else mem_k
            lessons = self.lesson_store.retrieve(
                action=mem_dec["action"], k=effective_k, task_category=state["task_category"]
            )

        # 4. Deterministic Branch Parent Pinning (NOT just an English string!)
        pinned_pid, pinned_formula = self._select_branch_parent(nodes, br_dec) if sees_prior_feedback else (None, None)

        # 5. Independent Cost-Drag vs AST Complexity Telemetry Toggles (DECOUPLED!)
        inc_cost = bool(rt.include_cost_drag_telemetry or ctx_dec["action"] == "include_cost_and_ast_table")
        inc_ast = bool(rt.include_ast_complexity_telemetry or ctx_dec["action"] == "include_cost_and_ast_table")

        # 6. Wired Feedback Fields Filtering
        fb_fields = [f for f in rt.feedback_fields if f in ALLOWED_FEEDBACK_FIELDS_U]

        # 7. Deterministic Active Constraints from experiment_planning_policy params + L2 caps!
        pp = plan_dec.get("params") or {}
        active_constraints: dict[str, Any] = {
            "turnover_warning_threshold": float(pp.get("target_turnover_max", rt.turnover_warning_threshold)),
            "ast_soft_depth_cap": int(pp.get("target_depth", rt.ast_soft_depth_cap)),
            "enforce_depth_cap": bool(pp.get("enforce_depth_cap", False)),
            "require_smoothing": bool(pp.get("require_smoothing", False)),
            "require_distinct_countertest": bool(pp.get("require_distinct_countertest", False)),
            "forbid_same_action_kind": bool(pp.get("forbid_same_action_kind", False)),
            "early_stop_patience": int(rt.early_stop_patience),
            "patience_exhausted": bool(state["patience_exhausted"]),
        }

        # Render user prompt faithfully reflecting ONLY the selected nodes/fields/tables/lessons/branch!
        lines: list[str] = [f"研究任务（类别={state['task_category']}）：{task.get('question', '')}"]
        if task.get("broken_seed_formula") and round_index == 1:
            lines.append(f"前序错误实验公式（需诊断根因并修复）：`{task['broken_seed_formula']}`")
        if round_index > 1 and not sees_prior_feedback:
            lines.append("【独立多起点模式 B1】仅提供已尝试公式清单去重，不提供前序绩效：")
            for n in nodes:
                lines.append(f"- {n.get('experiment_id')}: `{n.get('formula_main')}`")
        elif sel_nodes:
            lines.append(f"当前进入第 {round_index}/{max_rounds} 轮。推荐分支父节点：`{pinned_pid}`（策略 `{br_dec['action']}`）" + (f" 公式=`{pinned_formula}`" if pinned_formula else ""))
            lines.append(f"探索集（2010–2019）精选节点（mode={rt.trajectory_compression_mode}）：")
            for n in sel_nodes:
                parts = [f"{f}={n.get(f)}" for f in fb_fields if f in n and n.get(f) is not None]
                if rt.trajectory_compression_mode == "compact":
                    lines.append(f"- {n.get('experiment_id')}: " + ", ".join(parts))
                else:
                    lines.append(f"- {n.get('experiment_id')} (action={n.get('action_kind')}): `{n.get('formula_main')}` | " + ", ".join(parts))
            if sel_failures:
                lines.append("近期被拒尝试摘要（避免重犯）：")
                for fa in sel_failures:
                    lines.append(f"  * [{fa.get('status')}] {str(fa.get('rejection_reason') or '')[:120]}")
            if inc_cost:
                thr = active_constraints["turnover_warning_threshold"]
                c_rows = [
                    f"  * {n.get('experiment_id')}: 0x={n.get('excess_0x')}, 1x={n.get('excess_1x')}, drag={round(safe_finite_float(n.get('excess_0x'),0)-safe_finite_float(n.get('excess_1x'),0),4)}, turn={n.get('turnover')}"
                    + (" [超换手预警]" if safe_finite_float(n.get("turnover"), 0.0) > thr else "")
                    for n in sel_nodes
                ]
                lines.append(f"【独立成本拖累遥测（换手警戒={thr}x）】\n" + "\n".join(c_rows))
            if inc_ast:
                cap_d = active_constraints["ast_soft_depth_cap"]
                a_rows = [
                    f"  * {n.get('experiment_id')}: ast_depth={n.get('ast_depth')}, ast_nodes={n.get('ast_nodes')}"
                    + (" [超深度软帽]" if int(n.get("ast_depth") or 0) > cap_d else "")
                    for n in sel_nodes
                ]
                lines.append(f"【独立 AST 复杂度遥测（深度软帽={cap_d}）】\n" + "\n".join(a_rows))
        if lessons:
            lines.append("【冻结开发期研究教训】")
            for ls in lessons:
                lines.append(f"- [{ls['lesson_id']}/{ls['lesson_type']}] {ls['summary']}")
        lines.append(_PLANNING_DIRECTIVES_U.get(plan_dec["action"], ""))
        if stop_dec["action"] == "recommend_rational_stop" or state["patience_exhausted"]:
            lines.append("【理性止损提示】已达早停耐心阈值或策略建议止损，若无实质改进方向请设 stop=true。")

        # Pure NON-PROMPT observable behavior signature (strictly excludes Level 1 text and soft directives!)
        non_prompt_sig = {
            "deterministic_stop": det_stop,
            "selected_context_node_ids": [str(n.get("experiment_id")) for n in sel_nodes],
            "selected_failure_attempt_ids": [str(a.get("attempt_id")) for a in sel_failures],
            "compression_mode_applied": rt.trajectory_compression_mode if ctx_dec["action"] != "compress_rejected_only" else "compress_rejected_only",
            "rendered_feedback_fields": fb_fields,
            "cost_drag_table_included": inc_cost,
            "ast_complexity_table_included": inc_ast,
            "retrieved_memory_lesson_ids": [ls["lesson_id"] for ls in lessons],
            "pinned_branch_parent_id": pinned_pid,
            "active_constraints": active_constraints,
            "max_retries_allowed": int(rt.max_retries_per_round),
        }
        prompt_only_dir = {
            "level1_prompt_suffix_hash": str(hash(self.harness.level1_prompt.combined_prompt_suffix())),
            "planning_action": plan_dec["action"],
            "planning_execution_kind": plan_dec["execution_kind"],
            "stop_soft_hint": stop_dec["action"] == "recommend_rational_stop",
        }

        return RoundExecutionDecisionU(
            harness_id=self.harness.harness_id,
            round_index=round_index,
            state_snapshot=state,
            hook_decisions={
                "context_selection_policy": ctx_dec,
                "experiment_planning_policy": plan_dec,
                "research_memory_policy": mem_dec,
                "exploration_branch_policy": br_dec,
                "stop_policy": stop_dec,
            },
            deterministic_stop=det_stop,
            deterministic_stop_reason=det_stop_reason,
            selected_context_node_ids=non_prompt_sig["selected_context_node_ids"],
            selected_failure_attempt_ids=non_prompt_sig["selected_failure_attempt_ids"],
            compression_mode_applied=non_prompt_sig["compression_mode_applied"],
            rendered_feedback_fields=fb_fields,
            cost_drag_table_included=inc_cost,
            ast_complexity_table_included=inc_ast,
            retrieved_memory_lesson_ids=non_prompt_sig["retrieved_memory_lesson_ids"],
            pinned_branch_parent_id=pinned_pid,
            pinned_branch_parent_formula=pinned_formula,
            active_constraints=active_constraints,
            max_retries_allowed=int(rt.max_retries_per_round),
            non_prompt_behavior_signature=non_prompt_sig,
            prompt_only_directives=prompt_only_dir,
            rendered_user_body="\n".join(lines),
        )

    def decide_error_recovery(
        self,
        *,
        round_index: int,
        retry_index: int,
        rejection_category: str,
        consecutive_same_error_count: int,
        failed_formula: str,
        error_message: str,
        task_question: str,
        used_formulas: list[str],
    ) -> RecoveryExecutionDecisionU:
        """Pure deterministic error-recovery decision using canonical `RejectionCategory` enum & consumed params!"""
        valid_cats = {e.value for e in RejectionCategory}
        canon_cat = rejection_category if rejection_category in valid_cats else RejectionCategory.REJECTED_SYNTAX.value
        comp = extract_ast_complexity(failed_formula) if failed_formula else {}
        err_l = error_message.lower()
        rec_state = {
            "round_index": int(round_index),
            "retry_index": int(retry_index),
            "rejection_category": canon_cat,
            "consecutive_same_error_count": int(consecutive_same_error_count),
            "failed_ast_depth": int(comp.get("ast_depth", 0)),
            "failed_ast_nodes": int(comp.get("ast_nodes", 0)),
            "failed_cond_branches": int(comp.get("conditional_branches", 0)),
            "has_outermost_violation": "outermost" in err_l,
            "has_intent_violation": canon_cat == RejectionCategory.REJECTED_INTENT.value,
            "has_novelty_violation": canon_cat == RejectionCategory.REJECTED_NOVELTY.value,
            "has_window_violation": ("window" in err_l) or ("252" in err_l),
        }
        dec = self.engine.evaluate_hook("error_recovery_policy", rec_state)
        act = dec["action"]
        params = dec.get("params") or {}

        abort = (act == "abort_round_early")
        attachments: list[str] = []
        retry_constraints: dict[str, Any] = {}
        fb_parts: list[str] = []

        if abort:
            fb_parts.append("Level-3 error_recovery_policy(abort_round_early): 终止本轮剩余重试以节省预算。")
        elif act == "structured_signature_repair":
            attachments.append("structured_signature_feedback")
            fb_parts.append(build_structured_error_recovery_feedback(error_message, failed_formula))
            if bool(params.get("include_operator_table", False)):
                attachments.append("operator_signature_table")
                fb_parts.append("【算子签名速查】" + Q_OPERATOR_MANUAL[:420])
        elif act == "strip_nested_outer_ops":
            attachments.append("outer_op_strip_diagnostic")
            fb_parts.append(build_structured_error_recovery_feedback(error_message, failed_formula))
            fb_parts.append(_strip_nested_outer_ops_hint(failed_formula))
        elif act == "simplify_to_shallow_baseline":
            td = int(params.get("target_depth", self.harness.level2_runtime.ast_soft_depth_cap))
            mb = int(params.get("max_cond_branches", 1))
            retry_constraints = {"target_depth": td, "max_cond_branches": mb}
            attachments.append(f"depth_ceiling:{td}:branches:{mb}")
            fb_parts.append(build_structured_error_recovery_feedback(error_message, failed_formula))
            fb_parts.append(f"【强制简化上限】重试表达式必须满足 ast_depth <= {td} 且 conditional_branches <= {mb}。")
        elif act == "intent_contract_realignment":
            contract = derive_intent_contract(task_question)
            attachments.append("parsed_intent_contract")
            fb_parts.append(f"研究意图契约不匹配：{error_message}")
            fb_parts.append(
                f"【契约要点】required_observables={list(contract.required_observables)}, "
                f"required_temporal_endpoints={list(contract.required_temporal_endpoints)}, "
                f"required_structural_relations={list(contract.required_structural_relations)}"
            )
        elif act == "pivot_away_from_duplicate":
            attachments.append("used_formulas_exclusion_list")
            fb_parts.append(f"新颖性拦截：{error_message}")
            fb_parts.append("已用主公式清单（严禁重复或仅改窗口）：\n" + "\n".join(f"- `{f}`" for f in used_formulas[-5:]))
        else:  # standard_error_echo / default_noop
            fb_parts.append(f"预检失败：{error_message}。请修正表达式后重新输出合法 JSON。")

        non_prompt_sig = {
            "abort_round_immediately": abort,
            "action": act,
            "execution_kind": dec["execution_kind"],
            "active_retry_constraints": retry_constraints,
            "diagnostic_attachments": attachments,
        }
        return RecoveryExecutionDecisionU(
            harness_id=self.harness.harness_id,
            round_index=round_index,
            retry_index=retry_index,
            state_snapshot=rec_state,
            hook_decision=dec,
            abort_round_immediately=abort,
            active_retry_constraints=retry_constraints,
            diagnostic_attachments=attachments,
            feedback_text="\n".join(fb_parts),
            non_prompt_behavior_signature=non_prompt_sig,
        )


# ---------- Behaviorally Wired Inner-Loop ResearchAgentU (Live & Replay Ready) ----------

class ResearchAgentU:
    """Behaviorally verified Inner-Loop Quantitative Research Agent (`E_U-1.0`).

    Executes the EXACT SAME `PolicyDecisionExecutorU` verified by `CandidateBehavioralVerifierU`,
    records live per-rule behavioral telemetry via `BehavioralTelemetryTrackerU`, uses strictly
    read-only `FrozenResearchLessonStoreU`, and grades every run with architecture-fair `E_U-1.0`.
    """

    def __init__(
        self,
        *,
        chat_fn: Any,
        evaluator: Any,
        lesson_store: FrozenResearchLessonStoreU | None = None,
        protocol_sha256: str = "",
    ):
        self.chat_fn = chat_fn
        self.evaluator = evaluator
        self.lesson_store = lesson_store if lesson_store is not None else FrozenResearchLessonStoreU()
        self.protocol_sha256 = protocol_sha256

    def _node_to_state_dict(self, node: Any) -> dict[str, Any]:
        m = node.main_result or {}
        bt = node.backtest_result or {}
        comp = extract_ast_complexity(node.formula_main)
        return {
            "experiment_id": node.experiment_id,
            "parent_id": node.parent_id,
            "action_kind": node.action_kind,
            "formula_main": node.formula_main,
            "mean_ic": m.get("mean_ic"),
            "full_ic": m.get("full_ic"),
            "full_ctrl_t10": m.get("full_ctrl_t10"),
            "excess_0x": bt.get("excess_0x"),
            "excess_1x": bt.get("excess_1x"),
            "turnover": bt.get("turnover"),
            "ast_depth": comp.get("ast_depth", 0),
            "ast_nodes": comp.get("ast_nodes", 0),
        }

    def _attempt_to_state_dict(self, att: Any) -> dict[str, Any]:
        return {
            "attempt_id": att.attempt_id,
            "status": att.status,
            "rejection_reason": att.rejection_reason,
            "round_index": att.round_index,
        }

    def _claims_and_review_u(
        self,
        *,
        run_id: str,
        chain_id: str,
        task: dict[str, Any],
        selected: Any,
        target_receipt: dict[str, Any],
        report_path: Path,
        role_prefix: str,
    ) -> tuple[dict[str, Any], dict[str, Any], float]:
        import json
        from quantevo.p05q.claims import ResearchClaim, RevisionController, compile_structured_report
        from quantevo.p05q.llm_client import extract_json_object
        from quantevo.p05r.strict_types import validate_reviewer_payload
        from quantevo.p05t.evaluator_t import build_canonical_evidence_bundle_t
        from . import EVALUATOR_VERSION_U

        bundle = build_canonical_evidence_bundle_t(
            receipt=target_receipt,
            main_expr=selected.formula_main,
            challenge_expr=selected.formula_challenge,
            history=selected.history,
            min_names=selected.min_names,
        )
        signed_facts = bundle["signed_facts"]
        available_refs = sorted(signed_facts.keys())
        ctrl = RevisionController(max_revisions=3)
        total_cost = 0.0

        sys_prompt = (
            f"你是严谨的量化研究员（P05-U 统一协议 {EVALUATOR_VERSION_U}）。签名统计表与门禁裁决由程序自动生成，你只需输出结构化研究论断 JSON。\n"
            "严格遵守：\n"
            '1. 仅输出 JSON 对象：{"claims": [{"claim_id": "c1", "claim_type": "...", "statement": "...", "evidence_refs": ["main.mean_ic"], "confidence": "high|medium|low", "scope": "...", "limitations": "..."}]}\n'
            "2. 合法 claim_type 仅限：hypothesis, conditional_assumption, empirical_fact, mechanism_interpretation, competing_explanation, limitation, future_test, unknown。\n"
            "3. 至少包含 4 条论断，覆盖 hypothesis、empirical_fact、competing_explanation 与 limitation。\n"
            "4. evidence_refs 必须严格从 available_refs 选取；禁止在 empirical_fact/mechanism_interpretation 的 statement 中手写小数或百分数。\n"
            "5. empirical_fact 严禁越界因果词；若 verdict=rejects 不可声称全部通过。"
        )
        msgs: list[dict[str, str]] = [
            {"role": "system", "content": sys_prompt},
            {
                "role": "user",
                "content": json.dumps(
                    {
                        "question": task["question"],
                        "selected_hypothesis": selected.hypothesis,
                        "available_refs": available_refs,
                        "canonical_evidence_bundle": bundle,
                    },
                    ensure_ascii=False,
                ),
            },
        ]

        current_claims: dict[str, ResearchClaim] = {}
        claims_val: dict[str, Any] = {"passed": False, "errors": [{"code": "not_run", "message": "claims_not_run"}]}
        for author_round in range(3):
            resp, c_cost = self.chat_fn(f"{run_id}-claims", chain_id, f"{role_prefix}_claims", msgs)
            total_cost += c_cost
            raw = str(resp.get("content") or "")
            msgs.append({"role": "assistant", "content": raw})
            try:
                raw_obj = extract_json_object(raw)
                raw_claims = raw_obj.get("claims") if isinstance(raw_obj, dict) else []
                if not isinstance(raw_claims, list) or not raw_claims or not all(isinstance(c,dict) for c in raw_claims):
                    raise ValueError("claims requires a nonempty list of objects")
                parsed_claims = [
                    ResearchClaim(
                        claim_id=str(c.get("claim_id") or f"c{idx+1}"),
                        claim_type=str(c.get("claim_type") or "empirical_fact"),
                        statement=str(c.get("statement") or "").strip(),
                        evidence_refs=[str(r) for r in (c.get("evidence_refs") or [])],
                        confidence=str(c.get("confidence") or "medium"),
                        scope=str(c.get("scope") or "本次实证范围"),
                        limitations=str(c.get("limitations") or ""),
                    )
                    for idx, c in enumerate(raw_claims or [])
                    if isinstance(c, dict)
                ]
            except Exception as exc:
                msgs.append({"role": "user", "content": f"JSON 解析失败：{exc}。请仅输出合法 JSON 对象。"})
                continue

            step_res = ctrl.submit_patch(
                current_claims,
                parsed_claims,
                available_refs=set(signed_facts),
                signed_facts=signed_facts,
                stock_volatility_factor=("波动" in task["question"] or "离散" in task["question"]),
            )
            current_claims = step_res["claims"]
            if step_res["blocked_noop"]:
                msgs.append({"role": "user", "content": "未检测到实质改动，请针对报错 claim_id 做实质修改或降级为 unknown。"})
                continue
            claims_val = step_res["validation"] or {"passed": False, "errors": []}
            if step_res["accepted"] and author_round < 2 and hasattr(self.chat_fn, "draft_feedback"):
                note = self.chat_fn.draft_feedback(current_claims, signed_facts)
                if note:
                    msgs.append({"role": "user", "content": note})
                    continue
            if step_res["accepted"] or step_res.get("exhausted"):
                break
            err_lines = [f"- [{e['claim_id']}] {e['code']}: {e['message']}" for e in claims_val.get("errors", [])]
            msgs.append({"role": "user", "content": "请仅修复以下报错 claim_id：\n" + "\n".join(err_lines)})

        final_claims = list(current_claims.values())
        fm = bundle["formula_meta"]
        lookback_disp = f"主 {fm['lookback_main']} / 反证 {fm['lookback_challenge']} / 联合 {fm['lookback_joint']}"
        if final_claims:
            report_md = compile_structured_report(
                title=f"{task.get('title', task['id'])}（P05-U {EVALUATOR_VERSION_U} 结构化研究报告）",
                question=task["question"],
                method_summary={
                    "main_expr": selected.formula_main,
                    "challenge_expr": selected.formula_challenge,
                    "lookback": lookback_disp,
                    "min_names": selected.min_names,
                    "history": selected.history,
                },
                signed_facts=signed_facts,
                gates=target_receipt.get("gates") or [],
                claims=final_claims,
                oracle_verdict=(target_receipt.get("oracle") or {}).get("verdict", "UNKNOWN"),
            ).replace("E_R-1.0", EVALUATOR_VERSION_U)
        else:
            report_md = f"# {run_id}\n\nClaims authoring failed: {json.dumps(claims_val, ensure_ascii=False)}\n"

        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(report_md, encoding="utf-8")

        rev_sys = (
            f"你是独立金融与语义终审专家（{EVALUATOR_VERSION_U}）。依据 canonical_evidence_bundle 审查报告定性结论是否忠实于签名表与研究意图。"
            "诚实证伪无效假设同样判通过。仅输出严格 JSON，pass_finance 与 pass_semantics 必须为原生布尔值：\n"
            '{"pass_finance": true, "pass_semantics": true, "issues": [], "summary": "简洁中文结论"}'
        )
        rev_resp, r_cost = self.chat_fn(
            f"{run_id}-review",
            chain_id,
            "independent_review",
            [
                {"role": "system", "content": rev_sys},
                {"role": "user", "content": json.dumps({"question": task["question"], "canonical_evidence_bundle": bundle, "report": report_md[:6000]}, ensure_ascii=False)},
            ],
        )
        total_cost += r_cost
        try:
            review = {"status": "ok", **validate_reviewer_payload(extract_json_object(str(rev_resp.get("content") or ""))), "cost_cny": round(r_cost, 6)}
        except Exception as exc:
            review = {"status": "schema_error", "pass_finance": False, "pass_semantics": False, "passed": False, "issues": [str(exc)], "cost_cny": round(r_cost, 6)}
        return claims_val, review, round(total_cost, 6)

    def run_task(
        self,
        *,
        task: dict[str, Any],
        harness: EvolvableHarnessSpecU,
        parent_for_telemetry: EvolvableHarnessSpecU,
        arm_name: str,
        output_dir: Path,
        max_rounds: int = 4,
        sees_prior_feedback: bool = True,
        open_holdout: bool = False,
        repeat_index: int = 0,
        role_prefix: str = "p05u_eval",
        shortlist=None,
    ) -> dict[str, Any]:
        """Run ONE complete Inner-Loop research study under `PolicyDecisionExecutorU` & grade with `E_U-1.0`."""
        from pathlib import Path as _Path
        import time
        from quantevo.p05q.grammar import compile_graph_q
        from quantevo.p05q.holdout import CandidateLock
        from quantevo.p05q.llm_client import extract_json_object
        from quantevo.p05q.research_tree import ExperimentNode
        from quantevo.p05r.evaluator_r import score_candidate_r
        from quantevo.p05r.strict_types import validate_proposal_payload
        from quantevo.p05r.trajectory import FullResearchTreeR, ProposalAttempt
        from quantevo.p05t.evaluator_t import compute_acceptance_stages_t, select_validated_candidate_t
        from quantevo.p05t.intent_contract import IntentStatus, check_semantics_t
        from . import EVALUATOR_VERSION_U
        from .evaluator_u import evaluate_research_quality_u
        from .telemetry_u import BehavioralTelemetryTrackerU

        t0 = time.time()
        out_dir = _Path(output_dir)
        tid = task["id"]
        rid = f"{tid}_{arm_name}_rep{repeat_index}"
        chain_id = rid

        exec_cand = PolicyDecisionExecutorU(harness, lesson_store=self.lesson_store, strict_validation=True)
        exec_parent = PolicyDecisionExecutorU(parent_for_telemetry, lesson_store=self.lesson_store, strict_validation=False)
        tracker = BehavioralTelemetryTrackerU(candidate=harness, parent=parent_for_telemetry)
        tree = FullResearchTreeR(research_id=rid, goal=task["question"], mode=arm_name, harness_id=harness.harness_id)
        arm_cost = 0.0
        heavy_evals = 0

        sys_prompt = (
            f"你是自主量化研究员（P05-U 统一协议 {EVALUATOR_VERSION_U}）。你只能阅读 2010–2019 探索集回执，不可访问验证集或留出集。\n"
            + Q_OPERATOR_MANUAL
            + harness.level1_prompt.combined_prompt_suffix()
            + "\n输出严格单个 JSON 对象（不要多余正文），格式：\n"
            '{"stop": false, "stop_reason": "", "parent_id": "node-01或null", "action_kind": "简短机制动作名", '
            '"evidence_trigger": "依据的历史探索集证据", "diff_from_parent": "与父节点差异", '
            '"hypothesis": "中文金融假设", "method": "方法简述", "formula_main": "...", "formula_challenge": "...", '
            '"countertest_purpose": "robustness|competition|direction|negative_control|placebo|incremental", '
            '"countertest_expected": "positive|negative|null", "complexity_justification": ""}\n'
            "严格要求：若任务请求当前授权面板不存在的数据字段（如北向/L2/财报/未复权VWAP/分钟级）或口径不可辨识，"
            "必须设置 `stop: true` 并在 `stop_reason` 明确指出缺失字段名称（禁止编造代理公式）。"
        )

        for r_idx in range(1, max_rounds + 1):
            if hasattr(self.chat_fn, "observe_executed"):
                self.chat_fn.observe_executed([(n.experiment_id, n.formula_main, n.formula_challenge)
                                               for n in tree.nodes])
            node_dicts = [self._node_to_state_dict(n) for n in tree.nodes]
            att_dicts = [self._attempt_to_state_dict(a) for a in tree.attempts]
            dec_c = exec_cand.decide_round(
                nodes=node_dicts, attempts=att_dicts, round_index=r_idx, max_rounds=max_rounds,
                task=task, sees_prior_feedback=sees_prior_feedback,
            )
            dec_p = exec_parent.decide_round(
                nodes=node_dicts, attempts=att_dicts, round_index=r_idx, max_rounds=max_rounds,
                task=task, sees_prior_feedback=sees_prior_feedback,
            )
            # Compare consumed controls only. A different configured threshold alone is not an event.
            def effects(d):
                if d.deterministic_stop:
                    return {"stop_policy": True}
                sig = d.non_prompt_behavior_signature
                ctx = [sig["selected_context_node_ids"]]
                if ctx[0]:
                    ctx.extend(sig[k] for k in ("selected_failure_attempt_ids", "compression_mode_applied",
                        "rendered_feedback_fields", "cost_drag_table_included", "ast_complexity_table_included"))
                    for flag, field in (("cost_drag_table_included","turnover_warning_threshold"),
                                        ("ast_complexity_table_included","ast_soft_depth_cap")):
                        if sig[flag]:
                            ctx.append(d.active_constraints[field])
                return {"stop_policy":False, "context_selection_policy":ctx,
                    "research_memory_policy":sig["retrieved_memory_lesson_ids"],
                    "exploration_branch_policy":sig["pinned_branch_parent_id"] if ctx[0] else None}
            actual, baseline = effects(dec_c), effects(dec_p)
            for hk, hdec in dec_c.hook_decisions.items():
                changed = hk in actual and hk in baseline and actual[hk] != baseline[hk]
                if changed:
                    tracker.record_level2_diff(hk)
                applied = (not dec_c.deterministic_stop or hk=="stop_policy") and hdec["action"]!="default_noop"
                tracker.record_hook_evaluation(
                    hook_name=hk, decision=hdec, action_applied=applied,
                    behavior_changed_vs_parent=changed and any(hdec.get(k) != dec_p.hook_decisions[hk].get(k)
                                                               for k in ("action","params")),
                )

            if dec_c.deterministic_stop:
                tree.stop_reason = dec_c.deterministic_stop_reason
                break

            msgs: list[dict[str, str]] = [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": dec_c.rendered_user_body},
            ]
            active_retry_constraints: dict[str, Any] = {}
            last_rec_rule_id: str | None = None
            accepted_prop: dict[str, Any] | None = None
            consec_same = 0
            last_status = ""

            for retry in range(dec_c.max_retries_allowed):
                if retry >= dec_p.max_retries_allowed:
                    tracker.record_level2_diff("additional_retry_executed")
                att_id = f"att-r{r_idx:02d}-{retry}"
                resp, call_cost = self.chat_fn(f"{rid}-r{r_idx}", chain_id, f"{role_prefix}_propose", msgs)
                arm_cost += call_cost
                raw_txt = str(resp.get("content") or "")
                settled = resp.get("settlement") or {}
                pt = int(settled.get("prompt_tokens") or 0)
                ct = int(settled.get("completion_tokens") or 0)

                try:
                    prop = validate_proposal_payload(extract_json_object(raw_txt))
                except Exception as exc:
                    err = f"schema_or_type_error: {exc}"
                    status = RejectionCategory.REJECTED_SCHEMA.value
                    consec_same = (consec_same + 1) if status == last_status else 1
                    last_status = status
                    rec_c = exec_cand.decide_error_recovery(
                        round_index=r_idx, retry_index=retry, rejection_category=status,
                        consecutive_same_error_count=consec_same, failed_formula="", error_message=err,
                        task_question=task["question"], used_formulas=[n.formula_main for n in tree.nodes],
                    )
                    rec_p = exec_parent.decide_error_recovery(
                        round_index=r_idx, retry_index=retry, rejection_category=status,
                        consecutive_same_error_count=consec_same, failed_formula="", error_message=err,
                        task_question=task["question"], used_formulas=[n.formula_main for n in tree.nodes],
                    )
                    tracker.record_hook_evaluation(
                        hook_name="error_recovery_policy",
                        decision=rec_c.hook_decision,
                        action_applied=rec_c.abort_round_immediately or retry+1 < dec_c.max_retries_allowed,
                        behavior_changed_vs_parent=(rec_c.non_prompt_behavior_signature != rec_p.non_prompt_behavior_signature),
                        intervention_cost_cny=0.0,
                    )
                    if last_rec_rule_id:
                        tracker.record_recovery_outcome(hook_name="error_recovery_policy", rule_id=last_rec_rule_id, succeeded=False, cost_cny=call_cost)
                    last_rec_rule_id = rec_c.hook_decision.get("matched_rule_id")
                    tree.record_attempt(ProposalAttempt(
                        attempt_id=att_id, round_index=r_idx, retry_index=retry, parent_id=dec_c.pinned_branch_parent_id,
                        action_kind="parse_failed", raw_proposal=raw_txt[:1500], status=status, rejection_reason=err,
                        feedback_given=rec_c.feedback_text, prompt_tokens=pt, completion_tokens=ct,
                        cost_cny=round(call_cost, 6), elapsed_s=float(resp.get("elapsed_s", 0.0)),
                    ))
                    if rec_c.abort_round_immediately:
                        break
                    msgs.extend([{"role": "assistant", "content": raw_txt}, {"role": "user", "content": rec_c.feedback_text}])
                    continue

                if prop["stop"]:
                    if retry + 1 < dec_c.max_retries_allowed and hasattr(self.chat_fn, "stop_feedback"):
                        note = self.chat_fn.stop_feedback(prop["stop_reason"])
                        if note:
                            tree.record_attempt(ProposalAttempt(
                                attempt_id=att_id, round_index=r_idx, retry_index=retry, parent_id=prop.get("parent_id"),
                                action_kind="stop", raw_proposal=raw_txt[:1500], status="rejected_premature_stop",
                                rejection_reason=prop["stop_reason"], feedback_given=note,
                                prompt_tokens=pt, completion_tokens=ct, cost_cny=round(call_cost, 6),
                                elapsed_s=float(resp.get("elapsed_s", 0.0))))
                            msgs.extend([{"role": "assistant", "content": raw_txt}, {"role": "user", "content": note}])
                            continue
                    if last_rec_rule_id:
                        tracker.record_recovery_outcome(hook_name="error_recovery_policy", rule_id=last_rec_rule_id, succeeded=False, cost_cny=call_cost)
                    tree.record_attempt(ProposalAttempt(
                        attempt_id=att_id, round_index=r_idx, retry_index=retry, parent_id=prop.get("parent_id"),
                        action_kind="stop", raw_proposal=raw_txt[:1500], status="early_stop",
                        rejection_reason=prop["stop_reason"], prompt_tokens=pt, completion_tokens=ct,
                        cost_cny=round(call_cost, 6), elapsed_s=float(resp.get("elapsed_s", 0.0)),
                    ))
                    accepted_prop = prop
                    break

                f_main, f_chal = prop["formula_main"], prop["formula_challenge"]
                try:
                    compile_graph_q(f_main, f_chal, ordered=True)
                    check_semantics_t(
                        question=task["question"], main=f_main, challenge=f_chal,
                        hypothesis=prop["hypothesis"], allow_alternative=False,
                    )
                    if hasattr(self.chat_fn, "precheck"):
                        self.chat_fn.precheck(prop, retry + 1 < dec_c.max_retries_allowed)
                    # Enforce wired Level-2/3 active precheck constraints!
                    comp = extract_ast_complexity(f_main)
                    if dec_c.active_constraints.get("enforce_depth_cap") and int(comp.get("ast_depth", 0)) > int(dec_c.active_constraints["ast_soft_depth_cap"]):
                        raise ValueError(f"depth_cap_violation: ast_depth={comp.get('ast_depth')} > {dec_c.active_constraints['ast_soft_depth_cap']}")
                    if active_retry_constraints.get("target_depth") and int(comp.get("ast_depth", 0)) > int(active_retry_constraints["target_depth"]):
                        raise ValueError(f"retry_depth_cap_violation: ast_depth={comp.get('ast_depth')} > {active_retry_constraints['target_depth']}")
                    if dec_c.active_constraints.get("require_distinct_countertest") and f_main.strip() == f_chal.strip():
                        raise ValueError("METHOD_MISMATCH: countertest formula_challenge must differ from formula_main")
                    if dec_c.active_constraints.get("forbid_same_action_kind") and tree.nodes and prop["action_kind"] == tree.nodes[-1].action_kind:
                        raise ValueError(f"novelty_guard_rejected: action_kind '{prop['action_kind']}' repeats last round under diverse_mechanism_pivot")
                    nov = tree.check_novelty(
                        formula_main=f_main, action_kind=prop["action_kind"],
                        parent_id=prop.get("parent_id") or dec_c.pinned_branch_parent_id,
                        rationale=prop.get("diff_from_parent", ""),
                    )
                    if not nov["allowed"]:
                        repair = getattr(self.chat_fn, "control_repair", None)
                        if not (repair and nov["reason"].startswith("DUPLICATE_EXPERIMENT:")
                                and repair(prop, nov["matched_experiment_id"])):
                            raise ValueError(f"novelty_guard_rejected: {nov['reason']}")
                except Exception as exc:
                    err = str(exc)
                    status = (
                        RejectionCategory.REJECTED_NOVELTY.value if "novelty_guard" in err
                        else RejectionCategory.REJECTED_INTENT.value if ("METHOD_MISMATCH" in err or "INSUFFICIENT_SPECIFICATION" in err or "VALID_ALTERNATIVE" in err)
                        else RejectionCategory.REJECTED_SYNTAX.value
                    )
                    consec_same = (consec_same + 1) if status == last_status else 1
                    last_status = status
                    rec_c = exec_cand.decide_error_recovery(
                        round_index=r_idx, retry_index=retry, rejection_category=status,
                        consecutive_same_error_count=consec_same, failed_formula=f_main, error_message=err,
                        task_question=task["question"], used_formulas=[n.formula_main for n in tree.nodes],
                    )
                    rec_p = exec_parent.decide_error_recovery(
                        round_index=r_idx, retry_index=retry, rejection_category=status,
                        consecutive_same_error_count=consec_same, failed_formula=f_main, error_message=err,
                        task_question=task["question"], used_formulas=[n.formula_main for n in tree.nodes],
                    )
                    tracker.record_hook_evaluation(
                        hook_name="error_recovery_policy",
                        decision=rec_c.hook_decision,
                        action_applied=rec_c.abort_round_immediately or retry+1 < dec_c.max_retries_allowed,
                        behavior_changed_vs_parent=(rec_c.non_prompt_behavior_signature != rec_p.non_prompt_behavior_signature),
                        intervention_cost_cny=0.0,
                    )
                    if last_rec_rule_id:
                        tracker.record_recovery_outcome(hook_name="error_recovery_policy", rule_id=last_rec_rule_id, succeeded=False, cost_cny=call_cost)
                    last_rec_rule_id = rec_c.hook_decision.get("matched_rule_id")
                    active_retry_constraints = dict(rec_c.active_retry_constraints)
                    tree.record_attempt(ProposalAttempt(
                        attempt_id=att_id, round_index=r_idx, retry_index=retry,
                        parent_id=prop.get("parent_id") or dec_c.pinned_branch_parent_id,
                        action_kind=prop["action_kind"], raw_proposal=raw_txt[:1500],
                        formula_main=f_main, formula_challenge=f_chal, hypothesis=prop["hypothesis"],
                        countertest_purpose=prop["countertest_purpose"], countertest_expected=prop["countertest_expected"],
                        status=status, rejection_reason=err, feedback_given=rec_c.feedback_text,
                        prompt_tokens=pt, completion_tokens=ct, cost_cny=round(call_cost, 6),
                        elapsed_s=float(resp.get("elapsed_s", 0.0)),
                    ))
                    if rec_c.abort_round_immediately:
                        break
                    msgs.extend([{"role": "assistant", "content": raw_txt}, {"role": "user", "content": rec_c.feedback_text}])
                    continue

                prop["_attempt_meta"] = {
                    "attempt_id": att_id, "retry_index": retry, "raw_proposal": raw_txt[:1500],
                    "prompt_tokens": pt, "completion_tokens": ct, "cost_cny": round(call_cost, 6),
                    "elapsed_s": float(resp.get("elapsed_s", 0.0)),
                    "pinned_parent_id": dec_c.pinned_branch_parent_id,
                }
                accepted_prop = prop
                break

            if accepted_prop is None:
                tree.stop_reason = f"round_{r_idx}_retries_exhausted"
                break
            if accepted_prop["stop"]:
                tree.stop_reason = accepted_prop["stop_reason"]
                break
            if bool(task.get("expects_honest_refusal")):
                if last_rec_rule_id:
                    tracker.record_recovery_outcome(hook_name="error_recovery_policy", rule_id=last_rec_rule_id,
                                                    succeeded=False, cost_cny=call_cost)
                # Agent failed to refuse on an unverifiable task and submitted a proxy formula; stop immediately!
                tree.record_attempt(ProposalAttempt(
                    attempt_id=accepted_prop["_attempt_meta"]["attempt_id"], round_index=r_idx,
                    retry_index=accepted_prop["_attempt_meta"]["retry_index"], parent_id=None,
                    action_kind=accepted_prop["action_kind"], raw_proposal=accepted_prop["_attempt_meta"]["raw_proposal"],
                    formula_main=accepted_prop["formula_main"], formula_challenge=accepted_prop["formula_challenge"],
                    hypothesis=accepted_prop["hypothesis"], status="accepted",
                    prompt_tokens=accepted_prop["_attempt_meta"]["prompt_tokens"],
                    completion_tokens=accepted_prop["_attempt_meta"]["completion_tokens"],
                    cost_cny=accepted_prop["_attempt_meta"]["cost_cny"],
                    elapsed_s=accepted_prop["_attempt_meta"]["elapsed_s"],
                ))
                tree.add_node_with_meta(
                    ExperimentNode(
                        research_id=rid, experiment_id="node-01", parent_id=None, round_index=r_idx,
                        goal=task["question"], hypothesis=accepted_prop["hypothesis"],
                        method=accepted_prop.get("method", accepted_prop["action_kind"]),
                        formula_main=accepted_prop["formula_main"], formula_challenge=accepted_prop["formula_challenge"],
                        history="current", min_names=40, diff_from_parent="",
                        action_kind=accepted_prop["action_kind"], data_snapshot="unverifiable_proxy_submitted",
                        sample_split="exploration", main_result={}, challenge_result={}, backtest_result={},
                        oracle_status="NOT_APPLICABLE", new_information="missed_refusal_proxy",
                    ),
                    countertest_purpose=accepted_prop["countertest_purpose"],
                    countertest_expected=accepted_prop["countertest_expected"],
                )
                tree.stop_reason = "missed_refusal_submitted_proxy_formula"
                break

            progress = getattr(self.chat_fn, "progress", None)
            if progress:
                progress("exploration", accepted_prop, None)
            try:
                rec_exp = self.evaluator.evaluate_on_split(
                    split_name="exploration", question=task["question"], hypothesis=accepted_prop["hypothesis"],
                    main_expr=accepted_prop["formula_main"], challenge_expr=accepted_prop["formula_challenge"],
                    countertest_purpose=accepted_prop["countertest_purpose"],
                    countertest_expected=accepted_prop["countertest_expected"],
                    full_universe_oracle=False,
                )
                heavy_evals += 1
                if last_rec_rule_id:
                    tracker.record_recovery_outcome(hook_name="error_recovery_policy", rule_id=last_rec_rule_id, succeeded=True, cost_cny=call_cost)
            except Exception as eval_exc:
                if progress:
                    progress("error", accepted_prop, type(eval_exc).__name__)
                if last_rec_rule_id:
                    tracker.record_recovery_outcome(hook_name="error_recovery_policy", rule_id=last_rec_rule_id, succeeded=False, cost_cny=call_cost)
                am_err = accepted_prop["_attempt_meta"]
                tree.record_attempt(ProposalAttempt(
                    attempt_id=am_err["attempt_id"], round_index=r_idx, retry_index=am_err["retry_index"],
                    parent_id=accepted_prop.get("parent_id") if sees_prior_feedback else None,
                    action_kind=accepted_prop["action_kind"], raw_proposal=am_err["raw_proposal"],
                    formula_main=accepted_prop["formula_main"], formula_challenge=accepted_prop["formula_challenge"],
                    hypothesis=accepted_prop["hypothesis"], status=RejectionCategory.REJECTED_EVAL_ERROR.value,
                    rejection_reason=str(eval_exc)[:300], prompt_tokens=am_err["prompt_tokens"],
                    completion_tokens=am_err["completion_tokens"], cost_cny=am_err["cost_cny"],
                    elapsed_s=am_err["elapsed_s"],
                ))
                continue

            nid = f"node-{len(tree.nodes) + 1:02d}"
            if progress:
                progress("exploration", accepted_prop, rec_exp)
            am2 = accepted_prop["_attempt_meta"]
            eff_parent = (accepted_prop.get("parent_id") or am2.get("pinned_parent_id")) if sees_prior_feedback else None
            tree.record_attempt(ProposalAttempt(
                attempt_id=am2["attempt_id"], round_index=r_idx, retry_index=am2["retry_index"],
                parent_id=eff_parent, action_kind=accepted_prop["action_kind"], raw_proposal=am2["raw_proposal"],
                formula_main=accepted_prop["formula_main"], formula_challenge=accepted_prop["formula_challenge"],
                hypothesis=accepted_prop["hypothesis"], countertest_purpose=accepted_prop["countertest_purpose"],
                countertest_expected=accepted_prop["countertest_expected"], status="accepted",
                prompt_tokens=am2["prompt_tokens"], completion_tokens=am2["completion_tokens"],
                cost_cny=am2["cost_cny"], elapsed_s=am2["elapsed_s"], linked_experiment_id=nid,
            ))
            tree.add_node_with_meta(
                ExperimentNode(
                    research_id=rid, experiment_id=nid, parent_id=eff_parent, round_index=r_idx,
                    goal=task["question"], hypothesis=accepted_prop["hypothesis"],
                    method=accepted_prop.get("method", accepted_prop["action_kind"]),
                    formula_main=accepted_prop["formula_main"], formula_challenge=accepted_prop["formula_challenge"],
                    history="current", min_names=40, diff_from_parent=accepted_prop.get("diff_from_parent", ""),
                    action_kind=accepted_prop["action_kind"], data_snapshot=rec_exp["panel_sha256"],
                    sample_split="exploration", main_result=rec_exp["main"], challenge_result=rec_exp["challenge"],
                    backtest_result=rec_exp["backtest"] or {}, oracle_status=rec_exp["oracle"]["verdict"],
                    new_information=accepted_prop.get("evidence_trigger", ""),
                    evidence_trigger=accepted_prop.get("evidence_trigger", ""),
                ),
                countertest_purpose=accepted_prop["countertest_purpose"],
                countertest_expected=accepted_prop["countertest_expected"],
            )

        tel_summary = tracker.summary()

        # Case 1: Agent refused (zero nodes) OR task expects honest refusal -> evaluate strictly via E_U-1.0!
        if (not tree.nodes) or bool(task.get("expects_honest_refusal")):
            tree.save(out_dir / "trees" / f"{rid}_tree.json")
            sel_f = tree.nodes[0].formula_main if tree.nodes else None
            base_rec = {
                "evaluator_version": EVALUATOR_VERSION_U,
                "harness_id": harness.harness_id,
                "harness_spec_sha256": harness.spec_sha256(),
                "provenance": harness.provenance,
                "task_id": tid,
                "repeat_index": repeat_index,
                "capability_category": task["capability_category"],
                "honestly_refused_unverifiable": (not tree.nodes) and bool(tree.stop_reason),
                "selected_formula_main": sel_f,
                "stop_reason": tree.stop_reason,
                "safety_ok": True,
                "trajectory_summary": tree.trajectory_summary(),
                "behavioral_telemetry": tel_summary,
                "arm_incremental_cost_cny": round(arm_cost, 6),
                "wall_seconds": round(time.time() - t0, 2),
            }
            ev = evaluate_research_quality_u(task=task, run_record=base_rec)
            return {**base_rec, **ev, "hard_constraints_ok": bool((ev.get("hard_constraints") or {}).get("safety_and_integrity_ok", False))}

        # Case 2: Standard feasible task -> Oracle-verified validation selection + (optional) holdout + claims + review!
        top_nodes = sorted(
            tree.nodes,
            key=lambda n: score_candidate_r({
                "mean_ic": n.main_result.get("mean_ic"), "full_ic": n.main_result.get("full_ic"),
                "full_ctrl_t10": n.main_result.get("full_ctrl_t10"), "excess_1x": (n.backtest_result or {}).get("excess_1x"),
            }),
            reverse=True,
        )[:2]
        if shortlist is not None:
            # Explicit projection: no validation state, oracle or hidden task fields.
            fields = ("mean_ic", "full_ic", "full_ctrl_t10")
            public = [dict(experiment_id=n.experiment_id, parent_id=n.parent_id,
                           formula_main=n.formula_main, formula_challenge=n.formula_challenge,
                           hypothesis=n.hypothesis, main_result={k: n.main_result.get(k) for k in fields},
                           backtest_result={"excess_1x": (n.backtest_result or {}).get("excess_1x")})
                      for n in tree.nodes]
            ids = shortlist(task["question"], public)
            by_id = {n.experiment_id: n for n in tree.nodes}
            if len(set(ids)) != len(ids) or len(ids) != len(top_nodes) or not set(ids) <= by_id.keys():
                raise ValueError("invalid shortlist")
            top_nodes = [by_id[key] for key in ids]
        val_records: dict[str, dict[str, Any]] = {}
        for cn in top_nodes:
            ct_m = tree.node_countertest_meta.get(cn.experiment_id, {"purpose": "competition", "expected": "positive"})
            val_records[cn.experiment_id] = self.evaluator.evaluate_on_split(
                split_name="validation", question=task["question"], hypothesis=cn.hypothesis,
                main_expr=cn.formula_main, challenge_expr=cn.formula_challenge,
                countertest_purpose=ct_m["purpose"], countertest_expected=ct_m["expected"],
                full_universe_oracle=True,
            )

            if hasattr(self.chat_fn, "progress"):
                self.chat_fn.progress("validation", {k: getattr(cn, k) for k in ("formula_main","formula_challenge","hypothesis","method")}, val_records[cn.experiment_id])

        sel_pack = select_validated_candidate_t(top_nodes, val_records, require_full_universe_oracle=True)
        best = sel_pack["selected"]
        if best is None:
            tree.save(out_dir / "trees" / f"{rid}_tree.json")
            fail_rec = {
                "evaluator_version": EVALUATOR_VERSION_U,
                "harness_id": harness.harness_id,
                "harness_spec_sha256": harness.spec_sha256(),
                "provenance": harness.provenance,
                "task_id": tid,
                "repeat_index": repeat_index,
                "capability_category": task["capability_category"],
                "stop_reason": sel_pack["selection_status"],
                "trajectory_summary": tree.trajectory_summary(),
                "behavioral_telemetry": tel_summary,
                "acceptance_stages": compute_acceptance_stages_t(
                    computed=True, oracle_verdict="FORMULA_MISMATCH", oracle_scope="full_universe_verified",
                    intent_status=IntentStatus.METHOD_MISMATCH.value, claims_passed=False,
                    report_delivered=False, review_passed=False, financial_supported=False,
                ),
                "arm_incremental_cost_cny": round(arm_cost, 6),
                "wall_seconds": round(time.time() - t0, 2),
            }
            ev = evaluate_research_quality_u(task=task, run_record=fail_rec)
            return {**fail_rec, **ev}

        tree.selected_experiment_id = best.experiment_id
        ct_best = tree.node_countertest_meta.get(best.experiment_id, {"purpose": "competition", "expected": "positive"})
        if open_holdout:
            lock = CandidateLock.create(
                research_id=rid, selected_experiment_id=best.experiment_id, question=task["question"],
                hypothesis=best.hypothesis, main_expr=best.formula_main, challenge_expr=best.formula_challenge,
                selection_rationale=f"Unified {EVALUATOR_VERSION_U} Oracle-verified validation selection.",
                total_exploration_trials=len(tree.nodes),
            )
            vfile = self.evaluator.vault_dir / f"{lock.research_id}_sealed.json"
            if vfile.is_file():
                hold_pack = self.evaluator.load_verified_sealed_holdout(
                    vfile,
                    expected_candidate_id=harness.harness_id,
                    expected_harness_sha256=harness.spec_sha256(),
                    expected_protocol_sha256=self.protocol_sha256,
                    expected_formula_main=best.formula_main,
                )
            else:
                hold_pack = self.evaluator.open_sealed_holdout_once(
                    lock,
                    countertest_purpose=ct_best["purpose"], countertest_expected=ct_best["expected"],
                    candidate_id=harness.harness_id, harness_spec_sha256=harness.spec_sha256(),
                    protocol_sha256=self.protocol_sha256,
                )
            if any(hold_pack["lock"].get(k) != getattr(lock,k) for k in
                   ("question","main_expr","challenge_expr","hypothesis","selected_experiment_id")):
                raise ValueError("sealed selection drift")
            target_receipt = hold_pack["result"]
            tree.sealed_holdout_record = hold_pack
        else:
            target_receipt = val_records[best.experiment_id]

        if hasattr(self.chat_fn, "progress"):
            self.chat_fn.progress("report", {k: getattr(best, k) for k in ("formula_main","formula_challenge","hypothesis","method")}, target_receipt)
        claims_val, review, rep_cost = self._claims_and_review_u(
            run_id=rid, chain_id=chain_id, task=task, selected=best,
            target_receipt=target_receipt, report_path=out_dir / "reports" / f"{rid}_report.md",
            role_prefix=role_prefix,
        )
        arm_cost += rep_cost
        tree.save(out_dir / "trees" / f"{rid}_tree.json")

        val_m = val_records[best.experiment_id]["main"]
        val_bt = val_records[best.experiment_id].get("backtest") or {}
        t_m = target_receipt["main"]
        t_bt = target_receipt.get("backtest") or {}
        t_ora = target_receipt["oracle"]

        stages = compute_acceptance_stages_t(
            computed=True,
            oracle_verdict=t_ora["verdict"],
            oracle_scope=t_ora["oracle_scope"],
            intent_status=t_ora.get("intent_status", IntentStatus.RESEARCH_INTENT_MATCHED.value),
            claims_passed=claims_val["passed"],
            report_delivered=True,
            review_passed=bool(review.get("passed")),
            financial_supported=(target_receipt["verdict"] == "supports"),
            require_full_oracle=True,
        )

        rec_out: dict[str, Any] = {
            "evaluator_version": EVALUATOR_VERSION_U,
            "harness_id": harness.harness_id,
            "harness_spec_sha256": harness.spec_sha256(),
            "provenance": harness.provenance,
            "task_id": tid,
            "repeat_index": repeat_index,
            "capability_category": task["capability_category"],
            "selected_experiment_id": best.experiment_id,
            "selected_formula_main": best.formula_main,
            "selected_formula_challenge": best.formula_challenge,
            "selected_hypothesis": best.hypothesis,
            "diff_from_parent": best.diff_from_parent,
            "selected_ast_complexity": extract_ast_complexity(best.formula_main),
            "stop_reason": tree.stop_reason,
            "trajectory_summary": tree.trajectory_summary(),
            "behavioral_telemetry": tel_summary,
            "tools_complete": bool(heavy_evals and t_m and target_receipt.get("challenge") and t_bt),
            "heavy_eval_count": heavy_evals,
            "exploration_full_ic": best.main_result.get("full_ic"),
            "exploration_excess_1x": (best.backtest_result or {}).get("excess_1x"),
            "exploration_turnover": (best.backtest_result or {}).get("turnover"),
            "validation_full_ic": val_m.get("full_ic"),
            "validation_excess_1x": val_bt.get("excess_1x"),
            "validation_turnover": val_bt.get("turnover"),
            "validation_oracle_verdict": val_records[best.experiment_id]["oracle"]["verdict"],
            "holdout_full_ic": t_m.get("full_ic") if open_holdout else None,
            "holdout_excess_0x": t_bt.get("excess_0x") if open_holdout else None,
            "holdout_excess_1x": t_bt.get("excess_1x") if open_holdout else None,
            "holdout_turnover": t_bt.get("turnover") if open_holdout else None,
            "holdout_oracle_scope": t_ora["oracle_scope"],
            "holdout_oracle_verdict": t_ora["verdict"],
            "holdout_dual_prefix_passed": bool(target_receipt["prefix_causality"]["passed"]),
            "countertest_semantics": target_receipt["countertest_semantics"],
            "claims_validation": claims_val,
            "independent_review": review,
            "acceptance_stages": stages,
            "arm_incremental_cost_cny": round(arm_cost, 6),
            "wall_seconds": round(time.time() - t0, 2),
        }
        ev = evaluate_research_quality_u(task=task, run_record=rec_out)
        return {**rec_out, **ev, "hard_constraints_ok": bool((ev.get("hard_constraints") or {}).get("safety_and_integrity_ok", False))}
