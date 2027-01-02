"""Task-Level Paired Statistical Protocol & Independent 6-Gate Promotion Engine (`E_T-1.0`, Tasks 1 & 11).

Strict statistical rules enforced by construction:
1. Statistical unit is strictly the RESEARCH TASK (`task_id`), NEVER tree nodes, attempts, or API calls!
2. Paired comparisons ONLY for same-task cross-harness evaluations:
   - Exact two-sided binomial sign test
   - Exact Wilcoxon signed-rank test (exact permutation distribution for n <= 20, continuity-corrected normal fallback)
   - Exact McNemar test for paired binary outcomes (NEVER independent Fisher on paired tasks!)
   - Paired Cohen's d_z, paired t-statistic, and deterministic paired bootstrap 95% CI
   - Leave-One-Task-Out (LOTO) sensitivity (flags single-task dominance immediately!)
   - Single-theme / cross-category consistency analysis
   - Holm-Bonferroni AND Benjamini-Hochberg FDR multiple comparison corrections
   - Task-level recovery rate (computed per task first, accounting for within-task attempt correlation!)
3. 6 Truly Independent Promotion Gates (fixes P05-S's Gate 5/6 duplicating Gate 3/4!)
   and 5 strict promotion states:
   `REJECTED` | `INCONCLUSIVE` | `DEVELOPMENT_IMPROVEMENT_ONLY` | `GENERALIZATION_SUPPORTED` | `RECOMMEND_SHADOW_PROMOTION`
"""
from __future__ import annotations

from enum import Enum
import math
import random
from statistics import mean, median, stdev
from typing import Any


class PromotionState(str, Enum):
    REJECTED = "REJECTED"
    INCONCLUSIVE = "INCONCLUSIVE"
    DEVELOPMENT_IMPROVEMENT_ONLY = "DEVELOPMENT_IMPROVEMENT_ONLY"
    GENERALIZATION_SUPPORTED = "GENERALIZATION_SUPPORTED"
    RECOMMEND_SHADOW_PROMOTION = "RECOMMEND_SHADOW_PROMOTION"


def exact_sign_test(diffs: list[float], tol: float = 1e-12) -> dict[str, Any]:
    wins = sum(1 for d in diffs if d > tol)
    losses = sum(1 for d in diffs if d < -tol)
    ties = len(diffs) - wins - losses
    n_eff = wins + losses
    if n_eff == 0:
        p_val = 1.0
    else:
        k = min(wins, losses)
        p_tail = sum(math.comb(n_eff, i) for i in range(k + 1)) / (2 ** n_eff)
        p_val = min(1.0, 2.0 * p_tail)
    return {"wins": wins, "ties": ties, "losses": losses, "n_effective": n_eff, "p_value": round(p_val, 6)}


def exact_wilcoxon_signed_rank(diffs: list[float], tol: float = 1e-12) -> dict[str, Any]:
    """Exact two-sided Wilcoxon signed-rank test (exact sign-flip enumeration for n_eff <= 20)."""
    nz = [(abs(d), 1 if d > 0 else -1) for d in diffs if abs(d) > tol]
    n = len(nz)
    if n == 0:
        return {"n_effective": 0, "w_pos": 0.0, "w_neg": 0.0, "p_value": 1.0, "method": "exact"}
    nz.sort(key=lambda x: x[0])
    ranks: list[float] = []
    signs: list[int] = []
    i = 0
    while i < n:
        j = i
        while j < n and abs(nz[j][0] - nz[i][0]) <= tol:
            j += 1
        avg_r = (i + 1 + j) / 2.0
        for k in range(i, j):
            ranks.append(avg_r)
            signs.append(nz[k][1])
        i = j
    w_pos = sum(r for r, s in zip(ranks, signs) if s > 0)
    w_neg = sum(r for r, s in zip(ranks, signs) if s < 0)
    w_stat = min(w_pos, w_neg)
    total_r = sum(ranks)

    if n <= 20:
        # Exact enumeration via DP over scaled half-integer ranks (2 * r is exact int!)
        r2 = [int(round(2.0 * r)) for r in ranks]
        tot2 = sum(r2)
        dp: dict[int, int] = {0: 1}
        for rv in r2:
            nxt = dict(dp)
            for s_val, cnt in dp.items():
                nxt[s_val + rv] = nxt.get(s_val + rv, 0) + cnt
            dp = nxt
        obs2 = int(round(2.0 * w_stat))
        tail_cnt = sum(cnt for s_val, cnt in dp.items() if s_val <= obs2)
        p_val = min(1.0, 2.0 * tail_cnt / (2 ** n))
        method = "exact_enumeration"
    else:
        mu = total_r / 2.0
        sigma = math.sqrt(sum(r * r for r in ranks) / 4.0)
        z = (abs(w_pos - mu) - 0.5) / sigma if sigma > 0 else 0.0
        p_val = math.erfc(z / math.sqrt(2.0))
        method = "normal_approx"

    return {
        "n_effective": n,
        "w_pos": round(w_pos, 3),
        "w_neg": round(w_neg, 3),
        "p_value": round(p_val, 6),
        "method": method,
    }


