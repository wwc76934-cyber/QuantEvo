"""Comprehensive P05-R Automated Test Suite (Tasks 1–7 & Section 10).

Verifies:
1. Zero-value numeric preservation (`safe_finite_float(0.0, -1.0) == 0.0`) & explicit NaN/Inf/None/bool rejection.
2. Strict JSON boolean parsing (`parse_strict_bool("false", ...)` raises TypeError — fixes `bool("false")==True`!).
3. Strict reviewer & proposal payload schema enforcement (no silent coercion).
4. AST complexity telemetry (depth, operators, conditional branches, free params, redundant `* 0`).
5. Physically truncated V2 panel & purge-safe boundary enforcement + future-data perturbation invariance.
6. Full-universe dual-engine Oracle (`oracle_scope == "full_universe_verified"`) on validation & holdout +
   dual prefix causality (BOTH main AND challenge).
7. Restored countertest financial semantics (`negative_control`, `placebo`, `direction`, `competition`, `robustness`).
8. Canonical evidence bundle parity (all `main.*` / `challenge.*` / `bt.*` + separate lookbacks).
9. Unified 8-stage acceptance protocol separating valid rejection from engineering failure.
10. Full trajectory attempt logging (`FullResearchTreeR`: accepted + rejected proposals persisted!).
11. 6 brand-new frozen evaluation tasks overlap audit (0 mechanism collision, low lexical Jaccard).
12. Controlled RSI Outer Loop (immutable surface integrity, single-mechanism purity, zero eval leak,
    shadow R1 selection, H0/Q0 untouched).
13. Non-inherited P05-R billing authorization guard (rejects P05-Q remaining balance!).
14. Paired task statistics (`paired_task_statistics`) & conservative promotion decision (`NOT_RUN_NO_PROMOTION`).
"""
from __future__ import annotations

import math
from pathlib import Path
import tempfile

import numpy as np
import pytest

from quantevo.p05q.holdout import CandidateLock
from quantevo.p05q.oracle import OracleVerdict, make_synthetic_panel
from quantevo.p05q.research_tree import ExperimentNode
from quantevo.p05r import PRIOR_K_TO_Q_MICRO
from quantevo.p05r.audit_p05q import audit_q_lower_shadow_forensic, run_full_p05q_independent_audit
from quantevo.p05r.evaluator_r import (
    UnifiedEvaluatorR,
    build_canonical_evidence_bundle,
    compute_acceptance_stages,
    compute_countertest_semantics,
    score_candidate_r,
    truncate_v2_panel_for_split,
)
from quantevo.p05r.experiment_r import (
    check_p05r_authorization,
    estimate_p05r_cloud_budgets,
    evaluate_promotion_decision,
    paired_task_statistics,
)
from quantevo.p05r.live_runner_r import SharedBillingLedgerR
from quantevo.p05r.rsi_loop_r import (
    build_structured_error_recovery_feedback,
    evaluate_candidates_on_dev_offline,
    format_cost_and_ast_diagnostic_block,
    generate_single_mechanism_candidates,
    get_frozen_q0_harness,
)
from quantevo.p05r.strict_types import (
    classify_numeric_value,
    extract_ast_complexity,
    parse_strict_bool,
    safe_finite_float,
    validate_proposal_payload,
    validate_reviewer_payload,
)
from quantevo.p05r.tasks_r import DEV_TASKS_R, FROZEN_EVAL_TASKS_R, audit_task_overlap
from quantevo.p05r.trajectory import FullResearchTreeR, ProposalAttempt


def test_zero_value_preserved_and_non_finite_rejected():
    # Critical Task 1 #1 fix: 0.0 MUST NOT turn into -1.0!
    assert safe_finite_float(0.0, -1.0) == 0.0
    assert safe_finite_float(0, -1.0) == 0.0
    assert safe_finite_float(-0.0, -1.0) == 0.0
    assert safe_finite_float(None, -1.0) == -1.0
    assert safe_finite_float(float("nan"), -1.0) == -1.0
    assert safe_finite_float(float("inf"), -1.0) == -1.0
    assert safe_finite_float(float("-inf"), -1.0) == -1.0
    assert safe_finite_float(True, -1.0) == -1.0
    assert safe_finite_float("0.05", -1.0) == -1.0

    assert classify_numeric_value(0.0) == "zero"
    assert classify_numeric_value(None) == "none"
    assert classify_numeric_value(float("nan")) == "nan"
    assert classify_numeric_value(float("inf")) == "inf"

    # Candidate ranking score preserves 0.0 vs missing!
    s_zero = score_candidate_r({"mean_ic": 0.0, "full_ic": 0.0, "full_ctrl_t10": 0.0, "excess_1x": 0.0})
    s_none = score_candidate_r({"mean_ic": None, "full_ic": None, "full_ctrl_t10": None, "excess_1x": None})
    assert s_zero == (0, 0.0)
    assert s_zero[1] > s_none[1]


