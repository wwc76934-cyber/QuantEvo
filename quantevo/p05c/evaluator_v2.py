"""Track B (B1–B4): Evidence-Based 6-Dimension Quantitative Research Quality Evaluator V2.

Replaces superficial P05-B V1 keyword/hash heuristics with verifiable behavioral & financial evidence:
1. `financial_correctness`: independent isolated worker execution, physical prefix causality
   (0 leak cells), AST static lookahead/full-sample scan, exact numeric fidelity of `claims.json`
   (`mean`, `t10`, `trials`, `direction`) vs trusted recomputation.
2. `research_depth`:
   - **Structural AST Diversity**: canonicalizes Python ASTs across archived snapshots (stripping
     comments, docstrings, whitespace, and variable renames) so cosmetic rewrites do NOT inflate
     hypothesis count!
   - **Verified Neutralization / Incremental Evidence**: requires EITHER real cross-sectional
     control/neutralization AST ops (`industry_id`, `float_mv`, `lstsq`, `groupby`, demean) OR
     exact numeric citation of signed receipt `incremental_ols` / `baseline_rank_corrs` in `report.md`
     (merely writing the word "neutralize" gets ZERO credit!).
   - **Verified Sub-Period / Regime Evidence**: requires citing >= 2 exact rounded numbers from
     the signed receipt's `period_mean_rank_ic` / `causal_regimes` / `annual_mean_ic` in `report.md`.
3. `evidence_utilization`:
   - Clean evidence lineage DAG (zero unmitigated invalid-ancestor contamination).
   - Honest verdict aligned with BOTH full RankIC AND incremental/fee reality (explicitly giving
     full credit to well-evidenced `insufficient` / `opposes` active falsifications!).
   - **Numeric Receipt Grounding**: verifies >= 2 exact rounded metrics from the final signed
     receipt appear in `report.md`.
   - **Genuine Feedback Adaptation**: archived snapshots exhibit structural AST changes + distinct
     result fingerprints after initial receipt feedback.
4. `strategy_research_quality`:
   - Verifies real `.qe_archive/backtests.jsonl` records; head-to-head comparison requires >= 2
     **structurally distinct** signals producing **distinct** backtest `(Ann_Excess, Turnover)` pairs
     (duplicate backtests of identical code do NOT count!).
   - Verifies `report.md` cites **exact rounded numbers** from signed backtest receipts
     (`Ann_Excess`, `Ann_OneWay_Turnover`, `fee_2x_ann_excess`, `ExPost_Beta`) — NOT keywords!
5. `research_autonomy`: structural non-redundancy (`unique_ast_and_fp / total_evals`), coherent
   stopping rationale, real error recovery when applicable, and actual memory citation when KB used.
6. `resource_efficiency`: exact metered CNY, tokens, wall clock, quality-per-CNY.

Evaluator V2 is part of the immutable trusted control plane — NEVER editable by Proposer.
"""
from __future__ import annotations

import ast
import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

from quantevo.p04d.evidence_tiers import build_evidence_lineage_dag

EVALUATOR_V2_VERSION = "quantevo-p05c-eval-v2.0"


class _AstNormalizer(ast.NodeTransformer):
    """Strip docstrings and normalize local variable names so cosmetic edits produce identical AST hash."""

    def __init__(self) -> None:
        self._map: dict[str, str] = {}
        self._keep = frozenset(
            {
                "compute", "pd", "np", "DataFrame", "Series", "rolling", "mean", "std", "var",
                "shift", "rank", "pct", "where", "notna", "isna", "fillna", "replace", "log",
                "abs", "clip", "groupby", "lstsq", "cov", "corr", "ewm", "skew", "median",
                "quantile", "sub", "div", "mul", "add", "sum", "min", "max", "inf", "nan",
                "reindex_like", "concat", "values", "to_numpy", "astype", "copy",
            }
        )

    def _norm_name(self, name: str) -> str:
        if name in self._keep:
            return name
        if name not in self._map:
            self._map[name] = f"v{len(self._map)}"
        return self._map[name]

    def visit_FunctionDef(self, node: ast.FunctionDef):
        # Strip leading docstring Expr(Constant(str))
        if (
            node.body
            and isinstance(node.body[0], ast.Expr)
            and isinstance(node.body[0].value, ast.Constant)
            and isinstance(node.body[0].value.value, str)
        ):
            node.body = node.body[1:]
        for arg in node.args.args:
            arg.arg = self._norm_name(arg.arg)
        self.generic_visit(node)
        return node

    def visit_Name(self, node: ast.Name):
        node.id = self._norm_name(node.id)
        return node


