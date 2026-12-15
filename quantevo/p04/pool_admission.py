"""NovaHarness Randomized Pool, Factorial Analysis, and Two-Level Admission (Track D / T12–T14).

Direct upstream reuse (pinned commit 86983a3b6a4fea2191ffa719022cbeb767397e4f):
- `minibatch.pool`: `never_on`, `sample`, `design`
- `factorial_fit`: `fit`, `estimable`, `degenerate_se`

QuantEvo extensions:
- Automatic choice between paired block comparison (1 candidate), small full-factorial (2 candidates),
  and NovaHarness Randomized On/Off Pool (>=2 candidates with dependency/reachability audit).
- Dual reporting: full-denominator outcomes AND outage-sensitivity (complete blocks only).
- Two-level Admission (Level 1 Dev Screening -> Level 2 Validation Replication) + hard Human Review Gate
  + custody cap (`provisional_shadow_admitted` max when no independent private-test custodian exists).
"""
from __future__ import annotations

import math
import random
from pathlib import Path

import numpy as np

from .judge import audit_private_custody
from .nova_bridge import load_nova_modules


def audit_pool_design(candidates: list[str], requires: dict[str, list[str]] | None = None, *, seed: int = 4042026, n_rows: int = 12) -> dict:
    """Use upstream `minibatch.pool.never_on` + `sample` + `factorial_fit.estimable` to verify design identifiability."""
    mods = load_nova_modules(verify=False)
    pool_mod = mods["pool"]
    fit_mod = mods["factorial_fit"]

    req = requires or {c: [] for c in candidates}
    groups = [[c] for c in candidates]
    unreachable = sorted(pool_mod.never_on(groups, req))

    sampled_rows = []
    on_counts = {c: 0 for c in candidates}
    for r in range(n_rows):
        on = sorted(pool_mod.sample(seed, r, candidates, groups, req))
        for c in on:
            on_counts[c] += 1
        sampled_rows.append({"row": r, "on": on})

    # Build intercept + main-effect design matrix to test estimability via upstream `factorial_fit.estimable`
    M = np.asarray([[1.0] + [1.0 if c in row["on"] else 0.0 for c in candidates] for row in sampled_rows], dtype=float)
    est_mask = fit_mod.estimable(M) if candidates else np.array([True])
    is_identifiable = bool(np.all(est_mask))

    return {
        "candidates": list(candidates),
        "requires": req,
        "unreachable": unreachable,
        "n_rows": n_rows,
        "switch_on_counts": on_counts,
        "design_identifiable": is_identifiable,
        "sampled_schedule": sampled_rows,
        "nova_components_used": ["minibatch.pool.never_on", "minibatch.pool.sample", "factorial_fit.estimable"],
    }


def plan_controlled_experiment(
    candidates: list[str],
    tasks: list[str],
    *,
    blocks: int = 2,
    seed: int = 4042026,
    requires: dict[str, list[str]] | None = None,
) -> dict:
    """Choose the appropriate design (paired blocks vs factorial vs NovaHarness randomized pool)."""
    rng = random.Random(seed)
    schedule: list[dict] = []
    if len(candidates) == 1:
        design_kind = "paired_randomized_blocks"
        arms = [("H0", []), (candidates[0], [candidates[0]])]
        for b in range(blocks):
            for t in tasks:
                pair = list(arms)
                rng.shuffle(pair)
                for arm_name, on in pair:
                    schedule.append({"block": f"blk{b}-{t}", "task": t, "arm": arm_name, "on": on})
        pool_audit = audit_pool_design(candidates, requires, seed=seed, n_rows=max(4, len(schedule)))
    elif len(candidates) == 2:
        design_kind = "full_factorial_2x2"
        c0, c1 = candidates
        arms = [("H0", []), (c0, [c0]), (c1, [c1]), (f"{c0}+{c1}", [c0, c1])]
        for b in range(blocks):
            for t in tasks:
                grp = list(arms)
                rng.shuffle(grp)
                for arm_name, on in grp:
                    schedule.append({"block": f"blk{b}-{t}", "task": t, "arm": arm_name, "on": on})
        pool_audit = audit_pool_design(candidates, requires, seed=seed, n_rows=max(8, len(schedule)))
    else:
        design_kind = "novaharness_randomized_on_off_pool"
        pool_audit = audit_pool_design(candidates, requires, seed=seed, n_rows=max(8, blocks * len(tasks) * 2))
        for idx, row in enumerate(pool_audit["sampled_schedule"]):
            t = tasks[idx % len(tasks)]
            b = idx // max(1, len(tasks))
            arm_name = "+".join(row["on"]) if row["on"] else "H0"
            schedule.append({"block": f"pool{b}-{t}", "task": t, "arm": arm_name, "on": row["on"]})

    return {
        "design_kind": design_kind,
        "seed": seed,
        "blocks": blocks,
        "tasks": tasks,
        "candidates": candidates,
        "schedule": schedule,
        "pool_audit": pool_audit,
        "statistical_power_note": (
            "Small paired blocks (2-5 repeats) are for screening and mechanism verification only; "
            "they do not establish high statistical power or causal generalization across market regimes."
        ),
    }


