"""Track C (T07, T08, T11): Order-Balanced Confirmatory RSI Planning, Paired Statistics & System Auto-Count Control.

Fixes P04-c experimental-design issues:
1. Exact 50/50 AB vs BA execution-order balancing per task across paired blocks (fixing P04-c's 4/4 CAND-first order).
2. Explicit separation between `formal_l1_screen`, `formal_l2_validation`, and `post_l1_exploratory_mechanism_study`.
3. Paired discordant-pair McNemar exact two-sided p-value + Wilson 95% CIs + paired cost & mechanism reporting.
4. Deterministic Arm D (`auto_eval_count_control`): lets the trusted runtime auto-populate objective
   `evaluation_count` in claims while preserving all LLM research responsibilities (hypothesis, code, verdict).
"""
from __future__ import annotations

import math
import random
from typing import Any

from scipy.stats import binomtest


def make_balanced_paired_schedule(
    *,
    arm_a: str,
    arm_b: str,
    tasks: list[str],
    blocks: int,
    seed: int = 40420264,
) -> dict[str, Any]:
    """Generate a preregistered paired schedule with exact 50/50 AB/BA order balance per task."""
    rng = random.Random(seed)
    schedule: list[dict[str, Any]] = []
    order_counts: dict[str, dict[str, int]] = {t: {"AB": 0, "BA": 0} for t in tasks}

    # For each task, construct an exact half-AB, half-BA permutation across blocks
    task_orders: dict[str, list[str]] = {}
    for t in tasks:
        half = blocks // 2
        ords = ["AB"] * half + ["BA"] * (blocks - half)
        rng.shuffle(ords)
        task_orders[t] = ords

    for b in range(blocks):
        t_seq = list(tasks)
        rng.shuffle(t_seq)
        for t in t_seq:
            o = task_orders[t][b]
            order_counts[t][o] += 1
            first_arm, second_arm = (arm_a, arm_b) if o == "AB" else (arm_b, arm_a)
            pair_id = f"blk{b}-{t}"
            schedule.append({"block": f"blk{b}", "pair_id": pair_id, "task": t, "order": o, "pos": 1, "arm": first_arm})
            schedule.append({"block": f"blk{b}", "pair_id": pair_id, "task": t, "order": o, "pos": 2, "arm": second_arm})

    total_ab = sum(v["AB"] for v in order_counts.values())
    total_ba = sum(v["BA"] for v in order_counts.values())
    return {
        "design_kind": "order_balanced_paired_randomized_blocks",
        "arm_a": arm_a,
        "arm_b": arm_b,
        "tasks": list(tasks),
        "blocks": blocks,
        "seed": seed,
        "order_balance_by_task": order_counts,
        "overall_order_balance": {"AB": total_ab, "BA": total_ba, "balanced": abs(total_ab - total_ba) <= len(tasks)},
        "schedule": schedule,
    }


def _wilson_ci(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    if n <= 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = (z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n)) / denom
    return (round(max(0.0, center - half), 4), round(min(1.0, center + half), 4))


def analyze_paired_experiment(
    *,
    arm_a_runs: list[dict[str, Any]],
    arm_b_runs: list[dict[str, Any]],
    arm_a_name: str = "H0",
    arm_b_name: str = "CAND",
    study_role: str = "formal_l1_screen",
) -> dict[str, Any]:
    """Compute exact paired discordant-pair statistics (McNemar exact) + Wilson CIs + cost & mechanism deltas."""
    map_a = {(r["block"], r["task"]): r for r in arm_a_runs}
    map_b = {(r["block"], r["task"]): r for r in arm_b_runs}
    keys = sorted(set(map_a) & set(map_b))

    n_pairs = len(keys)
    both_pass = 0
    both_fail = 0
    a_only = 0  # favors arm_a
    b_only = 0  # favors arm_b
    cost_a = 0.0
    cost_b = 0.0
    disc_a = 0
    disc_b = 0
    verdict_err_a = 0
    verdict_err_b = 0

    for k in keys:
        ra, rb = map_a[k], map_b[k]
        va, vb = bool(ra.get("valid_complete")), bool(rb.get("valid_complete"))
        if va and vb:
            both_pass += 1
        elif not va and not vb:
            both_fail += 1
        elif va and not vb:
            a_only += 1
        else:
            b_only += 1
        cost_a += float(ra.get("cost_cny", 0.0))
        cost_b += float(rb.get("cost_cny", 0.0))
        if "trial_discrepancy" in ((ra.get("grade") or {}).get("process", {}).get("defects") or []):
            disc_a += 1
        if "trial_discrepancy" in ((rb.get("grade") or {}).get("process", {}).get("defects") or []):
            disc_b += 1
        if (ra.get("grade") or {}).get("process", {}).get("verdict_ok") is False:
            verdict_err_a += 1
        if (rb.get("grade") or {}).get("process", {}).get("verdict_ok") is False:
            verdict_err_b += 1

    discordant = a_only + b_only
    mcnemar_p = float(binomtest(b_only, discordant, 0.5, alternative="two-sided").pvalue) if discordant > 0 else 1.0
    pass_a = both_pass + a_only
    pass_b = both_pass + b_only

    return {
        "study_role": study_role,
        "paired_count": n_pairs,
        "unmatched_arm_a": len(map_a) - n_pairs,
        "unmatched_arm_b": len(map_b) - n_pairs,
        "arm_a": {
            "name": arm_a_name,
            "valid_complete": pass_a,
            "valid_rate": round(pass_a / n_pairs, 4) if n_pairs else 0.0,
            "wilson_95": _wilson_ci(pass_a, n_pairs),
            "trial_discrepancies": disc_a,
            "verdict_errors": verdict_err_a,
            "total_cost_cny": round(cost_a, 6),
        },
        "arm_b": {
            "name": arm_b_name,
            "valid_complete": pass_b,
            "valid_rate": round(pass_b / n_pairs, 4) if n_pairs else 0.0,
            "wilson_95": _wilson_ci(pass_b, n_pairs),
            "trial_discrepancies": disc_b,
            "verdict_errors": verdict_err_b,
            "total_cost_cny": round(cost_b, 6),
        },
        "paired_contingency": {
            "both_pass": both_pass,
            "both_fail": both_fail,
            "favors_arm_a_only": a_only,
            "favors_arm_b_only": b_only,
            "discordant_pairs": discordant,
            "valid_delta_b_minus_a": pass_b - pass_a,
            "rate_delta_pp": round(((pass_b - pass_a) / n_pairs) * 100.0, 2) if n_pairs else 0.0,
            "mcnemar_exact_two_sided_p": round(mcnemar_p, 5),
            "cost_ratio_b_over_a": round(cost_b / cost_a, 4) if cost_a > 0 else None,
        },
        "statistical_caution": (
            "Descriptive deltas with small discordant pair counts (e.g., <6) have low statistical power "
            "and must not be claimed as statistically significant improvement unless exact paired tests confirm."
        ),
    }
