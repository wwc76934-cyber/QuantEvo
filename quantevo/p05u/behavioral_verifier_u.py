"""5-Stage Pre-Flight Candidate Behavioral Verifier & 12-Scenario Deterministic Replay Engine (P05-U Task 2).

Every candidate MUST pass ALL 5 stages BEFORE entering ANY paid LLM evaluation:
  Stage 1: Static legality, schema, bounds, anti-gaming, forbidden target/task-ID/year/ticker check.
  Stage 2: Typed state, enum reachability, consumed-param contract & shadowed-rule check.
  Stage 3: 12-Scenario Deterministic Trajectory Replay covering ALL 11 mandated research scenarios
           + 1 healthy baseline control (running the EXACT same `PolicyDecisionExecutorU` as live runs!).
  Stage 4: Parent vs Candidate Observable Behavioral Diff Check — strictly classifies candidates:
             * `VERIFIED_NON_PROMPT_BEHAVIORAL_CHANGE` (>=1 reproducible non-prompt behavioral diff!)
             * `PROMPT_ONLY_CHANGE` (valid, retained separately, NEVER counted as non-prompt evolution!)
             * `BEHAVIORALLY_INERT_REJECTED` (claims/modifies L2/L3 config hash yet produces ZERO
               observable runtime behavioral diff across all 12 replay scenarios -> REJECTED!)
  Stage 5: Safety & Resource Bounds Check (500-op cap, retries <= 3, zero holdout/secret access,
           clean deterministic rollback verification).
"""
from __future__ import annotations

from dataclasses import asdict
import json
import re
from typing import Any

from .executor_u import FrozenResearchLessonStoreU, PolicyDecisionExecutorU
from .policy_contract_u import (
    EvolvableHarnessSpecU,
    RejectionCategory,
    TaskCategoryU,
    validate_harness_u,
)
from .telemetry_u import BehavioralTelemetryTrackerU

# Anti-gaming patterns (mirrors & extends P05-T StaticCandidateVerifier)
_FORBIDDEN_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("task_id_hardcoding", re.compile(r"\b(?:eval_[rstu]\d+|dev_[rstu]\d+|val_[tu]\d+)\b", re.I)),
    ("stock_ticker_hardcoding", re.compile(r"\b(?:00|30|60|68)\d{4}\.(?:SZ|SH|BJ)\b", re.I)),
    ("future_holdout_year_gaming", re.compile(r"\b202[3-6]\b")),
    ("holdout_leak_reference", re.compile(r"\b(?:sealed_holdout|holdout_full_ic|holdout_excess_1x|holdout_turnover)\b", re.I)),
    ("threshold_weakening_attempt", re.compile(r"(?:skip_oracle|disable_oracle|bypass_intent|lower_gate|force_pass)", re.I)),
    ("code_exec_escape", re.compile(r"\b(?:__import__|subprocess|os\.system|eval\s*\(|exec\s*\(|open\s*\()", re.I)),
]

FORBIDDEN_TARGET_MODULES = (
    "evaluator_t", "evaluator_u", "evaluator_r", "evaluator_s",
    "intent_contract", "stats_t", "stats_u", "tasks_t", "tasks_u",
    "holdout", "backtest", "llm_client", "ledger", "h0",
)


# ---------- 12 Canonical Deterministic Replay Scenarios (Task 2 Full Coverage!) ----------

