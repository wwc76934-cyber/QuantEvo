"""P05-Q Multi-Dimensional Research Evaluation Matrix (Section 10).

Strictly reports 5 independent evaluation dimensions without collapsing them into a
single gameable composite score:
- A. 基础工程能力 (Engineering)
- B. 自主研究能力 (Research Autonomy)
- C. 金融研究质量 (Financial Quality)
- D. Agent 效率 (Efficiency)
- E. 完整研究交付 (End-to-End Verified Delivery)
"""
from __future__ import annotations

from typing import Any


def evaluate_autoresearch_run(run_output: dict[str, Any]) -> dict[str, Any]:
    tree = run_output["tree"]
    nodes = tree.get("nodes") or []
    n_total = len(nodes)
    n_computed = sum(1 for n in nodes if (n.get("main_result") or {}).get("status") == "ok")
    n_bt = sum(1 for n in nodes if bool(n.get("backtest_result")))
    n_oracle_verified = sum(1 for n in nodes if n.get("oracle_status") == "VERIFIED")
    n_failed = sum(1 for n in nodes if n.get("status") == "failed")

    # Autonomy signals
    unique_skeletons = len({n.get("skeleton_sig") for n in nodes if n.get("skeleton_sig")})
    evidence_driven_steps = sum(1 for n in nodes[1:] if n.get("parent_id") is not None and bool(n.get("evidence_trigger")))
    novelty_blocks = len(run_output.get("novelty_blocks") or [])
    new_info_nodes = sum(1 for n in nodes if len(str(n.get("new_information") or "")) >= 15)

    # Holdout financial metrics (if opened)
    holdout_rec = tree.get("sealed_holdout_record")
    h_res = (holdout_rec or {}).get("result") or {}
    h_main = h_res.get("main") or {}
    h_bt = h_res.get("backtest") or {}
    h_gates = h_res.get("gates") or []

    total_calls = sum(int(n.get("calls") or 0) for n in nodes)
    total_cost = round(sum(float(n.get("cost_cny") or 0.0) for n in nodes), 6)
    total_sec = float(run_output.get("total_seconds") or 0.0)
    claims_val = run_output.get("claims_validation") or {}

    return {
        "research_id": run_output["research_id"],
        "mode": run_output["mode"],
        "policy": run_output["policy"],
        "dimension_A_engineering": {
            "total_nodes": n_total,
            "factor_compute_rate": round(n_computed / max(1, n_total), 4),
            "backtest_completion_rate": round(n_bt / max(1, n_total), 4),
            "oracle_verified_rate": round(n_oracle_verified / max(1, n_total), 4),
            "prefix_causality_passed": bool((h_res.get("prefix_causality") or {}).get("passed")) if h_res else None,
            "failed_nodes": n_failed,
        },
        "dimension_B_autonomy": {
            "structurally_distinct_mechanisms": unique_skeletons,
            "evidence_conditioned_followups": evidence_driven_steps,
            "novelty_blocks_prevented": novelty_blocks,
            "nodes_producing_new_information": new_info_nodes,
            "rational_stop_reason": tree.get("stop_reason"),
            "uses_prior_round_evidence": evidence_driven_steps > 0,
        },
        "dimension_C_financial_quality": {
            "holdout_opened_once": holdout_rec is not None,
            "holdout_eval_window": h_res.get("eval_window"),
            "holdout_mean_ic": h_main.get("mean_ic"),
            "holdout_nw_t10": h_main.get("nw_t10"),
            "holdout_full_ic": h_main.get("full_ic"),
            "holdout_full_ctrl_t10": h_main.get("full_ctrl_t10"),
            "holdout_excess_0x": h_bt.get("excess_0x"),
            "holdout_excess_1x": h_bt.get("excess_1x"),
            "holdout_excess_2x": h_bt.get("excess_2x"),
            "holdout_turnover": h_bt.get("turnover"),
            "holdout_gates_passed": sum(1 for g in h_gates if g.get("passed")),
            "holdout_gates_total": len(h_gates),
            "multiple_testing_trials_disclosed": n_total,
        },
        "dimension_D_efficiency": {
            "llm_calls": total_calls,
            "llm_cost_cny": total_cost,
            "wall_seconds": round(total_sec, 2),
            "seconds_per_node": round(total_sec / max(1, n_total), 2),
        },
        "dimension_E_verified_delivery": {
            "oracle_verified_on_selected": (h_res.get("oracle") or {}).get("verdict") == "VERIFIED" if h_res else False,
            "structured_claims_valid": bool(claims_val.get("passed")) if claims_val else False,
            "holdout_verdict": h_res.get("verdict"),
            "note": (
                "Local zero-LLM-cost deterministic execution (does not substitute for paid live LLM benchmark; "
                "all verification dimensions reported separately without composite score collapsing)."
                if total_calls == 0
                else "Paid live LLM execution under P05-Q authorization."
            ),
        },
    }
