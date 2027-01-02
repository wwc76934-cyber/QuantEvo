"""P05-S Automated Test Suite: P0 Fix #1 (Control-Clause Preflight), P0 Fix #2 (Exact Two-Pass rolling_std),
Fast Neutral Bit-Parity, N=12 Unseen Overlap Audit, 2x2 Factorial Math, and Strict N=12 Promotion Gates."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from quantevo.p05q.oracle import IndependentOracleEngine, OracleVerdict, compare_matrices, make_synthetic_panel
from quantevo.p05r.audit_p05q import run_full_p05q_independent_audit
from quantevo.p05r.evaluator_r import IndependentVectorizedOracleR
from quantevo.p05s.evaluator_s import (
    UnifiedEvaluatorS,
    _exact_rolling_std_ddof1_engine1,
    _fast_neutral_engine1,
    check_semantics_s,
    required_primary_observables_s,
)
from quantevo.p05s.factorial_rsi_s import (
    build_p05s_factorial_harnesses,
    compute_factorial_2x2_decomposition,
    evaluate_promotion_s,
)
from quantevo.p05s.live_runner_s import SharedBillingLedgerS, check_p05s_authorization
from quantevo.p05s.tasks_s import FROZEN_EVAL_TASKS_S, audit_task_overlap_s


def test_p0_fix_1_control_clause_observable_preflight():
    # Exact P05-R eval_r2 Amihud question: MUST require 'amount' ONLY (NOT 'turn' from '控制规模、换手率与波动率风格'!)
    q_amihud = FROZEN_EVAL_TASKS_S[0]["question"]
    assert required_primary_observables_s(q_amihud) == {"amount"}
    amihud_m = "rank(log(safe_div(rolling_mean(safe_div(abs(hfq_close / hfq_open - 1), amount), 20), rolling_mean(safe_div(abs(hfq_close / hfq_open - 1), amount), 120))))"
    amihud_c = "rank(log(safe_div(rolling_mean(amount, 20), rolling_mean(amount, 120))))"
    sem = check_semantics_s(question=q_amihud, main=amihud_m, challenge=amihud_c)
    assert sem["status"] == "ok"

    # Genuine turnover tasks MUST STILL require 'turn'!
    assert required_primary_observables_s(FROZEN_EVAL_TASKS_S[7]["question"]) == {"turn"}
    assert required_primary_observables_s(FROZEN_EVAL_TASKS_S[11]["question"]) == {"turn"}
    with pytest.raises(ValueError, match="turn"):
        check_semantics_s(
            question=FROZEN_EVAL_TASKS_S[7]["question"],
            main="rank(rolling_std(ret(hfq_close, 1), 20))",
            challenge="rank(rolling_std(ret(hfq_close, 1), 60))",
        )


def test_p0_fix_2_exact_two_pass_rolling_std_and_fast_neutral_parity():
    from quantevo.p05q.grammar import compile_graph_q
    from quantevo.p05s.evaluator_s import patch_engine1_source_for_es

    raw_src, _ = compile_graph_q(
        "neutral(rolling_std(ret(hfq_close, 1), 5))",
        "rank(ts_rank(rolling_std(ret(hfq_close, 1), 10), 60))",
        ordered=True,
    )
    patched = patch_engine1_source_for_es(raw_src)
    assert "_exact_rolling_std_ddof1(" in patched and ".std(ddof=1)" not in patched
    assert "_fast_neutral(" in patched and ".groupby(" not in patched

    panel = make_synthetic_panel(n_dates=160, n_stocks=48, active_stocks=42, seed=2026)
    # Inject flat/halted price stretches (exact trigger of pandas one-pass .rolling().std() ~1e-16 noise!)
    panel["hfq_close"].iloc[20:45, 0] = 12.3456789
    panel["hfq_close"].iloc[60:95, 1] = 100.1234567
    panel["hfq_close"].iloc[10:50, 2] = 7.7777777

    # Direct comparison against Engine 2 on exact P05-R FORMULA_MISMATCH triggers!
    ev = UnifiedEvaluatorS(synthetic_panel=panel, enable_v2_backtest=False)
    for m_expr, c_expr in [
        (
            "neutral(rolling_mean(log(safe_div(rolling_std(ret(hfq_close, 1), 5), rolling_std(ret(hfq_close, 1), 20))), 5))",
            "neutral(rolling_mean(log(safe_div(rolling_std(ret(hfq_close, 1), 10), rolling_std(ret(hfq_close, 1), 20))), 5))",
        ),
        (
            "rank(negative(ret(hfq_close, 5)) * (1 - ts_rank(rolling_std(ret(hfq_close, 1), 10), 60)))",
            "rank(negative(ret(hfq_close, 5)))",
        ),
    ]:
        r = ev.evaluate_on_split(
            split_name="validation", question="波动与反转", hypothesis="parity",
            main_expr=m_expr, challenge_expr=c_expr, run_backtest=False, full_universe_oracle=True,
        )
        o = r["oracle"]
        assert o["verdict"] == OracleVerdict.VERIFIED.value
        assert o["dual_engine_main_na_mismatch"] == 0
        assert o["dual_engine_main_max_diff"] <= 1e-13
        assert o["dual_engine_chal_na_mismatch"] == 0
        assert o["dual_engine_chal_max_diff"] <= 1e-13


def test_12_unseen_tasks_overlap_audit_and_factorial_math(monkeypatch):
    ov = audit_task_overlap_s()
    assert ov["frozen_eval_task_count"] == 12
    assert ov["all_eval_mechanisms_unique"] is True
    assert ov["any_mechanism_collision_with_opened_history"] is False
    assert ov["all_preflight_observable_bindings_exact"] is True
    assert ov["overlap_audit_passed"] is True

    # Verify non-inherited P05-S authorization guard
    monkeypatch.delenv("P05S_AUTHORIZED", raising=False)
    monkeypatch.delenv("P05S_PRIOR_CONFIRMED", raising=False)
    assert check_p05s_authorization()["authorized"] is False
    with pytest.raises(PermissionError):
        SharedBillingLedgerS()

    # Verify 2x2 factorial decomposition + N=12 strict 6-gate promotion math
    dev_audit = run_full_p05q_independent_audit()
    h = build_p05s_factorial_harnesses(dev_audit)
    assert h["A3AB_ParsimonyRecovery"].parsimony_guard_active is True
    assert h["A3AB_ParsimonyRecovery"].error_recovery_mode == "structured_simplification"
    assert h["A3AB_ParsimonyRecovery"].shadow_only is True

    mock_tasks = []
    for i in range(12):
        def _arm(fic, ex1, turn):
            return {
                "holdout_full_ic": fic, "holdout_excess_1x": ex1, "holdout_turnover": turn,
                "holdout_oracle_scope": "full_universe_verified", "holdout_dual_prefix_passed": True,
                "holdout_bt_boundary": {"purge_gap_respected": True, "zero_future_v2_rows": True},
                "acceptance_stages": {"stage2_formula_verified": True, "stage7_full_research_accepted": True},
            }
        mock_tasks.append({
            "task_id": f"s{i+1}",
            "arms": {
                "A1_IndependentMultistart": _arm(0.000, -0.05, 20.0),
                "A2_Q0S_Baseline": _arm(-0.002, -0.07, 21.0),
                "A3A_ParsimonyCost": _arm(0.002, -0.04, 14.0),      # +0.004 IC, +3% ex1, -7x turn
                "A3B_StructuredRecovery": _arm(0.003, -0.03, 17.0), # +0.005 IC, +4% ex1, -4x turn
                "A3AB_ParsimonyRecovery": _arm(0.007, -0.01, 12.0), # additive + slight synergy
            },
        })
    fac = compute_factorial_2x2_decomposition(mock_tasks)
    assert fac["n_tasks"] == 12
    assert fac["metrics"]["holdout_full_ic"]["main_effect_A_parsimony_mean"] == 0.004
    assert fac["metrics"]["holdout_full_ic"]["main_effect_B_recovery_mean"] == 0.005
    assert fac["metrics"]["holdout_full_ic"]["interaction_AxB_mean"] == 0.0
    promo = evaluate_promotion_s(mock_tasks, candidate_arm="A3AB_ParsimonyRecovery")
    assert promo["decision"] == "RECOMMEND_SHADOW_PROMOTION"
    assert promo["h0_modified"] is False and promo["q0_modified"] is False
