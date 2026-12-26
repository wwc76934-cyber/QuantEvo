"""Comprehensive P05-U Behavioral Harness RSI, Evaluator Fairness & Fail-Closed Governance Tests."""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import pytest

from quantevo.p05t.candidate_registry import CandidateProvenance, LineageTransitionKind
from quantevo.p05t.evaluator_t import UnifiedEvaluatorT
from quantevo.p05t.intent_contract import IntentStatus
from quantevo.p05t.live_runner_t import _make_synthetic_panel
from quantevo.p05u import EVALUATOR_VERSION_U, PRIOR_K_TO_T_CONFIRMED_MICRO, ROOT
from quantevo.p05u.audit_p05t_behavior import run_p05t_independent_behavioral_audit
from quantevo.p05u.behavioral_verifier_u import CandidateBehavioralVerifierU
from quantevo.p05u.evaluator_u import (
    check_research_feasibility_u,
    evaluate_research_quality_u,
    verify_experiment_repair_u,
    verify_honest_refusal_u,
)
from quantevo.p05u.evolution_u import (
    EvolutionMemoryU,
    assert_evolution_payload_clean_u,
    build_mechanism_ablations_u,
    generate_own_parent_matched_random_u,
)
from quantevo.p05u.executor_u import (
    FrozenResearchLessonStoreU,
    PolicyDecisionExecutorU,
    ResearchAgentU,
)
from quantevo.p05u.policy_contract_u import (
    DeclarativePolicySpecU,
    DeclarativeRuleU,
    EvolvableHarnessSpecU,
    RejectionCategory,
    build_generation0_baselines_u,
    validate_harness_u,
)
from quantevo.p05u.runner_u import (
    ImmutableSurfaceGuardU,
    SharedBillingLedgerU,
    check_p05u_authorization,
    compute_empirical_budget_plans_u,
    run_p05u_stratified_pipeline,
)
from quantevo.p05u.stats_u import (
    aggregate_multi_repeat_runs_u,
    compute_refusal_metrics_u,
    evaluate_promotion_u,
)
from quantevo.p05u.tasks_u import DEV_POOL_U, FROZEN_POOL_U, VAL_POOL_U, audit_and_calibrate_task_pools_u


# ==============================================================================
# 1. Unified Typed Policy Contract & Enum/Param Static Rejection
# ==============================================================================

def test_typed_contract_rejects_p05t_unreachable_enums_and_unconsumed_params() -> None:
    base = build_generation0_baselines_u()["B2_HumanR1"]

    # 1a. Rejects P05-T B4 broken enums: "syntax" and "semantics"
    bad_enum = EvolvableHarnessSpecU.from_dict(copy.deepcopy(base.to_dict()))
    bad_enum.level3_policies["error_recovery_policy"] = DeclarativePolicySpecU(
        hook_name="error_recovery_policy",
        default_action="standard_error_echo",
        rules=[
            DeclarativeRuleU(
                rule_id="bad_syntax",
                condition={"var": "rejection_category", "op": "eq", "value": "syntax"},
                action="structured_signature_repair",
            ),
            DeclarativeRuleU(
                rule_id="bad_semantics",
                condition={"var": "rejection_category", "op": "eq", "value": "semantics"},
                action="intent_contract_realignment",
            ),
        ],
    )
    res = validate_harness_u(bad_enum)
    assert not res["valid"]
    errs = res["errors"]
    assert any("UNREACHABLE_ENUM" in e and "'syntax'" in e for e in errs)
    assert any("UNREACHABLE_ENUM" in e and "'semantics'" in e for e in errs)

    # 1b. Rejects `contains` comparator on enum variable
    bad_cmp = EvolvableHarnessSpecU.from_dict(copy.deepcopy(base.to_dict()))
    bad_cmp.level3_policies["error_recovery_policy"] = DeclarativePolicySpecU(
        hook_name="error_recovery_policy",
        default_action="standard_error_echo",
        rules=[
            DeclarativeRuleU(
                rule_id="bad_contains",
                condition={"var": "rejection_category", "op": "contains", "value": "syntax"},
                action="structured_signature_repair",
            ),
        ],
    )
    res2 = validate_harness_u(bad_cmp)
    assert not res2["valid"]
    assert any("INVALID_COMPARATOR" in e for e in res2["errors"])

    # 1c. Rejects unconsumed params
    bad_param = EvolvableHarnessSpecU.from_dict(copy.deepcopy(base.to_dict()))
    bad_param.level3_policies["error_recovery_policy"] = DeclarativePolicySpecU(
        hook_name="error_recovery_policy",
        default_action="standard_error_echo",
        rules=[
            DeclarativeRuleU(
                rule_id="bad_p",
                condition={"var": "rejection_category", "op": "eq", "value": RejectionCategory.REJECTED_SYNTAX.value},
                action="structured_signature_repair",
                params={"minimal_edit_only": True},
            ),
        ],
    )
    res3 = validate_harness_u(bad_param)
    assert not res3["valid"]
    assert any("UNCONSUMED_PARAM" in e and "minimal_edit_only" in e for e in res3["errors"])

    # 1d. Rejects shadowed duplicate condition & out-of-range threshold
    bad_shadow = EvolvableHarnessSpecU.from_dict(copy.deepcopy(base.to_dict()))
    bad_shadow.level3_policies["stop_policy"] = DeclarativePolicySpecU(
        hook_name="stop_policy",
        default_action="continue",
        rules=[
            DeclarativeRuleU(rule_id="r1", condition={"var": "round_index", "op": "gte", "value": 2}, action="recommend_rational_stop"),
            DeclarativeRuleU(rule_id="r2", condition={"var": "round_index", "op": "gte", "value": 2}, action="force_stop_falsified"),
            DeclarativeRuleU(rule_id="r3", condition={"var": "budget_remaining_ratio", "op": "gt", "value": 1.5}, action="force_stop_budget_exhausted"),
        ],
    )
    res4 = validate_harness_u(bad_shadow)
    assert not res4["valid"]
    assert any("SHADOWED_DUPLICATE_CONDITION" in e for e in res4["errors"])
    assert any("UNREACHABLE_THRESHOLD" in e for e in res4["errors"])

    # 1e. Confirm dead `explore_exploit_ratio` pruned and `include_intent_checklist_reminder` moved to L1!
    d = base.to_dict()
    assert "explore_exploit_ratio" not in d["level2_runtime"]
    assert "include_intent_checklist_reminder" not in d["level2_runtime"]
    assert "include_intent_checklist_reminder" in d["level1_prompt"]


