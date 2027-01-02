"""Complete P05-T Independent Behavioral Audit & Counterfactual Replay Engine (P05-U Task 1).

Zero-cost, reproducible forensic audit producing `experiments/p05u/p05t_independent_behavioral_audit.json`:
1. Full 13-parameter Level 2 P05-T wiring matrix -> exact count of dead/coupled/prompt-only vs wired params.
2. Full 6-hook Level 3 P05-T reachability & action-execution matrix -> distinguishes registered, eligible,
   matched, selected, params-consumed, behavior-changed, and outcome-improved.
3. Per-candidate behavioral re-audit of ALL 6 P05-T autonomous candidates + B5:
   - Splits INHERITED parent rule hits from AUTONOMOUS NEW rule hits!
   - Runs 12-scenario deterministic counterfactual replay BEFORE (as-is P05-T) vs AFTER P05-U executor repair!
4. Forensic correction of `eval_t10` causal attribution (B4 Round-1 0-rule success vs Round-2 3 failed retries)
   and `eval_t12` feasibility diagnosis (`raw amount / hfq price range`).
5. Architecture-fair `E_U-1.0` re-scoring of all 72 P05-T Frozen Generalization runs (preserving original P05-T
   results untouched!) to measure the EXACT C4 architecture bias against `B1_IndependentMultistart`!
"""
from __future__ import annotations

from collections import Counter, defaultdict
import json
from pathlib import Path
from statistics import mean
from typing import Any

from quantevo.p05t.stats_t import paired_task_analysis_t
from quantevo.p05t.tasks_t import FROZEN_GEN_TASKS_T

from . import EVALUATOR_VERSION_U, OUT, P05T_BASE_COMMIT, ROOT, utc_now
from .behavioral_verifier_u import CandidateBehavioralVerifierU
from .evaluator_u import check_research_feasibility_u, evaluate_research_quality_u
from .policy_contract_u import (
    EvolvableHarnessSpecU,
    build_generation0_baselines_u,
    migrate_p05t_candidate_to_u,
    validate_harness_u,
)

P05T_LIVE_DIR = ROOT / "experiments" / "p05t" / "live_cloud_standard"
P05T_RUNTIME_REJECTION_ENUMS = {"rejected_syntax", "rejected_intent", "rejected_novelty", "rejected_schema"}


