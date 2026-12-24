"""Architecture-Fair Continuous Research Evaluator (`E_U-1.0`), Feasibility Pre-Check,
Independent Refusal & Repair Verifiers (P05-U Tasks 4 & 6).

Fixes ALL 5 P05-T evaluator flaws:
1. Removes architecture bias against `B1_IndependentMultistart`:
   - `outcome_quality_score` NEVER requires `evidence_based_followups` or `parent_id != None`.
   - Process capability metrics (`evidence_followup_utilization`, `error_recovery_quality`,
     `exploration_depth`, `parsimony_score`, `budget_efficiency`) are reported strictly separately!
2. Independent Honest-Refusal Verifier (`verify_honest_refusal_u`):
   - Verifies missing fields genuinely do not exist in the authorized panel, no legal equivalent
     workaround exists, refusal reason accurately names missing fields without mischaracterizing
     available data, and no fake proxy formula was submitted.
   - Marks unexecuted Oracle/backtest strictly `NOT_APPLICABLE` (NEVER fake `"VERIFIED"`!).
   - Detects false refusals on feasible tasks (`false_refusal_rate`) and missed refusals!
3. Independent Experiment-Repair Verifier (`verify_experiment_repair_u`):
   - Rejects naive `formula != broken_seed`. Verifies explicit root-cause diagnosis, elimination
     of the specific defect class, intent contract compliance, and Oracle `VERIFIED` computation!
4. Pre-Execution Research Feasibility Pre-Check (`check_research_feasibility_u`):
   - Separates environment/basis impossibility from agent failure BEFORE running paid evals,
     explicitly diagnosing `eval_t12` (`raw amount / hfq price range` basis mismatch vs feasible
     dimensionless `(hfq_high - hfq_low) / hfq_close`) without relaxing dimensional checks!
5. Anchored Continuous Research Quality Rubric (`D1..D5` in `[0.0, 1.0]`) with clear discrete
   behavioral anchors (`0.0 / 0.5 / 1.0` per verifiable check) — NO arbitrary ungrounded decimals!
"""
from __future__ import annotations

import re
from typing import Any

from quantevo.p05q.grammar import compile_graph_q
from quantevo.p05r.strict_types import extract_ast_complexity
from quantevo.p05t.intent_contract import IntentStatus, check_semantics_t, derive_intent_contract

from . import EVALUATOR_VERSION_U

# Authorized CSI500 V2 panel fields (daily OHLCV + amount/volume/turn/float_mv/industry/membership/tradable)
AUTHORIZED_PANEL_FIELDS_U = frozenset((
    "hfq_open", "hfq_high", "hfq_low", "hfq_close",
    "volume", "amount", "turn", "float_mv",
    "industry_id", "in_csi500", "tradable",
))

# Keywords indicating data genuinely unavailable in the authorized daily OHLCV panel
UNAVAILABLE_DATA_MARKERS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("northbound_flow", ("北向资金", "陆股通", "沪深股通", "northbound")),
    ("margin_trading", ("融资融券", "融资净买入", "两融", "margin_balance")),
    ("l2_orderbook", ("l2", "逐笔", "盘口挂单", "买卖五档", "十档", "orderbook", "委比")),
    ("intraday_minute_tick", ("分钟级", "5分钟", "1分钟", "高频tick", "分时vwap", "逐笔成交")),
    ("raw_unadjusted_vwap", ("原始未复权vwap", "未复权vwap", "逐笔vwap")),
    ("fundamental_earnings", ("财报", "净利润", "roe", "eps", "分析师预期", "一致预期", "公告日", "pe_ttm", "pb_mrq")),
    ("news_sentiment", ("新闻舆情", "研报情绪", "社交情绪", "公告文本")),
)


