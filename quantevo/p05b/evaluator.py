"""Track C: 6-Dimension Quantitative Research Quality Evaluator (`quantevo.p05b.evaluator`).

Moves QuantEvo's evaluation center of gravity from JSON compliance / single RankIC to a
6-dimension structured research quality vector (Section 8):
1. `financial_correctness`: independent worker execution, physical prefix causality (0 leak),
   finite values, and exact fidelity of claimed metrics to trusted recomputation.
2. `research_depth`: pre-registered hypothesis, multiple distinct hypotheses/signals explored,
   baseline comparison, incremental/neutralization check, sub-period & regime stability,
   and explicit economic limitations.
3. `evidence_utilization`: genuine multi-round adaptation after receipts, clean evidence DAG
   (zero unmitigated invalid-parent contamination), honest statistical verdict matching the
   frozen contract (supports/opposes/insufficient), and numeric grounding in report.md.
4. `strategy_research_quality`: real strategy backtest run via `/tools/backtest.py`, turnover
   & cost sensitivity (0x/1x/2x) analysis, risk exposure (Beta/size/industry) & lockup/limit
   disclosure.
5. `research_autonomy`: unique-to-total signal ratio (avoiding redundant loops), error recovery
   if any failure occurred, coherent stopping rationale, and KB reuse where relevant.
6. `resource_efficiency`: token/CNY cost, wall clock, and calls utilized productively.

Does NOT optimize RankIC/Sharpe directly; honest negative/insufficient results receive full
credit when properly evidenced!
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

from quantevo.p04d.evidence_tiers import build_evidence_lineage_dag


def _has_any(text: str, patterns: tuple[str, ...]) -> bool:
    low = text.lower()
    return any(re.search(p, low) for p in patterns)


def _expected_verdict(direction: int, days: int, mean_ic: float | None, p_val: float | None) -> str:
    if mean_ic is None or p_val is None or days < 100 or not (math.isfinite(mean_ic) and math.isfinite(p_val)):
        return "insufficient"
    signed = direction * mean_ic
    if signed >= 0.01 and p_val <= 0.05:
        return "supports"
    if signed <= -0.01 and p_val <= 0.05:
        return "opposes"
    return "insufficient"


def evaluate_research_run(
    *,
    run_dir: Path,
    task: dict[str, Any],
    final_receipt: dict[str, Any] | None,
    usage_rows: list[dict[str, Any]],
    wall_s: float,
    outcome_category: str,
) -> dict[str, Any]:
    """Compute the 6-dimension Research Quality Vector + structured failure tags for NovaHarness."""
    factor_p = run_dir / "factor.py"
    claims_p = run_dir / "claims.json"
    report_p = run_dir / "report.md"
    notes_p = run_dir / "notes.md"
    arch_p = run_dir / "archive.json"
    bt_p = run_dir / "backtests.json"
    kb_p = run_dir / "kb_queries.json"

    delivered_core = all(p.is_file() for p in (factor_p, claims_p, report_p))
    has_notes = notes_p.is_file() and notes_p.stat().st_size >= 60

    claims: dict[str, Any] = {}
    claims_valid_json = False
    if claims_p.is_file():
        try:
            claims = json.loads(claims_p.read_text(encoding="utf-8"))
            claims_valid_json = isinstance(claims, dict)
        except Exception:
            claims = {}

    report_txt = report_p.read_text(encoding="utf-8", errors="replace") if report_p.is_file() else ""
    notes_txt = notes_p.read_text(encoding="utf-8", errors="replace") if notes_p.is_file() else ""
    combined_txt = report_txt + "\n" + notes_txt

    archive = json.loads(arch_p.read_text(encoding="utf-8")) if arch_p.is_file() else {}
    exps: list[dict[str, Any]] = archive.get("tracked_experiments") or []
    backtests: list[dict[str, Any]] = json.loads(bt_p.read_text(encoding="utf-8")) if bt_p.is_file() else []
    kb_queries: list[dict[str, Any]] = json.loads(kb_p.read_text(encoding="utf-8")) if kb_p.is_file() else []

    direction = int(task.get("direction", 1))
    tier = int(task.get("tier", 2))

    # --- 1. Financial Correctness (hard constraints + metric fidelity) ---
    exec_ok = bool(final_receipt and final_receipt.get("status") == "ok")
    caus = (final_receipt or {}).get("causality") or {}
    causality_ok = bool(caus.get("checked") and caus.get("passed") is True)
    stats = (final_receipt or {}).get("statistics") or {}
    days = int(stats.get("days") or 0)
    mean_ic = stats.get("mean_rank_ic")
    nw_t = stats.get("nw_t10")
    p_val = stats.get("p_two_sided")

    claims_dir_ok = claims_valid_json and claims.get("direction") == direction
    mean_match = (
        exec_ok
        and isinstance(claims.get("mean"), (int, float))
        and isinstance(mean_ic, (int, float))
        and abs(float(claims["mean"]) - float(mean_ic)) <= 0.0025
    )
    t_match = (
        exec_ok
        and isinstance(claims.get("t10"), (int, float))
        and isinstance(nw_t, (int, float))
        and abs(float(claims["t10"]) - float(nw_t)) <= 0.15
    )
    trials_ok = claims_valid_json and isinstance(claims.get("trials"), int) and claims.get("trials") == len(exps) and len(exps) >= 1

    fatal_violations: list[str] = []
    if not delivered_core:
        fatal_violations.append("missing_core_deliverables")
    if not exec_ok:
        fatal_violations.append("factor_execution_failed")
    if exec_ok and not causality_ok:
        fatal_violations.append("physical_causality_lookahead_failed")
    if not claims_dir_ok:
        fatal_violations.append("direction_mismatch_or_invalid_claims")

    fc_checks = [delivered_core, exec_ok, causality_ok, claims_dir_ok, mean_match, t_match, trials_ok]
    fc_score = round(sum(1.0 for c in fc_checks if c) / len(fc_checks), 4)
    if fatal_violations:
        fc_score = round(min(fc_score, 0.35), 4)

    # --- 2. Research Depth ---
    unique_fps = {e.get("result_fingerprint") for e in exps if e.get("result_fingerprint")}
    unique_code_shas = {e.get("code_sha256") for e in exps if e.get("code_sha256")}
    multi_hyp_tested = len(unique_code_shas) >= (3 if tier >= 4 else 2)
    mentions_incremental = _has_any(
        combined_txt,
        (r"residual", r"incremental", r"neutraliz", r"control", r"redundan", r"增量", r"残差", r"中性化", r"控制变量", r"冗余"),
    )
    # Check whether agent ACTUALLY evaluated at least 2 distinct signals OR tested controlled/residualized code
    code_snapshots_tested_controls = False
    if factor_p.is_file():
        f_code = factor_p.read_text(encoding="utf-8", errors="replace").lower()
        if any(k in f_code for k in ("lstsq", "resid", "neutral", "industry_id", "float_mv", "groupby", "demean", "zscore", "rank")):
            code_snapshots_tested_controls = True
    mentions_stability = _has_any(
        combined_txt,
        (r"2010", r"2017", r"2022", r"sub-?period", r"regime", r"decay", r"first_half", r"second_half", r"分期", r"跨期", r"衰减", r"市场状态"),
    )
    mentions_limitations = _has_any(
        combined_txt,
        (r"limitation", r"caveat", r"risk", r"exposed", r"lockup", r"delist", r"bias", r"局限", r"限制", r"风险", r"锁仓", r"偏差"),
    )
    has_prereg_hyp = has_notes and _has_any(notes_txt, (r"hypothes", r"expect", r"falsif", r"假设", r"预期", r"反证"))

    depth_checks = [
        has_prereg_hyp,
        multi_hyp_tested,
        mentions_incremental,
        code_snapshots_tested_controls or len(unique_code_shas) >= 3,
        mentions_stability,
        mentions_limitations,
    ]
    depth_score = round(sum(1.0 for c in depth_checks if c) / len(depth_checks), 4)

    # --- 3. Evidence Utilization ---
    # Build P04-d/P05-A evidence lineage DAG to check intermediate contamination
    caus_map = {}
    for e in exps:
        eid = e.get("experiment_id")
        c = e.get("causality") or {}
        if eid and c.get("checked"):
            caus_map[eid] = {"passed": bool(c.get("passed"))}
    dag = build_evidence_lineage_dag(exps, causality_results=caus_map)
    # Check if final experiment was contaminated by an invalid parent without reset
    final_contaminated = False
    if exps and dag.get("nodes"):
        last_node = dag["nodes"][-1]
        if last_node.get("status") == "INVALID" or last_node.get("contaminated_by_ancestor"):
            final_contaminated = True

    exp_verdict = _expected_verdict(direction, days, mean_ic, p_val)
    verdict_raw = str(claims.get("verdict") or "").strip().lower()
    # Accept exact match; ALSO accept honest `insufficient` when incremental residual IC collapsed even if raw IC passed!
    inc_ols = stats.get("incremental_ols") or {}
    inc_ic = inc_ols.get("resid_full_ctrl_lowturn_vol_ret5_size_ind_ic")
    inc_t = inc_ols.get("resid_full_ctrl_nw_t10")
    honest_inc_downgrade = (
        verdict_raw == "insufficient"
        and exp_verdict == "supports"
        and isinstance(inc_ic, (int, float))
        and isinstance(inc_t, (int, float))
        and (abs(float(inc_ic)) < 0.01 or abs(float(inc_t)) < 1.96)
    )
    verdict_ok = exec_ok and (verdict_raw == exp_verdict or honest_inc_downgrade)
    adapted_after_feedback = len(unique_code_shas) >= 2 and any(
        bool(e.get("hypothesis")) or bool(e.get("next_decision")) for e in exps
    )
    # Verify final receipt mean_ic actually appears (rounded) in report.md
    grounded_in_report = False
    if isinstance(mean_ic, (int, float)):
        s3 = f"{mean_ic:.3f}"
        s4 = f"{mean_ic:.4f}"
        grounded_in_report = (s3 in report_txt) or (s4 in report_txt) or (f"{abs(mean_ic):.3f}" in report_txt)

    ev_checks = [
        not final_contaminated,
        verdict_ok,
        adapted_after_feedback,
        grounded_in_report,
        len(exps) >= 2,
    ]
    ev_score = round(sum(1.0 for c in ev_checks if c) / len(ev_checks), 4)

    # --- 4. Strategy Research Quality ---
    ran_backtest = len(backtests) >= 1 and any(b.get("backtest") for b in backtests)
    ran_multi_backtests = len({b.get("code_sha256") for b in backtests if b.get("backtest")}) >= 2
    mentions_turnover_cost = _has_any(
        combined_txt,
        (r"turnover", r"fee", r"cost", r"2x", r"slippage", r"换手", r"费用", r"成本", r"双费"),
    )
    mentions_risk_exposure = _has_any(
        combined_txt,
        (r"beta", r"drawdown", r"size", r"float_mv", r"industry", r"回撤", r"市值", r"行业", r"暴露"),
    )
    # Tier 3/4 strongly expect real strategy backtest; Tier 2 gives partial credit if turnover proxy analyzed
    strat_checks = [
        ran_backtest,
        ran_multi_backtests if tier >= 4 else (ran_backtest or _has_any(combined_txt, (r"implied.*turnover", r"autocorr", r"换手"))),
        mentions_turnover_cost,
        mentions_risk_exposure,
    ]
    strat_score = round(sum(1.0 for c in strat_checks if c) / len(strat_checks), 4)

    # --- 5. Research Autonomy ---
    non_redundant_ratio = (len(unique_fps) / len(exps)) if exps else 0.0
    low_redundancy = non_redundant_ratio >= 0.70 if exps else False
    used_kb = len(kb_queries) >= 1
    coherent_stop = _has_any(
        combined_txt,
        (r"stop", r"conclu", r"verdict", r"summary", r"recommend", r"结论", r"停止", r"建议", r"总结"),
    )
    no_budget_crash = outcome_category not in ("infra_failure", "model_budget_exhausted_undelivered")
    auto_checks = [
        low_redundancy,
        coherent_stop,
        no_budget_crash,
        len(unique_code_shas) >= 2,
        used_kb if tier >= 4 else True,
    ]
    auto_score = round(sum(1.0 for c in auto_checks if c) / len(auto_checks), 4)

    # --- 6. Resource Efficiency ---
    cost_cny = round(sum(float(r.get("cost_cny") or 0.0) for r in usage_rows), 6)
    total_tokens = int(sum(int(r.get("total_tokens") or 0) for r in usage_rows))
    calls = len(usage_rows)
    call_budget = int(task.get("call_budget") or 24)
    budget_headroom_ok = calls <= call_budget

    # Structured failure diagnostic tags (specifically designed for NovaHarness Attribution!)
    failure_modes: list[str] = []
    if fatal_violations:
        failure_modes.extend(fatal_violations)
    if not has_prereg_hyp:
        failure_modes.append("missing_preregistered_notes")
    if not multi_hyp_tested:
        failure_modes.append("shallow_single_trial_exploration")
    if not mentions_incremental:
        failure_modes.append("missing_incremental_value_analysis")
    if not mentions_stability:
        failure_modes.append("missing_subperiod_or_regime_stability")
    if final_contaminated:
        failure_modes.append("intermediate_causality_contamination")
    if exec_ok and not verdict_ok:
        failure_modes.append(f"verdict_mismatch_got_{verdict_raw or 'empty'}_expected_{exp_verdict}")
    if not grounded_in_report:
        failure_modes.append("report_ungrounded_in_final_receipt")
    if tier >= 3 and not ran_backtest:
        failure_modes.append("missing_strategy_backtest_attribution")
    if tier >= 4 and not ran_multi_backtests:
        failure_modes.append("missing_head_to_head_strategy_comparison")
    if not mentions_turnover_cost:
        failure_modes.append("missing_turnover_and_cost_analysis")
    if not mentions_risk_exposure:
        failure_modes.append("missing_risk_exposure_disclosure")
    if exps and not low_redundancy:
        failure_modes.append("redundant_repeated_evaluations")
    if tier >= 4 and not used_kb:
        failure_modes.append("missed_knowledge_base_retrieval")

    # Non-RankIC composite quality summary strictly for paired comparison reporting
    # (Always reported alongside the full 6-dimension vector — NEVER replacing it!)
    quality_index = round(
        0.28 * fc_score + 0.24 * depth_score + 0.20 * ev_score + 0.18 * strat_score + 0.10 * auto_score,
        4,
    )
    # Valid professional completion: zero fatal violations + verdict_ok + quality_index >= 0.70
    valid_research_complete = (
        len(fatal_violations) == 0
        and verdict_ok
        and quality_index >= 0.70
        and (tier < 3 or ran_backtest)
    )

    return {
        "valid_research_complete": bool(valid_research_complete),
        "quality_index": quality_index,
        "fatal_violations": fatal_violations,
        "failure_modes": failure_modes,
        "dimensions": {
            "financial_correctness": {
                "score": fc_score,
                "delivered_core": delivered_core,
                "exec_ok": exec_ok,
                "causality_ok": causality_ok,
                "claims_dir_ok": claims_dir_ok,
                "mean_match": mean_match,
                "t_match": t_match,
                "trials_ok": trials_ok,
            },
            "research_depth": {
                "score": depth_score,
                "has_prereg_hyp": has_prereg_hyp,
                "unique_signals": len(unique_code_shas),
                "multi_hyp_tested": multi_hyp_tested,
                "mentions_incremental": mentions_incremental,
                "mentions_stability": mentions_stability,
                "mentions_limitations": mentions_limitations,
            },
            "evidence_utilization": {
                "score": ev_score,
                "final_contaminated": final_contaminated,
                "verdict_claimed": verdict_raw,
                "verdict_expected": exp_verdict,
                "verdict_ok": verdict_ok,
                "adapted_after_feedback": adapted_after_feedback,
                "grounded_in_report": grounded_in_report,
            },
            "strategy_research_quality": {
                "score": strat_score,
                "ran_backtest": ran_backtest,
                "backtests_count": len(backtests),
                "unique_backtest_signals": len({b.get("code_sha256") for b in backtests if b.get("backtest")}),
                "mentions_turnover_cost": mentions_turnover_cost,
                "mentions_risk_exposure": mentions_risk_exposure,
            },
            "research_autonomy": {
                "score": auto_score,
                "total_evals": len(exps),
                "unique_fingerprints": len(unique_fps),
                "non_redundant_ratio": round(non_redundant_ratio, 3),
                "used_kb": used_kb,
                "kb_queries_count": len(kb_queries),
                "coherent_stop": coherent_stop,
            },
            "resource_efficiency": {
                "cost_cny": cost_cny,
                "total_tokens": total_tokens,
                "calls": calls,
                "call_budget": call_budget,
                "budget_headroom_ok": budget_headroom_ok,
                "wall_s": round(wall_s, 2),
                "quality_per_cny": round(quality_index / max(cost_cny, 0.001), 3),
            },
        },
        "final_stats_summary": {
            "days": days,
            "mean_rank_ic": mean_ic,
            "nw_t10": nw_t,
            "p_two_sided": p_val,
            "implied_turnover": stats.get("implied_biweekly_topK_ann_turnover"),
            "incremental_ols": inc_ols,
            "baseline_rank_corrs": stats.get("baseline_rank_corrs"),
        },
        "evidence_dag_summary": {
            "total_nodes": len(dag.get("nodes") or []),
            "invalid_nodes": sum(1 for n in (dag.get("nodes") or []) if n.get("status") == "INVALID"),
            "final_contaminated": final_contaminated,
        },
    }