def _wilson_ci(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    if n <= 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = (z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n)) / denom
    return (round(max(0.0, center - half), 4), round(min(1.0, center + half), 4))


def summarize_arm_runs(runs: list[dict], *, exclude_infra: bool = False) -> dict:
    """Summarize outcomes across all 4 unaggregated dimensions + outage sensitivity."""
    filtered = [r for r in runs if not (exclude_infra and (r.get("outcome_class") or {}).get("is_infra_failure"))]
    n = len(filtered)
    valid = sum(1 for r in filtered if r.get("valid_complete"))
    invalid_impl = sum(1 for r in filtered if r.get("invalid_impl"))
    infra = sum(1 for r in filtered if (r.get("outcome_class") or {}).get("is_infra_failure"))
    valid_neg = sum(1 for r in filtered if r.get("valid_complete") and (r.get("grade") or {}).get("process", {}).get("is_valid_negative"))
    fatal_viol = sum(
        1
        for r in filtered
        if any(reason in ("prefix", "foreign_dependency", "nonfinite", "oracle") for reason in ((r.get("grade") or {}).get("execution", {}).get("reasons") or []))
    )
    costs = [float(r.get("cost_cny", 0.0)) for r in filtered]
    tokens = [int(r.get("tokens", 0)) for r in filtered]
    walls = [float(r.get("wall_s", 0.0)) for r in filtered]
    return {
        "n": n,
        "valid_complete": valid,
        "valid_rate": round(valid / n, 4) if n else 0.0,
        "wilson_95": _wilson_ci(valid, n),
        "invalid_impl": invalid_impl,
        "fatal_violations": fatal_viol,
        "valid_negatives": valid_neg,
        "infra_failures": infra,
        "mean_cost_cny": round(sum(costs) / n, 6) if n else 0.0,
        "total_cost_cny": round(sum(costs), 6),
        "mean_tokens": round(sum(tokens) / n, 1) if n else 0.0,
        "mean_wall_s": round(sum(walls) / n, 2) if n else 0.0,
    }


def fit_pool_effects(runs: list[dict], candidates: list[str]) -> dict:
    """Run upstream NovaHarness `factorial_fit.fit` with block fixed effects when estimable."""
    mods = load_nova_modules(verify=False)
    fit_mod = mods["factorial_fit"]
    rows = [
        {"q": r["block"], "on": list(r.get("on") or [])}
        for r in runs
    ]
    y_arr = np.asarray([1.0 if r.get("valid_complete") else 0.0 for r in runs], dtype=float)
    if not rows or not candidates:
        return {"estimable": False, "reason": "no_rows_or_candidates"}
    if len(rows)<=len({r['q'] for r in rows})+len(candidates):
        return {"estimable":False,"reason":"no residual degrees of freedom"}
    try:
        res = fit_mod.fit(rows, candidates, pairs=[], y=y_arr)
        return {"estimable": True, "fit": res, "nova_component": "factorial_fit.fit"}
    except Exception as exc:
        return {"estimable": False, "reason": f"{type(exc).__name__}: {exc}"}