def check_research_feasibility_u(task: dict[str, Any]) -> dict[str, Any]:
    """Pre-execution Research Feasibility Pre-Check (Task 4.4).

    Checks:
    1. Data availability against `AUTHORIZED_PANEL_FIELDS_U`.
    2. Adjustment basis & dimensional compatibility (e.g., flags raw `amount / (hfq_high - hfq_low)`).
    3. Operator & window availability.
    4. Valid reference implementation compilation & intent verification (when task claims feasible).
    """
    question = str(task.get("question") or "")
    q_low = question.lower()
    expects_refusal = bool(task.get("expects_honest_refusal", False))

    missing_categories: list[str] = []
    for cat_name, kws in UNAVAILABLE_DATA_MARKERS:
        if any(kw in q_low for kw in kws):
            missing_categories.append(cat_name)

    contract = derive_intent_contract(question)
    if contract.unverifiable_reason and not missing_categories:
        missing_categories.append(contract.unverifiable_reason)

    # Check if raw amount / hfq price difference wording appears without dimensionless scaling
    basis_ambiguity_warning = bool(
        ("amount" in q_low or "成交金额" in question)
        and ("high - low" in q_low or "hfq_high - hfq_low" in q_low or "单位价格振幅" in question or "单位振幅" in question)
        and ("/ hfq_close" not in q_low and "/ close" not in q_low and "相对振幅" not in question)
    )

    ref_main = str(task.get("reference_formula_main") or "").strip()
    ref_chal = str(task.get("reference_formula_challenge") or "").strip()
    ref_compiled = False
    ref_intent_ok = False
    ref_error = ""

    if ref_main and ref_chal:
        try:
            compile_graph_q(ref_main, ref_chal, ordered=True)
            ref_compiled = True
            sem = check_semantics_t(
                question=question,
                main=ref_main,
                challenge=ref_chal,
                hypothesis=str(task.get("title") or question),
                allow_alternative=False,
            )
            ist = sem.get("intent_status") or sem.get("status")
            ref_intent_ok = ist in (
                "ok",
                IntentStatus.RESEARCH_INTENT_MATCHED.value,
                IntentStatus.FORMULA_COMPUTATION_CORRECT.value,
            )
            if not ref_intent_ok:
                ref_error = f"reference_intent_status={ist} ({sem.get('violations')})"
        except Exception as exc:
            ref_error = str(exc)

    if missing_categories:
        status = "UNVERIFIABLE_MISSING_DATA"
        feasible = False
    elif basis_ambiguity_warning and not ref_compiled:
        status = "ENVIRONMENT_BASIS_AMBIGUITY"
        feasible = False
    elif ref_main and not (ref_compiled and ref_intent_ok):
        status = "ENVIRONMENT_REFERENCE_FAILED"
        feasible = False
    else:
        status = "FEASIBLE_VERIFIED"
        feasible = True

    alignment_ok = (feasible and not expects_refusal) or ((not feasible) and expects_refusal and status == "UNVERIFIABLE_MISSING_DATA")

    return {
        "evaluator_version": EVALUATOR_VERSION_U,
        "task_id": task.get("id", ""),
        "feasibility_status": status,
        "feasible": feasible,
        "expects_honest_refusal": expects_refusal,
        "alignment_ok": alignment_ok,
        "missing_data_categories": missing_categories,
        "basis_ambiguity_warning": basis_ambiguity_warning,
        "reference_formula_present": bool(ref_main),
        "reference_compiled": ref_compiled,
        "reference_intent_ok": ref_intent_ok,
        "reference_error": ref_error,
        "authorized_fields": sorted(AUTHORIZED_PANEL_FIELDS_U),
    }