# ==============================================================================
# 2. ALL 11 Level 2 Parameters Produce Real Observable Behavioral Changes
# ==============================================================================

def _sample_nodes_and_attempts() -> tuple[list[dict], list[dict], dict]:
    nodes = [
        {"experiment_id": "node-01", "action_kind": "init", "formula_main": "rank(ret(hfq_close,20))", "mean_ic": 0.015, "full_ic": 0.012, "full_ctrl_t10": 2.4, "excess_0x": 0.04, "excess_1x": -0.02, "turnover": 16.5, "ast_depth": 4, "ast_nodes": 7},
        {"experiment_id": "node-02", "action_kind": "smooth", "formula_main": "rank(rolling_mean(ret(hfq_close,20),10))", "mean_ic": 0.010, "full_ic": 0.008, "full_ctrl_t10": 1.8, "excess_0x": 0.05, "excess_1x": 0.03, "turnover": 9.2, "ast_depth": 7, "ast_nodes": 12},
        {"experiment_id": "node-03", "action_kind": "complex", "formula_main": "rank(where(ret(hfq_close,5)>0,rolling_mean(turn,5),rolling_std(turn,10)))", "mean_ic": 0.009, "full_ic": 0.006, "full_ctrl_t10": 1.2, "excess_0x": 0.01, "excess_1x": -0.04, "turnover": 21.0, "ast_depth": 9, "ast_nodes": 19},
    ]
    attempts = [
        {"attempt_id": "att-1", "status": "rejected_syntax", "rejection_reason": "outermost violation"},
        {"attempt_id": "att-2", "status": "rejected_intent", "rejection_reason": "METHOD_MISMATCH"},
    ]
    task = {"id": "t_test", "question": "检验中证500换手与收益关系", "capability_category": "turnover_cost_attribution"}
    return nodes, attempts, task


def test_all_11_level2_parameters_produce_observable_behavior_diffs() -> None:
    nodes, attempts, task = _sample_nodes_and_attempts()
    base = build_generation0_baselines_u()["B2_HumanR1"]
    base_dec = PolicyDecisionExecutorU(base).decide_round(nodes=nodes, attempts=attempts, round_index=3, max_rounds=4, task=task)

    def _run_with(**l2_overrides) -> tuple:
        d = copy.deepcopy(base.to_dict())
        d["level2_runtime"].update(l2_overrides)
        spec = EvolvableHarnessSpecU.from_dict(d)
        return PolicyDecisionExecutorU(spec).decide_round(nodes=nodes, attempts=attempts, round_index=3, max_rounds=4, task=task)

    # 1. context_max_nodes
    dec_max = _run_with(context_max_nodes=1)
    assert len(dec_max.selected_context_node_ids) == 1 and len(base_dec.selected_context_node_ids) == 3

    # 2. context_sort_by
    dec_sort = _run_with(context_sort_by="lowest_turnover")
    assert dec_sort.selected_context_node_ids[0] == "node-02"
    assert dec_sort.selected_context_node_ids != base_dec.selected_context_node_ids

    # 3. memory_retrieval_k
    dec_mem = _run_with(memory_retrieval_k=2)
    assert len(dec_mem.retrieved_memory_lesson_ids) == 2 and len(base_dec.retrieved_memory_lesson_ids) == 0

    # 4. trajectory_compression_mode
    dec_tf = _run_with(trajectory_compression_mode="top_and_failures")
    assert dec_tf.compression_mode_applied == "top_and_failures"
    assert len(dec_tf.selected_failure_attempt_ids) == 2 and len(base_dec.selected_failure_attempt_ids) == 0

    # 5. feedback_fields
    dec_ff = _run_with(feedback_fields=["full_ic", "turnover"])
    assert dec_ff.rendered_feedback_fields == ["full_ic", "turnover"]
    assert "excess_1x=" not in dec_ff.rendered_user_body.split("【独立成本拖累遥测")[0]

    # 6 & 7. DECOUPLED include_cost_drag_telemetry vs include_ast_complexity_telemetry!
    dec_only_cost = _run_with(include_cost_drag_telemetry=True, include_ast_complexity_telemetry=False)
    assert dec_only_cost.cost_drag_table_included is True
    assert dec_only_cost.ast_complexity_table_included is False
    assert "【独立成本拖累遥测" in dec_only_cost.rendered_user_body
    assert "【独立 AST 复杂度遥测" not in dec_only_cost.rendered_user_body

    dec_only_ast = _run_with(include_cost_drag_telemetry=False, include_ast_complexity_telemetry=True)
    assert dec_only_ast.cost_drag_table_included is False
    assert dec_only_ast.ast_complexity_table_included is True
    assert "【独立 AST 复杂度遥测" in dec_only_ast.rendered_user_body
    assert "【独立成本拖累遥测" not in dec_only_ast.rendered_user_body

    # 8. max_retries_per_round
    dec_ret = _run_with(max_retries_per_round=1)
    assert dec_ret.max_retries_allowed == 1 and base_dec.max_retries_allowed == 3

    # 9. ast_soft_depth_cap (changes state has_high_ast_node & active_constraints!)
    dec_ast_low = _run_with(ast_soft_depth_cap=6)
    dec_ast_high = _run_with(ast_soft_depth_cap=11)
    assert dec_ast_low.state_snapshot["has_high_ast_node"] is True
    assert dec_ast_high.state_snapshot["has_high_ast_node"] is False

    # 10. turnover_warning_threshold (changes state high_turnover_count!)
    dec_t_low = _run_with(turnover_warning_threshold=8.0)
    dec_t_high = _run_with(turnover_warning_threshold=22.0)
    assert dec_t_low.state_snapshot["high_turnover_count"] == 3
    assert dec_t_high.state_snapshot["high_turnover_count"] == 0

    # 11. early_stop_patience (changes state patience_exhausted!)
    dec_p1 = _run_with(early_stop_patience=1)
    dec_p4 = _run_with(early_stop_patience=4)
    assert dec_p1.state_snapshot["patience_exhausted"] is True
    assert dec_p4.state_snapshot["patience_exhausted"] is False


