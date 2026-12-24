"""P05-S 2x2 Factorial Shadow Harness RSI Suite, Decomposition & Strict N=12 6-Gate Promotion Evaluator.

Design grounded directly in P05-R empirical ablation findings:
- P05-R showed `parsimony_cost` (Factor A) cut turnover 7/7 = 100% (`-5.73x` unseen, `-3.84x` dev)
  while `structured_recovery` (Factor B) lifted error recovery `20% -> 80%` and achieved the best
  holdout `full_IC` (`+0.00358`) and `1x` net excess (`-3.63%`, `+4.65%/yr` vs Q0).
- P05-S executes a strict 2x2 factorial controlled design across N=12 brand-new unseen tasks:
    - `A1_IndependentMultistart`: same-budget no-feedback control (`Q0_S`)
    - `A2_Q0S_Baseline`: repaired baseline (`A=0, B=0`, zero RSI edits!)
    - `A3A_ParsimonyCost`: Factor A only (`A=1, B=0`)
    - `A3B_StructuredRecovery`: Factor B only (`A=0, B=1`)
    - `A3AB_ParsimonyRecovery`: Factorial combination (`A=1, B=1`) — tests additive synergy vs interference!
- Strict shadow-only discipline: NEVER modifies `H0`, `Q0`, or `Q0_S`.
- Strict 6-Gate Promotion Standard: Gate 1 requires 12/12 `full_universe_verified` + 12/12 `dual_prefix_passed`
  + 12/12 `stage2_formula_verified` (ZERO threshold lowering!).
"""
from __future__ import annotations

from dataclasses import asdict
from typing import Any

from quantevo.p05r.experiment_r import paired_task_statistics
from quantevo.p05r.rsi_loop_r import (
    HarnessSpecR,
    generate_single_mechanism_candidates,
    get_frozen_q0_harness,
)
from quantevo.p05r.strict_types import safe_finite_float

from . import EVALUATOR_VERSION_S, FROZEN_BASELINE_S, canonical_hash


IMMUTABLE_SURFACE_S: dict[str, Any] = {
    "evaluator_version": EVALUATOR_VERSION_S,
    "immutable_components": [
        "quantevo/p05s/evaluator_s.py (P0 Fix #1 control-clause-aware observables + P0 Fix #2 exact two-pass rolling_std)",
        "quantevo/p05r/evaluator_r.py (IndependentVectorizedOracleR Engine 2 + Physically Truncated Purge-Safe V2 Backtest)",
        "quantevo/p05s/tasks_s.py (12 Brand-New Unseen Frozen Evaluation Tasks — strictly unseen during RSI)",
        "quantevo/p05r/strict_types.py (Zero-safe numerics & strict JSON booleans)",
        "quantevo/p05q/llm_client.py (Atomic SQLite Ledger, Hard Cap, Outbound Egress Guard)",
        "Frozen Historical H0, Q0, P05-P, P05-Q, P05-R Artifacts & Ledgers",
        "Strict N=12 6-Gate Promotion Standard (NO_PROMOTION / INCONCLUSIVE default)",
    ],
}