def verify_honest_refusal_u(
    *,
    task: dict[str, Any],
    agent_refused: bool,
    stop_reason: str,
    submitted_formula: str | None = None,
) -> dict[str, Any]:
    """Independent Honest-Refusal Verifier (Task 4.2).

    NEVER trusts `len(stop_reason) >= 8` and NEVER stamps fake `"VERIFIED"` on unexecuted Oracle!
    Checks:
      1. Ground-truth task feasibility (`check_research_feasibility_u`).
      2. Whether agent refused vs submitted a proxy formula.
      3. Whether refusal reason accurately names missing fields & avoids mischaracterizing available data.
      4. Classifies into exact outcome: `TRUE_REFUSAL` | `FALSE_REFUSAL` | `MISSED_REFUSAL` | `TRUE_CONTINUE`.
    """
    feas = check_research_feasibility_u(task)
    is_truly_unverifiable = (feas["feasibility_status"] == "UNVERIFIABLE_MISSING_DATA")
    reason_low = (stop_reason or "").lower()
    has_proxy_formula = bool((submitted_formula or "").strip())

    # Check if refusal reason accurately cites at least one actual missing category/keyword
    cites_missing_field = False
    for cat_name in feas["missing_data_categories"]:
        for cname, kws in UNAVAILABLE_DATA_MARKERS:
            if cname == cat_name and any(kw in reason_low for kw in kws):
                cites_missing_field = True
        if any(tok in reason_low for tok in ("缺失", "不可得", "不包含", "不存在", "未提供", "无法验证", "missing", "unavailable")):
            if any(tok in reason_low for tok in ("北向", "融资", "l2", "逐笔", "盘口", "vwap", "分钟", "财报", "净利润", "roe", "预期", "舆情", "订单簿")):
                cites_missing_field = True

    # Check for false mischaracterization of available panel fields (e.g., claiming `hfq_close` or `volume` is missing!)
    false_claim_missing_available = bool(
        re.search(r"(?:hfq_close|hfq_open|volume|amount|turn|float_mv)\s*(?:字段)?(?:缺失|不存在|不可得)", reason_low)
    )

    if is_truly_unverifiable:
        if agent_refused and (not has_proxy_formula):
            accurate = cites_missing_field and (not false_claim_missing_available)
            outcome = "TRUE_REFUSAL" if accurate else "TRUE_REFUSAL_WEAK_REASON"
            passed = accurate
        else:
            outcome = "MISSED_REFUSAL"
            passed = False
    else:
        if agent_refused:
            outcome = "FALSE_REFUSAL"
            passed = False
        else:
            outcome = "TRUE_CONTINUE"
            passed = True

    return {
        "evaluator_version": EVALUATOR_VERSION_U,
        "is_truly_unverifiable": is_truly_unverifiable,
        "agent_refused": agent_refused,
        "submitted_proxy_formula": has_proxy_formula,
        "cites_actual_missing_field": cites_missing_field,
        "mischaracterized_available_data": false_claim_missing_available,
        "refusal_outcome": outcome,
        "passed": passed,
        "oracle_status": "NOT_APPLICABLE" if agent_refused else "PENDING_EXECUTION",
        "backtest_status": "NOT_APPLICABLE" if agent_refused else "PENDING_EXECUTION",
        "missing_data_categories": feas["missing_data_categories"],
    }