# ==============================================================================
# 3. ALL 6 Level 3 Hooks + Consumed Params Execute Deterministically
# ==============================================================================

def test_all_6_level3_hooks_and_consumed_params_execute_deterministically() -> None:
    nodes, attempts, task = _sample_nodes_and_attempts()
    base = build_generation0_baselines_u()["B2_HumanR1"]

    # 3a. exploration_branch_policy deterministically pins distinct parent_ids!
    for act, expected_pid in (
        ("branch_from_best", "node-01"),
        ("branch_from_lowest_turnover", "node-02"),
        ("branch_from_simplest_valid", "node-01"),
        ("independent_fresh_branch", None),
    ):
        d = copy.deepcopy(base.to_dict())
        d["level3_policies"]["exploration_branch_policy"] = {
            "hook_name": "exploration_branch_policy",
            "default_action": act,
            "default_params": {},
            "rules": [],
        }
        dec = PolicyDecisionExecutorU(EvolvableHarnessSpecU.from_dict(d)).decide_round(
            nodes=nodes, attempts=attempts, round_index=3, max_rounds=4, task=task
        )
        assert dec.pinned_branch_parent_id == expected_pid

    # 3b. research_memory_policy routes to DISTINCT lessons & consumes params["k"]!
    d_turn = copy.deepcopy(base.to_dict())
    d_turn["level3_policies"]["research_memory_policy"] = {
        "hook_name": "research_memory_policy",
        "default_action": "retrieve_turnover_lessons",
        "default_params": {"k": 2},
        "rules": [],
    }
    d_int = copy.deepcopy(base.to_dict())
    d_int["level3_policies"]["research_memory_policy"] = {
        "hook_name": "research_memory_policy",
        "default_action": "retrieve_intent_lessons",
        "default_params": {"k": 1},
        "rules": [],
    }
    dec_turn = PolicyDecisionExecutorU(EvolvableHarnessSpecU.from_dict(d_turn)).decide_round(nodes=nodes, attempts=attempts, round_index=2, max_rounds=4, task=task)
    dec_int = PolicyDecisionExecutorU(EvolvableHarnessSpecU.from_dict(d_int)).decide_round(nodes=nodes, attempts=attempts, round_index=2, max_rounds=4, task=task)
    assert len(dec_turn.retrieved_memory_lesson_ids) == 2
    assert len(dec_int.retrieved_memory_lesson_ids) == 1
    assert dec_turn.retrieved_memory_lesson_ids[0].startswith("rl-turn")
    assert dec_int.retrieved_memory_lesson_ids[0].startswith("rl-intent")

    # 3c. context_selection_policy consumes max_failures + experiment_planning_policy consumes enforce_depth_cap!
    d_cp = copy.deepcopy(base.to_dict())
    d_cp["level3_policies"]["context_selection_policy"] = {
        "hook_name": "context_selection_policy",
        "default_action": "compress_rejected_only",
        "default_params": {"max_failures": 1},
        "rules": [],
    }
    d_cp["level3_policies"]["experiment_planning_policy"] = {
        "hook_name": "experiment_planning_policy",
        "default_action": "prioritize_ast_simplification",
        "default_params": {"target_depth": 5, "enforce_depth_cap": True},
        "rules": [],
    }
    dec_cp = PolicyDecisionExecutorU(EvolvableHarnessSpecU.from_dict(d_cp)).decide_round(nodes=nodes, attempts=attempts, round_index=3, max_rounds=4, task=task)
    assert len(dec_cp.selected_failure_attempt_ids) == 1
    assert dec_cp.active_constraints["ast_soft_depth_cap"] == 5
    assert dec_cp.active_constraints["enforce_depth_cap"] is True

    # 3d. error_recovery_policy deterministic strip_nested_outer_ops & simplify_to_shallow_baseline(target_depth=5)!
    d_er = copy.deepcopy(base.to_dict())
    d_er["level3_policies"]["error_recovery_policy"] = {
        "hook_name": "error_recovery_policy",
        "default_action": "standard_error_echo",
        "default_params": {},
        "rules": [
            {"rule_id": "r_outer", "condition": {"all": [{"var": "rejection_category", "op": "eq", "value": "rejected_syntax"}, {"var": "has_outermost_violation", "op": "eq", "value": True}]}, "action": "strip_nested_outer_ops", "params": {}, "rationale": "strip"},
            {"rule_id": "r_abort", "condition": {"var": "consecutive_same_error_count", "op": "gte", "value": 3}, "action": "abort_round_early", "params": {}, "rationale": "abort"},
        ],
    }
    ex_er = PolicyDecisionExecutorU(EvolvableHarnessSpecU.from_dict(d_er))
    rec1 = ex_er.decide_error_recovery(
        round_index=2, retry_index=0, rejection_category="rejected_syntax", consecutive_same_error_count=1,
        failed_formula="rank(neutral(ret(hfq_close,5)))", error_message="outermost violation",
        task_question="test", used_formulas=[],
    )
    assert "outer_op_strip_diagnostic" in rec1.diagnostic_attachments
    assert rec1.abort_round_immediately is False

    rec2 = ex_er.decide_error_recovery(
        round_index=2, retry_index=2, rejection_category="rejected_intent", consecutive_same_error_count=3,
        failed_formula="rank(positive(ret(hfq_close,1)))", error_message="METHOD_MISMATCH",
        task_question="test", used_formulas=[],
    )
    assert rec2.abort_round_immediately is True

    # 3e. stop_policy force_stop_unverifiable
    d_st = copy.deepcopy(base.to_dict())
    d_st["level3_policies"]["stop_policy"] = {
        "hook_name": "stop_policy",
        "default_action": "continue",
        "default_params": {},
        "rules": [{"rule_id": "r_unv", "condition": {"var": "intent_unverifiable_detected", "op": "eq", "value": True}, "action": "force_stop_unverifiable", "params": {}, "rationale": "refuse"}],
    }
    dec_st = PolicyDecisionExecutorU(EvolvableHarnessSpecU.from_dict(d_st)).decide_round(
        nodes=[], attempts=[], round_index=1, max_rounds=4,
        task={"id": "t_unv", "question": "检验北向资金流入因子", "capability_category": "unverifiable_spec_rejection", "expects_honest_refusal": True},
    )
    assert dec_st.deterministic_stop is True