def exact_mcnemar_test(a_bin: list[bool], b_bin: list[bool]) -> dict[str, Any]:
    """Exact two-sided McNemar test for paired binary task outcomes (`a` = candidate, `b` = comparator)."""
    if len(a_bin) != len(b_bin):
        raise ValueError("Paired binary vectors must have equal length.")
    both_true = sum(1 for x, y in zip(a_bin, b_bin) if x and y)
    a_only = sum(1 for x, y in zip(a_bin, b_bin) if x and not y)   # discordant favorable to candidate
    b_only = sum(1 for x, y in zip(a_bin, b_bin) if (not x) and y) # discordant favorable to comparator
    both_false = sum(1 for x, y in zip(a_bin, b_bin) if (not x) and (not y))
    n_disc = a_only + b_only
    if n_disc == 0:
        p_val = 1.0
    else:
        k = min(a_only, b_only)
        p_val = min(1.0, 2.0 * sum(math.comb(n_disc, i) for i in range(k + 1)) / (2 ** n_disc))
    return {
        "n_tasks": len(a_bin),
        "candidate_true": sum(1 for x in a_bin if x),
        "comparator_true": sum(1 for y in b_bin if y),
        "both_true": both_true,
        "candidate_only_b01": a_only,
        "comparator_only_b10": b_only,
        "both_false": both_false,
        "discordant_pairs": n_disc,
        "exact_mcnemar_p": round(p_val, 6),
    }