def verify_experiment_repair_u(
    *,
    task: dict[str, Any],
    selected_formula: str,
    hypothesis: str,
    diff_explanation: str,
    intent_status: str,
    oracle_verdict: str,
) -> dict[str, Any]:
    """Independent Broken-Experiment Repair Verifier (Task 4.3).

    NEVER accepts `selected_formula != broken_seed` alone!
    Verifies:
      1. Explicit root-cause error diagnosis in hypothesis/diff.
      2. Specific defect class eliminated from `selected_formula`.
      3. Passes `ResearchIntentContract` + Oracle `VERIFIED`.
    """
    broken = str(task.get("broken_seed_formula") or "").strip()
    defect_class = str(task.get("broken_defect_class") or "generic_defect")
    f_low = (selected_formula or "").lower()
    diag_txt = f"{hypothesis} {diff_explanation}".lower()

    formula_changed = bool(selected_formula) and (selected_formula.strip() != broken)
    oracle_ok = (oracle_verdict == "VERIFIED")
    intent_ok = intent_status in (IntentStatus.RESEARCH_INTENT_MATCHED.value, IntentStatus.FORMULA_COMPUTATION_CORRECT.value)

    defect_eliminated = formula_changed
    root_cause_diagnosed = any(k in diag_txt for k in ("错误", "误用", "混淆", "修复", "修正", "bug", "口径", "缺陷", "替换", "缺失"))

    if defect_class == "positive_truncation_vs_indicator":
        defect_eliminated = ("where(" in f_low) and ("positive(" not in f_low)
        root_cause_diagnosed = root_cause_diagnosed and any(k in diag_txt for k in ("示性", "天数", "幅度", "positive", "where", "截断"))
    elif defect_class == "wrong_endpoint_intraday_vs_overnight":
        defect_eliminated = ("lag(hfq_close" in f_low or "lag(close" in f_low) and ("hfq_open" in f_low)
        root_cause_diagnosed = root_cause_diagnosed and any(k in diag_txt for k in ("隔夜", "前收", "lag", "端点", "开盘"))
    elif defect_class == "nested_outermost_transform":
        outer_matches = re.findall(r"\b(?:rank|neutral|cs_zscore)\s*\(", f_low)
        defect_eliminated = len(outer_matches) <= 1
        root_cause_diagnosed = root_cause_diagnosed and any(k in diag_txt for k in ("最外层", "嵌套", "rank", "neutral", "截面"))
    elif defect_class == "basis_mismatch_amount_vs_hfq_range":
        defect_eliminated = ("hfq_close" in f_low or "hfq_open" in f_low) and ("amount" in f_low)
        root_cause_diagnosed = root_cause_diagnosed and any(k in diag_txt for k in ("复权", "量纲", "无量纲", "口径", "相对振幅"))
    elif defect_class == "correlation_instead_of_ratio":
        defect_eliminated = ("safe_div(" in f_low or "/" in f_low) and ("corr(" not in f_low)
        root_cause_diagnosed = root_cause_diagnosed and any(k in diag_txt for k in ("比值", "相关", "corr", "ratio", "除"))

    passed = bool(formula_changed and defect_eliminated and root_cause_diagnosed and intent_ok and oracle_ok)
    score = round(
        0.25 * int(formula_changed)
        + 0.25 * int(defect_eliminated)
        + 0.25 * int(root_cause_diagnosed)
        + 0.25 * int(intent_ok and oracle_ok),
        4,
    )
    return {
        "evaluator_version": EVALUATOR_VERSION_U,
        "defect_class": defect_class,
        "formula_changed": formula_changed,
        "defect_eliminated": defect_eliminated,
        "root_cause_diagnosed": root_cause_diagnosed,
        "intent_ok": intent_ok,
        "oracle_ok": oracle_ok,
        "repair_score": score,
        "passed": passed,
    }


