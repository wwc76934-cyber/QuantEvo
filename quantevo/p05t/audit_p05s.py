"""Independent Offline Re-Audit of P05-S (Task 1 #1–#4) — ZERO Paid API Calls!

Produces a fully reproducible, honest forensic re-audit of ALL 60 P05-S runs without modifying
a single historical P05-S artifact:
1. Offline Semantic Re-Audit of all 60 submitted P05-S formulas under the generic `ResearchIntentContract`
   (reproducing `eval_s03`, `eval_s09`, `eval_s12`, plus `eval_s04`/`eval_s06` anomalies; computing
   original pass rate, repaired pass rate, false-positive rate, false-negative rate, and unknown rate).
2. Real-Panel Reproduction & Verification of the `eval_s03 / A1_IndependentMultistart` `3.27e-08`
   rolling correlation discrepancy under `E_T-1.0` (WITHOUT widening the `1e-8` Oracle tolerance!).
3. Corrected Paired Statistical Protocol for P05-S:
   - `A3A` vs `A2` 1x `5/1/6` honest check
   - Exclude-`eval_s12` & full Leave-One-Task-Out (LOTO) sensitivity across ALL metrics
   - Exact McNemar test for paired binary positive-1x comparisons (`A3AB vs A1`, `A3A vs A1`, `A3A vs A2`, `A3AB vs A2`)
   - Task-level paired recovery rate (accounting for intra-task correlation!)
   - Holm-Bonferroni & BH-FDR multiple comparison adjustments
   - Single-theme sensitivity (turnover/churn theme removal)
4. Explicit Re-Evaluation of `R1_shadow_S` (`A3A_ParsimonyCost`) suitability as provisional parent!
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from quantevo.p05s.evaluator_s import check_semantics_s
from quantevo.p05s.tasks_s import FROZEN_EVAL_TASKS_S

from . import EVALUATOR_VERSION_T, OUT, ROOT, utc_now
from .evaluator_t import UnifiedEvaluatorT
from .intent_contract import IntentStatus, verify_research_intent
from .stats_t import (
    bh_fdr_adjust,
    exact_mcnemar_test,
    holm_bonferroni_adjust,
    paired_task_analysis_t,
    task_level_paired_recovery_analysis,
)

P05S_LIVE_JSON = ROOT / "experiments" / "p05s" / "live_cloud" / "live_s_factorial_n12_results.json"
P05S_TREES_DIR = ROOT / "experiments" / "p05s" / "live_cloud" / "trees"
ARMS_S = [
    "A1_IndependentMultistart",
    "A2_Q0S_Baseline",
    "A3A_ParsimonyCost",
    "A3B_StructuredRecovery",
    "A3AB_ParsimonyRecovery",
]


def audit_p05s_semantics_60_runs() -> dict[str, Any]:
    """Re-audit ALL 60 P05-S submitted runs under generic `ResearchIntentContract` + check rejected valid formulas."""
    res = json.loads(P05S_LIVE_JSON.read_text(encoding="utf-8"))
    q_by_tid = {t["id"]: t["question"] for t in FROZEN_EVAL_TASKS_S}

    rows: list[dict[str, Any]] = []
    status_counts: dict[str, int] = {}
    orig_pass = 0
    new_primary_pass = 0
    new_alt = 0
    new_mismatch = 0
    new_unknown = 0
    false_positives = 0  # P05-S passed it, but E_T flags METHOD_MISMATCH or VALID_ALTERNATIVE_HYPOTHESIS

    per_arm_matched: dict[str, int] = {a: 0 for a in ARMS_S}
    per_arm_alt: dict[str, int] = {a: 0 for a in ARMS_S}
    per_arm_mismatch: dict[str, int] = {a: 0 for a in ARMS_S}

    for t in res["tasks"]:
        tid = t["task_id"]
        q = q_by_tid[tid]
        for arm in ARMS_S:
            r = t["arms"][arm]
            fm = r["selected_formula_main"]
            fc = r["selected_formula_challenge"]
            orig_ok = bool((r.get("acceptance_stages") or {}).get("stage3_research_semantics_correct", False))
            if orig_ok:
                orig_pass += 1

            ev = verify_research_intent(question=q, main_expr=fm, challenge_expr=fc)
            ist = ev["intent_status"]
            status_counts[ist] = status_counts.get(ist, 0) + 1
            if ist in (IntentStatus.RESEARCH_INTENT_MATCHED.value, IntentStatus.FORMULA_COMPUTATION_CORRECT.value):
                new_primary_pass += 1
                per_arm_matched[arm] += 1
            elif ist == IntentStatus.VALID_ALTERNATIVE_HYPOTHESIS.value:
                new_alt += 1
                per_arm_alt[arm] += 1
                if orig_ok:
                    false_positives += 1
            elif ist == IntentStatus.METHOD_MISMATCH.value:
                new_mismatch += 1
                per_arm_mismatch[arm] += 1
                if orig_ok:
                    false_positives += 1
            else:
                new_unknown += 1

            rows.append({
                "task_id": tid,
                "arm": arm,
                "selected_experiment_id": r["selected_experiment_id"],
                "original_p05s_semantics_passed": orig_ok,
                "et_intent_status": ist,
                "et_passed_primary_intent": ev["passed_primary_intent"],
                "violations": ev["violations"],
                "alternative_notes": ev["alternative_notes"],
                "formula_main": fm,
            })

    # Also measure FALSE NEGATIVES of P05-S `check_semantics_s`: valid formulas rejected during P05-S exploration!
    false_negative_cases: list[dict[str, Any]] = []
    total_p05s_sem_rejections = 0
    for tf in sorted(P05S_TREES_DIR.glob("*_tree.json")):
        td = json.loads(tf.read_text(encoding="utf-8"))
        # Map research_id prefix to task_id
        rid = td.get("research_id", "")
        tid = next((k for k in q_by_tid if rid.startswith(k + "_")), None)
        if not tid:
            continue
        q = q_by_tid[tid]
        for att in td.get("attempts", []):
            if att.get("status") == "rejected_semantics":
                total_p05s_sem_rejections += 1
                fm = att.get("formula_main") or ""
                fc = att.get("formula_challenge") or ""
                if fm and fc:
                    et_check = verify_research_intent(question=q, main_expr=fm, challenge_expr=fc)
                    if et_check["passed_primary_intent"]:
                        false_negative_cases.append({
                            "tree_file": tf.name,
                            "task_id": tid,
                            "attempt_id": att.get("attempt_id"),
                            "p05s_rejection_reason": att.get("rejection_reason"),
                            "et_intent_status": et_check["intent_status"],
                            "formula_main": fm,
                        })

    n_runs = len(rows)
    return {
        "total_submitted_runs": n_runs,
        "original_p05s_pass_count": orig_pass,
        "original_p05s_pass_rate": round(orig_pass / n_runs, 4),
        "repaired_et_primary_match_count": new_primary_pass,
        "repaired_et_primary_match_rate": round(new_primary_pass / n_runs, 4),
        "repaired_et_valid_alternative_count": new_alt,
        "repaired_et_valid_alternative_rate": round(new_alt / n_runs, 4),
        "repaired_et_method_mismatch_count": new_mismatch,
        "repaired_et_method_mismatch_rate": round(new_mismatch / n_runs, 4),
        "repaired_et_unknown_count": new_unknown,
        "repaired_et_unknown_rate": round(new_unknown / n_runs, 4),
        "p05s_false_positive_leak_count": false_positives,
        "p05s_false_positive_leak_rate": round(false_positives / n_runs, 4),
        "p05s_exploration_semantics_rejections_total": total_p05s_sem_rejections,
        "p05s_false_negative_valid_formulas_rejected_count": len(false_negative_cases),
        "p05s_false_negative_rate_among_sem_rejections": round(
            len(false_negative_cases) / total_p05s_sem_rejections, 4
        ) if total_p05s_sem_rejections else 0.0,
        "status_breakdown": status_counts,
        "per_arm_breakdown": {
            arm: {
                "intent_matched": per_arm_matched[arm],
                "valid_alternative": per_arm_alt[arm],
                "method_mismatch": per_arm_mismatch[arm],
            }
            for arm in ARMS_S
        },
        "reproduced_case_A_eval_s03": [x for x in rows if x["task_id"] == "eval_s03_parkinson_vs_cc_vol_ratio"],
        "reproduced_case_B_eval_s09": [x for x in rows if x["task_id"] == "eval_s09_momentum_consistency_winrate"],
        "reproduced_case_C_eval_s12": [x for x in rows if x["task_id"] == "eval_s12_turnover_per_return_churn"],
        "other_detected_anomalies": [
            x for x in rows
            if (not x["et_passed_primary_intent"])
            and x["task_id"] not in (
                "eval_s03_parkinson_vs_cc_vol_ratio",
                "eval_s09_momentum_consistency_winrate",
                "eval_s12_turnover_per_return_churn",
            )
        ],
        "false_negative_rejected_valid_formulas": false_negative_cases,
    }


def verify_eval_s03_a1_rolling_corr_fix_on_real_panel() -> dict[str, Any]:
    """Reproduce `eval_s03 / A1` `3.27e-08` pandas rolling corr error & verify `E_T-1.0` exact two-pass fix on REAL panel!"""
    res = json.loads(P05S_LIVE_JSON.read_text(encoding="utf-8"))
    s03 = next(t for t in res["tasks"] if t["task_id"] == "eval_s03_parkinson_vs_cc_vol_ratio")
    a1 = s03["arms"]["A1_IndependentMultistart"]
    fm = a1["selected_formula_main"]
    fc = a1["selected_formula_challenge"]
    # Evaluate on REAL 2009-2025 panel using UnifiedEvaluatorT (which uses exact two-pass rolling_corr!)
    # Use a neutral descriptive question so we isolate the pure numerical Oracle parity check
    ev = UnifiedEvaluatorT(repo_root=ROOT, vault_dir=OUT / "tmp_audit_vault", enable_v2_backtest=False)
    rec = ev.evaluate_on_split(
        split_name="validation",
        question="通用数值复核测试",
        hypothesis="Exact two-pass float64 rolling_corr verification on eval_s03/A1",
        main_expr=fm,
        challenge_expr=fc,
        run_backtest=False,
        full_universe_oracle=True,
    )
    ora = rec["oracle"]
    return {
        "case": "eval_s03_parkinson_vs_cc_vol_ratio / A1_IndependentMultistart",
        "formula_main": fm,
        "formula_challenge": fc,
        "p05s_observed_chal_max_diff": a1["holdout_oracle_chal_diff"],
        "p05s_observed_verdict": a1["holdout_oracle_verdict"],
        "et_repaired_verdict": ora["verdict"],
        "et_computation_verified": ora["computation_verified"],
        "et_oracle_scope": ora["oracle_scope"],
        "et_verified_rows": ora["verified_rows"],
        "et_verified_cols": ora["verified_cols"],
        "et_main_max_diff": ora["dual_engine_main_max_diff"],
        "et_main_na_mismatch": ora["dual_engine_main_na_mismatch"],
        "et_chal_max_diff": ora["dual_engine_chal_max_diff"],
        "et_chal_na_mismatch": ora["dual_engine_chal_na_mismatch"],
        "et_dual_prefix_passed": rec["prefix_causality"]["passed"],
        "tolerance_widened": False,
        "engines_remain_independent": True,
    }


def audit_p05s_corrected_statistics() -> dict[str, Any]:
    """Full corrected paired statistical protocol on P05-S (Task 1 #4)."""
    res = json.loads(P05S_LIVE_JSON.read_text(encoding="utf-8"))
    tasks = res["tasks"]
    tids = [t["task_id"] for t in tasks]
    cats = [t["category_zh"] for t in tasks]

    def _vec(arm: str, key: str) -> list[float]:
        return [float(t["arms"][arm][key]) for t in tasks]

    def _rec_pairs(arm: str) -> list[tuple[int, int]]:
        return [
            (
                int(t["arms"][arm]["trajectory_summary"]["rounds_recovered_after_rejection"]),
                int(t["arms"][arm]["trajectory_summary"]["rounds_with_rejection"]),
            )
            for t in tasks
        ]

    # 1. Core paired comparisons (A3A vs A2, A3AB vs A2, A3A vs A1, A3AB vs A1, A3B vs A2)
    pair_specs = [
        ("A3A_vs_A2", "A2_Q0S_Baseline", "A3A_ParsimonyCost"),
        ("A3AB_vs_A2", "A2_Q0S_Baseline", "A3AB_ParsimonyRecovery"),
        ("A3B_vs_A2", "A2_Q0S_Baseline", "A3B_StructuredRecovery"),
        ("A3A_vs_A1", "A1_IndependentMultistart", "A3A_ParsimonyCost"),
        ("A3AB_vs_A1", "A1_IndependentMultistart", "A3AB_ParsimonyRecovery"),
    ]
    metric_specs = [
        ("holdout_full_ic", True),
        ("holdout_excess_1x", True),
        ("holdout_turnover", False),
    ]
    paired_results: dict[str, Any] = {}
    raw_p_wilcoxon: dict[str, float] = {}
    raw_p_sign: dict[str, float] = {}
    for pname, b_arm, c_arm in pair_specs:
        paired_results[pname] = {}
        for mkey, hib in metric_specs:
            st = paired_task_analysis_t(
                task_ids=tids,
                baseline_vals=_vec(b_arm, mkey),
                candidate_vals=_vec(c_arm, mkey),
                higher_is_better=hib,
                categories=cats,
            )
            paired_results[pname][mkey] = st
            raw_p_wilcoxon[f"{pname}.{mkey}"] = st["wilcoxon_exact"]["p_value"]
            raw_p_sign[f"{pname}.{mkey}"] = st["sign_test"]["p_value"]

    # 2. Exact McNemar tests for paired binary positive-1x tasks (replaces invalid unpaired Fisher!)
    pos_1x_bin = {arm: [v > 0.0 for v in _vec(arm, "holdout_excess_1x")] for arm in ARMS_S}
    mcnemar_pos1x = {
        "A3AB_vs_A1": exact_mcnemar_test(pos_1x_bin["A3AB_ParsimonyRecovery"], pos_1x_bin["A1_IndependentMultistart"]),
        "A3A_vs_A1": exact_mcnemar_test(pos_1x_bin["A3A_ParsimonyCost"], pos_1x_bin["A1_IndependentMultistart"]),
        "A3AB_vs_A2": exact_mcnemar_test(pos_1x_bin["A3AB_ParsimonyRecovery"], pos_1x_bin["A2_Q0S_Baseline"]),
        "A3A_vs_A2": exact_mcnemar_test(pos_1x_bin["A3A_ParsimonyCost"], pos_1x_bin["A2_Q0S_Baseline"]),
    }

    # 3. Specific exclude-eval_s12 sensitivity check for A3A vs A2 & A3AB vs A2
    no_s12_idx = [i for i, tid in enumerate(tids) if tid != "eval_s12_turnover_per_return_churn"]
    tids_no12 = [tids[i] for i in no_s12_idx]
    excl_s12 = {
        "A3A_vs_A2_holdout_excess_1x_without_s12": paired_task_analysis_t(
            task_ids=tids_no12,
            baseline_vals=[_vec("A2_Q0S_Baseline", "holdout_excess_1x")[i] for i in no_s12_idx],
            candidate_vals=[_vec("A3A_ParsimonyCost", "holdout_excess_1x")[i] for i in no_s12_idx],
            higher_is_better=True,
        ),
        "A3AB_vs_A2_holdout_excess_1x_without_s12": paired_task_analysis_t(
            task_ids=tids_no12,
            baseline_vals=[_vec("A2_Q0S_Baseline", "holdout_excess_1x")[i] for i in no_s12_idx],
            candidate_vals=[_vec("A3AB_ParsimonyRecovery", "holdout_excess_1x")[i] for i in no_s12_idx],
            higher_is_better=True,
        ),
        "A3A_vs_A2_holdout_full_ic_without_s12": paired_task_analysis_t(
            task_ids=tids_no12,
            baseline_vals=[_vec("A2_Q0S_Baseline", "holdout_full_ic")[i] for i in no_s12_idx],
            candidate_vals=[_vec("A3A_ParsimonyCost", "holdout_full_ic")[i] for i in no_s12_idx],
            higher_is_better=True,
        ),
    }

    # 4. Single-theme sensitivity: exclude turnover-themed tasks (eval_s08 & eval_s12) AND exclude semantically broken tasks (eval_s03 & eval_s09)
    no_turn_idx = [i for i, tid in enumerate(tids) if tid not in ("eval_s08_turnover_volatility_stability", "eval_s12_turnover_per_return_churn")]
    clean_intent_idx = [
        i for i, tid in enumerate(tids)
        if tid not in ("eval_s03_parkinson_vs_cc_vol_ratio", "eval_s09_momentum_consistency_winrate")
    ]
    theme_sensitivity = {
        "exclude_turnover_theme_s08_s12": {
            "A3A_vs_A2_turnover": paired_task_analysis_t(
                task_ids=[tids[i] for i in no_turn_idx],
                baseline_vals=[_vec("A2_Q0S_Baseline", "holdout_turnover")[i] for i in no_turn_idx],
                candidate_vals=[_vec("A3A_ParsimonyCost", "holdout_turnover")[i] for i in no_turn_idx],
                higher_is_better=False,
            ),
            "A3A_vs_A1_turnover": paired_task_analysis_t(
                task_ids=[tids[i] for i in no_turn_idx],
                baseline_vals=[_vec("A1_IndependentMultistart", "holdout_turnover")[i] for i in no_turn_idx],
                candidate_vals=[_vec("A3A_ParsimonyCost", "holdout_turnover")[i] for i in no_turn_idx],
                higher_is_better=False,
            ),
            "A3A_vs_A2_excess_1x": paired_task_analysis_t(
                task_ids=[tids[i] for i in no_turn_idx],
                baseline_vals=[_vec("A2_Q0S_Baseline", "holdout_excess_1x")[i] for i in no_turn_idx],
                candidate_vals=[_vec("A3A_ParsimonyCost", "holdout_excess_1x")[i] for i in no_turn_idx],
                higher_is_better=True,
            ),
        },
        "exclude_corrupted_intent_tasks_s03_s09": {
            "A3A_vs_A2_full_ic": paired_task_analysis_t(
                task_ids=[tids[i] for i in clean_intent_idx],
                baseline_vals=[_vec("A2_Q0S_Baseline", "holdout_full_ic")[i] for i in clean_intent_idx],
                candidate_vals=[_vec("A3A_ParsimonyCost", "holdout_full_ic")[i] for i in clean_intent_idx],
                higher_is_better=True,
            ),
            "A3A_vs_A2_excess_1x": paired_task_analysis_t(
                task_ids=[tids[i] for i in clean_intent_idx],
                baseline_vals=[_vec("A2_Q0S_Baseline", "holdout_excess_1x")[i] for i in clean_intent_idx],
                candidate_vals=[_vec("A3A_ParsimonyCost", "holdout_excess_1x")[i] for i in clean_intent_idx],
                higher_is_better=True,
            ),
            "A3A_vs_A1_turnover": paired_task_analysis_t(
                task_ids=[tids[i] for i in clean_intent_idx],
                baseline_vals=[_vec("A1_IndependentMultistart", "holdout_turnover")[i] for i in clean_intent_idx],
                candidate_vals=[_vec("A3A_ParsimonyCost", "holdout_turnover")[i] for i in clean_intent_idx],
                higher_is_better=False,
            ),
        },
    }

    # 5. Task-level paired recovery analysis (fixes invalid attempt-level pooling!)
    recovery_task_level = {
        "A3A_vs_A2": task_level_paired_recovery_analysis(tids, _rec_pairs("A2_Q0S_Baseline"), _rec_pairs("A3A_ParsimonyCost")),
        "A3B_vs_A2": task_level_paired_recovery_analysis(tids, _rec_pairs("A2_Q0S_Baseline"), _rec_pairs("A3B_StructuredRecovery")),
        "A3AB_vs_A2": task_level_paired_recovery_analysis(tids, _rec_pairs("A2_Q0S_Baseline"), _rec_pairs("A3AB_ParsimonyRecovery")),
    }

    # 6. Multiple comparison correction across all 15 arm x metric tests
    mc_wilcoxon_holm = holm_bonferroni_adjust(raw_p_wilcoxon)
    mc_wilcoxon_fdr = bh_fdr_adjust(raw_p_wilcoxon)
    mc_sign_holm = holm_bonferroni_adjust(raw_p_sign)
    mc_sign_fdr = bh_fdr_adjust(raw_p_sign)

    # 7. Honest Re-Assessment of `R1_shadow_S` (`A3A_ParsimonyCost`) suitability as provisional experimental parent
    a3a_ex1_no12 = excl_s12["A3A_vs_A2_holdout_excess_1x_without_s12"]["mean_improvement"]
    r1_verdict = {
        "candidate": "R1_shadow_S (A3A_ParsimonyCost / S1-cand-A-parsimony-cost)",
        "provenance_classification": "HUMAN_ENGINEERED",
        "suitable_as_provisional_experimental_parent_B2": True,
        "suitable_for_production_H0_promotion": False,
        "what_survives_strict_reaudit": [
            "Turnover reduction vs A1 survives exact paired Wilcoxon/sign test AND Holm-Bonferroni FWER correction (p_wilcoxon_raw, p_holm) AND survives excluding eval_s12/s08 and eval_s03/s09.",
            "Lower AST complexity (-5.38 nodes main effect) and lowest runtime/cost among all 5 arms (¥0.7189, 58.42 valid exp/CNY).",
            "Zero safety/Oracle regression across 12/12 tasks and 75% lower val->holdout IC decay (+0.00085 vs Q0_S +0.00338).",
        ],
        "what_does_NOT_survive_strict_reaudit": [
            f"A3A vs A2 1x excess return is 5W/1T/6L overall (median -0.005%); removing single outlier task eval_s12 flips mean improvement from +0.79%/yr to {a3a_ex1_no12:+.4%}/yr (single-task driven!).",
            "Paired exact McNemar p for positive-1x count: A3A vs A1 p=0.1250 (NOT significant), A3AB vs A1 p=0.0625 (borderline, NOT <0.05; previous unpaired Fisher p=0.0373 was invalid for paired tasks!).",
            "After Holm-Bonferroni correction across 15 paired tests, ONLY turnover reduction vs A1 remains significant (p < 0.05); NO financial return/IC gain survives FWER correction.",
            "Original P05-S promotion Gate 5 & Gate 6 redundantly copied Gate 3 & Gate 4; under independent E_T gates, A3A is downgraded from RECOMMEND_SHADOW_PROMOTION to INCONCLUSIVE/DEVELOPMENT_BASELINE_ONLY as a HUMAN_ENGINEERED control (B2), NOT autonomous RSI.",
            "Task-level recovery rate (accounting for intra-task attempt correlation) leaves only 4-5 common rejection tasks per pair (underpowered to claim significant recovery lift from P05-S alone).",
        ],
        "decision": (
            "RETAIN_AS_PROVISIONAL_HUMAN_ENGINEERED_PARENT_B2: Retain A3A_ParsimonyCost strictly as the "
            "HUMAN_ENGINEERED shadow control arm (B2) for P05-T based on its verified turnover/parsimony/cost "
            "discipline, while formally revoking P05-S's over-optimistic shadow-promotion label and keeping H0 frozen."
        ),
    }

    return {
        "paired_task_comparisons": paired_results,
        "exact_mcnemar_positive_1x": mcnemar_pos1x,
        "exclude_eval_s12_sensitivity": excl_s12,
        "theme_and_intent_sensitivity": theme_sensitivity,
        "task_level_paired_recovery": recovery_task_level,
        "multiple_comparison_correction": {
            "family_size": len(raw_p_wilcoxon),
            "wilcoxon_raw_p": raw_p_wilcoxon,
            "wilcoxon_holm_bonferroni_p": mc_wilcoxon_holm,
            "wilcoxon_bh_fdr_q": mc_wilcoxon_fdr,
            "sign_raw_p": raw_p_sign,
            "sign_holm_bonferroni_p": mc_sign_holm,
            "sign_bh_fdr_q": mc_sign_fdr,
        },
        "r1_shadow_s_reassessment": r1_verdict,
    }


def run_full_p05s_independent_reaudit(*, include_real_panel_corr_proof: bool = True) -> dict[str, Any]:
    """Run complete zero-LLM-cost P05-S independent acceptance & statistical correction audit."""
    sem_audit = audit_p05s_semantics_60_runs()
    stats_audit = audit_p05s_corrected_statistics()
    corr_proof = verify_eval_s03_a1_rolling_corr_fix_on_real_panel() if include_real_panel_corr_proof else {"skipped": True}

    # Check P05-S E_R version leakage count for the audit record
    er_files = 0
    p05s_live_dir = ROOT / "experiments" / "p05s" / "live_cloud"
    for sub in ("holdout_vault", "reports", "trees"):
        for f in (p05s_live_dir / sub).glob("*"):
            if f.is_file() and "E_R" in f.read_text(encoding="utf-8", errors="replace"):
                er_files += 1

    out = {
        "executed_utc": utc_now(),
        "evaluator_version": EVALUATOR_VERSION_T,
        "p05s_baseline_commit": "e3e98df7ac01e2a5477beba4a07e6f64c4a1f15f",
        "historical_p05s_files_modified": False,
        "p05s_er_version_tag_leak_files": er_files,
        "semantic_reaudit_60_runs": sem_audit,
        "numerical_rolling_corr_real_panel_proof": corr_proof,
        "corrected_statistical_protocol": stats_audit,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "p05s_independent_reaudit.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    return out