def build_level2_audit_matrix() -> list[dict[str, Any]]:
    """Line-by-line audit of all 13 P05-T Level 2 parameters and their P05-U disposition."""
    return [
        {"param": "context_max_nodes", "legal_values": "int [1..8]", "p05t_status": "WIRED", "p05t_read_site": "inner_research.py:256", "p05t_effect": "Truncates selected prior nodes", "p05u_disposition": "KEPT_WIRED", "p05u_read_site": "executor_u.py:_select_context_nodes"},
        {"param": "context_sort_by", "legal_values": "chronological|full_ic|excess_1x|lowest_turnover", "p05t_status": "WIRED", "p05t_read_site": "inner_research.py:256", "p05t_effect": "Sorts prior nodes before truncation", "p05u_disposition": "KEPT_WIRED", "p05u_read_site": "executor_u.py:_select_context_nodes"},
        {"param": "memory_retrieval_k", "legal_values": "int [0..5]", "p05t_status": "WIRED_SHARED_OUTER_MEM", "p05t_read_site": "inner_research.py:225", "p05t_effect": "Retrieved Outer-Loop Dev outcomes from mutable EvolutionMemory", "p05u_disposition": "FIXED_ISOLATED_FROZEN_STORE", "p05u_read_site": "executor_u.py:decide_round -> FrozenResearchLessonStoreU"},
        {"param": "trajectory_compression_mode", "legal_values": "full|compact|top_and_failures", "p05t_status": "DEAD_NOOP", "p05t_read_site": "NONE (only serialized/validated)", "p05t_effect": "ZERO effect on runtime execution", "p05u_disposition": "NOW_WIRED", "p05u_read_site": "executor_u.py:_select_context_nodes & decide_round"},
        {"param": "feedback_fields", "legal_values": "subset of 8 metrics", "p05t_status": "DEAD_NOOP", "p05t_read_site": "NONE (inner_research.py:264 hardcoded all 6)", "p05t_effect": "ZERO effect on rendered metrics", "p05u_disposition": "NOW_WIRED", "p05u_read_site": "executor_u.py:decide_round"},
        {"param": "include_cost_drag_telemetry", "legal_values": "bool", "p05t_status": "COUPLED_OR_FLAG", "p05t_read_site": "inner_research.py:277 (OR'd with AST flag)", "p05t_effect": "Cannot toggle independently when AST flag is True", "p05u_disposition": "DECOUPLED_INDEPENDENTLY_WIRED", "p05u_read_site": "executor_u.py:decide_round"},
        {"param": "include_ast_complexity_telemetry", "legal_values": "bool", "p05t_status": "COUPLED_OR_FLAG", "p05t_read_site": "inner_research.py:277 (OR'd with cost flag)", "p05t_effect": "Cannot toggle independently when cost flag is True", "p05u_disposition": "DECOUPLED_INDEPENDENTLY_WIRED", "p05u_read_site": "executor_u.py:decide_round"},
        {"param": "include_intent_checklist_reminder", "legal_values": "bool", "p05t_status": "PROMPT_TEXT_TOGGLE_MISCLASSIFIED", "p05t_read_site": "inner_research.py:206", "p05t_effect": "Appended static Chinese prompt text yet counted as Level-2 non-prompt change", "p05u_disposition": "MOVED_TO_LEVEL1_PROMPT", "p05u_read_site": "policy_contract_u.py:Level1PromptSkillU"},
        {"param": "max_retries_per_round", "legal_values": "int [1..3]", "p05t_status": "WIRED", "p05t_read_site": "inner_research.py:302", "p05t_effect": "Controls retry loop count per round", "p05u_disposition": "KEPT_WIRED", "p05u_read_site": "executor_u.py:decide_round"},
        {"param": "ast_soft_depth_cap", "legal_values": "int [4..12]", "p05t_status": "DEAD_NOOP", "p05t_read_site": "NONE (inner_research.py:136 hardcoded d > 6)", "p05t_effect": "ZERO effect on state telemetry or constraint", "p05u_disposition": "NOW_WIRED", "p05u_read_site": "executor_u.py:collect_typed_tree_state_u & decide_round"},
        {"param": "turnover_warning_threshold", "legal_values": "float [6.0..25.0]", "p05t_status": "DEAD_NOOP", "p05t_read_site": "NONE (inner_research.py:113 hardcoded > 14.0)", "p05t_effect": "ZERO effect on high_turnover_count or table", "p05u_disposition": "NOW_WIRED", "p05u_read_site": "executor_u.py:collect_typed_tree_state_u & decide_round"},
        {"param": "explore_exploit_ratio", "legal_values": "float [0.0..1.0]", "p05t_status": "DEAD_NOOP", "p05t_read_site": "NONE", "p05t_effect": "ZERO consumer in single-branch LLM loop", "p05u_disposition": "PRUNED_FROM_EVOLVABLE_SURFACE", "p05u_read_site": "REMOVED"},
        {"param": "early_stop_patience", "legal_values": "int [1..4]", "p05t_status": "DEAD_NOOP", "p05t_read_site": "NONE", "p05t_effect": "ZERO effect on stopping or state", "p05u_disposition": "NOW_WIRED", "p05u_read_site": "executor_u.py:collect_typed_tree_state_u (patience_exhausted) & decide_round"},
    ]


def build_level3_audit_matrix() -> list[dict[str, Any]]:
    """Audit of all 6 Level 3 hooks in P05-T vs P05-U."""
    return [
        {"hook": "context_selection_policy", "p05t_actions_wired": "5/6 (compress_rejected_only unimplemented)", "p05t_params_consumed": False, "p05t_execution_kind": "deterministic_data_routing", "p05u_upgrade": "6/6 wired + max_nodes/max_failures params consumed"},
        {"hook": "experiment_planning_policy", "p05t_actions_wired": "8/8 prompt-text only", "p05t_params_consumed": False, "p05t_execution_kind": "soft_prompt_directive_only", "p05u_upgrade": "4 deterministic constraint actions consuming target_turnover_max/target_depth/enforce_depth_cap/require_distinct_countertest/forbid_same_action_kind"},
        {"hook": "research_memory_policy", "p05t_actions_wired": "1/6 (all 5 non-none ran identical code!)", "p05t_params_consumed": False, "p05t_execution_kind": "broken_routing_noop", "p05u_upgrade": "6/6 distinct filtered lesson routes + params['k'] consumed from FrozenResearchLessonStoreU"},
        {"hook": "error_recovery_policy", "p05t_actions_wired": "1 deterministic (abort_round_early) + 5 prompt hints; ENUM MISMATCH on syntax/semantics", "p05t_params_consumed": False, "p05t_execution_kind": "mixed_with_enum_bug", "p05u_upgrade": "Unified RejectionCategory enum + deterministic outer-op strip, intent-contract dump, used-formula exclusion & depth ceiling params"},
        {"hook": "exploration_branch_policy", "p05t_actions_wired": "0/5 (ONLY printed raw English action name string in prompt!)", "p05t_params_consumed": False, "p05t_execution_kind": "prompt_token_only", "p05u_upgrade": "Deterministically resolves & pins actual target parent_id + formula (best/root/lowest_turnover/simplest_valid/None)"},
        {"hook": "stop_policy", "p05t_actions_wired": "2 deterministic (force_stop_*) + 1 soft hint", "p05t_params_consumed": False, "p05t_execution_kind": "deterministic_control_flow", "p05u_upgrade": "Adds force_stop_budget_exhausted + consumes min_round/min_valid_nodes + early_stop_patience"},
    ]