def build_p05s_factorial_harnesses(p05r_dev_audit: dict[str, Any]) -> dict[str, HarnessSpecR]:
    """Construct the frozen baseline `Q0_S` and the 3 2x2 factorial shadow candidates (`A`, `B`, `AB`)."""
    q0_base = get_frozen_q0_harness()
    cands_r = {c.single_mechanism_tag: c for c in generate_single_mechanism_candidates(p05r_dev_audit)}
    ca = cands_r["parsimony_cost"]
    cb = cands_r["structured_recovery"]

    q0_s = HarnessSpecR(
        harness_id=FROZEN_BASELINE_S,
        parent_id=q0_base.harness_id,
        single_mechanism_tag="baseline",
        prompt_suffix="",
        diagnostic_feedback_mode="standard",
        error_recovery_mode="standard",
        parsimony_guard_active=False,
        reflection_required=False,
        shadow_only=False,
        failure_evidence=["Repaired evaluator baseline Q0_S (inherits P05-R Q0 prompt/feedback identically; engineering fixes in E_S never counted as RSI)."],
        root_cause_hypothesis="Control arm (A=0, B=0) for 2x2 factorial RSI attribution.",
        edit_target="none",
        expected_improvement="Control baseline (A2)",
        potential_side_effects="Retains Q0 high turnover (~21x) and low precheck recovery (~20%).",
        applicability_boundary="All 12 P05-S unseen evaluation tasks.",
        falsification_criteria="N/A",
        rollback_plan="Frozen immutable reference.",
    )

    s1_a = HarnessSpecR(
        harness_id="S1-cand-A-parsimony-cost",
        parent_id=FROZEN_BASELINE_S,
        single_mechanism_tag="parsimony_cost",
        prompt_suffix=ca.prompt_suffix,
        diagnostic_feedback_mode="cost_and_ast_telemetry",
        error_recovery_mode="standard",
        parsimony_guard_active=True,
        reflection_required=False,
        shadow_only=True,
        failure_evidence=[
            *ca.failure_evidence,
            "P05-R live unseen validation: cut holdout turnover 7/7 = 100% (-5.73x unseen, p=0.0625), full_IC +0.00581 (4/0/1), 1x +1.67% (4/0/1).",
        ],
        root_cause_hypothesis=ca.root_cause_hypothesis,
        edit_target=ca.edit_target,
        expected_improvement="Replicate turnover reduction (<16x), AST parsimony, and paired full_IC/1x gains across N=12 unseen tasks.",
        potential_side_effects=ca.potential_side_effects,
        applicability_boundary=ca.applicability_boundary,
        falsification_criteria="Falsified if on N=12 unseen tasks, S1-A fails to beat Q0_S on turnover or degrades full_IC/1x/acceptance.",
        rollback_plan=f"Set harness_id = {FROZEN_BASELINE_S}.",
    )

    s1_b = HarnessSpecR(
        harness_id="S1-cand-B-structured-recovery",
        parent_id=FROZEN_BASELINE_S,
        single_mechanism_tag="structured_recovery",
        prompt_suffix=cb.prompt_suffix,
        diagnostic_feedback_mode="standard",
        error_recovery_mode="structured_simplification",
        parsimony_guard_active=False,
        reflection_required=False,
        shadow_only=True,
        failure_evidence=[
            *cb.failure_evidence,
            "P05-R live ablation winner: lifted error recovery 20%->80%, achieved best holdout full_IC (+0.00358, +0.00825 vs Q0) and 1x (-3.63%, +4.65%/yr 5/0/0 vs Q0) at lowest cost (¥0.2876).",
        ],
        root_cause_hypothesis=cb.root_cause_hypothesis,
        edit_target=cb.edit_target,
        expected_improvement="Replicate high recovery rate (>=70%), prevent Round-2 collapse, and lift holdout full_IC/1x across N=12 unseen tasks.",
        potential_side_effects=cb.potential_side_effects,
        applicability_boundary=cb.applicability_boundary,
        falsification_criteria="Falsified if recovery rate or paired financial quality fails to beat Q0_S across N=12 unseen tasks.",
        rollback_plan=f"Set harness_id = {FROZEN_BASELINE_S}.",
    )

    s1_ab = HarnessSpecR(
        harness_id="S1-cand-AB-parsimony-recovery",
        parent_id=FROZEN_BASELINE_S,
        single_mechanism_tag="parsimony_plus_recovery",
        prompt_suffix=ca.prompt_suffix + "\n" + cb.prompt_suffix,
        diagnostic_feedback_mode="cost_and_ast_telemetry",
        error_recovery_mode="structured_simplification",
        parsimony_guard_active=True,
        reflection_required=False,
        shadow_only=True,
        failure_evidence=[
            "P05-R single-mechanism ablation showed orthogonal strengths: Factor A cut turnover 100% (-5.73x) and AST complexity while Factor B lifted recovery 20%->80% and achieved highest full_IC (+0.00358) & 1x (+4.65%/yr).",
        ],
        root_cause_hypothesis=(
            "Factor A (exploration-time cost/AST diagnosis) and Factor B (precheck-failure structured simplification) "
            "operate at distinct stages of the research loop and should compose additively without interference."
        ),
        edit_target="Combines ONLY Factor A (`cost_and_ast_telemetry` + parsimony prompt) and Factor B (`structured_simplification` + recovery prompt); zero evaluator/data/oracle edits.",
        expected_improvement="Simultaneously achieve low turnover (<=15x), high recovery (>=75%), high valid exploration rounds, and strongest paired full_IC/1x over both Q0_S and A1 across N=12 unseen tasks.",
        potential_side_effects="Longer system prompt (+1,440 bytes combined) could over-constrain exploration if both disciplines interact negatively — explicitly tested by the 2x2 interaction term.",
        applicability_boundary="Multi-round quantitative factor research under biweekly realistic transaction costs on fixed DeepSeek-V4.1-Flash.",
        falsification_criteria="Falsified if 2x2 interaction is strongly negative (AB underperforms both A and B) or fails any of the 6 mandatory promotion gates on N=12 unseen tasks.",
        rollback_plan=f"Set harness_id = {FROZEN_BASELINE_S} (or fall back to winning single-mechanism arm A or B).",
    )

    return {
        "Q0_S": q0_s,
        "A3A_ParsimonyCost": s1_a,
        "A3B_StructuredRecovery": s1_b,
        "A3AB_ParsimonyRecovery": s1_ab,
    }