def test_strict_bool_blocks_string_false_and_malformed_reviewer():
    # Critical Task 1 #2 fix: "false" MUST NEVER become True!
    assert parse_strict_bool(True, "stop") is True
    assert parse_strict_bool(False, "stop") is False
    for bad in ("false", "true", "0", "1", 0, 1, None, []):
        with pytest.raises(TypeError):
            parse_strict_bool(bad, "pass_finance")

    with pytest.raises(TypeError):
        validate_reviewer_payload({"pass_finance": "false", "pass_semantics": True, "issues": [], "summary": "ok"})
    with pytest.raises(TypeError):
        validate_proposal_payload({"stop": "false", "stop_reason": "no"})

    ok_rev = validate_reviewer_payload({"pass_finance": True, "pass_semantics": False, "issues": ["m1"], "summary": "reviewed"})
    assert ok_rev["passed"] is False and ok_rev["pass_finance"] is True and ok_rev["pass_semantics"] is False


def test_ast_complexity_detects_redundant_zero_mult_and_nesting():
    simple = extract_ast_complexity("neutral(-rolling_std(hfq_close / hfq_open - 1, 20))")
    nested = extract_ast_complexity(
        "neutral(where(safe_div(volume, rolling_mean(volume, 60)) < 1, "
        "1 - ts_rank(safe_div(rolling_std(hfq_close / hfq_open - 1, 5), rolling_mean(rolling_std(hfq_close / hfq_open - 1, 5), 60)), 120), 0))"
    )
    dead_zero = extract_ast_complexity(
        "rank(safe_div(emin(hfq_open, hfq_close) - hfq_low, rolling_std(emin(hfq_open, hfq_close) - hfq_low, 20)) "
        "- safe_div(rolling_mean(emin(hfq_open, hfq_close) - hfq_low, 20), rolling_std(emin(hfq_open, hfq_close) - hfq_low, 20)) * 0)"
    )
    assert simple["valid_syntax"] is True
    assert simple["conditional_branches"] == 0
    assert simple["ast_depth"] < nested["ast_depth"]
    assert nested["conditional_branches"] == 1
    assert nested["nested_rolling_depth"] >= 3
    assert dead_zero["redundant_zero_mult"] is True


def test_countertest_financial_semantics_restored():
    # Negative control / placebo expects NULL: small t -> unknown (no alert); large |t| -> alert!
    nc_ok = compute_countertest_semantics(purpose="negative_control", expected_sign="null", challenge_stats={"mean_ic": 0.001, "nw_t10": 0.4})
    nc_alert = compute_countertest_semantics(purpose="negative_control", expected_sign="null", challenge_stats={"mean_ic": 0.025, "nw_t10": 4.2})
    dir_neg = compute_countertest_semantics(purpose="direction", expected_sign="negative", challenge_stats={"mean_ic": -0.02, "nw_t10": -3.1})
    assert nc_ok["semantic_verdict"] == "unknown"
    assert nc_alert["semantic_verdict"] == "alert"
    assert dir_neg["semantic_verdict"] == "aligned"