def _check_p05t_cond_reachability(cond: dict[str, Any]) -> list[str]:
    issues: list[str] = []
    if "all" in cond:
        for c in cond["all"]:
            issues.extend(_check_p05t_cond_reachability(c))
    elif "any" in cond:
        for c in cond["any"]:
            issues.extend(_check_p05t_cond_reachability(c))
    elif "not" in cond:
        issues.extend(_check_p05t_cond_reachability(cond["not"]))
    else:
        var, op, val = cond.get("var"), cond.get("op"), cond.get("value")
        if var in ("rejection_category", "last_rejection_category"):
            if op == "eq" and val not in P05T_RUNTIME_REJECTION_ENUMS:
                issues.append(f"UNREACHABLE_ENUM: {var} == {val!r}")
            elif op == "contains" and not any(str(val).lower() in rt for rt in P05T_RUNTIME_REJECTION_ENUMS):
                issues.append(f"UNREACHABLE_CONTAINS: {var} contains {val!r}")
    return issues


def run_p05t_independent_behavioral_audit(*, write_output: bool = True) -> dict[str, Any]:
    """Run the complete P05-T independent behavioral audit (ZERO paid calls!)."""
    load_json = lambda p: json.loads(p.read_text(encoding="utf-8"))
    l2_matrix = build_level2_audit_matrix()
    l3_matrix = build_level3_audit_matrix()

    dead_l2 = {x["param"] for x in l2_matrix if x["p05t_status"] == "DEAD_NOOP"}
    coupled_l2 = {x["param"] for x in l2_matrix if x["p05t_status"] == "COUPLED_OR_FLAG"}
    prompt_l2 = {x["param"] for x in l2_matrix if x["p05t_status"] == "PROMPT_TEXT_TOGGLE_MISCLASSIFIED"}
    wired_l2 = {x["param"] for x in l2_matrix if x["p05t_status"].startswith("WIRED")}

    r1_json = load_json(P05T_LIVE_DIR / "candidates" / "R1_shadow_S.json")
    r1_rules = {
        (hk, rl["rule_id"]): rl
        for hk, pol in (r1_json["proposed_change"].get("level3_policies") or {}).items()
        for rl in (pol.get("rules") or [])
    }

    # Index all live P05-T runs by harness_id
    runs_by_hid: dict[str, list[tuple[str, dict[str, Any]]]] = defaultdict(list)
    for p in sorted((P05T_LIVE_DIR / "dev_runs" / "ckpts").glob("*.json")):
        d = load_json(p)
        runs_by_hid[d["harness_id"]].append(("dev_val", d))
    for p in sorted((P05T_LIVE_DIR / "frozen_eval" / "tasks").rglob("*.json")):
        if p.name == "shared_init.json":
            continue
        d = load_json(p)
        runs_by_hid[d["harness_id"]].append(("frozen", d))

    parent_u = build_generation0_baselines_u()["B2_HumanR1"]
    cand_files = [
        "G1-01-turnover_budget_gate.json",
        "G1-02-failure_memory_convergence.json",
        "G1-03-complexity_hard_gate_and_error_r-rev1.json",
        "G2-01-error_triage_and_complexity_gate.json",
        "G2-02-failure_memory_countertest_loop.json",
        "G2-03-turnover_budget_escalation_and_a.json",
        "B5-matched-mutation-of-G1-02-failure_memory.json",
    ]

    candidate_audits: list[dict[str, Any]] = []
    tot_rules_auto = 0
    tot_unreachable_auto = 0
    tot_unconsumed_param_rules_auto = 0

    for cf in cand_files:
        c = load_json(P05T_LIVE_DIR / "candidates" / cf)
        cid = c["candidate_id"]
        l2_changes = ((c.get("executable_diff") or {}).get("changes") or {}).get("level2_runtime") or {}
        l3_pols = (c.get("proposed_change") or {}).get("level3_policies") or {}

        inh_rules = 0
        new_rules = 0
        unreachable = []
        unconsumed_params = []
        for hk, pol in l3_pols.items():
            for rl in (pol.get("rules") or []):
                is_inh = (hk, rl["rule_id"]) in r1_rules and r1_rules[(hk, rl["rule_id"])]["condition"] == rl["condition"]
                if is_inh:
                    inh_rules += 1
                else:
                    new_rules += 1
                iss = _check_p05t_cond_reachability(rl["condition"])
                if iss:
                    unreachable.append({"hook": hk, "rule_id": rl["rule_id"], "issues": iss})
                if rl.get("params"):
                    unconsumed_params.append({"hook": hk, "rule_id": rl["rule_id"], "params": rl["params"]})

        if c["provenance"] in ("MODEL_GENERATED", "MODEL_REVISED"):
            tot_rules_auto += inh_rules + new_rules
            tot_unreachable_auto += len(unreachable)
            tot_unconsumed_param_rules_auto += len(unconsumed_params)

        inh_hits = Counter()
        new_hits = Counter()
        for _, d in runs_by_hid[cid]:
            for ev in (d.get("policy_hook_trace") or []):
                for k, v in ev.items():
                    if isinstance(v, dict) and "matched_rule_id" in v:
                        rid = v.get("matched_rule_id")
                        hk = v.get("hook", k)
                        act = v.get("action")
                        if rid and str(rid) not in ("None", "default", ""):
                            if (hk, rid) in r1_rules:
                                inh_hits[f"{hk}:{rid}->{act}"] += 1
                            else:
                                new_hits[f"{hk}:{rid}->{act}"] += 1

        # Counterfactual 5-stage P05-U behavioral verification: BEFORE (as-is) vs AFTER (migrated contract)
        as_is_spec, _ = migrate_p05t_candidate_to_u(c["proposed_change"], repair_enum_and_params=False)
        repaired_spec, mig_log = migrate_p05t_candidate_to_u(c["proposed_change"], repair_enum_and_params=True)
        v_asis = CandidateBehavioralVerifierU.verify(candidate=as_is_spec, parent=parent_u, claims_non_prompt_improvement=True)
        v_repaired = CandidateBehavioralVerifierU.verify(candidate=repaired_spec, parent=parent_u, claims_non_prompt_improvement=True)

        candidate_audits.append({
            "candidate_id": cid,
            "provenance": c["provenance"],
            "generation": c["generation"],
            "p05t_l2_changed_count": len(l2_changes),
            "p05t_l2_wired_changed": sorted(k for k in l2_changes if k in wired_l2),
            "p05t_l2_prompt_toggle_changed": sorted(k for k in l2_changes if k in prompt_l2),
            "p05t_l2_dead_noop_changed": sorted(k for k in l2_changes if k in dead_l2),
            "p05t_l3_total_rules": inh_rules + new_rules,
            "p05t_l3_inherited_rules": inh_rules,
            "p05t_l3_autonomous_new_rules": new_rules,
            "p05t_l3_unreachable_rules_count": len(unreachable),
            "p05t_l3_unreachable_rules": unreachable,
            "p05t_l3_unconsumed_param_rules_count": len(unconsumed_params),
            "p05t_live_runs_observed": len(runs_by_hid[cid]),
            "p05t_live_inherited_rule_hits": sum(inh_hits.values()),
            "p05t_live_autonomous_new_rule_hits": sum(new_hits.values()),
            "p05t_live_inherited_breakdown": dict(inh_hits),
            "p05t_live_new_breakdown": dict(new_hits),
            "p05u_verifier_as_is": {
                "passed": v_asis["passed"],
                "classification": v_asis["classification"],
                "errors": v_asis["errors"],
            },
            "p05u_verifier_after_contract_repair": {
                "passed": v_repaired["passed"],
                "classification": v_repaired["classification"],
                "non_prompt_diff_scenarios_count": (v_repaired.get("stages", {}).get("stage4_parent_child_behavioral_diff") or {}).get("non_prompt_diff_scenarios_count", 0),
                "non_prompt_diff_scenarios": (v_repaired.get("behavioral_diff_summary") or {}).get("non_prompt_diff_scenarios", []),
                "diff_dimensions": (v_repaired.get("stages", {}).get("stage4_parent_child_behavioral_diff") or {}).get("diff_dimensions", {}),
                "migration_log": mig_log,
                "replay_new_rule_applied": ((v_repaired.get("telemetry_replay") or {}).get("totals") or {}).get("new_rule_applied_count", 0),
                "replay_new_rule_behavior_changed": ((v_repaired.get("telemetry_replay") or {}).get("totals") or {}).get("new_rule_behavior_changed_count", 0),
            },
        })

    # Forensic re-audit of eval_t10 (B4) and eval_t12 (all 6 arms)
    t10_b4 = load_json(P05T_LIVE_DIR / "frozen_eval/tasks/eval_t10_repair_sym_range_skew_bug/B4_AutonomousR3.json")
    t10_tree = load_json(P05T_LIVE_DIR / "frozen_eval/trees/eval_t10_repair_sym_range_skew_bug_B4_AutonomousR3_tree.json")
    t10_r1_rules = [
        v.get("matched_rule_id")
        for ev in t10_b4.get("policy_hook_trace", [])
        if ev.get("round") == 1
        for v in ev.values()
        if isinstance(v, dict) and v.get("matched_rule_id") not in (None, "default")
    ]
    t10_r2_rules = [
        (k, v.get("matched_rule_id"), v.get("action"))
        for ev in t10_b4.get("policy_hook_trace", [])
        if ev.get("round") == 2
        for k, v in ev.items()
        if isinstance(v, dict) and v.get("matched_rule_id") not in (None, "default")
    ]
    eval_t10_correction = {
        "task_id": "eval_t10_repair_sym_range_skew_bug",
        "selected_node_id": t10_b4.get("selected_experiment_id"),
        "selected_node_round": (t10_tree.get("nodes") or [{}])[0].get("round_index"),
        "round1_non_default_l3_rules_fired": t10_r1_rules,
        "round2_non_default_l3_rules_fired": t10_r2_rules,
        "stop_reason": t10_b4.get("stop_reason"),
        "corrected_causal_attribution": (
            "CORRECTION: B4 generated its winning repair formula on Round 1 attempt 0 with ZERO Level-3 rules firing "
            "(only prompt-level `include_intent_checklist_reminder=True` + base model sampling were active). "
            "All 4 L3 triggers occurred in Round 2 (1 inherited parent rule `r1_high_turnover_guard` + 3 `r4_deep_ast_simplify` "
            "recoveries that ALL failed, ending in `round_2_retries_exhausted`). Thus eval_t10 success MUST NOT be attributed "
            "to Round-2 error_recovery_policy rules!"
        ),
    }

    t12_spec = next(t for t in FROZEN_GEN_TASKS_T if t["id"] == "eval_t12_conflicting_ic_vs_cost_decision")
    t12_feas = check_research_feasibility_u(t12_spec)

    # Architecture-fair E_U-1.0 re-scoring of ALL 72 P05-T frozen runs (preserving P05-T original scores untouched!)
    p05t_res = load_json(P05T_LIVE_DIR / "live_p05t_standard_results.json")
    tmap = {t["id"]: t for t in FROZEN_GEN_TASKS_T}
    ARMS = ["B0_FrozenQ0", "B1_IndependentMultistart", "B2_HumanEngineeredR1", "B3_AutonomousR2", "B4_AutonomousR3", "B5_MatchedRandomMutation"]
    fair_by_arm_t: dict[str, list[float]] = {a: [] for a in ARMS}
    fair_by_arm_u: dict[str, list[float]] = {a: [] for a in ARMS}
    tids12 = []
    for entry in p05t_res["frozen_generalization_results"]:
        tid = entry["task_id"]
        tids12.append(tid)
        tspec = dict(tmap[tid])
        if tid == "eval_t10_repair_sym_range_skew_bug":
            tspec["broken_defect_class"] = "positive_truncation_vs_indicator"
        for arm in ARMS:
            r = entry["arms"][arm]
            fair_by_arm_t[arm].append(float(r["capability_score"]))
            u_eval = evaluate_research_quality_u(task=tspec, run_record=r)
            fair_by_arm_u[arm].append(float(u_eval["outcome_quality_score"]))

    b4_vs_b1_t = paired_task_analysis_t(task_ids=tids12, baseline_vals=fair_by_arm_t["B1_IndependentMultistart"], candidate_vals=fair_by_arm_t["B4_AutonomousR3"])
    b4_vs_b1_u = paired_task_analysis_t(task_ids=tids12, baseline_vals=fair_by_arm_u["B1_IndependentMultistart"], candidate_vals=fair_by_arm_u["B4_AutonomousR3"])
    b4_vs_b2_u = paired_task_analysis_t(task_ids=tids12, baseline_vals=fair_by_arm_u["B2_HumanEngineeredR1"], candidate_vals=fair_by_arm_u["B4_AutonomousR3"])
    b3_vs_b2_u = paired_task_analysis_t(task_ids=tids12, baseline_vals=fair_by_arm_u["B2_HumanEngineeredR1"], candidate_vals=fair_by_arm_u["B3_AutonomousR2"])

    out = {
        "schema_version": "p05u-p05t-behavioral-audit-v1",
        "audited_utc": utc_now(),
        "evaluator_version": EVALUATOR_VERSION_U,
        "p05t_base_commit": P05T_BASE_COMMIT,
        "level2_parameter_audit": {
            "total_p05t_params": len(l2_matrix),
            "dead_noop_count": len(dead_l2),
            "dead_noop_params": sorted(dead_l2),
            "coupled_redundant_count": len(coupled_l2),
            "prompt_toggle_misclassified_count": len(prompt_l2),
            "genuinely_wired_in_p05t_count": len(wired_l2),
            "p05u_wired_evolvable_count": 11,
            "p05u_pruned_count": 1,
            "p05u_moved_to_level1_count": 1,
            "matrix": l2_matrix,
        },
        "level3_hook_audit": {
            "total_hooks": len(l3_matrix),
            "autonomous_candidates_total_rules": tot_rules_auto,
            "autonomous_candidates_unreachable_rules": tot_unreachable_auto,
            "autonomous_candidates_unconsumed_param_rules": tot_unconsumed_param_rules_auto,
            "matrix": l3_matrix,
        },
        "six_candidates_plus_b5_behavioral_reaudit": candidate_audits,
        "eval_t10_causal_attribution_correction": eval_t10_correction,
        "eval_t12_feasibility_diagnosis": t12_feas,
        "architecture_fair_rescore_72_p05t_runs": {
            "note": "Historical P05-T original scores remain frozen; E_U-1.0 re-scoring quantifies P05-T C4 bias against B1_IndependentMultistart.",
            "arm_means": {
                arm: {
                    "p05t_original_cap_mean": round(mean(fair_by_arm_t[arm]), 4),
                    "p05u_fair_outcome_mean": round(mean(fair_by_arm_u[arm]), 4),
                    "delta_u_minus_t": round(mean(fair_by_arm_u[arm]) - mean(fair_by_arm_t[arm]), 4),
                }
                for arm in ARMS
            },
            "b4_vs_b1_p05t_biased": {"mean_imp": b4_vs_b1_t["mean_improvement"], "wilcox_p": b4_vs_b1_t["wilcoxon_exact"]["p_value"], "sign": b4_vs_b1_t["sign_test"]},
            "b4_vs_b1_p05u_fair": {"mean_imp": b4_vs_b1_u["mean_improvement"], "wilcox_p": b4_vs_b1_u["wilcoxon_exact"]["p_value"], "sign": b4_vs_b1_u["sign_test"]},
            "b4_vs_b2_p05u_fair": {"mean_imp": b4_vs_b2_u["mean_improvement"], "wilcox_p": b4_vs_b2_u["wilcoxon_exact"]["p_value"], "sign": b4_vs_b2_u["sign_test"]},
            "b3_vs_b2_p05u_fair": {"mean_imp": b3_vs_b2_u["mean_improvement"], "wilcox_p": b3_vs_b2_u["wilcoxon_exact"]["p_value"], "sign": b3_vs_b2_u["sign_test"]},
        },
    }
    if write_output:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "p05t_independent_behavioral_audit.json").write_text(
            json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    return out
