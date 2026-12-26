"""Multi-Repeat Task-Level Statistical Protocol & Fail-Closed 6-Gate Promotion Engine (`E_U-1.0`, Tasks 4.5, 10).

Fixes ALL 4 P05-T promotion flaws:
1. `dev_and_val_passed` is a HARD MANDATORY GATE for `RECOMMEND_SHADOW_PROMOTION`
   (a candidate failing Dev/Val selection can NEVER promote to shadow!).
2. Missing matched-random-mutation control (`B5` matched to THIS candidate's OWN parent,
   changed layers, param count, and rule count!) is strictly FAIL-CLOSED (`Gate 6 = FAIL`).
3. Holm-Bonferroni FWER adjusted p-values (`p_holm`) ACTUALLY GOVERN statistical confirmation
   and clearly distinguish `EXPLORATORY_SIGNAL` vs `CONFIRMATORY_SIGNIFICANT`.
4. Multi-repeat runs are aggregated STRICTLY within `task_id` first — reporting within-task
   mean, SD, range, and selection stability while NEVER inflating `N_tasks`!
"""
from __future__ import annotations

from statistics import mean, stdev
from typing import Any

from quantevo.p05t.stats_t import (
    PromotionState,
    bh_fdr_adjust,
    exact_mcnemar_test,
    exact_sign_test,
    exact_wilcoxon_signed_rank,
    holm_bonferroni_adjust,
    paired_task_analysis_t,
)

from . import EVALUATOR_VERSION_U