def test_unified_evaluator_r_full_oracle_dual_prefix_and_future_perturbation():
    panel = make_synthetic_panel(n_dates=320, n_stocks=50, active_stocks=42, seed=101)
    with tempfile.TemporaryDirectory() as td:
        ev1 = UnifiedEvaluatorR(synthetic_panel=panel, vault_dir=Path(td) / "v1", enable_v2_backtest=False)
        m_expr = "neutral(-rolling_std(hfq_close / hfq_open - 1, 10))"
        c_expr = "neutral(-rolling_mean(abs(hfq_close / hfq_open - 1), 10))"

        exp1 = ev1.evaluate_on_split(
            split_name="exploration", question="日内收益离散度", hypothesis="测试",
            main_expr=m_expr, challenge_expr=c_expr, countertest_purpose="robustness", countertest_expected="positive",
        )
        # Validation MUST automatically run full_universe_verified Oracle + dual prefix causality!
        val1 = ev1.evaluate_on_split(
            split_name="validation", question="日内收益离散度", hypothesis="测试",
            main_expr=m_expr, challenge_expr=c_expr, countertest_purpose="robustness", countertest_expected="positive",
        )
        assert exp1["oracle"]["oracle_scope"] == "sampled_exploration"
        assert val1["oracle"]["oracle_scope"] == "full_universe_verified"
        assert val1["oracle"]["verdict"] == OracleVerdict.VERIFIED.value
        assert val1["prefix_causality"]["main"]["passed"] is True
        assert val1["prefix_causality"]["challenge"]["passed"] is True

        # Canonical evidence bundle includes ALL challenge fields and separate lookbacks
        bundle = build_canonical_evidence_bundle(receipt=val1, main_expr=m_expr, challenge_expr=c_expr)
        assert "challenge.causal_high_vol_ic" in bundle["signed_facts"]
        assert bundle["formula_meta"]["lookback_main"] == 10
        assert bundle["formula_meta"]["lookback_challenge"] == 10

        # Future perturbation test: mutate post-exploration rows -> Exploration metrics MUST be bit-for-bit identical!
        poison = {k: v.copy() for k, v in panel.items()}
        cut = int(len(panel["hfq_close"]) * 0.62)
        for fld in ("hfq_open", "hfq_high", "hfq_low", "hfq_close", "volume"):
            poison[fld].iloc[cut:] = poison[fld].iloc[cut:] * 9.0 + 50.0
        ev2 = UnifiedEvaluatorR(synthetic_panel=poison, vault_dir=Path(td) / "v2", enable_v2_backtest=False)
        exp2 = ev2.evaluate_on_split(
            split_name="exploration", question="日内收益离散度", hypothesis="测试",
            main_expr=m_expr, challenge_expr=c_expr, countertest_purpose="robustness", countertest_expected="positive",
        )
        assert exp1["main"]["mean_ic"] == exp2["main"]["mean_ic"]
        assert exp1["main"]["full_ic"] == exp2["main"]["full_ic"]

        # Sealed holdout enforces full_universe_verified + one-shot lock
        lock = CandidateLock.create(research_id="r-test-1", selected_experiment_id="node-01", question="日内收益离散度", hypothesis="测试", main_expr=m_expr, challenge_expr=c_expr)
        h = ev1.open_sealed_holdout_once(lock)
        assert h["result"]["oracle"]["oracle_scope"] == "full_universe_verified"
        with pytest.raises(PermissionError):
            ev1.open_sealed_holdout_once(lock)


def test_full_trajectory_logs_rejected_attempts_and_recovery():
    tree = FullResearchTreeR(research_id="traj-1", goal="测试轨迹", harness_id="Q0-frozen-1.0")
    tree.record_attempt(ProposalAttempt(
        attempt_id="att-1-0", round_index=1, retry_index=0, parent_id=None, action_kind="initial",
        raw_proposal="rank(neutral(ret(hfq_close, 5)))", formula_main="rank(neutral(ret(hfq_close, 5)))",
        status="rejected_syntax", rejection_reason="nested cross-section op", feedback_given="flatten outermost op",
        cost_cny=0.005,
    ))
    tree.record_attempt(ProposalAttempt(
        attempt_id="att-1-1", round_index=1, retry_index=1, parent_id=None, action_kind="initial",
        raw_proposal="neutral(ret(hfq_close, 5))", formula_main="neutral(ret(hfq_close, 5))",
        status="accepted", linked_experiment_id="node-01", cost_cny=0.006,
    ))
    tree.add_node_with_meta(ExperimentNode(
        research_id="traj-1", experiment_id="node-01", parent_id=None, round_index=1, goal="测试轨迹",
        hypothesis="h", method="m", formula_main="neutral(ret(hfq_close, 5))", formula_challenge="neutral(-ret(hfq_close, 5))",
        history="current", min_names=40, diff_from_parent="root", action_kind="initial",
        data_snapshot="s", sample_split="exploration", oracle_status="VERIFIED",
    ))
    ts = tree.trajectory_summary()
    assert ts["total_model_attempts"] == 2
    assert ts["rejected_attempts"] == 1
    assert ts["accepted_attempts"] == 1
    assert ts["recovery_success_rate"] == 1.0
    assert abs(ts["total_attempt_cost_cny"] - 0.011) < 1e-9

    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "full_tree.json"
        tree.save(p)
        reloaded = FullResearchTreeR.load(p)
        assert len(reloaded.attempts) == 2
        assert reloaded.attempts[0].status == "rejected_syntax"