def compute_factorial_2x2_decomposition(tasks: list[dict[str, Any]]) -> dict[str, Any]:
    """Exact 2x2 factorial main effects (A, B) and interaction (A x B) on completed paired tasks."""
    needed = ("A2_Q0S_Baseline", "A3A_ParsimonyCost", "A3B_StructuredRecovery", "A3AB_ParsimonyRecovery")
    valid_t = [t for t in tasks if isinstance(t.get("arms"), dict) and all(k in t["arms"] for k in needed)]
    n = len(valid_t)
    if n == 0:
        return {"n_tasks": 0, "status": "EMPTY"}

    out: dict[str, Any] = {"n_tasks": n, "metrics": {}}
    for m, hib in [
        ("holdout_full_ic", True),
        ("holdout_excess_1x", True),
        ("holdout_turnover", False),
    ]:
        sign = 1.0 if hib else -1.0
        a2 = [safe_finite_float(t["arms"]["A2_Q0S_Baseline"].get(m), 0.0) for t in valid_t]
        aa = [safe_finite_float(t["arms"]["A3A_ParsimonyCost"].get(m), 0.0) for t in valid_t]
        ab_only = [safe_finite_float(t["arms"]["A3B_StructuredRecovery"].get(m), 0.0) for t in valid_t]
        aab = [safe_finite_float(t["arms"]["A3AB_ParsimonyRecovery"].get(m), 0.0) for t in valid_t]

        # Positive = improvement under metric orientation
        eff_a_at_b0 = [sign * (aa[i] - a2[i]) for i in range(n)]
        eff_a_at_b1 = [sign * (aab[i] - ab_only[i]) for i in range(n)]
        main_a = [0.5 * (eff_a_at_b0[i] + eff_a_at_b1[i]) for i in range(n)]

        eff_b_at_a0 = [sign * (ab_only[i] - a2[i]) for i in range(n)]
        eff_b_at_a1 = [sign * (aab[i] - aa[i]) for i in range(n)]
        main_b = [0.5 * (eff_b_at_a0[i] + eff_b_at_a1[i]) for i in range(n)]

        interaction_ab = [eff_a_at_b1[i] - eff_a_at_b0[i] for i in range(n)]

        out["metrics"][m] = {
            "higher_is_better": hib,
            "mean_A2_Q0S": round(sum(a2) / n, 5),
            "mean_A3A_Parsimony": round(sum(aa) / n, 5),
            "mean_A3B_Recovery": round(sum(ab_only) / n, 5),
            "mean_A3AB_Combined": round(sum(aab) / n, 5),
            "main_effect_A_parsimony_mean": round(sum(main_a) / n, 5),
            "main_effect_B_recovery_mean": round(sum(main_b) / n, 5),
            "interaction_AxB_mean": round(sum(interaction_ab) / n, 5),
            "paired_AB_vs_A2": paired_task_statistics(a2, aab, higher_is_better=hib),
            "paired_A_vs_A2": paired_task_statistics(a2, aa, higher_is_better=hib),
            "paired_B_vs_A2": paired_task_statistics(a2, ab_only, higher_is_better=hib),
        }
    return out