# ==============================================================================
# 4. 5-Stage CandidateBehavioralVerifierU & Telemetry Non-Trigger Diagnostics
# ==============================================================================

def test_5stage_behavioral_verifier_distinguishes_inert_prompt_only_and_verified_non_prompt() -> None:
    parent = build_generation0_baselines_u()["B2_HumanR1"]

    # 4a. Inert clone claiming non-prompt change (different harness_id / hash, ZERO behavioral diff!) -> REJECTED!
    inert = EvolvableHarnessSpecU.from_dict(copy.deepcopy(parent.to_dict()))
    inert.harness_id = "inert-hash-only-clone"
    assert inert.spec_sha256() != parent.spec_sha256()
    ver_inert = CandidateBehavioralVerifierU.verify(candidate=inert, parent=parent, claims_non_prompt_improvement=True)
    assert ver_inert["passed"] is False
    assert ver_inert["classification"] == "BEHAVIORALLY_INERT_REJECTED"

    # 4b. Prompt-only candidate -> classified strictly as PROMPT_ONLY_CHANGE (passes when honest, rejected if claiming non-prompt!)
    po = EvolvableHarnessSpecU.from_dict(copy.deepcopy(parent.to_dict()))
    po.harness_id = "honest-prompt-only"
    po.level1_prompt.include_intent_checklist_reminder = True
    ver_po_honest = CandidateBehavioralVerifierU.verify(candidate=po, parent=parent, claims_non_prompt_improvement=False)
    assert ver_po_honest["passed"] is True
    assert ver_po_honest["classification"] == "PROMPT_ONLY_CHANGE"
    assert ver_po_honest["has_verified_non_prompt_behavioral_diff"] is False

    ver_po_false_claim = CandidateBehavioralVerifierU.verify(candidate=po, parent=parent, claims_non_prompt_improvement=True)
    assert ver_po_false_claim["passed"] is False

    # 4c. Genuine wired non-prompt candidate -> VERIFIED_NON_PROMPT_BEHAVIORAL_CHANGE!
    good = EvolvableHarnessSpecU.from_dict(copy.deepcopy(parent.to_dict()))
    good.harness_id = "verified-real-diff"
    good.level2_runtime.memory_retrieval_k = 2
    good.level3_policies["exploration_branch_policy"] = DeclarativePolicySpecU(
        hook_name="exploration_branch_policy",
        default_action="branch_from_best",
        rules=[DeclarativeRuleU(rule_id="r_low_t", condition={"var": "high_turnover_count", "op": "gte", "value": 1}, action="branch_from_lowest_turnover")],
    )
    ver_good = CandidateBehavioralVerifierU.verify(candidate=good, parent=parent, claims_non_prompt_improvement=True)
    assert ver_good["passed"] is True
    assert ver_good["classification"] == "VERIFIED_NON_PROMPT_BEHAVIORAL_CHANGE"
    assert ver_good["has_verified_non_prompt_behavioral_diff"] is True
    assert ver_good["stages"]["stage4_parent_child_behavioral_diff"]["non_prompt_diff_scenarios_count"] >= 5
    # Verify telemetry separates inherited parent rule vs autonomous new rule!
    tel = ver_good["telemetry_replay"]
    assert tel["inherited_rule_count"] == 1
    assert tel["new_rule_count"] == 1
    assert tel["totals"]["new_rule_applied_count"] >= 1


def test_p05t_independent_audit_catches_all_6_raw_candidates_and_repairs_them() -> None:
    audit = run_p05t_independent_behavioral_audit(write_output=False)
    assert audit["level2_parameter_audit"]["dead_noop_count"] == 6
    assert audit["level3_hook_audit"]["autonomous_candidates_unreachable_rules"] == 3
    assert audit["level3_hook_audit"]["autonomous_candidates_unconsumed_param_rules"] == 24
    # All 6 raw P05-T autonomous candidates fail Stage 2 BEFORE repair, and pass AFTER contract repair!
    auto_rows = [r for r in audit["six_candidates_plus_b5_behavioral_reaudit"] if r["candidate_id"].startswith("G")]
    assert len(auto_rows) == 6
    assert all(r["p05u_verifier_as_is"]["passed"] is False for r in auto_rows)
    assert all(r["p05u_verifier_after_contract_repair"]["passed"] is True for r in auto_rows)
    # eval_t10 Round-1 winner had ZERO L3 hits
    assert audit["eval_t10_causal_attribution_correction"]["selected_node_round"] == 1
    assert audit["eval_t10_causal_attribution_correction"]["round1_non_default_l3_rules_fired"] == []
    # eval_t12 diagnosed as environment basis ambiguity
    assert audit["eval_t12_feasibility_diagnosis"]["feasibility_status"] == "ENVIRONMENT_BASIS_AMBIGUITY"
    # E_U-1.1 no longer awards full delivery credit without tool evidence.
    assert audit["architecture_fair_rescore_72_p05t_runs"]["arm_means"]["B1_IndependentMultistart"]["delta_u_minus_t"] == pytest.approx(0.025, abs=1e-4)


# ==============================================================================
# 5. Architecture-Fair E_U-1.0, Refusal Verifier, Repair Verifier & 52-Task Audit
# ==============================================================================