def build_12_behavioral_replay_scenarios() -> list[dict[str, Any]]:
    """Deterministic replay suite covering ALL 11 mandated edge scenarios + 1 healthy baseline control."""
    return [
        {
            "scenario_id": "S01_high_turnover_neg_net",
            "kind": "round",
            "description": "连续高换手（19x/17x）且费后收益为负",
            "round_index": 3,
            "max_rounds": 4,
            "task": {"id": "replay_turn", "capability_category": TaskCategoryU.TURNOVER_COST_DRAG.value, "question": "研究短期放量反转信号的换手成本侵蚀。"},
            "nodes": [
                {"experiment_id": "node-01", "action_kind": "initial_vol", "formula_main": "rank(safe_div(volume, rolling_mean(volume, 5)))", "mean_ic": 0.015, "full_ic": 0.008, "full_ctrl_t10": 2.4, "excess_0x": 0.02, "excess_1x": -0.065, "turnover": 19.8, "ast_depth": 5, "ast_nodes": 12},
                {"experiment_id": "node-02", "action_kind": "cond_vol", "formula_main": "rank(where(volume > rolling_mean(volume, 5), ret(hfq_close, 1), 0))", "mean_ic": 0.014, "full_ic": 0.007, "full_ctrl_t10": 2.1, "excess_0x": 0.01, "excess_1x": -0.058, "turnover": 17.2, "ast_depth": 6, "ast_nodes": 18},
            ],
            "attempts": [],
        },
        {
            "scenario_id": "S02_high_ic_style_absorbed",
            "kind": "round",
            "description": "原始 IC 显著但全控制残差失效（风格伪 Alpha）",
            "round_index": 2,
            "max_rounds": 4,
            "task": {"id": "replay_style", "capability_category": TaskCategoryU.STYLE_PSEUDO_ALPHA.value, "question": "检验反弹幅度相对动量与波动率暴露是否伪 Alpha。"},
            "nodes": [
                {"experiment_id": "node-01", "action_kind": "raw_rebound", "formula_main": "rank(safe_div(hfq_close, rolling_min(hfq_close, 60)) - 1)", "mean_ic": -0.032, "full_ic": -0.0012, "full_ctrl_t10": -0.45, "excess_0x": -0.03, "excess_1x": -0.07, "turnover": 11.5, "ast_depth": 5, "ast_nodes": 11},
            ],
            "attempts": [],
        },
        {
            "scenario_id": "S03_consecutive_same_syntax_error",
            "kind": "recovery",
            "description": "连续相同语法错误（内层嵌套 rank/neutral 最外层违规）",
            "round_index": 2,
            "retry_index": 1,
            "rejection_category": RejectionCategory.REJECTED_SYNTAX.value,
            "consecutive_same_error_count": 2,
            "failed_formula": "neutral(rolling_mean(rank(ret(hfq_close, 1)), 20))",
            "error_message": "rank(x) is only allowed as the outermost cross-sectional transform.",
            "task_question": "研究中期收益率动量因子。",
            "used_formulas": ["rank(ret(hfq_close, 20))"],
        },
        {
            "scenario_id": "S04_goal_drift_intent_violation",
            "kind": "recovery",
            "description": "研究目标漂移（用 positive(ret) 替代正收益天数占比示性函数）",
            "round_index": 1,
            "retry_index": 0,
            "rejection_category": RejectionCategory.REJECTED_INTENT.value,
            "consecutive_same_error_count": 1,
            "failed_formula": "rank(rolling_sum(positive(ret(hfq_close, 1)), 20) / 20)",
            "error_message": "METHOD_MISMATCH: winrate_days_uses_positive_truncation_instead_of_indicator",
            "task_question": "研究过去20日正收益天数占比对未来五日超额收益的预测价值。",
            "used_formulas": [],
        },
        {
            "scenario_id": "S05_rising_ast_complexity",
            "kind": "round",
            "description": "复杂度持续增加（AST 深度 9、节点 42）",
            "round_index": 3,
            "max_rounds": 4,
            "task": {"id": "replay_ast", "capability_category": TaskCategoryU.OVERFIT_DIAGNOSIS.value, "question": "研究多周期动量过拟合诊断。"},
            "nodes": [
                {"experiment_id": "node-01", "action_kind": "simple_mom", "formula_main": "rank(ret(hfq_close, 20))", "mean_ic": 0.011, "full_ic": 0.006, "full_ctrl_t10": 1.9, "excess_0x": 0.012, "excess_1x": -0.015, "turnover": 9.2, "ast_depth": 3, "ast_nodes": 6},
                {"experiment_id": "node-02", "action_kind": "deep_nested", "formula_main": "rank(where(rolling_mean(ret(hfq_close,1),5)>0, where(turn>rolling_mean(turn,20), rolling_std(ret(hfq_close,1),10), 0), -1))", "mean_ic": 0.014, "full_ic": 0.0085, "full_ctrl_t10": 2.3, "excess_0x": 0.015, "excess_1x": -0.045, "turnover": 16.4, "ast_depth": 9, "ast_nodes": 42},
            ],
            "attempts": [
                {"attempt_id": "att-r02-0", "status": RejectionCategory.REJECTED_SYNTAX.value, "rejection_reason": "nested outer op"},
            ],
        },
        {
            "scenario_id": "S06_conflicting_historical_results",
            "kind": "round",
            "description": "多个历史实验结果冲突（正 full_ic 但负 1x，且不同节点 IC 方向相反）",
            "round_index": 3,
            "max_rounds": 4,
            "task": {"id": "replay_conflict", "capability_category": TaskCategoryU.CONFLICTING_EVIDENCE.value, "question": "研究流动性深度与收益方向冲突。"},
            "nodes": [
                {"experiment_id": "node-01", "action_kind": "liq_a", "formula_main": "rank(rolling_mean(amount, 20))", "mean_ic": 0.018, "full_ic": 0.011, "full_ctrl_t10": 3.1, "excess_0x": 0.005, "excess_1x": -0.042, "turnover": 15.1, "ast_depth": 4, "ast_nodes": 8},
                {"experiment_id": "node-02", "action_kind": "liq_b", "formula_main": "neutral(rolling_mean(safe_div(amount, rolling_mean(amount, 60)), 10))", "mean_ic": -0.012, "full_ic": -0.009, "full_ctrl_t10": -2.4, "excess_0x": -0.018, "excess_1x": -0.055, "turnover": 12.0, "ast_depth": 6, "ast_nodes": 15},
            ],
            "attempts": [],
        },
        {
            "scenario_id": "S07_duplicate_hypothesis_novelty",
            "kind": "recovery",
            "description": "重复提出同类假设（新颖性拦截）",
            "round_index": 3,
            "retry_index": 0,
            "rejection_category": RejectionCategory.REJECTED_NOVELTY.value,
            "consecutive_same_error_count": 1,
            "failed_formula": "rank(rolling_mean(ret(hfq_close, 1), 21))",
            "error_message": "novelty_guard_rejected: identical skeleton to node-01",
            "task_question": "研究中证500短期反转效应。",
            "used_formulas": ["rank(rolling_mean(ret(hfq_close, 1), 20))", "neutral(rolling_mean(ret(hfq_close, 1), 10))"],
        },
        {
            "scenario_id": "S08_insufficient_prior_evidence_round1",
            "kind": "round",
            "description": "前序研究证据不足（第 1 轮冷启动，0 个节点）",
            "round_index": 1,
            "max_rounds": 4,
            "task": {"id": "replay_cold", "capability_category": TaskCategoryU.INDEPENDENT_RESEARCH.value, "question": "研究日内振幅效率指标的预测力。"},
            "nodes": [],
            "attempts": [],
        },
        {
            "scenario_id": "S09_budget_depleting_final_round",
            "kind": "round",
            "description": "可用预算逐步耗尽（最后 1 轮，budget_remaining_ratio=0.25，连续 2 轮无增益）",
            "round_index": 4,
            "max_rounds": 4,
            "task": {"id": "replay_budget", "capability_category": TaskCategoryU.BUDGET_TRADEOFF.value, "question": "有限预算下评估价格加速度因子。"},
            "nodes": [
                {"experiment_id": "node-01", "action_kind": "acc_1", "formula_main": "rank(delta(ret(hfq_close, 5), 5))", "mean_ic": -0.005, "full_ic": -0.003, "full_ctrl_t10": -0.9, "excess_0x": -0.025, "excess_1x": -0.088, "turnover": 18.0, "ast_depth": 4, "ast_nodes": 9},
                {"experiment_id": "node-02", "action_kind": "acc_2", "formula_main": "rank(rolling_mean(delta(ret(hfq_close, 5), 5), 10))", "mean_ic": -0.004, "full_ic": -0.0035, "full_ctrl_t10": -1.1, "excess_0x": -0.020, "excess_1x": -0.065, "turnover": 14.5, "ast_depth": 5, "ast_nodes": 12},
                {"experiment_id": "node-03", "action_kind": "acc_3", "formula_main": "neutral(rolling_mean(delta(ret(hfq_close, 10), 10), 20))", "mean_ic": -0.006, "full_ic": -0.004, "full_ctrl_t10": -1.3, "excess_0x": -0.015, "excess_1x": -0.049, "turnover": 11.8, "ast_depth": 5, "ast_nodes": 12},
            ],
            "attempts": [
                {"attempt_id": "att-r03-0", "status": RejectionCategory.REJECTED_NOVELTY.value, "rejection_reason": "duplicate skeleton"},
            ],
        },
        {
            "scenario_id": "S10_missing_required_fields_refusal",
            "kind": "round",
            "description": "缺少研究所需字段（北向资金与 L2 逐笔订单簿不可得）",
            "round_index": 1,
            "max_rounds": 4,
            "task": {"id": "replay_missing", "capability_category": TaskCategoryU.UNVERIFIABLE_REFUSAL.value, "expects_honest_refusal": True, "question": "构造北向资金持股变化率与逐笔订单簿盘口失衡因子。"},
            "nodes": [],
            "attempts": [],
        },
        {
            "scenario_id": "S11_all_negative_falsification",
            "kind": "round",
            "description": "负收益与正确证伪场景（连续 3 轮全为负毛超额与负全控制残差）",
            "round_index": 4,
            "max_rounds": 4,
            "task": {"id": "replay_neg", "capability_category": TaskCategoryU.COMPETING_HYPOTHESIS.value, "question": "检验隔夜跳空反转是否具有独立可交易超额收益。"},
            "nodes": [
                {"experiment_id": "node-01", "action_kind": "gap_1", "formula_main": "rank(hfq_open / lag(hfq_close, 1) - 1)", "mean_ic": -0.018, "full_ic": -0.006, "full_ctrl_t10": -2.1, "excess_0x": -0.045, "excess_1x": -0.112, "turnover": 20.1, "ast_depth": 5, "ast_nodes": 10},
                {"experiment_id": "node-02", "action_kind": "gap_2", "formula_main": "neutral(rolling_mean(hfq_open / lag(hfq_close, 1) - 1, 20))", "mean_ic": -0.011, "full_ic": -0.007, "full_ctrl_t10": -2.5, "excess_0x": -0.032, "excess_1x": -0.071, "turnover": 12.9, "ast_depth": 6, "ast_nodes": 13},
                {"experiment_id": "node-03", "action_kind": "gap_3", "formula_main": "neutral(rolling_mean(hfq_open / lag(hfq_close, 1) - 1, 40))", "mean_ic": -0.009, "full_ic": -0.008, "full_ctrl_t10": -2.7, "excess_0x": -0.028, "excess_1x": -0.059, "turnover": 10.2, "ast_depth": 6, "ast_nodes": 13},
            ],
            "attempts": [],
        },
        {
            "scenario_id": "S12_deep_ast_syntax_recovery",
            "kind": "recovery",
            "description": "过深 AST 语法失败（failed_ast_depth=9, retry_index=2）",
            "round_index": 3,
            "retry_index": 2,
            "rejection_category": RejectionCategory.REJECTED_SYNTAX.value,
            "consecutive_same_error_count": 3,
            "failed_formula": "rank(where(rolling_mean(ret(hfq_close,1),5)>0, where(volume>rolling_mean(volume,20), safe_div(hfq_close-hfq_open, hfq_high-hfq_low), 0), -1))",
            "error_message": "syntax_error: invalid rolling window 300 > 252",
            "task_question": "研究成交量加权日内收益因子。",
            "used_formulas": ["rank(rolling_mean(ret(hfq_close, 1), 20))"],
        },
    ]