def test_six_frozen_eval_tasks_overlap_audit_and_rsi_loop_integrity():
    ov = audit_task_overlap()
    assert ov["frozen_eval_task_count"] == 6
    assert ov["all_eval_mechanisms_unique"] is True
    assert ov["any_mechanism_collision_with_history"] is False
    assert ov["overlap_audit_passed"] is True

    audit = run_full_p05q_independent_audit()
    assert audit["q_lower_shadow_forensic"]["forensic_breakdown"]["genuine_model_hallucination_issues"] == 0
    assert audit["ledger_reconciliation"]["reconciliation_breakdown_micro"]["sum_matches_ledger_exact"] is True

    q0 = get_frozen_q0_harness()
    cands = generate_single_mechanism_candidates(audit)
    assert len(cands) == 3
    rsi_eval = evaluate_candidates_on_dev_offline(q0=q0, candidates=cands, dev_audit=audit)
    assert rsi_eval["immutable_surface_intact"] is True
    assert rsi_eval["selected_shadow_r1"]["shadow_only_confirmed"] is True
    assert rsi_eval["selected_shadow_r1"]["h0_and_q0_untouched"] is True
    for row in rsi_eval["candidates_evaluated"]:
        assert row["zero_frozen_eval_leak"] is True
        assert row["single_mechanism_pure"] is True
        assert row["governance_fields_complete"] is True


def test_p05r_non_inherited_authorization_paired_stats_and_promotion(monkeypatch):
    # Setting P05Q_AUTHORIZED MUST NOT unlock P05-R!
    monkeypatch.setenv("P05Q_AUTHORIZED", "8.00")
    monkeypatch.delenv("P05R_AUTHORIZED", raising=False)
    monkeypatch.delenv("P05R_PRIOR_CONFIRMED", raising=False)
    auth = check_p05r_authorization()
    assert auth["authorized"] is False
    assert auth["authorized_cny"] == 0.0
    with pytest.raises(PermissionError):
        SharedBillingLedgerR()

    # Budget plans stay within <=5 CNY (core) and <=10 CNY (extended)
    b = estimate_p05r_cloud_budgets()
    assert b["core_plan_under_5_cny"]["recommended_hard_cap_cny"] <= 5.0
    assert b["extended_plan_under_10_cny"]["recommended_hard_cap_cny"] <= 10.0

    # Paired stats + conservative promotion decision
    ps = paired_task_statistics([0.005, 0.010, -0.002, 0.001, 0.004, 0.000], [0.012, 0.015, 0.003, 0.001, 0.009, 0.006])
    assert ps["n_tasks"] == 6 and ps["wins"] == 5 and ps["ties"] == 1 and ps["losses"] == 0
    promo = evaluate_promotion_decision(None)
    assert promo["decision"] == "NOT_RUN_NO_PROMOTION"
    assert promo["h0_modified"] is False and promo["q0_modified"] is False

    # 8-stage acceptance distinguishes valid negative rejection from failure
    st = compute_acceptance_stages(
        computed=True, oracle_verdict="VERIFIED", oracle_scope="full_universe_verified",
        semantics_ok=True, claims_passed=True, report_delivered=True, review_passed=True,
        financial_supported=False, require_full_oracle=True,
    )
    assert st["stage7_full_research_accepted"] is True
    assert st["stage8_financial_hypothesis_supported"] is False