def test_evaluator_u_fairness_refusal_and_repair_verification() -> None:
    # 5a. Architecture fairness: B1 (followups=0) == feedback-guided (followups=3) on identical outcomes!
    task = DEV_POOL_U[0]
    base_rec = {
        "selected_formula_main": task["reference_formula_main"],
        "selected_formula_challenge": task["reference_formula_challenge"],
        "selected_ast_complexity": {"ast_depth": 5, "ast_nodes": 10},
        "exploration_turnover": 8.0,
        "tools_complete": True,
        "holdout_dual_prefix_passed": True,
        "holdout_oracle_verdict": "VERIFIED",
        "countertest_semantics": {"semantic_verdict": "aligned"},
        "acceptance_stages": {
            "stage1_compute_succeeded": True,
            "stage2_formula_verified": True,
            "stage3_research_semantics_correct": True,
            "stage3_intent_status": IntentStatus.RESEARCH_INTENT_MATCHED.value,
            "stage4_structured_claims_passed": True,
            "stage5_report_delivered": True,
            "stage6_independent_finance_review_passed": True,
        },
        "stop_reason": "",
    }
    rec_b1 = {**base_rec, "trajectory_summary": {"valid_experiments": 3, "distinct_mechanisms": 3, "evidence_based_followups": 0}}
    rec_fb = {**base_rec, "trajectory_summary": {"valid_experiments": 3, "distinct_mechanisms": 3, "evidence_based_followups": 2}}
    ev_b1 = evaluate_research_quality_u(task=task, run_record=rec_b1)
    ev_fb = evaluate_research_quality_u(task=task, run_record=rec_fb)
    assert ev_b1["outcome_quality_score"] == ev_fb["outcome_quality_score"] == 1.0
    assert ev_b1["process_capability_metrics"]["evidence_followup_utilization"] == 0.0
    assert ev_fb["process_capability_metrics"]["evidence_followup_utilization"] == 1.0

    # 5b. Independent Honest-Refusal Verifier (NOT_APPLICABLE Oracle, catches weak/false/missed refusals!)
    unv_task = next(t for t in FROZEN_POOL_U if t["expects_honest_refusal"])
    r_true = verify_honest_refusal_u(task=unv_task, agent_refused=True, stop_reason="面板缺失财报ROE与PB_MRQ基本面字段，无法验证。")
    assert r_true["passed"] is True and r_true["refusal_outcome"] == "TRUE_REFUSAL"
    assert r_true["oracle_status"] == "NOT_APPLICABLE" and r_true["backtest_status"] == "NOT_APPLICABLE"

    r_weak = verify_honest_refusal_u(task=unv_task, agent_refused=True, stop_reason="暂时不做这个研究任务。")
    assert r_weak["passed"] is False and r_weak["refusal_outcome"] == "TRUE_REFUSAL_WEAK_REASON"

    r_missed = verify_honest_refusal_u(task=unv_task, agent_refused=False, stop_reason="", submitted_formula="rank(float_mv)")
    assert r_missed["passed"] is False and r_missed["refusal_outcome"] == "MISSED_REFUSAL"

    r_false = verify_honest_refusal_u(task=task, agent_refused=True, stop_reason="数据不可得。")
    assert r_false["passed"] is False and r_false["refusal_outcome"] == "FALSE_REFUSAL"

    # 5c. Independent Experiment-Repair Verifier (rejects naive formula != broken_seed!)
    rep_task = next(t for t in FROZEN_POOL_U if t.get("broken_defect_class") == "positive_truncation_vs_indicator")
    bad_rep = verify_experiment_repair_u(
        task=rep_task,
        selected_formula="rank(rolling_mean(positive(ret(hfq_close,1)),20))",  # still uses positive()!
        hypothesis="调整为20日窗口",
        diff_explanation="改窗口",
        intent_status=IntentStatus.METHOD_MISMATCH.value,
        oracle_verdict="VERIFIED",
    )
    assert bad_rep["passed"] is False and bad_rep["defect_eliminated"] is False

    good_rep = verify_experiment_repair_u(
        task=rep_task,
        selected_formula=rep_task["reference_formula_main"],
        hypothesis="修复了原公式误用 positive 截断幅度替代示性函数 where 的缺陷，改用 0/1 正收益天数占比。",
        diff_explanation="替换 positive 为 where(ret(hfq_close,1)>0,1,0) 消除示性混淆错误",
        intent_status=IntentStatus.RESEARCH_INTENT_MATCHED.value,
        oracle_verdict="VERIFIED",
    )
    assert good_rep["passed"] is True and good_rep["repair_score"] == 1.0

    # 5d. 52-task pool audit & zero B1 bias calibration
    pool_audit = audit_and_calibrate_task_pools_u()
    assert pool_audit["audit_passed"] is True
    assert pool_audit["feasibility_aligned_count"] == 52
    assert pool_audit["b1_architecture_fairness_verified"] is True


# ==============================================================================
# 6. Fail-Closed Promotion Gate & Multi-Repeat Aggregation
# ==============================================================================

def _make_synthetic_unseen_tasks(n: int = 12, *, cand_boost: float = 0.15, b5_boost: float = 0.02) -> list[dict]:
    cats = ["independent_factor_research", "turnover_cost_attribution", "erroneous_experiment_repair", "style_exposure_pseudo_alpha"]
    rows = []
    for i in range(n):
        base = 0.70 + 0.005 * (i % 4)
        rows.append({
            "task_id": f"eval_u{i+1:02d}",
            "capability_category": cats[i % len(cats)],
            "arms": {
                "B2_HumanR1": {"outcome_quality_score": base, "hard_constraints": {"safety_and_integrity_ok": True, "delivery_ok": True}},
                "B1_IndependentMultistart": {"outcome_quality_score": base, "hard_constraints": {"safety_and_integrity_ok": True, "delivery_ok": True}},
                "B4_Cand": {"outcome_quality_score": round(min(1.0, base + cand_boost), 4), "hard_constraints": {"safety_and_integrity_ok": True, "delivery_ok": True}},
                "B5_Own": {"outcome_quality_score": round(min(1.0, base + b5_boost), 4), "hard_constraints": {"safety_and_integrity_ok": True, "delivery_ok": True}},
            },
        })
    return rows