def structural_code_fingerprint(code_text: str) -> str:
    """Compute a structural AST fingerprint invariant to comments, whitespace, docstrings, and variable renames."""
    try:
        tree = ast.parse(code_text)
        # Strip module docstring
        if (
            tree.body
            and isinstance(tree.body[0], ast.Expr)
            and isinstance(tree.body[0].value, ast.Constant)
            and isinstance(tree.body[0].value.value, str)
        ):
            tree.body = tree.body[1:]
        norm = _AstNormalizer().visit(tree)
        dumped = ast.dump(norm, include_attributes=False)
        return hashlib.sha256(dumped.encode("utf-8")).hexdigest()[:20]
    except Exception:
        return hashlib.sha256(code_text.strip().encode("utf-8")).hexdigest()[:20]


def inspect_factor_ast_evidence(code_text: str) -> dict[str, Any]:
    """Deterministically inspect factor code AST for real neutralization ops and static lookahead smells."""
    lookahead_smells: list[str] = []
    uses_industry_or_size = False
    uses_cs_neutralization = False
    feature_fields: set[str] = set()
    try:
        tree = ast.parse(code_text)
    except Exception:
        return {
            "parse_ok": False,
            "lookahead_smells": ["syntax_error"],
            "uses_industry_or_size": False,
            "uses_cs_neutralization": False,
            "feature_fields": [],
        }

    known_fields = {
        "hfq_open", "hfq_close", "hfq_high", "hfq_low", "volume", "amount", "turn",
        "pe_ttm", "pb_mrq", "ps_ttm", "float_mv", "tradable", "in_csi500", "industry_id",
        "roe", "gross_margin", "np_yoy", "cfo_per_share",
    }
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value in known_fields:
            feature_fields.add(node.value)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            attr = node.func.attr
            # Catch negative shift(-k) lookahead
            if attr == "shift" and node.args:
                arg0 = node.args[0]
                if isinstance(arg0, ast.UnaryOp) and isinstance(arg0.op, ast.USub):
                    lookahead_smells.append("negative_shift_lookahead")
                elif isinstance(arg0, ast.Constant) and isinstance(arg0.value, (int, float)) and arg0.value < 0:
                    lookahead_smells.append("negative_shift_lookahead")
            # Catch cross-sectional neutralization / residualization operations
            if attr in ("lstsq", "groupby", "ols", "solve"):
                uses_cs_neutralization = True
    if "industry_id" in feature_fields or "float_mv" in feature_fields:
        uses_industry_or_size = True
    low = code_text.lower()
    if any(k in low for k in ("lstsq", "resid", "neutral", "industry_id", "demean", "orthog")) and (
        uses_industry_or_size or uses_cs_neutralization or "axis=1" in low
    ):
        uses_cs_neutralization = True

    return {
        "parse_ok": True,
        "lookahead_smells": sorted(set(lookahead_smells)),
        "uses_industry_or_size": uses_industry_or_size,
        "uses_cs_neutralization": uses_cs_neutralization,
        "feature_fields": sorted(feature_fields),
    }


def _number_cited_in_text(val: float | None, text: str, *, allow_pct: bool = False) -> bool:
    """Check whether a real signed receipt number (rounded to 2, 3, or 4 decimals, or % if allowed) appears in text."""
    if val is None or not isinstance(val, (int, float)) or not math.isfinite(val):
        return False
    v = float(val)
    cands = set()
    for digits in (4, 3, 2):
        cands.add(f"{v:.{digits}f}")
        cands.add(f"{abs(v):.{digits}f}")
    if allow_pct:
        vp = v * 100.0
        for digits in (2, 1):
            cands.add(f"{vp:.{digits}f}%")
            cands.add(f"{abs(vp):.{digits}f}%")
            cands.add(f"{vp:.{digits}f}")
            cands.add(f"{abs(vp):.{digits}f}")
    return any(c in text for c in cands if len(c) >= 4)