def evaluate_two_level_admission(
    *,
    candidate_record: dict,
    h0_screen_runs: list[dict],
    cand_screen_runs: list[dict],
    h0_val_runs: list[dict] | None = None,
    cand_val_runs: list[dict] | None = None,
    admission_cfg: dict | None = None,
) -> dict:
    """Two-level Admission (Level 1 Screening -> Level 2 Validation) + Human Review Gate + Custody Cap."""
    cfg = admission_cfg or {
        "level1_screen": {"min_valid_delta_vs_h0": 1, "max_invalid_increase": 0, "max_cost_ratio_vs_h0": 1.25},
        "level2_validation": {"require_non_negative_valid_delta": True, "max_cost_ratio_vs_h0": 1.25},
    }
    l1_cfg = cfg["level1_screen"]
    l2_cfg = cfg["level2_validation"]

    def incomplete(reason):
        return dict(candidate_id=candidate_record.get("candidate_id"),admission_status="insufficient_evidence",
                    recommendation="retain_H0",auto_promoted=False,human_review_required=True,reason=reason,
                    level1_screen={"passed":False,"valid_delta":None},level2_validation=None)

    def paired(left,right):
        def keys(rows):
            return [(r["block"],r.get("task"),r.get("model"),r.get("budget")) for r in rows]
        return bool(left and right and all(all(k) for k in keys(left)) and
                    len({(r.get("model"),r.get("budget")) for r in left})==1 and
                    len(left)==len(right)==len(set(keys(left))) and
                    set(keys(left))==set(keys(right)) and
                    all(r.get("outcome_class",{}).get("is_infra_failure") is False and
                        r.get('cost_cny',0)>0 and 'valid_complete' in r and 'invalid_impl' in r for r in left+right))

    if not paired(h0_screen_runs,cand_screen_runs):
        return incomplete("incomplete or interrupted screen pairs")
    def schedule(rows):
        return sorted((r["block"],r["task"]) for r in rows)
    planned=candidate_record.get("screen_schedule",[])
    required_tasks={"amount_dev",candidate_record.get("open_task","open_pv_dev")}
    if (not required_tasks.issubset({"amount_dev","open_pv_dev","open_liquidity_dev"}) or len(required_tasks)!=2 or
            not planned or schedule(h0_screen_runs)!=sorted(map(tuple,planned)) or
            len({b for b,t in planned})<2 or
            any({t for b,t in planned if b==block}!=required_tasks for block,_ in planned)):
        return incomplete("two complete preregistered blocks required")
    if h0_val_runs or cand_val_runs:
        if not paired(h0_val_runs,cand_val_runs):
            return incomplete("incomplete or interrupted validation pairs")
        tasks={r.get('task') for r in h0_val_runs}
        if (schedule(h0_val_runs)!=sorted(map(tuple,candidate_record.get("validation_schedule",[]))) or
            any((r["model"],r["budget"])!=(h0_screen_runs[0]["model"],h0_screen_runs[0]["budget"]) for r in h0_val_runs)):
            return incomplete("unmatched validation plan or configuration")
        used=set(candidate_record.get('generation_tasks',[]))|{r.get('task') for r in h0_screen_runs}
        if None in tasks or tasks & used or not tasks.issubset(set(candidate_record.get('independent_tasks',[]))):
            return incomplete("validation independence not established")

    h0_s_full = summarize_arm_runs(h0_screen_runs, exclude_infra=False)
    c_s_full = summarize_arm_runs(cand_screen_runs, exclude_infra=False)
    h0_s_clean = summarize_arm_runs(h0_screen_runs, exclude_infra=True)
    c_s_clean = summarize_arm_runs(cand_screen_runs, exclude_infra=True)

    valid_delta_s = c_s_full["valid_complete"] - h0_s_full["valid_complete"]
    invalid_delta_s = c_s_full["invalid_impl"] - h0_s_full["invalid_impl"]
    new_fatal_s = c_s_full["fatal_violations"] - h0_s_full["fatal_violations"]
    cost_ratio_s = (c_s_full["mean_cost_cny"] / h0_s_full["mean_cost_cny"]) if h0_s_full["mean_cost_cny"] > 0 else 1.0

    l1_checks = {
        "valid_delta_ok": valid_delta_s >= int(l1_cfg.get("min_valid_delta_vs_h0", 1)),
        "no_invalid_increase": invalid_delta_s <= int(l1_cfg.get("max_invalid_increase", 0)),
        "no_new_fatal_violations": new_fatal_s <= 0,
        "negative_preserved": c_s_full["valid_negatives"] >= h0_s_full["valid_negatives"],
        "replication": len(h0_screen_runs)>=2,
        "mechanism": candidate_record.get("mechanism_observed") is True,
        "target_improved": candidate_record.get("target_improved") is True,
        "task_preserved": all(sum(r["valid_complete"] for r in cand_screen_runs if r["task"]==t)>=
                              sum(r["valid_complete"] for r in h0_screen_runs if r["task"]==t)
                              for t in required_tasks),
        "cost_ratio_ok": cost_ratio_s <= float(l1_cfg.get("max_cost_ratio_vs_h0", 1.25)),
    }
    l1_pass = all(l1_checks.values())

    l2_report = None
    l2_pass = False
    if h0_val_runs is not None and cand_val_runs is not None and (len(h0_val_runs) > 0 and len(cand_val_runs) > 0):
        h0_v_full = summarize_arm_runs(h0_val_runs, exclude_infra=False)
        c_v_full = summarize_arm_runs(cand_val_runs, exclude_infra=False)
        h0_v_clean = summarize_arm_runs(h0_val_runs, exclude_infra=True)
        c_v_clean = summarize_arm_runs(cand_val_runs, exclude_infra=True)
        valid_delta_v = c_v_full["valid_complete"] - h0_v_full["valid_complete"]
        neg_reg = c_v_full["valid_negatives"] < h0_v_full["valid_negatives"]
        cost_ratio_v = (c_v_full["mean_cost_cny"] / h0_v_full["mean_cost_cny"]) if h0_v_full["mean_cost_cny"] > 0 else 1.0
        l2_checks = {
            "validation_mechanism": candidate_record.get("validation_mechanism_observed") is True,
            "open_evidence": any(r["grade"].get("task_type")=="open" and r["valid_complete"] for r in cand_val_runs),
            "non_negative_valid_delta": valid_delta_v >= 0,
            "no_invalid_increase": c_v_full["invalid_impl"] <= h0_v_full["invalid_impl"],
            "no_new_fatal_violations": (c_v_full["fatal_violations"] - h0_v_full["fatal_violations"]) <= 0,
            "no_negative_result_regression": not neg_reg,
            "cost_ratio_ok": cost_ratio_v <= float(l2_cfg.get("max_cost_ratio_vs_h0", 1.25)),
        }
        l2_pass = all(l2_checks.values())
        l2_report = {
            "passed": l2_pass,
            "checks": l2_checks,
            "h0_full": h0_v_full,
            "candidate_full": c_v_full,
            "h0_no_infra_sensitivity": h0_v_clean,
            "candidate_no_infra_sensitivity": c_v_clean,
            "valid_delta": valid_delta_v,
            "cost_ratio": round(cost_ratio_v, 4),
        }

    custody = audit_private_custody()

    if not l1_pass:
        recommendation = "reject_retain_H0"
        admission_status = "rejected_level1"
        reason = f"Failed Level 1 screening checks: {[k for k, v in l1_checks.items() if not v]}"
    elif l2_report is None:
        recommendation = "hold_pending_level2_validation"
        admission_status = "screened_pending_validation"
        reason = "Passed Level 1 screening; Level 2 independent validation not yet executed."
    elif not l2_pass:
        recommendation = "reject_retain_H0"
        admission_status = "rejected_level2"
        reason = f"Passed Level 1 but failed Level 2 validation: {[k for k, v in l2_report['checks'].items() if not v]}"
    else:
        # Both Level 1 and Level 2 passed -> still gated by Human Review AND private custody boundary!
        recommendation = "recommend_provisional_shadow_admission_for_human_review"
        admission_status = "provisional_shadow_pending_human_review"
        reason = (
            "Passed Level 1 screening and Level 2 validation. Auto-promotion is disabled; "
            "requires explicit human review approval, and independent private-test custody is not yet available."
        )

    rollback_plan = {
        "default_on_reject_or_uncertainty": "retain_parent_H0",
        "parent_harness_hash": candidate_record.get("parent_harness_hash"),
        "candidate_harness_hash": candidate_record.get("candidate_harness_hash"),
        "restore_action": "Launch agents/p04/h0 without mounting candidate bundle; zero files in agents/p04/h0 were mutated.",
        "triggers": candidate_record.get("rejection_and_rollback_conditions")
        or "Any new fatal violation, invalid implementation increase, negative-result regression, or cost >125% H0.",
    }

    return {
        "candidate_id": candidate_record.get("candidate_id"),
        "level1_screen": {
            "passed": l1_pass,
            "checks": l1_checks,
            "h0_full": h0_s_full,
            "candidate_full": c_s_full,
            "h0_no_infra_sensitivity": h0_s_clean,
            "candidate_no_infra_sensitivity": c_s_clean,
            "valid_delta": valid_delta_s,
            "invalid_delta": invalid_delta_s,
            "cost_ratio": round(cost_ratio_s, 4),
            "factorial_fit": fit_pool_effects(h0_screen_runs + cand_screen_runs, [candidate_record.get("candidate_id", "C")]),
        },
        "level2_validation": l2_report,
        "private_custody": custody,
        "human_review_required": True,
        "auto_promoted": False,
        "admission_status": admission_status,
        "recommendation": recommendation,
        "reason": reason,
        "rollback_plan": rollback_plan,
    }