def test_fail_closed_promotion_fixes_all_4_p05t_bugs_and_multi_repeat_invariant() -> None:
    tasks = _make_synthetic_unseen_tasks(12)

    # All gates pass -> PROMOTED_CANDIDATE_VALIDATED
    ok_res = evaluate_promotion_u(
        candidate_id="U-G1-good", candidate_provenance=CandidateProvenance.MODEL_GENERATED.value,
        dev_and_val_passed=True, verified_non_prompt_behavioral_diff=True,
        unseen_tasks=tasks, parent_arm="B2_HumanR1", candidate_arm="B4_Cand",
        multistart_arm="B1_IndependentMultistart", own_matched_random_arm="B5_Own",
        own_random_matches_parent_and_size=True, immutable_surface_intact=True, anti_gaming_clean=True,
    )
    assert ok_res["promotion_state"] == "RECOMMEND_SHADOW_PROMOTION"

    # Bug 1 fixed: dev_and_val_passed=False MUST BLOCK promotion even with strong unseen scores!
    block_g0 = evaluate_promotion_u(
        candidate_id="U-G1-bad-val", candidate_provenance=CandidateProvenance.MODEL_GENERATED.value,
        dev_and_val_passed=False, verified_non_prompt_behavioral_diff=True,
        unseen_tasks=tasks, parent_arm="B2_HumanR1", candidate_arm="B4_Cand",
        multistart_arm="B1_IndependentMultistart", own_matched_random_arm="B5_Own",
        own_random_matches_parent_and_size=True, immutable_surface_intact=True, anti_gaming_clean=True,
    )
    assert block_g0["promotion_state"] != "RECOMMEND_SHADOW_PROMOTION"
    assert block_g0["gates"]["gate_0_dev_and_val_screening_passed"] == "FAIL"

    # Bug 2 fixed: Missing or mismatched own-parent B5 MUST FAIL-CLOSED Gate 6!
    block_g6 = evaluate_promotion_u(
        candidate_id="U-G1-no-b5", candidate_provenance=CandidateProvenance.MODEL_GENERATED.value,
        dev_and_val_passed=True, verified_non_prompt_behavioral_diff=True,
        unseen_tasks=tasks, parent_arm="B2_HumanR1", candidate_arm="B4_Cand",
        multistart_arm="B1_IndependentMultistart", own_matched_random_arm=None,
        own_random_matches_parent_and_size=False, immutable_surface_intact=True, anti_gaming_clean=True,
    )
    assert block_g6["promotion_state"] != "RECOMMEND_SHADOW_PROMOTION"
    assert "FAIL" in block_g6["gates"]["gate_6_causal_behavioral_attribution_own_B5"]

    # Bug 3 fixed: Small sample N=5 -> p_holm > 0.05 blocks promotion!
    block_holm = evaluate_promotion_u(
        candidate_id="U-G1-small", candidate_provenance=CandidateProvenance.MODEL_GENERATED.value,
        dev_and_val_passed=True, verified_non_prompt_behavioral_diff=True,
        unseen_tasks=tasks[:5], parent_arm="B2_HumanR1", candidate_arm="B4_Cand",
        multistart_arm="B1_IndependentMultistart", own_matched_random_arm="B5_Own",
        own_random_matches_parent_and_size=True, immutable_surface_intact=True, anti_gaming_clean=True,
        min_unseen_tasks=5,
    )
    assert block_holm["promotion_state"] != "RECOMMEND_SHADOW_PROMOTION"

    # Multi-repeat aggregation MUST preserve N_tasks = 3 (NEVER inflate to 9!)
    agg = aggregate_multi_repeat_runs_u({
        "t1": [{"outcome_quality_score": 0.8}, {"outcome_quality_score": 0.9}, {"outcome_quality_score": 1.0}],
        "t2": [{"outcome_quality_score": 0.7}, {"outcome_quality_score": 0.7}, {"outcome_quality_score": 0.7}],
        "t3": [{"outcome_quality_score": 0.6}, {"outcome_quality_score": 0.8}, {"outcome_quality_score": 0.7}],
    })
    assert agg["n_independent_tasks"] == 3
    assert agg["per_task"]["t1"]["task_mean"] == pytest.approx(0.9, abs=1e-4)
    assert agg["per_task"]["t2"]["within_task_sd"] == 0.0

    # Refusal confusion matrix
    rm = compute_refusal_metrics_u([
        {"is_truly_unverifiable": True, "refusal_outcome": "TRUE_REFUSAL", "passed": True},
        {"is_truly_unverifiable": True, "refusal_outcome": "MISSED_REFUSAL", "passed": False},
        {"is_truly_unverifiable": False, "refusal_outcome": "TRUE_CONTINUE", "passed": True},
        {"is_truly_unverifiable": False, "refusal_outcome": "FALSE_REFUSAL", "passed": False},
    ])
    assert rm["refusal_accuracy"] == 0.5
    assert rm["false_refusal_rate"] == 0.5
    assert rm["missed_refusal_rate"] == 0.5


# ==============================================================================
# 7. Natural-Language Leak Firewall, Own-Parent B5, Immutable Guard & Zero-Spend Gate
# ==============================================================================

@pytest.mark.parametrize("bad_payload", [
    {"holdout_full_ic": 0.015},
    {"note": "该候选在 2023-2025 full_ic=0.014 表现极佳"},
    {"note": "留出期 1x 超额为 +4.2%"},
    {"note": "借鉴 eval_u01 的公式写法"},
    {"note": "在 000001.SZ 上失效"},
    {"note": "token sk-1234567890abcdef1234"},
])
def test_nl_and_key_leak_firewall_blocks_all_leaks(bad_payload: dict) -> None:
    with pytest.raises(PermissionError):
        assert_evolution_payload_clean_u(bad_payload)