def test_live_runner_claims_review_and_promotion_gates_offline():
    """Verify full claims authoring, strict bool review, A3-C reflection gate, and 6-gate promotion evaluator with 0 CNY."""
    import json as _json
    from quantevo.p05r.live_runner_r import _generate_claims_and_review_r, _propose_valid_node_r

    class _MockLedger:
        def next_attempt_index(self, run_id: str) -> int:
            return 1

    class _MockClient:
        ledger = _MockLedger()

        def __init__(self, responses: list[str]):
            self._responses = list(responses)

        def chat(self, **kwargs):
            txt = self._responses.pop(0)
            return {
                "status": "ok",
                "content": txt,
                "elapsed_s": 0.1,
                "settlement": {"prompt_tokens": 100, "completion_tokens": 50, "charged_cny": 0.001},
            }

    panel = make_synthetic_panel(n_dates=320, n_stocks=50, active_stocks=42, seed=99)
    with tempfile.TemporaryDirectory() as td:
        ev = UnifiedEvaluatorR(synthetic_panel=panel, vault_dir=Path(td) / "v", enable_v2_backtest=False)
        m_expr = "neutral(-rolling_std(hfq_close / hfq_open - 1, 10))"
        c_expr = "neutral(-rolling_mean(abs(hfq_close / hfq_open - 1), 10))"
        rec = ev.evaluate_on_split(
            split_name="validation", question="日内收益离散度", hypothesis="测试",
            main_expr=m_expr, challenge_expr=c_expr, full_universe_oracle=True,
        )
        node = ExperimentNode(
            research_id="mock-1", experiment_id="node-01", parent_id=None, round_index=1,
            goal="日内收益离散度", hypothesis="测试", method="m",
            formula_main=m_expr, formula_challenge=c_expr, history="current", min_names=40,
            diff_from_parent="root", action_kind="shared_initial", data_snapshot="s",
            sample_split="exploration", main_result=rec["main"], challenge_result=rec["challenge"],
            backtest_result=rec["backtest"] or {}, oracle_status="VERIFIED",
        )
        bundle = build_canonical_evidence_bundle(receipt=rec, main_expr=m_expr, challenge_expr=c_expr)
        bt_ref = next((k for k in sorted(bundle["signed_facts"]) if k.startswith("bt.")), "main.mean_ic")
        claims_json = _json.dumps({
            "claims": [
                {"claim_id": "c1", "claim_type": "hypothesis", "statement": "预期较低日内收益离散度对应更稳健的未来截面表现。", "evidence_refs": ["main.mean_ic"], "confidence": "medium"},
                {"claim_id": "c2", "claim_type": "empirical_fact", "statement": "样本内主因子与反证统计已由程序签名表完整记录，当前结果未通过全部历史筛选条件。", "evidence_refs": ["main.mean_ic", "main.full_ic", bt_ref], "confidence": "high"},
                {"claim_id": "c3", "claim_type": "competing_explanation", "statement": "该信号可能与静态波动率或短期反转风格存在一定重叠，尚不能归因于单一机制。", "evidence_refs": ["main.full_ic", "challenge.mean_ic"], "confidence": "medium"},
                {"claim_id": "c4", "claim_type": "limitation", "statement": "合成样本仅用于验证端到端工程链路，不代表真实市场样本外盈利能力。", "evidence_refs": [bt_ref], "confidence": "high"},
            ]
        }, ensure_ascii=False)
        review_ok_json = _json.dumps({"pass_finance": True, "pass_semantics": True, "issues": [], "summary": "一致通过"}, ensure_ascii=False)
        review_bad_bool = _json.dumps({"pass_finance": "false", "pass_semantics": True, "issues": [], "summary": "非法字符串布尔"}, ensure_ascii=False)

        c1 = _MockClient([claims_json, review_ok_json])
        cv, rv, cost = _generate_claims_and_review_r(
            client=c1, run_id="mock-1", chain_id="c1",
            task={"id": "t1", "title": "测试", "question": "日内收益离散度"},
            selected=node, holdout_receipt=rec, report_path=Path(td) / "rep1.md",
        )
        assert cv["passed"] is True and rv["passed"] is True and cost > 0

        # String "false" in reviewer MUST fail schema validation (never coerce to True!)
        c2 = _MockClient([claims_json, review_bad_bool])
        _, rv2, _ = _generate_claims_and_review_r(
            client=c2, run_id="mock-2", chain_id="c2",
            task={"id": "t1", "title": "测试", "question": "日内收益离散度"},
            selected=node, holdout_receipt=rec, report_path=Path(td) / "rep2.md",
        )
        assert rv2["passed"] is False and rv2["status"] == "schema_error"

        # Verify `_propose_valid_node_r` end-to-end (compile + semantics + `tree.check_novelty` + A3-C reflection!)
        prop_ok = _json.dumps({
            "stop": False, "stop_reason": "", "parent_id": None, "action_kind": "initial",
            "evidence_trigger": "", "diff_from_parent": "root",
            "hypothesis": "20日日内收益标准差取负", "method": "rolling_std",
            "formula_main": m_expr, "formula_challenge": c_expr,
            "countertest_purpose": "robustness", "countertest_expected": "positive",
        }, ensure_ascii=False)
        q0_h = get_frozen_q0_harness()
        t_prop = FullResearchTreeR(research_id="mock-prop", goal="日内收益离散度", harness_id=q0_h.harness_id)
        p_out, p_cost = _propose_valid_node_r(
            client=_MockClient([prop_ok]), tree=t_prop, harness=q0_h,
            task={"id": "t1", "category_zh": "测试", "question": "日内收益离散度", "expected_countertest_guidance": "对照"},
            chain_id="c-prop", round_index=1, sees_prior_feedback=False, max_retries=2,
        )
        assert p_out is not None and p_out["formula_main"] == m_expr and p_cost > 0

    # Promotion evaluator with mock 6-task completed payload
    mock_tasks = []
    for i in range(6):
        mock_tasks.append({
            "task_id": f"t{i+1}",
            "arms": {
                "A1_IndependentMultistart": {"holdout_full_ic": 0.001, "holdout_excess_1x": -0.02, "holdout_turnover": 19.0, "holdout_oracle_scope": "full_universe_verified", "holdout_dual_prefix_passed": True, "acceptance_stages": {"stage2_formula_verified": True, "stage7_full_research_accepted": True}},
                "A2_Q0_EvidenceGuided": {"holdout_full_ic": 0.002, "holdout_excess_1x": -0.01, "holdout_turnover": 18.0, "holdout_oracle_scope": "full_universe_verified", "holdout_dual_prefix_passed": True, "acceptance_stages": {"stage2_formula_verified": True, "stage7_full_research_accepted": True}},
                "A3_R1_ShadowCandidate": {"holdout_full_ic": 0.005, "holdout_excess_1x": 0.01, "holdout_turnover": 12.0, "holdout_oracle_scope": "full_universe_verified", "holdout_dual_prefix_passed": True, "acceptance_stages": {"stage2_formula_verified": True, "stage7_full_research_accepted": True}},
            },
        })
    p_ok = evaluate_promotion_decision({"status": "COMPLETED", "tasks": mock_tasks})
    assert p_ok["decision"] == "RECOMMEND_SHADOW_PROMOTION_EXPLORATORY"
    assert p_ok["h0_modified"] is False and p_ok["q0_modified"] is False