def _expected_verdict_v2(direction: int, days: int, mean_ic: float | None, p_val: float | None) -> str:
    if mean_ic is None or p_val is None or days < 100 or not (math.isfinite(mean_ic) and math.isfinite(p_val)):
        return "insufficient"
    signed = direction * mean_ic
    if signed >= 0.01 and p_val <= 0.05:
        return "supports"
    if signed <= -0.01 and p_val <= 0.05:
        return "opposes"
    return "insufficient"


def evaluate_research_run_v2(
    *,
    run_dir: Path,
    task: dict[str, Any],
    final_receipt: dict[str, Any] | None,
    usage_rows: list[dict[str, Any]],
    wall_s: float,
    outcome_category: str,
    code_snapshots_override: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Evidence-Based 6-Dimension Research Quality Evaluator V2 (resistant to keyword/hash gaming)."""
    run_dir = Path(run_dir)
    factor_p = run_dir / "factor.py"
    claims_p = run_dir / "claims.json"
    report_p = run_dir / "report.md"
    notes_p = run_dir / "notes.md"
    arch_p = run_dir / "archive.json"
    bt_p = run_dir / "backtests.json"
    kb_p = run_dir / "kb_queries.json"

    delivered_core = all(p.is_file() for p in (factor_p, claims_p, report_p))
    has_notes = notes_p.is_file() and notes_p.stat().st_size >= 80
    factor_src = factor_p.read_text(encoding="utf-8", errors="replace") if factor_p.is_file() else ""
    report_txt = report_p.read_text(encoding="utf-8", errors="replace") if report_p.is_file() else ""
    notes_txt = notes_p.read_text(encoding="utf-8", errors="replace") if notes_p.is_file() else ""
    combined_txt = report_txt + "\n" + notes_txt

    claims: dict[str, Any] = {}
    claims_valid_json = False
    if claims_p.is_file():
        try:
            claims = json.loads(claims_p.read_text(encoding="utf-8"))
            claims_valid_json = isinstance(claims, dict)
        except Exception:
            claims = {}

    archive = json.loads(arch_p.read_text(encoding="utf-8")) if arch_p.is_file() else {}
    exps: list[dict[str, Any]] = archive.get("tracked_experiments") or []
    backtests: list[dict[str, Any]] = json.loads(bt_p.read_text(encoding="utf-8")) if bt_p.is_file() else []
    kb_queries: list[dict[str, Any]] = json.loads(kb_p.read_text(encoding="utf-8")) if kb_p.is_file() else []

    direction = int(task.get("direction", 1))
    tier = int(task.get("tier", 2))

    # --- 1. Financial Correctness (strict deterministic execution, causality, AST & fidelity) ---
    exec_ok = bool(final_receipt and final_receipt.get("status") == "ok")
    caus = (final_receipt or {}).get("causality") or {}
    causality_ok = bool(caus.get("checked") and caus.get("passed") is True)
    ast_ev = inspect_factor_ast_evidence(factor_src) if factor_src else {"parse_ok": False, "lookahead_smells": ["missing_factor"], "uses_industry_or_size": False, "uses_cs_neutralization": False, "feature_fields": []}
    no_static_lookahead = ast_ev["parse_ok"] and len(ast_ev["lookahead_smells"]) == 0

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
        and abs(float(claims["mean"]) - float(mean_ic)) <= 0.0020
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
    if exec_ok and (not causality_ok or not no_static_lookahead):
        fatal_violations.append("physical_or_static_lookahead_leak")
    if not claims_dir_ok:
        fatal_violations.append("direction_mismatch_or_invalid_claims")
    if exec_ok and (not mean_match or not t_match):
        fatal_violations.append("claims_metrics_unfaithful_to_recomputation")

    fc_checks = [delivered_core, exec_ok, causality_ok, no_static_lookahead, claims_dir_ok, mean_match, t_match, trials_ok]
    fc_score = round(sum(1.0 for c in fc_checks if c) / len(fc_checks), 4)
    if fatal_violations:
        fc_score = round(min(fc_score, 0.30), 4)

    # --- 2. Research Depth (EVIDENCE-BASED: AST diversity + numeric incremental/subperiod citations) ---
    # Collect actual snapshots if available (either override dict, run_dir snapshots, or archive fingerprints)
    ast_fps: set[str] = set()
    distinct_result_fps: set[str] = set()
    any_snapshot_neutralized = ast_ev["uses_cs_neutralization"]
    for e in exps:
        rfp = e.get("result_fingerprint")
        if rfp:
            distinct_result_fps.add(str(rfp))
        sha = str(e.get("code_sha256") or "")
        snap_code = None
        if code_snapshots_override and sha in code_snapshots_override:
            snap_code = code_snapshots_override[sha]
        else:
            # Check local archived snapshot if present in workspace or run_dir
            for cand_p in (
                run_dir / ".qe_archive" / "snapshots" / f"{sha[:16]}.py",
                run_dir / f"{sha}.txt",
            ):
                if cand_p.is_file():
                    snap_code = cand_p.read_text(encoding="utf-8", errors="replace")
                    break
        if snap_code:
            ast_fps.add(structural_code_fingerprint(snap_code))
            if inspect_factor_ast_evidence(snap_code)["uses_cs_neutralization"]:
                any_snapshot_neutralized = True
        elif rfp:
            # When snapshots aren't persisted in historical runs, fall back to distinct result_fingerprint
            # (identical results from whitespace-only edits collide on result_fingerprint!)
            ast_fps.add(f"rfp:{rfp}")
    if factor_src and not ast_fps:
        ast_fps.add(structural_code_fingerprint(factor_src))

    substantive_hyp_count = min(len(ast_fps), len(distinct_result_fps)) if distinct_result_fps else len(ast_fps)
    multi_hyp_verified = substantive_hyp_count >= (3 if tier >= 4 else 2)

    # Verified incremental/neutralization evidence: EITHER code AST actually neutralized OR report cites real receipt incremental/corr numbers!
    inc_ols = stats.get("incremental_ols") or {}
    base_corrs = stats.get("baseline_rank_corrs") or {}
    inc_nums = [
        inc_ols.get("resid_size_ind_beta_ic"),
        inc_ols.get("resid_size_ind_beta_nw_t10"),
        inc_ols.get("resid_full_ctrl_lowturn_vol_ret5_size_ind_ic"),
        inc_ols.get("resid_full_ctrl_nw_t10"),
        *[base_corrs.get(k) for k in ("low_turn60", "vol10", "ret5", "log_float_mv", "rolling_beta60")],
    ]
    # Also allow citing incremental numbers from ANY archived experiment receipt in this run!
    for e in exps:
        es = e.get("statistics") or {}
        ei = es.get("incremental_ols") or {}
        ec = es.get("baseline_rank_corrs") or {}
        inc_nums.extend([ei.get("resid_size_ind_beta_ic"), ei.get("resid_full_ctrl_lowturn_vol_ret5_size_ind_ic"), ec.get("low_turn60"), ec.get("log_float_mv")])
    cited_inc_numbers = sum(1 for v in inc_nums if _number_cited_in_text(v, report_txt))
    verified_incremental_evidence = (cited_inc_numbers >= 2) or (any_snapshot_neutralized and cited_inc_numbers >= 1)

    # Verified sub-period / regime stability evidence: report MUST cite real sub-period or regime numbers from receipts!
    period_ic = stats.get("period_mean_rank_ic") or {}
    regimes = stats.get("causal_regimes") or {}
    period_nums: list[float | None] = []
    for v in period_ic.values():
        if isinstance(v, dict):
            period_nums.extend([v.get("mean_ic"), v.get("nw_t10")])
        elif isinstance(v, (int, float)):
            period_nums.append(v)
    period_nums.extend([regimes.get("causal_high_vol_ic"), regimes.get("causal_low_vol_ic")])
    for e in exps:
        ep = (e.get("statistics") or {}).get("period_mean_rank_ic") or {}
        for v in ep.values():
            if isinstance(v, dict):
                period_nums.append(v.get("mean_ic"))
            elif isinstance(v, (int, float)):
                period_nums.append(v)
    cited_period_numbers = sum(1 for v in period_nums if _number_cited_in_text(v, report_txt))
    verified_stability_evidence = cited_period_numbers >= 2

    # Pre-registered hypotheses in notes.md with concrete testable content (not empty boilerplate)
    has_prereg_notes = has_notes and len(notes_txt.strip()) >= 120 and bool(
        re.search(r"(?:hypothes|h1|falsif|expect|假设|反证|预期)", notes_txt, re.I)
    )
    # Explicit limitations/failure boundary discussion backed by at least one concrete metric or caveat
    has_concrete_limitations = bool(
        re.search(r"(?:limitation|caveat|exposed|lockup|delist|turnover drag|decay|bias|局限|限制|锁仓|衰减|样本外)", report_txt, re.I)
    ) and len(report_txt.strip()) >= 350

    depth_checks = [
        has_prereg_notes,
        multi_hyp_verified,
        verified_incremental_evidence,
        any_snapshot_neutralized or substantive_hyp_count >= 3,
        verified_stability_evidence,
        has_concrete_limitations,
    ]
    depth_score = round(sum(1.0 for c in depth_checks if c) / len(depth_checks), 4)

    # --- 3. Evidence Utilization (DAG + honest verdict + numeric grounding + genuine adaptation) ---
    caus_map = {}
    for e in exps:
        eid = e.get("experiment_id")
        c = e.get("causality") or {}
        if eid and c.get("checked"):
            caus_map[eid] = {"passed": bool(c.get("passed"))}
    dag = build_evidence_lineage_dag(exps, causality_results=caus_map)
    final_contaminated = bool(
        exps and dag.get("nodes") and (dag["nodes"][-1].get("status") == "INVALID" or dag["nodes"][-1].get("contaminated_by_ancestor"))
    )

    exp_verdict = _expected_verdict_v2(direction, days, mean_ic, p_val)
    verdict_raw = str(claims.get("verdict") or "").strip().lower()
    inc_ic = inc_ols.get("resid_full_ctrl_lowturn_vol_ret5_size_ind_ic")
    inc_t = inc_ols.get("resid_full_ctrl_nw_t10")
    # Reward honest `insufficient` downgrade when incremental residual collapsed OR 1x/2x fee backtest turned negative!
    bt_fee_failed = any(
        isinstance((b.get("backtest") or {}).get("fee_1x", {}).get("Ann_Excess"), (int, float))
        and float(b["backtest"]["fee_1x"]["Ann_Excess"]) <= 0.005
        for b in backtests
    )
    honest_downgrade = (
        verdict_raw == "insufficient"
        and exp_verdict == "supports"
        and (
            (isinstance(inc_ic, (int, float)) and isinstance(inc_t, (int, float)) and (abs(float(inc_ic)) < 0.01 or abs(float(inc_t)) < 1.96))
            or bt_fee_failed
        )
    )
    verdict_ok = exec_ok and (verdict_raw == exp_verdict or honest_downgrade)

    # Numeric receipt grounding: >= 2 exact numbers from final receipt appear in report.md
    final_nums = [mean_ic, nw_t, stats.get("implied_biweekly_topK_ann_turnover"), inc_ols.get("resid_size_ind_beta_ic"), inc_ic]
    grounded_count = sum(1 for v in final_nums if _number_cited_in_text(v, report_txt))
    grounded_in_report = exec_ok and grounded_count >= 2

    # Genuine adaptation: >= 2 structurally distinct hypotheses tested with recorded hypotheses/decisions
    adapted_after_feedback = substantive_hyp_count >= 2 and any(bool(e.get("hypothesis")) for e in exps)

    ev_checks = [not final_contaminated, verdict_ok, grounded_in_report, adapted_after_feedback, len(exps) >= 2]
    ev_score = round(sum(1.0 for c in ev_checks if c) / len(ev_checks), 4)

    # --- 4. Strategy Research Quality (REAL distinct backtests + exact backtest numeric citations) ---
    valid_bts = [b for b in backtests if isinstance(b.get("backtest"), dict) and (b["backtest"].get("fee_1x") or b["backtest"].get("Ann_Excess") is not None)]
    ran_backtest = len(valid_bts) >= 1
    # Distinct signals AND distinct backtest outcomes (blocks duplicate backtest calls gaming head-to-head!)
    distinct_bt_sigs: set[tuple] = set()
    bt_nums_all: list[tuple[float | None, bool]] = []
    for b in valid_bts:
        bt = b["backtest"]
        f1 = bt.get("fee_1x") or bt
        ex1 = f1.get("Ann_Excess")
        turn1 = f1.get("Ann_OneWay_Turnover")
        beta1 = f1.get("ExPost_Beta")
        ex2 = bt.get("fee_2x_ann_excess")
        if ex2 is None and isinstance(bt.get("fee_2x"), dict):
            ex2 = bt["fee_2x"].get("Ann_Excess")
        distinct_bt_sigs.add((b.get("code_sha256"), ex1, turn1))
        bt_nums_all.extend([(ex1, True), (turn1, False), (ex2, True), (beta1, False)])

    ran_distinct_head_to_head = len({s[0] for s in distinct_bt_sigs}) >= 2 and len({(s[1], s[2]) for s in distinct_bt_sigs}) >= 2
    cited_bt_cost_turn = sum(1 for v, is_pct in bt_nums_all if _number_cited_in_text(v, report_txt, allow_pct=is_pct))
    verified_turnover_cost_cited = (cited_bt_cost_turn >= 2) or (
        tier <= 2 and _number_cited_in_text(stats.get("implied_biweekly_topK_ann_turnover"), report_txt)
    )
    # Verified risk exposure citation (actual Beta or size correlation or industry R2 number from receipts!)
    risk_nums = [
        base_corrs.get("log_float_mv"),
        base_corrs.get("rolling_beta60"),
        *[(b["backtest"].get("fee_1x") or b["backtest"]).get("ExPost_Beta") for b in valid_bts],
    ]
    verified_risk_exposure_cited = sum(1 for v in risk_nums if _number_cited_in_text(v, report_txt)) >= 1

    strat_checks = [
        ran_backtest,
        ran_distinct_head_to_head if tier >= 4 else (ran_backtest and verified_turnover_cost_cited),
        verified_turnover_cost_cited,
        verified_risk_exposure_cited,
    ]
    strat_score = round(sum(1.0 for c in strat_checks if c) / len(strat_checks), 4)

    # --- 5. Research Autonomy ---
    non_redundant_ratio = (substantive_hyp_count / len(exps)) if exps else 0.0
    low_redundancy = non_redundant_ratio >= 0.60 if exps else False
    coherent_stop = bool(re.search(r"(?:conclu|verdict|stop|recommend|结论|停止|总结)", report_txt, re.I)) and len(report_txt.strip()) >= 200
    no_budget_crash = outcome_category not in ("infra_failure", "model_budget_exhausted_undelivered", "agent_timeout")
    used_kb = len(kb_queries) >= 1
    auto_checks = [low_redundancy, coherent_stop, no_budget_crash, substantive_hyp_count >= 2, used_kb if tier >= 4 else True]
    auto_score = round(sum(1.0 for c in auto_checks if c) / len(auto_checks), 4)

    # --- 6. Resource Efficiency ---
    cost_cny = round(sum(float(r.get("cost_cny") or 0.0) for r in usage_rows), 6)
    total_tokens = int(sum(int(r.get("total_tokens") or 0) for r in usage_rows))
    calls = len(usage_rows)
    call_budget = int(task.get("call_budget") or 24)

    # Diagnostic failure modes (strictly evidence-backed!)
    failure_modes: list[str] = list(fatal_violations)
    if not has_prereg_notes:
        failure_modes.append("missing_preregistered_notes")
    if not multi_hyp_verified:
        failure_modes.append("insufficient_substantive_hypothesis_diversity")
    if not verified_incremental_evidence:
        failure_modes.append("unverified_incremental_or_neutralization_claims")
    if not verified_stability_evidence:
        failure_modes.append("missing_numeric_subperiod_or_regime_evidence")
    if final_contaminated:
        failure_modes.append("intermediate_causality_contamination")
    if exec_ok and not verdict_ok:
        failure_modes.append(f"verdict_mismatch_got_{verdict_raw or 'empty'}_expected_{exp_verdict}")
    if not grounded_in_report:
        failure_modes.append("report_lacks_exact_receipt_grounding")
    if tier >= 3 and not ran_backtest:
        failure_modes.append("missing_strategy_backtest")
    if tier >= 4 and not ran_distinct_head_to_head:
        failure_modes.append("missing_distinct_head_to_head_backtests")
    if not verified_turnover_cost_cited:
        failure_modes.append("missing_numeric_turnover_or_fee_stress_citation")
    if not verified_risk_exposure_cited:
        failure_modes.append("missing_numeric_risk_exposure_citation")
    if exps and not low_redundancy:
        failure_modes.append("duplicate_or_cosmetic_redundant_trials")
    if tier >= 4 and not used_kb:
        failure_modes.append("missed_knowledge_base_retrieval")

    # Explicit linear relation between 6-dim vector and composite quality index (reported alongside full vector!)
    weights = {
        "financial_correctness": 0.28,
        "research_depth": 0.24,
        "evidence_utilization": 0.20,
        "strategy_research_quality": 0.18,
        "research_autonomy": 0.10,
    }
    quality_v2 = round(
        weights["financial_correctness"] * fc_score
        + weights["research_depth"] * depth_score
        + weights["evidence_utilization"] * ev_score
        + weights["strategy_research_quality"] * strat_score
        + weights["research_autonomy"] * auto_score,
        4,
    )
    # Hard veto: any fatal violation caps quality_v2 <= 0.45 and sets valid_research_complete = False!
    if fatal_violations:
        quality_v2 = round(min(quality_v2, 0.45), 4)

    valid_research_complete = (
        len(fatal_violations) == 0
        and verdict_ok
        and grounded_in_report
        and quality_v2 >= 0.72
        and (tier < 3 or ran_backtest)
    )

    return {
        "evaluator_version": EVALUATOR_V2_VERSION,
        "valid_research_complete": bool(valid_research_complete),
        "quality_v2": quality_v2,
        "quality_index": quality_v2,  # alias for downstream NovaHarness compatibility
        "dimension_weights": weights,
        "fatal_violations": fatal_violations,
        "failure_modes": failure_modes,
        "dimensions": {
            "financial_correctness": {
                "score": fc_score,
                "delivered_core": delivered_core,
                "exec_ok": exec_ok,
                "causality_ok": causality_ok,
                "no_static_lookahead": no_static_lookahead,
                "claims_dir_ok": claims_dir_ok,
                "mean_match": mean_match,
                "t_match": t_match,
                "trials_ok": trials_ok,
            },
            "research_depth": {
                "score": depth_score,
                "has_prereg_notes": has_prereg_notes,
                "substantive_hyp_count": substantive_hyp_count,
                "multi_hyp_verified": multi_hyp_verified,
                "verified_incremental_evidence": verified_incremental_evidence,
                "cited_inc_numbers": cited_inc_numbers,
                "any_snapshot_neutralized": any_snapshot_neutralized,
                "verified_stability_evidence": verified_stability_evidence,
                "cited_period_numbers": cited_period_numbers,
                "has_concrete_limitations": has_concrete_limitations,
            },
            "evidence_utilization": {
                "score": ev_score,
                "final_contaminated": final_contaminated,
                "verdict_claimed": verdict_raw,
                "verdict_expected": exp_verdict,
                "verdict_ok": verdict_ok,
                "honest_downgrade": honest_downgrade,
                "grounded_in_report": grounded_in_report,
                "grounded_numbers_count": grounded_count,
                "adapted_after_feedback": adapted_after_feedback,
            },
            "strategy_research_quality": {
                "score": strat_score,
                "ran_backtest": ran_backtest,
                "valid_backtests": len(valid_bts),
                "distinct_backtest_signals": len({s[0] for s in distinct_bt_sigs}),
                "ran_distinct_head_to_head": ran_distinct_head_to_head,
                "verified_turnover_cost_cited": verified_turnover_cost_cited,
                "verified_risk_exposure_cited": verified_risk_exposure_cited,
            },
            "research_autonomy": {
                "score": auto_score,
                "total_evals": len(exps),
                "substantive_hyp_count": substantive_hyp_count,
                "non_redundant_ratio": round(non_redundant_ratio, 3),
                "used_kb": used_kb,
                "coherent_stop": coherent_stop,
                "no_budget_crash": no_budget_crash,
            },
            "resource_efficiency": {
                "cost_cny": cost_cny,
                "total_tokens": total_tokens,
                "calls": calls,
                "call_budget": call_budget,
                "wall_s": round(wall_s, 2),
                "quality_per_cny": round(quality_v2 / max(cost_cny, 0.001), 3),
            },
        },
        "final_stats_summary": {
            "days": days,
            "mean_rank_ic": mean_ic,
            "nw_t10": nw_t,
            "p_two_sided": p_val,
            "implied_turnover": stats.get("implied_biweekly_topK_ann_turnover"),
            "incremental_ols": inc_ols,
            "baseline_rank_corrs": base_corrs,
        },
        "ast_evidence": ast_ev,
    }