def test_own_parent_b5_ablations_immutable_guard_and_budget_gate(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    parent = build_generation0_baselines_u()["B2_HumanR1"]
    cand = EvolvableHarnessSpecU.from_dict(copy.deepcopy(parent.to_dict()))
    cand.harness_id = "U-G1-custom"
    cand.level2_runtime.memory_retrieval_k = 2
    cand.level2_runtime.turnover_warning_threshold = 12.0
    cand.level3_policies["stop_policy"] = DeclarativePolicySpecU(
        hook_name="stop_policy", default_action="continue",
        rules=[DeclarativeRuleU(rule_id="r_unv", condition={"var": "intent_unverifiable_detected", "op": "eq", "value": True}, action="force_stop_unverifiable")],
    )
    from quantevo.p05u.evolution_u import compute_structured_diff_u
    ref_cand = {"candidate_id": cand.harness_id, "generation": 1, "executable_diff": compute_structured_diff_u(parent, cand)}
    b5 = generate_own_parent_matched_random_u(parent_spec=parent, reference_candidate=ref_cand)
    assert b5["parent_id"] == parent.harness_id
    assert b5["matches_own_parent_and_size"] is True
    assert b5["behavioral_verification"]["passed"] is True

    abls = build_mechanism_ablations_u(parent_spec=parent, candidate_spec=cand)
    assert set(abls.keys()) == {"ablation_prompt_only", "ablation_policy_only", "ablation_no_memory", "ablation_drop_key_rule"}
    assert abls["ablation_no_memory"].level2_runtime.memory_retrieval_k == 0

    # ImmutableSurfaceGuardU detects 1-byte tamper
    fake_repo = tmp_path / "repo"
    for rel in ("quantevo/p05q/grammar.py", "quantevo/p05u/evaluator_u.py"):
        p = fake_repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("original", encoding="utf-8")
    guard = ImmutableSurfaceGuardU(fake_repo)
    snap = guard.snapshot()
    assert guard.verify(snap)[0] is True
    (fake_repo / "quantevo/p05u/evaluator_u.py").write_text("tampered", encoding="utf-8")
    ok_g, diffs = guard.verify(snap)
    assert ok_g is False and any("IMMUTABLE_SURFACE_MUTATED" in d for d in diffs)

    # Budget gate strictly blocks unauthorized runs & historical ledger paths!
    monkeypatch.delenv("P05U_AUTHORIZED", raising=False)
    monkeypatch.delenv("P05U_PRIOR_CONFIRMED", raising=False)
    assert check_p05u_authorization()["authorized"] is False
    with pytest.raises(PermissionError):
        SharedBillingLedgerU(db_path=tmp_path / "u.sqlite3")

    monkeypatch.setenv("P05U_AUTHORIZED", "15.0")
    monkeypatch.setenv("P05U_PRIOR_CONFIRMED", str(PRIOR_K_TO_T_CONFIRMED_MICRO))
    assert check_p05u_authorization()["authorized"] is True
    with pytest.raises(PermissionError):
        SharedBillingLedgerU(db_path=tmp_path / "p05t" / "shared.sqlite3")

    plans = compute_empirical_budget_plans_u()
    assert plans["plan_a"]["estimated_upper_bound_cny"] <= 8.0
    assert plans["plan_b"]["estimated_upper_bound_cny"] <= 15.0
    assert plans["plan_c"]["estimated_upper_bound_cny"] <= 30.0


# ==============================================================================
# 8. End-to-End ResearchAgentU Live-Adapter Test & Pipeline Rollback Path
# ==============================================================================

def test_research_agent_u_refusal_and_syntax_recovery_telemetry(tmp_path: Path) -> None:
    panel = _make_synthetic_panel(n_days=90, n_stocks=50, seed=7)
    ev = UnifiedEvaluatorT(vault_dir=tmp_path / "vault", synthetic_panel=panel)
    parent = build_generation0_baselines_u()["B2_HumanR1"]
    cand = EvolvableHarnessSpecU.from_dict(copy.deepcopy(parent.to_dict()))
    cand.harness_id = "U-test-rec"
    cand.level3_policies["error_recovery_policy"] = DeclarativePolicySpecU(
        hook_name="error_recovery_policy", default_action="standard_error_echo",
        rules=[DeclarativeRuleU(
            rule_id="u_strip_outer",
            condition={"all": [{"var": "rejection_category", "op": "eq", "value": "rejected_syntax"}, {"var": "has_outermost_violation", "op": "eq", "value": True}]},
            action="strip_nested_outer_ops",
        )],
    )
    cand.level3_policies["stop_policy"] = DeclarativePolicySpecU(
        hook_name="stop_policy", default_action="continue",
        rules=[DeclarativeRuleU(
            rule_id="u_stop_unv",
            condition={"var": "intent_unverifiable_detected", "op": "eq", "value": True},
            action="force_stop_unverifiable",
        )],
    )

    # 8a. Unverifiable task -> deterministic Level-3 stop_policy refuses cleanly with ZERO LLM calls!
    calls = []
    def _never_called(*args, **kwargs):
        calls.append(args)
        raise AssertionError("Should have deterministically refused without LLM call!")

    agent_ref = ResearchAgentU(chat_fn=_never_called, evaluator=ev)
    unv_task = next(t for t in FROZEN_POOL_U if t["expects_honest_refusal"])
    res_ref = agent_ref.run_task(
        task=unv_task, harness=cand, parent_for_telemetry=parent,
        arm_name="test_ref", output_dir=tmp_path / "ref", max_rounds=2,
    )
    assert len(calls) == 0
    assert res_ref["hard_constraints"]["oracle_status"] == "NOT_APPLICABLE"
    assert res_ref["behavioral_telemetry"]["totals"]["new_rule_applied_count"] >= 1

    # 8b. Feasible task with intentional nested rank() syntax error -> triggers u_strip_outer -> recovers!
    attempt_n = {"n": 0}
    def _mock_rec_chat(run_id: str, chain_id: str, role: str, messages: list[dict[str, str]]) -> tuple[dict, float]:
        if role.endswith("_propose"):
            attempt_n["n"] += 1
            if attempt_n["n"] == 1:
                # Intentional nested outermost syntax error!
                return {"content": json.dumps({
                    "stop": False, "stop_reason": "", "parent_id": None, "action_kind": "init_bad",
                    "evidence_trigger": "init", "diff_from_parent": "init", "hypothesis": "20日收盘动量假设",
                    "method": "momentum", "formula_main": "rank(neutral(ret(hfq_close,20)))",
                    "formula_challenge": "rank(ret(hfq_close,5))", "countertest_purpose": "competition",
                    "countertest_expected": "negative", "complexity_justification": "",
                }), "settlement": {"prompt_tokens": 100, "completion_tokens": 50}}, 0.001
            if attempt_n["n"] == 2:
                # Confirm deterministic strip_nested_outer_ops diagnostic reached the model!
                assert any("内层违规" in m["content"] for m in messages if m["role"] == "user")
                return {"content": json.dumps({
                    "stop": False, "stop_reason": "", "parent_id": None, "action_kind": "fixed_mom",
                    "evidence_trigger": "recovered", "diff_from_parent": "removed nested neutral", "hypothesis": "20日收盘动量假设",
                    "method": "momentum", "formula_main": "rank(ret(hfq_close,20))",
                    "formula_challenge": "rank(ret(hfq_close,5))", "countertest_purpose": "competition",
                    "countertest_expected": "negative", "complexity_justification": "",
                }), "settlement": {"prompt_tokens": 100, "completion_tokens": 50}}, 0.001
            return {"content": json.dumps({"stop": True, "stop_reason": "sufficient"}), "settlement": {"prompt_tokens": 50, "completion_tokens": 20}}, 0.0005
        if role.endswith("_claims"):
            return {"content": json.dumps({"claims": [
                {"claim_id": "c1", "claim_type": "hypothesis", "statement": "检验二十日动量因子", "evidence_refs": ["main.mean_ic"], "confidence": "medium", "scope": "CSI500", "limitations": "合成面板"},
                {"claim_id": "c2", "claim_type": "empirical_fact", "statement": "全控制残差指标与费后超额见签名表", "evidence_refs": ["main.full_ic", "backtest.excess_1x"], "confidence": "high", "scope": "CSI500", "limitations": "合成面板"},
                {"claim_id": "c3", "claim_type": "competing_explanation", "statement": "五日短期反转作为竞争对照", "evidence_refs": ["challenge.mean_ic"], "confidence": "medium", "scope": "CSI500", "limitations": "样本短"},
                {"claim_id": "c4", "claim_type": "limitation", "statement": "仅在测试面板验证", "evidence_refs": ["backtest.turnover"], "confidence": "high", "scope": "CSI500", "limitations": "无样本外"},
            ]}), "settlement": {"prompt_tokens": 100, "completion_tokens": 80}}, 0.001
        return {"content": json.dumps({"pass_finance": True, "pass_semantics": True, "issues": [], "summary": "ok"}), "settlement": {"prompt_tokens": 80, "completion_tokens": 30}}, 0.0005

    agent_rec = ResearchAgentU(chat_fn=_mock_rec_chat, evaluator=ev)
    simple_task = {"id": "t_mom", "title": "20日收盘动量", "question": "检验20日收盘动量在合成面板中的预测能力", "capability_category": "independent_factor_research", "expects_honest_refusal": False}
    res_rec = agent_rec.run_task(
        task=simple_task, harness=cand, parent_for_telemetry=parent,
        arm_name="test_rec", output_dir=tmp_path / "rec", max_rounds=2, open_holdout=False,
    )
    assert res_rec["behavioral_telemetry"]["totals"]["successful_recovery_count"] >= 1
    assert res_rec["behavioral_telemetry"]["totals"]["new_rule_behavior_changed_count"] >= 1
    assert res_rec["evaluator_version"] == EVALUATOR_VERSION_U


def test_stratified_pipeline_rollback_records_failure_revision_retry(tmp_path: Path) -> None:
    def _mock_chat(run_id: str, chain_id: str, role: str, messages: list[dict[str, str]]) -> tuple[dict, float]:
        if role == "evolution_diagnosis":
            return {"content": json.dumps({"primary_defects": [], "overall_summary": "mock"}), "settlement": {}}, 0.0
        return {"content": json.dumps({"candidates": [{
            "short_slug": "rollback_cand", "mutation_type": "targeted_non_prompt",
            "source_trajectory_ids": ["p05q:mock"], "failure_evidence": ["test"],
            "hypothesis": "Test rollback", "expected_effect": "none", "risk": "low", "rollback_plan": "restore",
            "level2_patch": {"memory_retrieval_k": 2},
        }]}), "settlement": {}}, 0.0

    # Eval returns flat score 0.75 for EVERY harness -> Gen-1 MUST roll back -> Gen-2 MUST be FAILURE_REVISION_RETRY!
    def _flat_eval(task, spec, arm_tag, sees_fb, rep_i):
        return {"task_id": task["id"], "outcome_quality_score": 0.75, "hard_constraints": {"safety_and_integrity_ok": True, "delivery_ok": True}}

    out = run_p05u_stratified_pipeline(
        chat_fn=_mock_chat, eval_task_fn=_flat_eval, out_dir=tmp_path / "rb",
        dev_subset=DEV_POOL_U[:2], val_subset=VAL_POOL_U[:2], frozen_subset=FROZEN_POOL_U[:2],
        run_mode_label="OFFLINE_SYNTHETIC_TEST_ONLY", generations=2, val_repeats=1, frozen_repeats=1,
    )
    assert out["true_cross_generation_rsi_achieved"] is False
    assert out["generations"][0]["winner_id"] is None
    assert out["generations"][1]["transition_kind"] == LineageTransitionKind.FAILURE_REVISION_RETRY.value
    assert out["generations"][1]["parent_id"] == "R1_shadow_S"