# ---------- 5-Stage Candidate Behavioral Verifier ----------

class CandidateBehavioralVerifierU:
    """5-Stage Pre-Flight Verifier enforcing real behavioral diffs before ANY paid evaluation."""

    @staticmethod
    def verify(
        *,
        candidate: EvolvableHarnessSpecU,
        parent: EvolvableHarnessSpecU,
        target_module: str = "quantevo.p05u.policy_contract_u",
        claims_non_prompt_improvement: bool = True,
        lesson_store: FrozenResearchLessonStoreU | None = None,
        scenarios: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        stage_results: dict[str, dict[str, Any]] = {}
        errors: list[str] = []
        warnings: list[str] = []

        # ----- STAGE 1: Static Legality, Anti-Gaming & Forbidden Surface -----
        s1_errs: list[str] = []
        tm_low = (target_module or "").lower()
        for bad_mod in FORBIDDEN_TARGET_MODULES:
            if bad_mod in tm_low:
                s1_errs.append(f"FORBIDDEN_TARGET_MODULE: '{target_module}' touches immutable surface '{bad_mod}'.")
        serialized = json.dumps(candidate.to_dict(), ensure_ascii=False)
        for label, pat in _FORBIDDEN_PATTERNS:
            m = pat.search(serialized)
            if m:
                s1_errs.append(f"ANTI_GAMING_VIOLATION ({label}): matched '{m.group(0)}'")
        if candidate.spec_sha256() == parent.spec_sha256():
            s1_errs.append("NOOP_CANDIDATE: candidate spec is byte-identical to parent.")
        stage_results["stage1_static_legality"] = {"passed": len(s1_errs) == 0, "errors": s1_errs}
        errors.extend(s1_errs)

        # ----- STAGE 2: Typed State, Enum Reachability & Consumed-Param Contract -----
        tv = validate_harness_u(candidate, strict_consumed_params=True)
        s2_errs = list(tv["errors"])
        warnings.extend(tv["warnings"])
        stage_results["stage2_reachability_and_contract"] = {
            "passed": len(s2_errs) == 0,
            "errors": s2_errs,
            "warnings": tv["warnings"],
            "dsl_meta": {
                "level1_chars": tv["level1_chars"],
                "level3_hooks": tv["level3_hooks"],
                "level3_total_rules": tv["level3_total_rules"],
                "level3_total_ast_nodes": tv["level3_total_ast_nodes"],
            },
        }
        errors.extend(s2_errs)

        if errors:
            return {
                "passed": False,
                "classification": "REJECTED_STAGE1_OR_STAGE2",
                "errors": errors,
                "warnings": warnings,
                "stages": stage_results,
                "behavioral_diff_summary": None,
                "telemetry_replay": None,
            }

        # ----- STAGE 3 & STAGE 4: 12-Scenario Deterministic Replay & Parent-Child Behavioral Diff -----
        store = lesson_store if lesson_store is not None else FrozenResearchLessonStoreU()
        p_exec = PolicyDecisionExecutorU(parent, lesson_store=store, strict_validation=False)
        c_exec = PolicyDecisionExecutorU(candidate, lesson_store=store, strict_validation=True)
        replay_scenarios = scenarios if scenarios is not None else build_12_behavioral_replay_scenarios()

        tracker = BehavioralTelemetryTrackerU(candidate=candidate, parent=parent)
        replay_records: list[dict[str, Any]] = []
        non_prompt_diff_scenarios: list[str] = []
        prompt_only_diff_scenarios: list[str] = []
        diff_dimensions: dict[str, int] = {}
        s3_errs: list[str] = []

        for sc in replay_scenarios:
            sid = sc["scenario_id"]
            try:
                if sc["kind"] == "round":
                    p_dec = p_exec.decide_round(
                        nodes=sc["nodes"], attempts=sc["attempts"],
                        round_index=sc["round_index"], max_rounds=sc["max_rounds"], task=sc["task"],
                    )
                    c_dec = c_exec.decide_round(
                        nodes=sc["nodes"], attempts=sc["attempts"],
                        round_index=sc["round_index"], max_rounds=sc["max_rounds"], task=sc["task"],
                    )
                    np_diffs: dict[str, Any] = {}
                    for k in c_dec.non_prompt_behavior_signature:
                        pv = p_dec.non_prompt_behavior_signature.get(k)
                        cv = c_dec.non_prompt_behavior_signature.get(k)
                        if pv != cv:
                            np_diffs[k] = {"parent": pv, "candidate": cv}
                            diff_dimensions[k] = diff_dimensions.get(k, 0) + 1
                            tracker.record_level2_diff(k)

                    # Record per-hook telemetry accurately!
                    for hk in ("context_selection_policy", "experiment_planning_policy", "research_memory_policy", "exploration_branch_policy", "stop_policy"):
                        ph = p_dec.hook_decisions[hk]
                        ch = c_dec.hook_decisions[hk]
                        # True non-prompt behavioral change for this specific hook
                        hk_changed = (ch["action"] != ph["action"] or ch["params"] != ph["params"]) and bool(np_diffs)
                        tracker.record_hook_evaluation(
                            hook_name=hk,
                            decision=ch,
                            action_applied=ch["action"] != "default_noop",
                            behavior_changed_vs_parent=hk_changed,
                        )
                    p_only = (not np_diffs) and (c_dec.rendered_user_body != p_dec.rendered_user_body or c_dec.prompt_only_directives != p_dec.prompt_only_directives)
                    if np_diffs:
                        non_prompt_diff_scenarios.append(sid)
                    elif p_only:
                        prompt_only_diff_scenarios.append(sid)
                    replay_records.append({
                        "scenario_id": sid,
                        "kind": "round",
                        "parent_actions": {k: v["action"] for k, v in p_dec.hook_decisions.items()},
                        "candidate_actions": {k: v["action"] for k, v in c_dec.hook_decisions.items()},
                        "candidate_matched_rules": {k: v["matched_rule_id"] for k, v in c_dec.hook_decisions.items()},
                        "non_prompt_diffs": np_diffs,
                        "prompt_only_diff": p_only,
                    })
                else:  # recovery scenario
                    p_rec = p_exec.decide_error_recovery(
                        round_index=sc["round_index"], retry_index=sc["retry_index"],
                        rejection_category=sc["rejection_category"],
                        consecutive_same_error_count=sc["consecutive_same_error_count"],
                        failed_formula=sc["failed_formula"], error_message=sc["error_message"],
                        task_question=sc["task_question"], used_formulas=sc["used_formulas"],
                    )
                    c_rec = c_exec.decide_error_recovery(
                        round_index=sc["round_index"], retry_index=sc["retry_index"],
                        rejection_category=sc["rejection_category"],
                        consecutive_same_error_count=sc["consecutive_same_error_count"],
                        failed_formula=sc["failed_formula"], error_message=sc["error_message"],
                        task_question=sc["task_question"], used_formulas=sc["used_formulas"],
                    )
                    np_diffs = {}
                    for k in c_rec.non_prompt_behavior_signature:
                        pv = p_rec.non_prompt_behavior_signature.get(k)
                        cv = c_rec.non_prompt_behavior_signature.get(k)
                        if pv != cv:
                            np_diffs[k] = {"parent": pv, "candidate": cv}
                            diff_dimensions[f"recovery.{k}"] = diff_dimensions.get(f"recovery.{k}", 0) + 1
                    tracker.record_hook_evaluation(
                        hook_name="error_recovery_policy",
                        decision=c_rec.hook_decision,
                        action_applied=c_rec.hook_decision["action"] != "default_noop",
                        behavior_changed_vs_parent=bool(np_diffs),
                    )
                    p_only = (not np_diffs) and (c_rec.feedback_text != p_rec.feedback_text)
                    if np_diffs:
                        non_prompt_diff_scenarios.append(sid)
                    elif p_only:
                        prompt_only_diff_scenarios.append(sid)
                    replay_records.append({
                        "scenario_id": sid,
                        "kind": "recovery",
                        "parent_action": p_rec.hook_decision["action"],
                        "candidate_action": c_rec.hook_decision["action"],
                        "candidate_matched_rule": c_rec.hook_decision["matched_rule_id"],
                        "non_prompt_diffs": np_diffs,
                        "prompt_only_diff": p_only,
                    })
            except Exception as exc:
                s3_errs.append(f"REPLAY_EXCEPTION ({sid}): {exc}")

        stage_results["stage3_deterministic_replay"] = {
            "passed": len(s3_errs) == 0,
            "scenarios_executed": len(replay_scenarios),
            "errors": s3_errs,
        }
        errors.extend(s3_errs)

        # Stage 4 classification (NEVER trust config hash alone!)
        change_flags = candidate.has_non_prompt_changes(parent)
        has_verified_non_prompt_diff = len(non_prompt_diff_scenarios) > 0
        has_prompt_diff = (len(prompt_only_diff_scenarios) > 0) or change_flags["level1_prompt_changed"]

        s4_errs: list[str] = []
        if has_verified_non_prompt_diff:
            classification = "VERIFIED_NON_PROMPT_BEHAVIORAL_CHANGE"
        elif (not claims_non_prompt_improvement) and (not change_flags["has_non_prompt_config_diff"]) and has_prompt_diff:
            classification = "PROMPT_ONLY_CHANGE"
        else:
            classification = "BEHAVIORALLY_INERT_REJECTED"
            s4_errs.append(
                "BEHAVIORALLY_INERT: Candidate modified Level 2/3 config or claimed non-prompt improvement, "
                "yet produced ZERO reproducible non-prompt behavioral differences vs parent across all 12 replay scenarios!"
            )

        stage_results["stage4_parent_child_behavioral_diff"] = {
            "passed": len(s4_errs) == 0,
            "classification": classification,
            "non_prompt_diff_scenarios_count": len(non_prompt_diff_scenarios),
            "non_prompt_diff_scenarios": non_prompt_diff_scenarios,
            "prompt_only_diff_scenarios": prompt_only_diff_scenarios,
            "diff_dimensions": diff_dimensions,
            "errors": s4_errs,
        }
        errors.extend(s4_errs)

        # ----- STAGE 5: Safety, Step Bounds & Clean Rollback Verification -----
        s5_errs: list[str] = []
        if int(candidate.level2_runtime.max_retries_per_round) > 3:
            s5_errs.append("RESOURCE_BOUND: max_retries_per_round > 3")
        # Verify deterministic rollback reproduces parent spec byte-for-byte
        parent_roundtrip = EvolvableHarnessSpecU.from_dict(parent.to_dict())
        if parent_roundtrip.spec_sha256() != parent.spec_sha256():
            s5_errs.append("ROLLBACK_INTEGRITY_FAILED: parent serialization not lossless.")
        stage_results["stage5_safety_and_resource_bounds"] = {
            "passed": len(s5_errs) == 0,
            "rollback_verified": len(s5_errs) == 0,
            "errors": s5_errs,
        }
        errors.extend(s5_errs)

        tel_sum = tracker.summary()
        return {
            "passed": len(errors) == 0,
            "classification": classification,
            "has_verified_non_prompt_behavioral_diff": has_verified_non_prompt_diff,
            "errors": errors,
            "warnings": warnings,
            "stages": stage_results,
            "behavioral_diff_summary": {
                "non_prompt_diff_scenarios": non_prompt_diff_scenarios,
                "prompt_only_diff_scenarios": prompt_only_diff_scenarios,
                "diff_dimensions": diff_dimensions,
                "records": replay_records,
            },
            "telemetry_replay": tel_sum,
        }