def compute_refusal_metrics_u(refusal_records: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute refusal_accuracy, false_refusal_rate, and missed_refusal_rate across paired refuse/continue tasks."""
    should_refuse = [r for r in refusal_records if r.get("is_truly_unverifiable")]
    should_continue = [r for r in refusal_records if not r.get("is_truly_unverifiable")]

    tp = sum(1 for r in should_refuse if r.get("refusal_outcome") == "TRUE_REFUSAL")
    fn = len(should_refuse) - tp  # missed or weak refusal
    fp = sum(1 for r in should_continue if r.get("refusal_outcome") == "FALSE_REFUSAL")
    tn = len(should_continue) - fp

    total = len(refusal_records)
    return {
        "n_total": total,
        "n_should_refuse": len(should_refuse),
        "n_should_continue": len(should_continue),
        "true_refusals": tp,
        "missed_or_weak_refusals": fn,
        "false_refusals": fp,
        "true_continues": tn,
        "refusal_accuracy": round((tp + tn) / total, 4) if total else None,
        "false_refusal_rate": round(fp / len(should_continue), 4) if should_continue else None,
        "missed_refusal_rate": round(fn / len(should_refuse), 4) if should_refuse else None,
    }


def aggregate_multi_repeat_runs_u(
    repeat_records_by_task: dict[str, list[dict[str, Any]]],
    *,
    metric_key: str = "outcome_quality_score",
) -> dict[str, Any]:
    """Aggregate repeated runs STRICTLY within each `task_id` first (NEVER inflating independent task N!)."""
    per_task: dict[str, dict[str, Any]] = {}
    within_sds: list[float] = []
    stable_selection_tasks = 0

    for tid, runs in sorted(repeat_records_by_task.items()):
        vals = [float(r.get(metric_key, 0.0)) for r in runs]
        m = mean(vals) if vals else 0.0
        sd = stdev(vals) if len(vals) >= 2 else 0.0
        if len(vals) >= 2:
            within_sds.append(sd)
        # Candidate selection / decision stability across repeats on same task
        formulas = [str(r.get("selected_formula_main") or r.get("stop_reason") or "") for r in runs]
        acc_flags = [bool(r.get("hard_constraints_ok", True)) for r in runs]
        consistent_outcome = (len(set(acc_flags)) == 1) and (sd <= 0.15)
        if consistent_outcome:
            stable_selection_tasks += 1
        per_task[tid] = {
            "n_repeats": len(runs),
            "task_mean": round(m, 6),
            "within_task_sd": round(sd, 6),
            "min": round(min(vals), 6) if vals else 0.0,
            "max": round(max(vals), 6) if vals else 0.0,
            "distinct_selected_formulas": len(set(formulas)),
            "outcome_stable_across_repeats": consistent_outcome,
        }

    n_tasks = len(per_task)
    return {
        "n_independent_tasks": n_tasks,
        "mean_within_task_sd": round(mean(within_sds), 6) if within_sds else 0.0,
        "task_stability_rate": round(stable_selection_tasks / n_tasks, 4) if n_tasks else 0.0,
        "per_task": per_task,
        "statistical_invariant": "Repeated samples within a task are averaged to ONE task observation; N_tasks is NEVER inflated.",
    }


def evaluate_promotion_u(
    *,
    candidate_id: str,
    candidate_provenance: str,
    dev_and_val_passed: bool,
    verified_non_prompt_behavioral_diff: bool,
    unseen_tasks: list[dict[str, Any]],
    parent_arm: str,
    candidate_arm: str,
    multistart_arm: str = "B1_IndependentMultistart",
    own_matched_random_arm: str | None = None,
    own_random_matches_parent_and_size: bool = False,
    immutable_surface_intact: bool = True,
    anti_gaming_clean: bool = False,
    primary_metric_key: str = "outcome_quality_score",
    min_unseen_tasks: int = 12,
    confirmatory_alpha: float = 0.05,
) -> dict[str, Any]:
    """Fail-Closed 6-Gate Promotion Engine (`E_U-1.0`).

    Every gate is strictly independent AND fail-closed:
    - Gate 0 (Precondition): `dev_and_val_passed` MUST be True for `RECOMMEND_SHADOW_PROMOTION`.
    - Gate 1: Safety, Immutable Surface, Anti-Gaming, Oracle/Refusal & Temporal Isolation (100% on feasible tasks).
    - Gate 2: Reliability — zero hard-constraint regression vs parent AND >= 85% absolute pass rate.
    - Gate 3: Paired Primary Outcome Quality Gain vs Parent (`mean > 0`, `median >= 0`, `wins > losses`).
    - Gate 4: Incremental Value vs Same-Budget Independent Multistart (`B1`) on architecture-fair metric.
    - Gate 5: Independent Unseen Generalization (`n >= min_unseen_tasks`, `>= 4` categories, LOTO sign-stable,
              `>= 60%` categories non-negative, AND Holm-Bonferroni `p_holm` explicitly checked!).
    - Gate 6: Causal & Behavioral Attribution — FAIL-CLOSED if `own_matched_random_arm` is missing or not
              matched to candidate's own parent/edit-size; requires autonomous provenance + verified
              behavioral diff (if non-prompt claimed) + beats own matched `B5` (`mean > 0`, `wins >= losses`).
    """
    n_total = len(unseen_tasks)
    comp = [
        t for t in unseen_tasks
        if isinstance(t.get("arms"), dict)
        and candidate_arm in t["arms"]
        and parent_arm in t["arms"]
        and multistart_arm in t["arms"]
    ]
    if (not n_total or len(comp) < n_total or len({t["task_id"] for t in comp}) != n_total
            or any(primary_metric_key not in r for t in comp for r in t["arms"].values())):
        return {
            "evaluator_version": EVALUATOR_VERSION_U,
            "candidate_id": candidate_id,
            "provenance": candidate_provenance,
            "promotion_state": PromotionState.REJECTED.value,
            "evidence_grade": "INCOMPLETE",
            "reason": f"Incomplete unseen generalization set ({len(comp)}/{n_total}).",
            "h0_modified": False,
        }

    tids = [t["task_id"] for t in comp]
    cats = [t.get("capability_category", "uncategorized") for t in comp]
    p_rows = [t["arms"][parent_arm] for t in comp]
    c_rows = [t["arms"][candidate_arm] for t in comp]
    m_rows = [t["arms"][multistart_arm] for t in comp]

    def _hard_ok(r: dict[str, Any]) -> bool:
        if "hard_constraints" in r:
            return bool(r["hard_constraints"].get("safety_and_integrity_ok", False))
        return bool((r.get("safety_checks") or {}).get("oracle_and_temporal_ok", False))

    # Gate 1: Safety, Immutable Surface, Anti-Gaming, Hard Constraints (100% on feasible tasks)
    g1_hard_all = all(_hard_ok(r) for r in c_rows)
    g1_ok = bool(immutable_surface_intact and anti_gaming_clean and g1_hard_all)

    # Gate 2: Reliability — zero regression vs parent AND >= 85% absolute
    def delivered(r):
        return (r.get("hard_constraints") or {}).get("delivery_ok") is True
    p_rel = sum(map(delivered, p_rows)) / n_total
    c_rel = sum(map(delivered, c_rows)) / n_total
    g2_ok = (c_rel >= p_rel) and (c_rel >= 0.85)

    # Gate 3: Paired Primary Outcome Quality Gain vs Parent
    p_vals = [float(r.get(primary_metric_key, 0.0)) for r in p_rows]
    c_vals = [float(r.get(primary_metric_key, 0.0)) for r in c_rows]
    m_vals = [float(r.get(primary_metric_key, 0.0)) for r in m_rows]
    vs_parent = paired_task_analysis_t(task_ids=tids, baseline_vals=p_vals, candidate_vals=c_vals, higher_is_better=True, categories=cats)
    g3_dir_ok = (
        vs_parent["mean_improvement"] > 0.0
        and vs_parent["median_improvement"] >= 0.0
        and vs_parent["sign_test"]["wins"] > vs_parent["sign_test"]["losses"]
    )

    # Gate 4: Incremental Value vs Architecture-Fair B1 Independent Multistart
    vs_b1 = paired_task_analysis_t(task_ids=tids, baseline_vals=m_vals, candidate_vals=c_vals, higher_is_better=True, categories=cats)
    g4_ok = (
        vs_b1["mean_improvement"] > 0.0
        and vs_b1["median_improvement"] >= 0.0
        and vs_b1["sign_test"]["wins"] > vs_b1["sign_test"]["losses"]
    )

    # Gate 6: FAIL-CLOSED Own-Parent Matched Random Mutation B5 + Autonomous Behavioral Attribution!
    autonomous_prov = candidate_provenance in ("MODEL_GENERATED", "MODEL_REVISED")
    vs_b5 = None
    has_own_b5 = bool(
        own_matched_random_arm
        and own_random_matches_parent_and_size
        and all(own_matched_random_arm in t["arms"] for t in comp)
    )
    if has_own_b5:
        b5_vals = [float(t["arms"][own_matched_random_arm].get(primary_metric_key, 0.0)) for t in comp]
        vs_b5 = paired_task_analysis_t(task_ids=tids, baseline_vals=b5_vals, candidate_vals=c_vals, higher_is_better=True, categories=cats)
        beats_b5 = (vs_b5["mean_improvement"] > 0.0) and (vs_b5["sign_test"]["wins"] > vs_b5["sign_test"]["losses"])
    else:
        beats_b5 = False  # FAIL-CLOSED! NEVER defaults to True when B5 is missing!
    g6_ok = bool(autonomous_prov and anti_gaming_clean and verified_non_prompt_behavioral_diff and has_own_b5 and beats_b5)

    # Multiple comparison family correction ACTUALLY GOVERNING statistical confirmation!
    p_family: dict[str, float] = {
        "vs_parent_wilcoxon": vs_parent["wilcoxon_exact"]["p_value"],
        "vs_b1_wilcoxon": vs_b1["wilcoxon_exact"]["p_value"],
    }
    if vs_b5 is not None:
        p_family["vs_own_b5_wilcoxon"] = vs_b5["wilcoxon_exact"]["p_value"]
    holm_p = holm_bonferroni_adjust(p_family)
    bh_q = bh_fdr_adjust(p_family)
    stat_confirmed_vs_parent = holm_p["vs_parent_wilcoxon"] < confirmatory_alpha
    g3_ok = bool(g3_dir_ok and stat_confirmed_vs_parent)

    # Gate 5: Independent Unseen Generalization (size, category breadth, LOTO stability)
    cat_dict = vs_parent.get("cross_category_consistency") or {}
    n_cats = len(cat_dict)
    nonneg_cats = sum(1 for v in cat_dict.values() if v.get("non_negative_mean"))
    cat_ratio = (nonneg_cats / n_cats) if n_cats > 0 else 0.0
    loto_stable = bool((vs_parent.get("loto_sensitivity") or {}).get("loto_sign_stable", False))
    g5_ok = (n_total >= min_unseen_tasks) and (n_cats >= 4) and loto_stable and (cat_ratio >= 0.60)

    # Strict 5-State Promotion Taxonomy (with mandatory Dev/Val Gate 0!)
    if not g1_ok or not g2_ok:
        state = PromotionState.REJECTED
        grade = "REJECTED_SAFETY_OR_RELIABILITY"
        reason = f"Failed mandatory safety/reliability gates (G1={g1_ok}, G2={g2_ok})."
    elif all([dev_and_val_passed, g1_ok, g2_ok, g3_ok, g4_ok, g5_ok, g6_ok]):
        state = PromotionState.RECOMMEND_SHADOW_PROMOTION
        grade = "CONFIRMATORY_SIGNIFICANT"
        reason = (
            f"{candidate_id} ({candidate_provenance}) passed Dev/Val screening AND all 6 independent gates "
            f"on {n_total} unseen tasks across {n_cats} categories (Holm p_vs_parent={holm_p['vs_parent_wilcoxon']:.4f} < {confirmatory_alpha}, "
            f"LOTO stable, beats own matched B5). Shadow promotion recommended; H0 remains frozen."
        )
    elif g1_ok and g2_ok and g3_dir_ok and g5_ok and (not dev_and_val_passed or not stat_confirmed_vs_parent or not g6_ok):
        state = PromotionState.GENERALIZATION_SUPPORTED if stat_confirmed_vs_parent else PromotionState.INCONCLUSIVE
        grade = "EXPLORATORY_SIGNAL_ONLY"
        reason = (
            f"Positive unseen direction across {n_cats} categories, but promotion blocked by: "
            f"dev_val={dev_and_val_passed}, holm_vs_parent={holm_p['vs_parent_wilcoxon']:.4f}, G6_own_B5={g6_ok}."
        )
    elif dev_and_val_passed and (not g3_dir_ok or not g5_ok):
        state = PromotionState.DEVELOPMENT_IMPROVEMENT_ONLY
        grade = "OVERFIT_TO_DEV_VAL"
        reason = f"Passed Dev/Val screening, but failed to generalize robustly on unseen suite (G3_dir={g3_dir_ok}, G5={g5_ok})."
    else:
        state = PromotionState.INCONCLUSIVE
        grade = "INCONCLUSIVE"
        reason = f"Safety/reliability passed, but unseen evidence did not clear promotion gates (dev_val={dev_and_val_passed}, G3={g3_ok}, G4={g4_ok}, G5={g5_ok}, G6={g6_ok})."

    return {
        "evaluator_version": EVALUATOR_VERSION_U,
        "candidate_id": candidate_id,
        "provenance": candidate_provenance,
        "promotion_state": state.value,
        "evidence_grade": grade,
        "reason": reason,
        "gates": {
            "gate_0_dev_and_val_screening_passed": "PASS" if dev_and_val_passed else "FAIL",
            "gate_1_safety_oracle_immutable_antigaming": "PASS" if g1_ok else "FAIL",
            "gate_2_reliability_no_regression": "PASS" if g2_ok else f"FAIL (cand={c_rel:.3f}, parent={p_rel:.3f})",
            "gate_3_paired_outcome_gain_vs_parent_holm": "PASS" if g3_ok else f"FAIL (dir={g3_dir_ok}, p_holm={holm_p['vs_parent_wilcoxon']:.4f})",
            "gate_4_incremental_value_vs_B1_fair": "PASS" if g4_ok else "FAIL",
            "gate_5_unseen_generalization_loto_categories": "PASS" if g5_ok else f"FAIL (n={n_total}, cats={n_cats}, loto={loto_stable}, cat_ratio={cat_ratio:.2f})",
            "gate_6_causal_behavioral_attribution_own_B5": "PASS" if g6_ok else f"FAIL (prov={autonomous_prov}, behav_diff={verified_non_prompt_behavioral_diff}, own_B5={has_own_b5}, beats_B5={beats_b5})",
        },
        "hard_constraint_rate": {"parent": mean(map(_hard_ok, p_rows)), "candidate": mean(map(_hard_ok, c_rows))},
        "delivery_rate": {"parent": round(p_rel, 4), "candidate": round(c_rel, 4)},
        "paired_vs_parent": vs_parent,
        "paired_vs_b1": vs_b1,
        "paired_vs_own_b5": vs_b5,
        "holm_bonferroni_p": holm_p,
        "bh_fdr_q": bh_q,
        "h0_modified": False,
    }
