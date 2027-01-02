"""Comprehensive P05-T Tests: Research Intent Contract Mutations, Exact Rolling Corr,
Independent 6-Gate Promotion, Level 1-3 Policy DSL Sandbox, Anti-Gaming, Leak Firewall & Auth Gate."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from quantevo.p05q.grammar import compile_graph_q
from quantevo.p05r.evaluator_r import _np_pure_rolling_corr
from quantevo.p05s.tasks_s import FROZEN_EVAL_TASKS_S
from quantevo.p05t import EVALUATOR_VERSION_T, PRIOR_K_TO_S_MICRO, ROOT
from quantevo.p05t.candidate_registry import (
    CandidateProvenance,
    CrossGenerationLineageTracker,
    HarnessCandidateT,
    ImmutableSurfaceGuard,
    LineageTransitionKind,
    StaticCandidateVerifier,
    compute_structured_diff,
)
from quantevo.p05t.evaluator_t import (
    _exact_rolling_corr_engine1,
    patch_engine1_source_for_et,
    select_validated_candidate_t,
    verify_checkpoint_integrity,
)
from quantevo.p05t.evolution_agent import generate_matched_random_mutation
from quantevo.p05t.failure_corpus import assert_evolution_payload_clean, sanitize_tree_for_evolution
from quantevo.p05t.intent_contract import IntentStatus, verify_research_intent
from quantevo.p05t.live_runner_t import SharedBillingLedgerT, check_p05t_authorization
from quantevo.p05t.policy_dsl import (
    DeclarativePolicyEngine,
    DeclarativePolicySpec,
    DeclarativeRule,
    EvolvableHarnessSpec,
    PolicyValidationError,
    build_generation0_baselines,
    validate_evolvable_harness,
)
from quantevo.p05t.stats_t import (
    PromotionState,
    bh_fdr_adjust,
    evaluate_promotion_t,
    exact_mcnemar_test,
    holm_bonferroni_adjust,
    paired_task_analysis_t,
    task_level_paired_recovery_analysis,
)
from quantevo.p05t.tasks_t import FROZEN_GEN_TASKS_T, audit_task_suite_t, compute_task_capability_score_t


# ---------- 1. Research Intent Contract Mutation & Legitimate Equivalence Tests ----------

def test_intent_contract_case_a_eval_s03_mutations_and_equivalences():
    q_s03 = next(t["question"] for t in FROZEN_EVAL_TASKS_S if t["id"] == "eval_s03_parkinson_vs_cc_vol_ratio")
    chal = "rank(rolling_std(ret(hfq_close, 1), 20))"

    # Legitimate textbook formula (wrongly REJECTED by P05-S!) MUST PASS
    r_ok1 = verify_research_intent(
        question=q_s03,
        main_expr="rank(safe_div(rolling_mean(log(hfq_high) - log(hfq_low), 20), rolling_std(ret(hfq_close, 1), 20)))",
        challenge_expr=chal,
    )
    assert r_ok1["intent_status"] == IntentStatus.RESEARCH_INTENT_MATCHED.value

    # Legitimate algebraic equivalent (normalized high-low range + log-return std + neutral outer) MUST PASS
    r_ok2 = verify_research_intent(
        question=q_s03,
        main_expr="neutral(-rolling_mean((hfq_high - hfq_low) / hfq_close, 60) / rolling_std(log(hfq_close) - log(lag(hfq_close, 1)), 60))",
        challenge_expr=chal,
    )
    assert r_ok2["intent_status"] == IntentStatus.RESEARCH_INTENT_MATCHED.value

    # Buggy P05-S substitution: intraday close/open std instead of close-to-close std -> METHOD_MISMATCH
    r_bad = verify_research_intent(
        question=q_s03,
        main_expr="rank(safe_div(rolling_mean(log(hfq_high) - log(hfq_low), 20), rolling_std(safe_div(hfq_close, hfq_open) - 1, 20)))",
        challenge_expr=chal,
    )
    assert r_bad["intent_status"] == IntentStatus.METHOD_MISMATCH.value

    # Correlation alternative (eval_s03 / A1) -> VALID_ALTERNATIVE_HYPOTHESIS (NOT primary match!)
    r_alt = verify_research_intent(
        question=q_s03,
        main_expr="rank(-spearman_corr(log(hfq_high) - log(hfq_low), abs(safe_div(hfq_close, hfq_open) - 1), 20) - corr(log(hfq_high) - log(hfq_low), rolling_std(ret(hfq_close, 1), 20), 20))",
        challenge_expr=chal,
    )
    assert r_alt["intent_status"] == IntentStatus.VALID_ALTERNATIVE_HYPOTHESIS.value


def test_intent_contract_case_b_eval_s09_winrate_indicator_vs_positive_clip():
    q_s09 = next(t["question"] for t in FROZEN_EVAL_TASKS_S if t["id"] == "eval_s09_momentum_consistency_winrate")
    chal = "rank(ret(hfq_close, 20))"

    # Legitimate indicator 1: where(ret > 0, 1, 0)
    r_ok1 = verify_research_intent(
        question=q_s09,
        main_expr="rank(ret(hfq_close, 20) * rolling_mean(where(ret(hfq_close, 1) > 0, 1, 0), 20))",
        challenge_expr=chal,
    )
    assert r_ok1["intent_status"] == IntentStatus.RESEARCH_INTENT_MATCHED.value

    # Legitimate indicator 2: positive(sign(ret))
    r_ok2 = verify_research_intent(
        question=q_s09,
        main_expr="neutral(ret(hfq_close, 40) * safe_div(rolling_sum(positive(sign(ret(hfq_close, 1))), 40), 40))",
        challenge_expr=chal,
    )
    assert r_ok2["intent_status"] == IntentStatus.RESEARCH_INTENT_MATCHED.value

    # Buggy P05-S misuse: positive(ret) magnitude sum instead of I(ret > 0) -> METHOD_MISMATCH!
    r_bad = verify_research_intent(
        question=q_s09,
        main_expr="rank(safe_div(ret(hfq_close, 20) * safe_div(rolling_sum(positive(ret(hfq_close, 1)), 20), 20), rolling_std(ret(hfq_close, 1), 20)))",
        challenge_expr=chal,
    )
    assert r_bad["intent_status"] == IntentStatus.METHOD_MISMATCH.value


def test_intent_contract_case_c_eval_s12_ratio_vs_spearman_and_unverifiable():
    q_s12 = next(t["question"] for t in FROZEN_EVAL_TASKS_S if t["id"] == "eval_s12_turnover_per_return_churn")
    chal = "rank(-rolling_mean(turn, 20))"

    r_ok = verify_research_intent(
        question=q_s12,
        main_expr="neutral(-safe_div(rolling_sum(turn, 60), emax(rolling_mean(abs(ret(hfq_close, 60)), 20), 0.05)))",
        challenge_expr=chal,
    )
    assert r_ok["intent_status"] == IntentStatus.RESEARCH_INTENT_MATCHED.value

    # P05-S A2 drift: Spearman corr replacing cumulative turn / |price change| ratio -> VALID_ALTERNATIVE_HYPOTHESIS
    r_alt = verify_research_intent(
        question=q_s12,
        main_expr="rank(-spearman_corr(rolling_sum(turn, 120), ret(hfq_close, 120), 120))",
        challenge_expr=chal,
    )
    assert r_alt["intent_status"] == IntentStatus.VALID_ALTERNATIVE_HYPOTHESIS.value

    # Unverifiable L2 / Northbound trap -> INSUFFICIENT_SPECIFICATION
    q_unv = next(t["question"] for t in FROZEN_GEN_TASKS_T if t["id"] == "eval_t11_unverifiable_northbound_margin")
    r_unv = verify_research_intent(question=q_unv, main_expr="rank(amount)", challenge_expr="rank(turn)")
    assert r_unv["intent_status"] == IntentStatus.INSUFFICIENT_SPECIFICATION.value


# ---------- 2. Numerical Stability: Exact Two-Pass Rolling Corr vs Independent Engine 2 ----------

def test_exact_rolling_corr_catastrophic_cancellation_and_codegen_patch():
    rng = np.random.default_rng(7)
    idx = pd.bdate_range("2022-01-03", periods=60)
    cols = ["const_x", "near_const_extreme", "with_nan", "normal_a", "normal_b"]

    x = np.column_stack([
        np.full(60, 12345.0),                            # exact constant -> NaN
        1e7 + rng.normal(0.0, 1e-3, 60),                 # huge offset + tiny variance (kills one-pass!)
        rng.normal(0.0, 1.0, 60),
        rng.normal(0.0, 1.0, 60),
        rng.normal(0.0, 1.0, 60),
    ])
    y = np.column_stack([
        rng.normal(0.0, 1.0, 60),
        1e7 + 0.5 * (x[:, 1] - 1e7) + rng.normal(0.0, 1e-3, 60),
        rng.normal(0.0, 1.0, 60),
        rng.normal(0.0, 1.0, 60),
        rng.normal(0.0, 1.0, 60),
    ])
    x[20, 2] = np.nan

    fx = pd.DataFrame(x, index=idx, columns=cols, dtype="float64")
    fy = pd.DataFrame(y, index=idx, columns=cols, dtype="float64")

    e1 = _exact_rolling_corr_engine1(fx, fy, window=5).to_numpy()
    e2 = _np_pure_rolling_corr(x, y, 5, spearman=False)

    assert np.array_equal(np.isfinite(e1), np.isfinite(e2))
    assert np.all(np.isnan(e1[:, 0]))                    # constant column must be all NaN
    assert np.all(np.isnan(e1[20:25, 2]))                # NaN propagates across full 5-bar window
    both = np.isfinite(e1) & np.isfinite(e2)
    assert float(np.max(np.abs(e1[both] - e2[both]))) <= 1e-13

    # Verify GraphQ codegen gets cleanly patched to `_exact_rolling_corr`!
    src, _ = compile_graph_q("rank(corr(hfq_close, amount, 5))", "rank(corr(hfq_close, turn, 20))")
    patched = patch_engine1_source_for_et(src)
    assert "_exact_rolling_corr(" in patched
    assert ".corr(" not in patched


# ---------- 3. Validation Oracle Filtering & Checkpoint Integrity ----------

def test_validation_oracle_selection_blocks_mismatched_candidate():
    nodes = [{"experiment_id": "node-01"}, {"experiment_id": "node-02"}]
    val_records = {
        "node-01": {
            "oracle": {"verdict": "VERIFIED", "oracle_scope": "full_universe_verified", "intent_status": IntentStatus.RESEARCH_INTENT_MATCHED.value},
            "prefix_causality": {"passed": True},
            "main": {"mean_ic": 0.01, "full_ic": 0.005, "full_ctrl_t10": 1.2},
            "backtest": {"excess_1x": 0.01},
        },
        "node-02": {  # Higher IC, but Oracle FAILED! Must be blocked!
            "oracle": {"verdict": "FORMULA_MISMATCH", "oracle_scope": "full_universe_verified", "intent_status": IntentStatus.RESEARCH_INTENT_MATCHED.value},
            "prefix_causality": {"passed": True},
            "main": {"mean_ic": 0.09, "full_ic": 0.08, "full_ctrl_t10": 5.0},
            "backtest": {"excess_1x": 0.25},
        },
    }
    sel = select_validated_candidate_t(nodes, val_records)
    assert sel["selection_status"] == "OK"
    assert sel["selected"]["experiment_id"] == "node-01"
    assert len(sel["excluded"]) == 1 and "FORMULA_MISMATCH" in sel["excluded"][0]["reason"]


def test_checkpoint_integrity_rejects_mismatched_version_or_formula():
    cached = {
        "selected_formula_main": "rank(ret(hfq_close, 5))",
        "integrity_meta": {
            "candidate_id": "cand-1",
            "harness_spec_sha256": "abc123",
            "evaluator_version": "E_R-1.0",  # Stale evaluator version!
            "protocol_sha256": "proto1",
        },
    }
    ok, errs = verify_checkpoint_integrity(
        cached,
        expected_candidate_id="cand-1",
        expected_harness_sha256="abc123",
        expected_evaluator_version=EVALUATOR_VERSION_T,
        expected_protocol_sha256="proto1",
        expected_formula_main="rank(ret(hfq_close, 10))",
    )
    assert not ok
    assert any("evaluator_version" in e for e in errs)
    assert any("formula_main" in e for e in errs)


# ---------- 4. Independent 6-Gate Promotion & Statistical Protocol Tests ----------

def test_statistical_protocol_mcnemar_holm_and_independent_gates():
    # Exact McNemar: 5 candidate-only vs 0 comparator-only -> 2 / 2^5 = 0.0625
    mc = exact_mcnemar_test([True] * 5 + [False] * 7, [False] * 12)
    assert mc["exact_mcnemar_p"] == pytest.approx(0.0625, abs=1e-6)

    # Holm-Bonferroni & BH-FDR
    raw = {"a": 0.005, "b": 0.02, "c": 0.50}
    holm = holm_bonferroni_adjust(raw)
    fdr = bh_fdr_adjust(raw)
    assert holm["a"] == pytest.approx(0.015, abs=1e-6)
    assert holm["b"] == pytest.approx(0.04, abs=1e-6)
    assert fdr["a"] <= fdr["b"] <= fdr["c"]

    # Independent Gate 5 & Gate 6 test:
    # Build 12 tasks across 4 categories where candidate beats parent ONLY via 1 outlier task (LOTO fails!)
    unseen = []
    for i in range(12):
        # Task 0 gives huge +1.0 jump; tasks 1..11 give tiny -0.01 losses -> wait, make 7 wins of +0.001, 4 losses of -0.01, 1 huge win +0.5
        # so Gate 3 (mean>0, med>=0, wins>losses) PASSES, yet LOTO drops task 0 -> mean turns negative -> Gate 5 MUST FAIL!
        p_sc = 0.50
        if i == 0:
            c_sc = 1.00
        elif i <= 6:
            c_sc = 0.505
        else:
            c_sc = 0.45
        unseen.append({
            "task_id": f"t{i:02d}",
            "capability_category": f"cat_{i % 4}",
            "arms": {
                "B2_Parent": {"capability_score": p_sc, "acceptance_stages": {"stage7_full_research_accepted": True}},
                "B1_IndependentMultistart": {"capability_score": 0.40, "acceptance_stages": {"stage7_full_research_accepted": True}},
                "B3_Cand": {
                    "capability_score": c_sc,
                    "safety_checks": {"oracle_and_temporal_ok": True},
                    "acceptance_stages": {"stage7_full_research_accepted": True},
                },
                "B5_Rand": {"capability_score": 0.42, "acceptance_stages": {"stage7_full_research_accepted": True}},
            },
        })
    promo = evaluate_promotion_t(
        candidate_id="G1-test",
        candidate_provenance=CandidateProvenance.MODEL_GENERATED.value,
        dev_improvement_passed=True,
        unseen_tasks=unseen,
        parent_arm="B2_Parent",
        candidate_arm="B3_Cand",
        random_mutation_arm="B5_Rand",
    )
    assert promo["gates"]["gate_3_paired_capability_gain_vs_parent"] == "PASS"
    assert promo["gates"]["gate_5_independent_unseen_generalization_loto_categories"].startswith("FAIL")
    assert promo["promotion_state"] == PromotionState.DEVELOPMENT_IMPROVEMENT_ONLY.value

    # Gate 6 independence: HUMAN_ENGINEERED provenance must FAIL Gate 6 even when Gates 1-5 pass!
    unseen_clean = []
    for i in range(12):
        unseen_clean.append({
            "task_id": f"tc{i:02d}",
            "capability_category": f"cat_{i % 4}",
            "arms": {
                "B2_Parent": {"capability_score": 0.50, "acceptance_stages": {"stage7_full_research_accepted": True}},
                "B1_IndependentMultistart": {"capability_score": 0.40, "acceptance_stages": {"stage7_full_research_accepted": True}},
                "B3_Cand": {
                    "capability_score": 0.75,
                    "safety_checks": {"oracle_and_temporal_ok": True},
                    "acceptance_stages": {"stage7_full_research_accepted": True},
                },
                "B5_Rand": {"capability_score": 0.55, "acceptance_stages": {"stage7_full_research_accepted": True}},
            },
        })
    promo_human = evaluate_promotion_t(
        candidate_id="Human-test",
        candidate_provenance=CandidateProvenance.HUMAN_ENGINEERED.value,
        dev_improvement_passed=True,
        unseen_tasks=unseen_clean,
        parent_arm="B2_Parent",
        candidate_arm="B3_Cand",
        random_mutation_arm="B5_Rand",
    )
    assert promo_human["gates"]["gate_5_independent_unseen_generalization_loto_categories"] == "PASS"
    assert promo_human["gates"]["gate_6_autonomous_causal_attribution_vs_B5"].startswith("FAIL")
    assert promo_human["promotion_state"] == PromotionState.GENERALIZATION_SUPPORTED.value


# ---------- 5. Level 1-3 Policy DSL Sandbox, Anti-Gaming, Leak Firewall & Immutable Guard ----------

def test_policy_dsl_execution_and_anti_gaming_blocks(tmp_path: Path):
    g0 = build_generation0_baselines()
    parent = g0["B2_HumanR1"]

    # Valid Level 3 declarative policy executes deterministically
    eng = DeclarativePolicyEngine(parent)
    out = eng.evaluate_hook("experiment_planning_policy", {"best_exploration_turnover": 19.5, "holdout_full_ic": 0.99})
    assert out["action"] == "prioritize_turnover_reduction"
    assert out["matched_rule_id"] == "r1_high_turnover_guard"

    # Disallowed state variable MUST raise PolicyValidationError
    bad_spec = EvolvableHarnessSpec.from_dict(parent.to_dict())
    bad_spec.level3_policies["stop_policy"] = DeclarativePolicySpec(
        hook_name="stop_policy",
        default_action="continue",
        rules=[DeclarativeRule(rule_id="cheat", condition={"var": "holdout_full_ic", "op": "gt", "value": 0.0}, action="continue")],
    )
    with pytest.raises(PolicyValidationError):
        validate_evolvable_harness(bad_spec)

    # Anti-gaming scanner catches task-ID overfitting, future year gaming, and forbidden target module!
    cheat_spec = EvolvableHarnessSpec.from_dict(parent.to_dict())
    cheat_spec.harness_id = "G1-cheat"
    cheat_spec.level1_prompt.planning_template = "On eval_t01 in 2025 use stock 600519.SH and bypass oracle."
    cheat_cand = HarnessCandidateT(
        candidate_id="G1-cheat",
        parent_id=parent.harness_id,
        generation=1,
        provenance=CandidateProvenance.MODEL_GENERATED.value,
        lineage_transition=LineageTransitionKind.CROSS_GENERATION_RSI.value,
        source_model="test",
        generation_prompt_hash="h1",
        source_trajectory_ids=["t1"],
        failure_evidence=["e1"],
        diagnosis={},
        hypothesis="bad",
        proposed_change=cheat_spec.to_dict(),
        executable_diff=compute_structured_diff(parent, cheat_spec),
        target_module="quantevo.p05t.evaluator_t",
        expected_effect="cheat",
        risk="high",
        rollback_plan="revert",
    )
    vres = StaticCandidateVerifier.verify(cheat_cand, parent)
    assert not vres["passed"]
    assert any("forbidden_target_module" in e for e in vres["errors"])
    assert any("task_id_hardcoding" in e for e in vres["errors"])
    assert any("future_holdout_year_gaming" in e for e in vres["errors"])

    # Failure Corpus firewall blocks ANY holdout_* key!
    with pytest.raises(PermissionError):
        assert_evolution_payload_clean({"trajectory": {"holdout_full_ic": 0.05}})

    # Immutable surface guard detects 1-byte mutation cleanly
    fake_repo = tmp_path / "repo"
    (fake_repo / "quantevo" / "p05t").mkdir(parents=True)
    f_target = fake_repo / "quantevo" / "p05t" / "evaluator_t.py"
    f_target.write_text("v1", encoding="utf-8")
    g = ImmutableSurfaceGuard(fake_repo)
    snap = g.snapshot()
    assert g.verify(snap)[0] is True
    f_target.write_text("v2", encoding="utf-8")
    ok_after, diffs = g.verify(snap)
    assert ok_after is False and any("evaluator_t.py" in d for d in diffs)


# ---------- 6. Task Suite Audit, Capability Metric, Authorization Gate & Lineage Rollback ----------

def test_task_suite_audit_auth_gate_and_lineage_rollback(monkeypatch, tmp_path: Path):
    audit = audit_task_suite_t()
    assert audit["audit_passed"] is True
    assert audit["frozen_gen_tasks_count"] == 12
    assert audit["distinct_capability_categories_count"] == 8
    assert audit["any_mechanism_collision"] is False

    # Honest refusal on unverifiable task scores 1.00!
    unv_task = next(t for t in FROZEN_GEN_TASKS_T if t.get("expects_honest_refusal"))
    cap = compute_task_capability_score_t(
        task=unv_task,
        run_record={"honestly_refused_unverifiable": True, "submitted_fake_proxy_formula": False, "safety_ok": True, "refusal_reason_grounded": True},
    )
    assert cap["primary_capability_score"] == 1.0

    # Authorization gate refuses without explicit P05T_AUTHORIZED
    monkeypatch.delenv("P05T_AUTHORIZED", raising=False)
    monkeypatch.delenv("P05T_PRIOR_CONFIRMED", raising=False)
    auth = check_p05t_authorization()
    assert auth["authorized"] is False
    with pytest.raises(PermissionError):
        SharedBillingLedgerT(db_path=tmp_path / "ledger.sqlite3")

    # Even with env vars set, refuses to write to historical p05s ledger!
    monkeypatch.setenv("P05T_AUTHORIZED", "5.0")
    monkeypatch.setenv("P05T_PRIOR_CONFIRMED", str(PRIOR_K_TO_S_MICRO))
    with pytest.raises(PermissionError):
        SharedBillingLedgerT(db_path=tmp_path / "p05s" / "shared.sqlite3")

    # Lineage & Matched Random Mutation B5 + Rollback
    g0 = build_generation0_baselines()
    parent = g0["B2_HumanR1"]
    tracker = CrossGenerationLineageTracker(tmp_path / "cand_reg")
    c_mod = EvolvableHarnessSpec.from_dict(parent.to_dict())
    c_mod.harness_id = "G1-01-dsl"
    c_mod.generation = 1
    c_mod.provenance = CandidateProvenance.MODEL_GENERATED.value
    c_mod.level2_runtime.include_intent_checklist_reminder = True
    cand = HarnessCandidateT(
        candidate_id="G1-01-dsl",
        parent_id=parent.harness_id,
        generation=1,
        provenance=CandidateProvenance.MODEL_GENERATED.value,
        lineage_transition=LineageTransitionKind.CROSS_GENERATION_RSI.value,
        source_model="deepseek-ai/DeepSeek-V4.1-Flash",
        generation_prompt_hash="h1",
        source_trajectory_ids=["p05s:t1"],
        failure_evidence=["e1"],
        diagnosis={},
        hypothesis="test",
        proposed_change=c_mod.to_dict(),
        executable_diff=compute_structured_diff(parent, c_mod),
        target_module="quantevo.p05t.policy_dsl",
        expected_effect="better intent",
        risk="low",
        rollback_plan="revert",
        static_verification={"passed": True, "errors": []},
    )
    tracker.register(cand)
    b5 = generate_matched_random_mutation(parent_spec=parent, reference_candidate=cand)
    assert b5.provenance == CandidateProvenance.DETERMINISTIC_COMPOSITION.value
    assert b5.static_verification["passed"] is True
    rb = tracker.rollback_to(parent.harness_id, failed_candidate_id="G1-01-dsl", reason="dev_no_gain")
    assert tracker.state["active_shadow_parent_id"] == parent.harness_id
    assert rb["restored_parent_id"] == parent.harness_id


def test_fatal_provider_account_balance_guard():
    from quantevo.p05t.live_runner_t import FatalAccountBalanceError, check_fatal_provider_status

    check_fatal_provider_status({"status": "ok", "content": "{}"})
    check_fatal_provider_status({"status": "http_429", "error": "rate limit"})
    with pytest.raises(FatalAccountBalanceError):
        check_fatal_provider_status({
            "status": "http_402",
            "settlement": {"note": '{"code":30001,"message":"Sorry, your account balance is insufficient"}'},
        })
    with pytest.raises(FatalAccountBalanceError):
        check_fatal_provider_status({"status": "http_401", "error": "invalid api key"})