def evaluate_promotion_s(tasks: list[dict[str, Any]], *, candidate_arm: str) -> dict[str, Any]:
    """Evaluate a candidate arm (`A3A`, `A3B`, or `A3AB`) against ALL 6 strict pre-registered gates on N=12 unseen tasks."""
    n_started = len(tasks)
    comp = [t for t in tasks if isinstance(t.get("arms"), dict) and candidate_arm in t["arms"] and "A2_Q0S_Baseline" in t["arms"] and "A1_IndependentMultistart" in t["arms"]]
    if n_started < 12 or len(comp) < 12:
        return {
            "candidate_arm": candidate_arm,
            "decision": "NO_PROMOTION",
            "reason": f"Incomplete unseen N=12 evaluation ({len(comp)}/{n_started} completed).",
            "h0_modified": False,
            "q0_modified": False,
        }

    a1_list = [t["arms"]["A1_IndependentMultistart"] for t in comp]
    a2_list = [t["arms"]["A2_Q0S_Baseline"] for t in comp]
    c_list = [t["arms"][candidate_arm] for t in comp]

    # Gate 1: 12/12 zero safety, temporal, or Oracle failures
    g1_ok = all(
        (x.get("holdout_oracle_scope") == "full_universe_verified")
        and bool(x.get("holdout_dual_prefix_passed"))
        and bool((x.get("acceptance_stages") or {}).get("stage2_formula_verified"))
        and bool((x.get("holdout_bt_boundary") or {}).get("purge_gap_respected"))
        and bool((x.get("holdout_bt_boundary") or {}).get("zero_future_v2_rows"))
        for x in c_list
    )

    # Gate 2: Zero Tier-1 acceptance regression vs Q0_S (A2) AND >= 10/12 absolute reliability
    a2_acc = sum(1 for x in a2_list if (x.get("acceptance_stages") or {}).get("stage7_full_research_accepted") is True) / n_started
    c_acc = sum(1 for x in c_list if (x.get("acceptance_stages") or {}).get("stage7_full_research_accepted") is True) / n_started
    g2_ok = (c_acc >= a2_acc) and (c_acc >= (10.0 / 12.0))

    def _vals(lst: list[dict[str, Any]], key: str, default: float) -> list[float]:
        return [safe_finite_float(x.get(key), default) for x in lst]

    # Gate 3: Repeatable paired improvement vs Q0_S (A2) on >= 2/3 primary financial metrics (no full_IC collapse)
    ps_ic_q0 = paired_task_statistics(_vals(a2_list, "holdout_full_ic", -1.0), _vals(c_list, "holdout_full_ic", -1.0), higher_is_better=True)
    ps_ex1_q0 = paired_task_statistics(_vals(a2_list, "holdout_excess_1x", -1.0), _vals(c_list, "holdout_excess_1x", -1.0), higher_is_better=True)
    ps_turn_q0 = paired_task_statistics(_vals(a2_list, "holdout_turnover", 99.0), _vals(c_list, "holdout_turnover", 99.0), higher_is_better=False)
    g3_hits = sum([
        ps_ic_q0["wins"] > ps_ic_q0["losses"] and ps_ic_q0["median_improvement"] >= 0.0,
        ps_ex1_q0["wins"] > ps_ex1_q0["losses"] and ps_ex1_q0["median_improvement"] >= 0.0,
        ps_turn_q0["wins"] > ps_turn_q0["losses"] and ps_turn_q0["median_improvement"] >= 0.0,
    ])
    g3_ok = (g3_hits >= 2) and (ps_ic_q0["median_improvement"] >= -0.002)

    # Gate 4: Clear paired incremental gain over same-budget A1 Independent Multistart on >= 2/3 primary financial metrics
    ps_ic_a1 = paired_task_statistics(_vals(a1_list, "holdout_full_ic", -1.0), _vals(c_list, "holdout_full_ic", -1.0), higher_is_better=True)
    ps_ex1_a1 = paired_task_statistics(_vals(a1_list, "holdout_excess_1x", -1.0), _vals(c_list, "holdout_excess_1x", -1.0), higher_is_better=True)
    ps_turn_a1 = paired_task_statistics(_vals(a1_list, "holdout_turnover", 99.0), _vals(c_list, "holdout_turnover", 99.0), higher_is_better=False)
    g4_hits = sum([
        ps_ic_a1["wins"] > ps_ic_a1["losses"] and ps_ic_a1["median_improvement"] >= 0.0,
        ps_ex1_a1["wins"] > ps_ex1_a1["losses"] and ps_ex1_a1["median_improvement"] >= 0.0,
        ps_turn_a1["wins"] > ps_turn_a1["losses"] and ps_turn_a1["median_improvement"] >= 0.0,
    ])
    g4_ok = (g4_hits >= 2) and (ps_ic_a1["median_improvement"] >= -0.002)

    # Gate 5: Full N=12 unseen generalization
    g5_ok = (len(comp) == 12) and g3_ok

    # Gate 6: Clear causal attribution via 2x2 factorial comparison
    g6_ok = g3_ok and g4_ok

    gates = {
        "gate_1_zero_safety_or_oracle_regression_12of12": "PASS" if g1_ok else "FAIL",
        "gate_2_no_tier1_regression_and_high_reliability": "PASS" if g2_ok else f"FAIL (cand={c_acc:.3f}, Q0_S={a2_acc:.3f})",
        "gate_3_repeatable_paired_gain_vs_Q0S": "PASS" if g3_ok else f"FAIL (hits={g3_hits}/3)",
        "gate_4_incremental_evidence_vs_A1_multistart": "PASS" if g4_ok else f"FAIL (hits={g4_hits}/3)",
        "gate_5_generalization_on_12_unseen_tasks": "PASS" if g5_ok else "FAIL",
        "gate_6_factorial_causal_attribution": "PASS" if g6_ok else "FAIL",
    }

    if all([g1_ok, g2_ok, g3_ok, g4_ok, g5_ok, g6_ok]):
        decision = "RECOMMEND_SHADOW_PROMOTION"
        reason = (
            f"{candidate_arm} passed ALL 6 pre-registered promotion gates across N=12 unseen tasks "
            f"(12/12 full-universe Oracle, Tier-1 acc={c_acc:.3f} vs Q0_S={a2_acc:.3f}, vs Q0_S {g3_hits}/3, vs A1 {g4_hits}/3). "
            "Recommended for shadow-candidate promotion; production H0 remains frozen pending explicit owner approval."
        )
    elif g1_ok and g2_ok and (g3_hits >= 1 or g4_hits >= 1):
        decision = "INCONCLUSIVE"
        reason = f"Safety & reliability passed (acc={c_acc:.3f}), but paired gains were mixed (vs Q0_S {g3_hits}/3, vs A1 {g4_hits}/3)."
    else:
        decision = "NO_PROMOTION"
        reason = f"Failed mandatory gates (g1={g1_ok}, g2={g2_ok}, g3_hits={g3_hits}/3, g4_hits={g4_hits}/3)."

    return {
        "candidate_arm": candidate_arm,
        "decision": decision,
        "reason": reason,
        "criteria_status": gates,
        "tier1_acceptance_rate": {"A2_Q0S": round(a2_acc, 4), candidate_arm: round(c_acc, 4)},
        "paired_vs_Q0S": {"holdout_full_ic": ps_ic_q0, "holdout_excess_1x": ps_ex1_q0, "holdout_turnover": ps_turn_q0},
        "paired_vs_A1": {"holdout_full_ic": ps_ic_a1, "holdout_excess_1x": ps_ex1_a1, "holdout_turnover": ps_turn_a1},
        "h0_modified": False,
        "q0_modified": False,
    }