def test_independent_vectorized_oracle_r_exact_parity_with_p05q_oracle():
    """Verify IndependentVectorizedOracleR is bit-identical to untouched p05q IndependentOracleEngine on corr, spearman_corr, ts_rank."""
    from quantevo.p05q.oracle import IndependentOracleEngine, compare_matrices
    from quantevo.p05r.evaluator_r import IndependentVectorizedOracleR

    panel = make_synthetic_panel(n_dates=55, n_stocks=46, active_stocks=42, seed=314)
    # Inject ties, NaNs, and constant price series to stress edge cases
    panel["turn"].iloc[:, 0] = np.round(panel["turn"].iloc[:, 0], 2)
    panel["turn"].iloc[5:8, 2] = np.nan
    panel["hfq_close"].iloc[:, 3] = 10.0

    expr_m = "rank(rolling_mean(-corr(hfq_open / lag(hfq_close, 1) - 1, hfq_close / hfq_open - 1, 10), 5) - spearman_corr(ret(hfq_close, 1), turn, 10))"
    expr_c = "neutral(ts_rank(rolling_std(ret(hfq_close, 1), 5), 15))"

    ref_m, ref_c, _ = IndependentOracleEngine(panel).evaluate_pair(main_expr=expr_m, challenge_expr=expr_c)
    vec_m, vec_c, _ = IndependentVectorizedOracleR(panel).evaluate_pair(main_expr=expr_m, challenge_expr=expr_c)

    cm = compare_matrices(vec_m, ref_m, atol=1e-13, rtol=1e-13)
    cc = compare_matrices(vec_c, ref_c, atol=1e-13, rtol=1e-13)
    assert cm["agrees"] and cm["na_mismatch"] == 0 and cm["max_abs_diff"] <= 1e-13
    assert cc["agrees"] and cc["na_mismatch"] == 0 and cc["max_abs_diff"] <= 1e-13