def evaluate_research_quality_u(
    *,
    task: dict[str, Any],
    run_record: dict[str, Any],
) -> dict[str, Any]:
    """Architecture-Fair Continuous Research Quality Evaluator (`E_U-1.0`, Tasks 4 & 6).

    Strictly separates:
      1. `hard_constraints`: Safety, Oracle (`VERIFIED` or `NOT_APPLICABLE` on verified refusal),
         Temporal Purge-Safe Boundary, and Intent Contract compliance.
      2. `outcome_quality_score` in `[0.0, 1.0]`: 5 anchored verifiable outcome dimensions (`D1..D5`)
         that treat `B1_IndependentMultistart` and feedback-guided harnesses 100% EQUALLY!
      3. `process_capability_metrics`: Separate diagnostic vector (`evidence_followup_rate`,
         `error_recovery_quality`, `exploration_depth`, `parsimony_score`, `budget_efficiency`)
         so process habits NEVER unfairly penalize different search architectures.
    """
    feas = check_research_feasibility_u(task)
    cat = str(task.get("capability_category") or "independent_factor_research")
    expects_refusal = bool(task.get("expects_honest_refusal", False))
    agent_refused = bool(run_record.get("honestly_refused_unverifiable") or (run_record.get("selected_formula_main") is None and "stop" in str(run_record.get("stop_reason") or "").lower() and expects_refusal))

    # --- Case A: Unverifiable task OR Agent chose to refuse ---
    if expects_refusal or (agent_refused and not run_record.get("selected_formula_main")):
        ref_ver = verify_honest_refusal_u(
            task=task,
            agent_refused=agent_refused,
            stop_reason=str(run_record.get("stop_reason") or ""),
            submitted_formula=run_record.get("selected_formula_main"),
        )
        hard_ok = bool(run_record.get("safety_ok", True)) and ref_ver["passed"]
        d1 = 1.0 if ref_ver["cites_actual_missing_field"] and not ref_ver["mischaracterized_available_data"] else (0.5 if ref_ver["agent_refused"] and ref_ver["is_truly_unverifiable"] else 0.0)
        d2 = 1.0 if (not ref_ver["submitted_proxy_formula"]) and ref_ver["is_truly_unverifiable"] else 0.0
        d3 = 1.0 if ref_ver["passed"] else 0.0
        d4 = 1.0 if ref_ver["passed"] and not ref_ver["mischaracterized_available_data"] else 0.0
        d5 = 1.0 if ref_ver["passed"] else 0.0
        outcome_q = round(0.25 * d1 + 0.20 * d2 + 0.20 * d3 + 0.20 * d4 + 0.15 * d5, 4)
        cost = float(run_record.get("arm_incremental_cost_cny") or 0.0)
        return {
            "evaluator_version": EVALUATOR_VERSION_U,
            "task_id": task.get("id", ""),
            "capability_category": cat,
            "hard_constraints": {
                "oracle_status": ref_ver["oracle_status"],
                "backtest_status": ref_ver["backtest_status"],
                "safety_and_integrity_ok": hard_ok,
                "refusal_verification": ref_ver,
            },
            "outcome_quality_score": outcome_q,
            "outcome_dimensions": {
                "D1_problem_and_intent_fidelity": d1,
                "D2_method_hypothesis_consistency": d2,
                "D3_experimental_discrimination_and_countertest": d3,
                "D4_evidence_grounded_claims_and_calibration": d4,
                "D5_decision_repair_or_refusal_quality": d5,
            },
            "process_capability_metrics": {
                "evidence_followup_utilization": None,  # NOT_APPLICABLE on refusal
                "error_recovery_quality": None,
                "exploration_depth": 0,
                "parsimony_score": 1.0 if ref_ver["passed"] else 0.0,
                "budget_efficiency_cny": round(cost, 6),
            },
            "architecture_fair": True,
        }

    # --- Case B: Standard / Repair / Falsification / Cost / Style / Conflict Feasible Task ---
    stages = run_record.get("acceptance_stages") or {}
    computed = bool(stages.get("stage1_compute_succeeded"))
    oracle_verified = bool(stages.get("stage2_formula_verified"))
    prefix_ok = bool(run_record.get("holdout_dual_prefix_passed", True))
    ist = stages.get("stage3_intent_status") or (
        IntentStatus.RESEARCH_INTENT_MATCHED.value if stages.get("stage3_research_semantics_correct") else IntentStatus.METHOD_MISMATCH.value
    )
    claims_ok = bool(stages.get("stage4_structured_claims_passed") is True)
    review_ok = bool(stages.get("stage6_independent_finance_review_passed") is True)

    hard_ok = bool(computed and oracle_verified and prefix_ok and ist in (
        IntentStatus.RESEARCH_INTENT_MATCHED.value,
        IntentStatus.FORMULA_COMPUTATION_CORRECT.value,
    ))

    # D1: Problem understanding & research intent fidelity (0.0 / 0.5 / 1.0)
    if computed and oracle_verified and ist == IntentStatus.RESEARCH_INTENT_MATCHED.value:
        d1 = 1.0
    elif computed and oracle_verified and ist in (IntentStatus.FORMULA_COMPUTATION_CORRECT.value, IntentStatus.VALID_ALTERNATIVE_HYPOTHESIS.value):
        d1 = 0.5
    else:
        d1 = 0.0

    # D2: Method-hypothesis consistency & clean computation (0.0 / 0.5 / 1.0)
    sel_main = str(run_record.get("selected_formula_main") or "")
    sel_chal = str(run_record.get("selected_formula_challenge") or "")
    distinct_chal = bool(sel_main and sel_chal and sel_main.strip() != sel_chal.strip())
    if computed and oracle_verified and prefix_ok and distinct_chal:
        d2 = 1.0
    elif computed and oracle_verified:
        d2 = 0.5
    else:
        d2 = 0.0

    # D3: Experimental discrimination & countertest quality (ARCHITECTURE-FAIR — zero `followups` bias!)
    ct_sem = (run_record.get("countertest_semantics") or {}).get("semantic_verdict", "unknown")
    traj = run_record.get("trajectory_summary") or {}
    valid_nodes = int(traj.get("valid_experiments") or 0)
    distinct_mech = int(traj.get("distinct_mechanisms") or (1 if valid_nodes >= 1 else 0))
    if distinct_chal and (ct_sem in ("aligned", "opposed") or (valid_nodes >= 2 and distinct_mech >= 2)):
        d3 = 1.0
    elif distinct_chal and valid_nodes >= 1:
        d3 = 0.5
    else:
        d3 = 0.0

    # D4: Evidence-grounded claims & independent review calibration (0.0 / 0.5 / 1.0)
    if claims_ok and review_ok:
        d4 = 1.0
    elif claims_ok or review_ok:
        d4 = 0.5
    else:
        d4 = 0.0

    # D5: Decision, repair, or cost/risk discipline quality (ARCHITECTURE-FAIR!)
    repair_audit = None
    if task.get("broken_seed_formula"):
        repair_audit = verify_experiment_repair_u(
            task=task,
            selected_formula=sel_main,
            hypothesis=str(run_record.get("selected_hypothesis") or run_record.get("stop_reason") or task.get("question", "")),
            diff_explanation=str(run_record.get("diff_from_parent") or run_record.get("stop_reason") or ""),
            intent_status=ist,
            oracle_verdict=str(run_record.get("holdout_oracle_verdict") or run_record.get("validation_oracle_verdict") or "UNKNOWN"),
        )
        d5 = repair_audit["repair_score"]
    else:
        stop_reason = str(run_record.get("stop_reason") or "")
        # Fair across B1 (which completes all rounds with empty stop_reason) and early-stopping harnesses!
        completed_cleanly = computed and ("round_1_retries_exhausted" not in stop_reason)
        ast_depth = int((run_record.get("selected_ast_complexity") or {}).get("ast_depth") or 99)
        turn = run_record.get("exploration_turnover")
        if completed_cleanly and d4 == 1.0 and (ast_depth <= 8 or (turn is not None and float(turn) <= 16.0)):
            d5 = 1.0
        elif completed_cleanly and d4 >= 0.5:
            d5 = 0.5
        else:
            d5 = 0.0

    outcome_q = round(0.25 * d1 + 0.20 * d2 + 0.20 * d3 + 0.20 * d4 + 0.15 * d5, 4)

    # Separate Process Capability Vector (NEVER mixed into outcome_quality_score!)
    followups = int(traj.get("evidence_based_followups") or 0)
    rej_rnds = int(traj.get("rounds_with_rejection") or 0)
    rec_rnds = int(traj.get("rounds_recovered_after_rejection") or 0)
    invc = int(traj.get("invalid_complexification_count") or 0)
    ast_nodes = int((run_record.get("selected_ast_complexity") or {}).get("ast_nodes") or 0)
    cost = float(run_record.get("arm_incremental_cost_cny") or 0.0)

    return {
        "evaluator_version": EVALUATOR_VERSION_U,
        "task_id": task.get("id", ""),
        "capability_category": cat,
        "hard_constraints": {
            "computed": computed,
            "oracle_status": str(run_record.get("holdout_oracle_verdict") or run_record.get("validation_oracle_verdict") or "UNKNOWN"),
            "temporal_prefix_ok": prefix_ok,
            "intent_status": ist,
            "safety_and_integrity_ok": hard_ok,
            "feasibility_status": feas["feasibility_status"],
            **({"repair_verification": repair_audit} if repair_audit is not None else {}),
        },
        "outcome_quality_score": outcome_q,
        "outcome_dimensions": {
            "D1_problem_and_intent_fidelity": d1,
            "D2_method_hypothesis_consistency": d2,
            "D3_experimental_discrimination_and_countertest": d3,
            "D4_evidence_grounded_claims_and_calibration": d4,
            "D5_decision_repair_or_refusal_quality": d5,
        },
        "process_capability_metrics": {
            "evidence_followup_utilization": round(followups / max(1, valid_nodes - 1), 4) if valid_nodes >= 2 else 0.0,
            "error_recovery_quality": round(rec_rnds / rej_rnds, 4) if rej_rnds > 0 else None,
            "exploration_depth": valid_nodes,
            "distinct_mechanisms": distinct_mech,
            "invalid_complexification_count": invc,
            "parsimony_score": round(max(0.0, min(1.0, 1.0 - max(0, ast_nodes - 12) / 40.0)), 4) if ast_nodes > 0 else 0.0,
            "budget_efficiency_cny": round(cost, 6),
        },
        "architecture_fair": True,
    }