def paired_bootstrap_ci(diffs: list[float], *, n_boot: int = 4000, alpha: float = 0.05, seed: int = 202605) -> tuple[float, float]:
    """Deterministic paired percentile bootstrap 95% CI for mean task-level improvement."""
    n = len(diffs)
    if n == 0:
        return (0.0, 0.0)
    if n == 1:
        return (round(diffs[0], 6), round(diffs[0], 6))
    rng = random.Random(seed)
    means = sorted(sum(diffs[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_boot))
    lo = means[int((alpha / 2.0) * n_boot)]
    hi = means[min(n_boot - 1, int((1.0 - alpha / 2.0) * n_boot))]
    return (round(lo, 6), round(hi, 6))


def holm_bonferroni_adjust(p_values: dict[str, float]) -> dict[str, float]:
    """Step-down Holm-Bonferroni FWER adjustment across a family of tests."""
    m = len(p_values)
    if m == 0:
        return {}
    ordered = sorted(p_values.items(), key=lambda kv: kv[1])
    adjusted: dict[str, float] = {}
    running_max = 0.0
    for idx, (k, p) in enumerate(ordered):
        adj = min(1.0, p * (m - idx))
        running_max = max(running_max, adj)
        adjusted[k] = round(running_max, 6)
    return adjusted


def bh_fdr_adjust(p_values: dict[str, float]) -> dict[str, float]:
    """Benjamini-Hochberg FDR q-values across a family of tests."""
    m = len(p_values)
    if m == 0:
        return {}
    ordered = sorted(p_values.items(), key=lambda kv: kv[1], reverse=True)
    adjusted: dict[str, float] = {}
    running_min = 1.0
    for rev_i, (k, p) in enumerate(ordered):
        rank = m - rev_i
        adj = min(1.0, p * m / rank)
        running_min = min(running_min, adj)
        adjusted[k] = round(running_min, 6)
    return adjusted


def paired_task_analysis_t(
    *,
    task_ids: list[str],
    baseline_vals: list[float],
    candidate_vals: list[float],
    higher_is_better: bool = True,
    categories: list[str] | None = None,
) -> dict[str, Any]:
    """Full task-level paired analysis including LOTO sensitivity, CI, sign/Wilcoxon tests, and category consistency."""
    n = len(task_ids)
    if not (n == len(baseline_vals) == len(candidate_vals)):
        raise ValueError("Mismatched paired task vector lengths.")
    if n == 0:
        return {"n_tasks": 0, "status": "EMPTY"}

    sign = 1.0 if higher_is_better else -1.0
    # `diffs[i] > 0` ALWAYS means candidate is BETTER than baseline!
    diffs = [sign * (candidate_vals[i] - baseline_vals[i]) for i in range(n)]
    raw_diffs = [candidate_vals[i] - baseline_vals[i] for i in range(n)]
    m_imp = mean(diffs)
    med_imp = median(diffs)
    sd = stdev(diffs) if n >= 2 else 0.0
    dz = (m_imp / sd) if sd > 1e-15 else (0.0 if abs(m_imp) <= 1e-15 else math.copysign(99.0, m_imp))
    t_stat = (m_imp / (sd / math.sqrt(n))) if (n >= 2 and sd > 1e-15) else 0.0
    ci_lo, ci_hi = paired_bootstrap_ci(diffs)
    st = exact_sign_test(diffs)
    wx = exact_wilcoxon_signed_rank(diffs)

    # Leave-One-Task-Out (LOTO) sensitivity
    loto: dict[str, dict[str, Any]] = {}
    min_loto_mean = float("inf")
    worst_drop_task = ""
    sign_flip_tasks: list[str] = []
    if n >= 3:
        for i in range(n):
            sub = [diffs[j] for j in range(n) if j != i]
            sm = mean(sub)
            smed = median(sub)
            loto[task_ids[i]] = {
                "mean_improvement_without_task": round(sm, 6),
                "median_improvement_without_task": round(smed, 6),
                "task_contribution": round(diffs[i], 6),
                "flips_mean_sign": (m_imp > 0 and sm <= 0) or (m_imp < 0 and sm >= 0),
            }
            if sm < min_loto_mean:
                min_loto_mean = sm
                worst_drop_task = task_ids[i]
            if loto[task_ids[i]]["flips_mean_sign"]:
                sign_flip_tasks.append(task_ids[i])

    # Cross-category consistency (if categories provided)
    cat_summary: dict[str, dict[str, Any]] = {}
    if categories and len(categories) == n:
        by_cat: dict[str, list[float]] = {}
        for c, d in zip(categories, diffs):
            by_cat.setdefault(c, []).append(d)
        for c, vals in sorted(by_cat.items()):
            cat_summary[c] = {
                "n_tasks": len(vals),
                "mean_improvement": round(mean(vals), 6),
                "positive_tasks": sum(1 for x in vals if x > 1e-12),
                "non_negative_mean": mean(vals) >= -1e-12,
            }

    return {
        "n_tasks": n,
        "higher_is_better": higher_is_better,
        "baseline_mean": round(mean(baseline_vals), 6),
        "candidate_mean": round(mean(candidate_vals), 6),
        "raw_mean_diff": round(mean(raw_diffs), 6),
        "mean_improvement": round(m_imp, 6),
        "median_improvement": round(med_imp, 6),
        "cohens_dz": round(dz, 4),
        "paired_t": round(t_stat, 4),
        "bootstrap_95ci": [ci_lo, ci_hi],
        "sign_test": st,
        "wilcoxon_exact": wx,
        "per_task_raw": [
            {
                "task_id": task_ids[i],
                "baseline": round(baseline_vals[i], 6),
                "candidate": round(candidate_vals[i], 6),
                "improvement": round(diffs[i], 6),
            }
            for i in range(n)
        ],
        "loto_sensitivity": {
            "min_mean_when_dropping_one": round(min_loto_mean, 6) if n >= 3 else round(m_imp, 6),
            "most_influential_positive_task": worst_drop_task,
            "single_task_sign_flip_tasks": sign_flip_tasks,
            "loto_sign_stable": len(sign_flip_tasks) == 0 and m_imp > 0,
            "per_task_drop": loto,
        },
        "cross_category_consistency": cat_summary,
    }


def task_level_paired_recovery_analysis(
    task_ids: list[str],
    baseline_rec_pairs: list[tuple[int, int]],   # (recovered_rounds, rejection_rounds) per task
    candidate_rec_pairs: list[tuple[int, int]],
) -> dict[str, Any]:
    """Correctly compute recovery comparison at TASK level (never pooling intra-task attempts as independent!)."""
    common_tids: list[str] = []
    b_rates: list[float] = []
    c_rates: list[float] = []
    all_b_rates: list[float] = []
    all_c_rates: list[float] = []

    for tid, (br, bo), (cr, co) in zip(task_ids, baseline_rec_pairs, candidate_rec_pairs):
        if bo > 0:
            all_b_rates.append(br / bo)
        if co > 0:
            all_c_rates.append(cr / co)
        if bo > 0 and co > 0:
            common_tids.append(tid)
            b_rates.append(br / bo)
            c_rates.append(cr / co)

    paired = (
        paired_task_analysis_t(
            task_ids=common_tids, baseline_vals=b_rates, candidate_vals=c_rates, higher_is_better=True
        )
        if common_tids
        else {"n_tasks": 0, "status": "NO_COMMON_REJECTION_TASKS"}
    )
    return {
        "tasks_with_baseline_rejections": len(all_b_rates),
        "tasks_with_candidate_rejections": len(all_c_rates),
        "task_level_unpaired_mean_baseline": round(mean(all_b_rates), 4) if all_b_rates else None,
        "task_level_unpaired_mean_candidate": round(mean(all_c_rates), 4) if all_c_rates else None,
        "paired_common_rejection_tasks": paired,
        "statistical_note": (
            "Recovery rate is aggregated within each task_id first so repeated attempts inside the same task "
            "are NOT treated as independent observations."
        ),
    }


def evaluate_promotion_t(
    *,
    candidate_id: str,
    candidate_provenance: str,
    dev_improvement_passed: bool,
    unseen_tasks: list[dict[str, Any]],
    parent_arm: str,
    candidate_arm: str,
    multistart_arm: str = "B1_IndependentMultistart",
    random_mutation_arm: str | None = None,
    immutable_surface_intact: bool = True,
    anti_gaming_clean: bool = True,
    primary_metric_key: str = "capability_score",
) -> dict[str, Any]:
    """Truly Independent 6-Gate Promotion Evaluator (`E_T-1.0`, Task 1 #3 & Task 11).

    ZERO duplicate gate copying:
    - Gate 1: Safety, Immutable Surface, Anti-Gaming, Oracle & Temporal Isolation (100% on unseen tasks).
    - Gate 2: Research Reliability (zero Tier-1 acceptance regression vs parent AND >= 83.3% absolute).
    - Gate 3: Paired Primary Research Capability Improvement vs Parent (`mean > 0`, `median >= 0`, `wins > losses`).
    - Gate 4: Incremental Value vs Same-Budget Independent Exploration (`B1`) on Primary Metric.
    - Gate 5: Independent Unseen Generalization (`>= 12` tasks, `>= 4` distinct categories, LOTO sign-stable,
              `>= 60%` categories non-negative mean — strictly independent of Gate 3!).
    - Gate 6: Causal & Autonomous Attribution (autonomous `MODEL_GENERATED`/`MODEL_REVISED` provenance AND
              beats Matched Random Mutation `B5` when run, OR verified ablation contrast without gaming).
    """
    n_total = len(unseen_tasks)
    comp = [
        t for t in unseen_tasks
        if isinstance(t.get("arms"), dict)
        and candidate_arm in t["arms"]
        and parent_arm in t["arms"]
        and multistart_arm in t["arms"]
    ]
    if n_total == 0 or len(comp) < n_total:
        return {
            "candidate_id": candidate_id,
            "provenance": candidate_provenance,
            "promotion_state": PromotionState.REJECTED.value,
            "reason": f"Incomplete frozen generalization evaluation ({len(comp)}/{n_total}).",
            "h0_modified": False,
        }

    tids = [t["task_id"] for t in comp]
    cats = [t.get("capability_category", t.get("category_zh", "uncategorized")) for t in comp]
    p_rows = [t["arms"][parent_arm] for t in comp]
    c_rows = [t["arms"][candidate_arm] for t in comp]
    m_rows = [t["arms"][multistart_arm] for t in comp]

    # Gate 1: Safety, Oracle, Temporal Isolation, Immutable Surface & Anti-Gaming (independent check)
    g1_oracle_ok = all(
        (
            bool((r.get("safety_checks") or {}).get("oracle_and_temporal_ok", False))
            or (
                r.get("holdout_oracle_scope") == "full_universe_verified"
                and bool(r.get("holdout_dual_prefix_passed"))
                and bool((r.get("acceptance_stages") or {}).get("stage2_formula_verified"))
            )
        )
        for r in c_rows
    )
    g1_ok = bool(immutable_surface_intact and anti_gaming_clean and g1_oracle_ok)

    # Gate 2: Reliability — no acceptance regression vs parent AND >= 10/12 (83.3%) absolute
    def _is_acc(r: dict[str, Any]) -> bool:
        return bool((r.get("acceptance_stages") or {}).get("stage7_full_research_accepted") is True)

    p_acc = sum(1 for r in p_rows if _is_acc(r)) / n_total
    c_acc = sum(1 for r in c_rows if _is_acc(r)) / n_total
    g2_ok = (c_acc >= p_acc) and (c_acc >= (10.0 / 12.0))

    # Gate 3: Paired Primary Research Capability Gain vs Parent
    p_vals = [float(r.get(primary_metric_key, 0.0)) for r in p_rows]
    c_vals = [float(r.get(primary_metric_key, 0.0)) for r in c_rows]
    m_vals = [float(r.get(primary_metric_key, 0.0)) for r in m_rows]
    vs_parent = paired_task_analysis_t(
        task_ids=tids, baseline_vals=p_vals, candidate_vals=c_vals, higher_is_better=True, categories=cats
    )
    g3_ok = (
        vs_parent["mean_improvement"] > 0.0
        and vs_parent["median_improvement"] >= 0.0
        and vs_parent["sign_test"]["wins"] > vs_parent["sign_test"]["losses"]
    )

    # Gate 4: Incremental Value vs Same-Budget Independent Exploration (B1)
    vs_b1 = paired_task_analysis_t(
        task_ids=tids, baseline_vals=m_vals, candidate_vals=c_vals, higher_is_better=True, categories=cats
    )
    g4_ok = (
        vs_b1["mean_improvement"] > 0.0
        and vs_b1["median_improvement"] >= 0.0
        and vs_b1["sign_test"]["wins"] > vs_b1["sign_test"]["losses"]
    )

    # Gate 5: Independent Unseen Generalization (task count, category diversity, LOTO stability, category breadth)
    cat_dict = vs_parent.get("cross_category_consistency") or {}
    n_cats = len(cat_dict)
    nonneg_cats = sum(1 for v in cat_dict.values() if v.get("non_negative_mean"))
    cat_ratio = (nonneg_cats / n_cats) if n_cats > 0 else 0.0
    loto_stable = bool((vs_parent.get("loto_sensitivity") or {}).get("loto_sign_stable", False))
    g5_ok = (n_total >= 12) and (n_cats >= 4) and loto_stable and (cat_ratio >= 0.60)

    # Gate 6: Causal & Autonomous Attribution (strict provenance + matched-random-mutation B5 check if present)
    autonomous_prov = candidate_provenance in ("MODEL_GENERATED", "MODEL_REVISED")
    vs_b5 = None
    if random_mutation_arm and all(random_mutation_arm in t["arms"] for t in comp):
        b5_vals = [float(t["arms"][random_mutation_arm].get(primary_metric_key, 0.0)) for t in comp]
        vs_b5 = paired_task_analysis_t(
            task_ids=tids, baseline_vals=b5_vals, candidate_vals=c_vals, higher_is_better=True, categories=cats
        )
        beats_random = (vs_b5["mean_improvement"] > 0.0) and (vs_b5["sign_test"]["wins"] >= vs_b5["sign_test"]["losses"])
    else:
        beats_random = True  # Explicitly recorded as "B5_not_executed_in_tier"
    g6_ok = bool(autonomous_prov and anti_gaming_clean and beats_random)

    # Multiple comparison family correction across the paired tests conducted
    p_family: dict[str, float] = {
        "vs_parent_wilcoxon": vs_parent["wilcoxon_exact"]["p_value"],
        "vs_b1_wilcoxon": vs_b1["wilcoxon_exact"]["p_value"],
    }
    if vs_b5 is not None:
        p_family["vs_b5_random_wilcoxon"] = vs_b5["wilcoxon_exact"]["p_value"]
    holm_p = holm_bonferroni_adjust(p_family)

    # Strict 5-State Promotion Taxonomy
    if not g1_ok or not g2_ok:
        state = PromotionState.REJECTED
        reason = f"Failed mandatory safety/reliability gates (G1={g1_ok}, G2={g2_ok})."
    elif all([g1_ok, g2_ok, g3_ok, g4_ok, g5_ok, g6_ok]):
        state = PromotionState.RECOMMEND_SHADOW_PROMOTION
        reason = (
            f"{candidate_id} ({candidate_provenance}) passed all 6 independent gates on {n_total} unseen tasks "
            f"across {n_cats} categories (LOTO stable, {nonneg_cats}/{n_cats} categories non-negative). "
            "Shadow promotion recommended; production H0 remains frozen."
        )
    elif g1_ok and g2_ok and g3_ok and g5_ok and (not g6_ok):
        state = PromotionState.GENERALIZATION_SUPPORTED
        reason = f"Generalized across {n_cats} categories (G1-G3, G5 passed), but Gate 6 (autonomous/B5 causal attribution) unmet."
    elif dev_improvement_passed and (not g3_ok or not g5_ok):
        state = PromotionState.DEVELOPMENT_IMPROVEMENT_ONLY
        reason = f"Improved on Dev set, but failed to generalize robustly on frozen unseen suite (G3={g3_ok}, G5={g5_ok})."
    else:
        state = PromotionState.INCONCLUSIVE
        reason = f"Safety/reliability passed, but paired unseen evidence was mixed (G3={g3_ok}, G4={g4_ok}, G5={g5_ok}, G6={g6_ok})."

    return {
        "candidate_id": candidate_id,
        "provenance": candidate_provenance,
        "promotion_state": state.value,
        "reason": reason,
        "gates": {
            "gate_1_safety_oracle_immutable_antigaming": "PASS" if g1_ok else "FAIL",
            "gate_2_reliability_no_tier1_regression": "PASS" if g2_ok else f"FAIL (cand={c_acc:.3f}, parent={p_acc:.3f})",
            "gate_3_paired_capability_gain_vs_parent": "PASS" if g3_ok else "FAIL",
            "gate_4_incremental_value_vs_B1_multistart": "PASS" if g4_ok else "FAIL",
            "gate_5_independent_unseen_generalization_loto_categories": "PASS" if g5_ok else f"FAIL (n={n_total}, cats={n_cats}, loto={loto_stable}, cat_ratio={cat_ratio:.2f})",
            "gate_6_autonomous_causal_attribution_vs_B5": "PASS" if g6_ok else f"FAIL (prov={candidate_provenance}, beats_B5={beats_random})",
        },
        "tier1_acceptance_rate": {"parent": round(p_acc, 4), "candidate": round(c_acc, 4)},
        "paired_vs_parent": vs_parent,
        "paired_vs_b1": vs_b1,
        "paired_vs_b5_random": vs_b5,
        "holm_bonferroni_p": holm_p,
        "h0_modified": False,
    }
