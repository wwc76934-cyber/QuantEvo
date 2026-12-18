"""P05-F Independent Control-Plane Task Acceptance & 4-Dimension Evaluator (P2 + Section 2 Fixes #3 & #4).

Strictly enforces:
1. `report_available` (file exists) != `accepted_valid` (verified research completion)!
2. Integrates `quantevo.p05e.audit.comparison()` directly into live task acceptance using
   control-plane verified receipts + AST code metadata (NEVER trusting agent self-claims!).
3. Distinguishes signal residualization vs portfolio-level risk neutrality.
4. Enforces strict `run_mode` separation — NEVER mixes `autonomous_model_run`,
   `operator_assisted_run`, `scripted_replay`, and `deterministic_research_pipeline`.
5. Marks open-ended financial semantic quality explicitly as `pending_independent_blind_review`
   rather than fabricating automatic scores.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Any

from quantevo.p04c.receipts import verify_receipt
from quantevo.p05c.evaluator_v2 import inspect_factor_ast_evidence, structural_code_fingerprint as _ast_structural_fingerprint
from quantevo.p05d.evidence import fields
from quantevo.p05e.audit import comparison as audit_comparison

from . import RUN_MODES, digest, fingerprint, read, save


def _extract_code_design_descriptor(code_text: str, rec: dict[str, Any]) -> dict[str, Any]:
    """Derive normalized comparison descriptor strictly from verified Python AST + signed receipt."""
    ast_info = inspect_factor_ast_evidence(code_text)
    struct_fp = _ast_structural_fingerprint(code_text)

    # Extract rolling window integers from `.rolling(N` calls (sorted tuple)
    wins = sorted({int(m) for m in re.findall(r"\.rolling\(\s*(\d+)", code_text)})
    # Extract control variables used inside factor code
    controls: set[str] = set()
    if "industry_id" in code_text:
        controls.add("industry")
    if "float_mv" in code_text:
        controls.add("size")
    if "beta" in code_text.lower():
        controls.add("beta")
    if "amount" in code_text and ("log" in code_text or "resid" in code_text or "neutral" in code_text):
        controls.add("liquidity")

    # Strip rolling window & min_periods literals so scripts differing ONLY in rolling window share `base_signal_fp`
    window_agnostic_src = re.sub(r"\.rolling\(\s*\d+(?:\s*,\s*min_periods\s*=\s*\d+)?", ".rolling(W", code_text)
    base_signal_fp = _ast_structural_fingerprint(window_agnostic_src)

    is_bt = rec.get("receipt_kind") == "strategy_backtest"
    return {
        "authenticated": True,
        "prefix_pass": bool((rec.get("causality") or {}).get("passed", True)) if not is_bt else True,
        "panel": str(rec.get("panel_sha256") or "real_16y")[:16],
        "dates": "2010-2025" if not is_bt else "2017-2025",
        "pool": "dynamic_csi500",
        "label": "fwd5d" if not is_bt else "biweekly_top50",
        "cost": 1 if is_bt else 0,
        "strategy": "ts_csnet_v2_top50" if is_bt else "rank_ic",
        "signal": base_signal_fp,
        "exact_signal_fp": struct_fp,
        "window": tuple(wins) if wins else (0,),
        "controls": sorted(controls),
        "ast_neutralized": bool(ast_info.get("uses_neutralization")),
        "lookahead_smells": list(ast_info.get("lookahead_smells") or []),
    }


def validate_session_comparisons(verified_receipts: list[dict[str, Any]]) -> dict[str, Any]:
    """Run `quantevo.p05e.audit.comparison()` across verified evaluate/backtest experiments.

    Detects:
    - Valid matched single-variable comparisons (smoothing / increment / components)
    - Confounded multi-variable changes (e.g., changing BOTH signal and window/controls at once!)
    - Non-nested control comparisons
    """
    evals = [r for r in verified_receipts if r["kind"] == "factor_evaluation" and r["verified"]]
    if len(evals) < 2:
        return {
            "checked_pairs": 0,
            "matched_pairs": [],
            "confounded_pairs": [],
            "not_nested_pairs": [],
            "has_valid_matched_comparison": False,
            "has_confounded_only": False,
        }

    matched: list[dict[str, Any]] = []
    confounded: list[dict[str, Any]] = []
    not_nested: list[dict[str, Any]] = []

    for i in range(len(evals)):
        for j in range(i + 1, len(evals)):
            a, b = evals[i], evals[j]
            da, db = a["descriptor"], b["descriptor"]
            if da["exact_signal_fp"] == db["exact_signal_fp"]:
                continue  # identical AST duplicate, not a comparison
            # Try each valid single-variable comparison kind via P05-E's audited `comparison()`
            pair_verdicts = {}
            for kind in ("smoothing", "increment", "components"):
                v_ab = audit_comparison(kind, da, db)
                v_ba = audit_comparison(kind, db, da)
                if "matched" in (v_ab, v_ba):
                    pair_verdicts[kind] = "matched"
                elif "not_nested" in (v_ab, v_ba):
                    pair_verdicts[kind] = "not_nested"
                else:
                    pair_verdicts[kind] = v_ab
            if "matched" in pair_verdicts.values():
                win_kind = next(k for k, v in pair_verdicts.items() if v == "matched")
                matched.append({"left": a["experiment"], "right": b["experiment"], "kind": win_kind})
            elif "not_nested" in pair_verdicts.values():
                not_nested.append({"left": a["experiment"], "right": b["experiment"], "verdicts": pair_verdicts})
            else:
                confounded.append({
                    "left": a["experiment"],
                    "right": b["experiment"],
                    "diffs": sorted(k for k in ("signal", "window", "controls") if da[k] != db[k]),
                    "verdicts": pair_verdicts,
                })

    return {
        "checked_pairs": len(matched) + len(confounded) + len(not_nested),
        "matched_pairs": matched,
        "confounded_pairs": confounded,
        "not_nested_pairs": not_nested,
        "has_valid_matched_comparison": len(matched) >= 1,
        "has_confounded_only": len(matched) == 0 and (len(confounded) + len(not_nested)) > 0,
    }


def _check_report_numeric_grounding(report_text: str, verified_receipts: list[dict[str, Any]]) -> dict[str, Any]:
    """Verify that `report.md` cites real numbers originating from signed receipts (not empty buzzwords)."""
    if not report_text.strip():
        return {"grounded": False, "matched_metrics": [], "total_candidate_metrics": 0, "citation_rate": 0.0}
    matched: list[str] = []
    candidates = 0
    for r in verified_receipts:
        if not r["verified"]:
            continue
        for k, v in (r.get("metrics") or {}).items():
            if not isinstance(v, (int, float)):
                continue
            candidates += 1
            # Match either raw value (e.g. -0.0339 / 0.0423) or percentage form (e.g. -12.31% / 6.55%)
            pats = {f"{v:.4f}", f"{v:.3f}", f"{v:.2f}", f"{v * 100:.2f}%", f"{v * 100:.1f}%"}
            if any(p in report_text for p in pats):
                matched.append(f"{r['experiment']}.{k}={v}")
    rate = round(len(matched) / max(candidates, 1), 4)
    return {
        "grounded": len(matched) >= 2,
        "matched_metrics": matched[:16],
        "total_candidate_metrics": candidates,
        "citation_rate": rate,
    }


def evaluate_session_acceptance(root: Path, *, task_spec: dict[str, Any] | None = None) -> dict[str, Any]:
    """Independently grade a P05-F research session strictly from control-plane receipts & code."""
    root = Path(root)
    state = read(root / "state.json")
    run_mode = state.get("run_mode")
    if run_mode not in RUN_MODES:
        raise ValueError(f"Invalid or missing run_mode in state.json: {run_mode!r}")

    key = (root / "key").read_bytes()
    ws = root / "workspace"
    report_path = ws / "report.md"
    notes_path = ws / "notes.md"
    factor_path = ws / "factor.py"
    claims_path = ws / "claims.json"

    report_text = report_path.read_text(encoding="utf-8", errors="replace") if report_path.is_file() else ""
    notes_text = notes_path.read_text(encoding="utf-8", errors="replace") if notes_path.is_file() else ""

    # 1. Cryptographically re-verify EVERY receipt issued by control plane
    verified_rows: list[dict[str, Any]] = []
    fatal_violations: list[str] = []
    deficiencies: list[str] = []
    seen_ast_fps: list[str] = []
    tool_failures = 0
    tool_recoveries = 0
    last_failed = False

    for item in state.get("tools", []):
        exp = item["experiment"]
        rec_p = root / "receipts" / f"{exp}.json"
        code_p = root / "receipts" / f"{exp}.py"
        if not rec_p.is_file() or not code_p.is_file():
            fatal_violations.append(f"missing_control_receipt_or_code:{exp}")
            continue
        rec = read(rec_p)
        code_txt = code_p.read_text(encoding="utf-8", errors="replace")
        # Ignore TTL on post-hoc offline audit (since we check signature, run_id, source fingerprint & code hash)
        ok_sig, sig_reason = verify_receipt(
            rec,
            key,
            expected_run_id=state["run"],
            expected_task_id=state.get("task_id", "open"),
            now=float(rec.get("expires_at", 0)) - 1.0,
        )
        ok_hash = (
            fingerprint(rec) == item.get("source")
            and digest(code_p) == item.get("code")
            and digest(code_p).startswith(str(rec.get("factor_code_sha256") or ""))
        )
        if not ok_sig or not ok_hash:
            fatal_violations.append(f"receipt_integrity_failed:{exp}:{sig_reason}")
            continue

        if rec.get("status") != "ok":
            tool_failures += 1
            last_failed = True
            verified_rows.append({"experiment": exp, "kind": rec.get("receipt_kind"), "verified": False, "status": rec.get("status")})
            continue
        if last_failed:
            tool_recoveries += 1
            last_failed = False

        ast_info = inspect_factor_ast_evidence(code_txt)
        if not ast_info["parse_ok"] or ast_info["lookahead_smells"]:
            fatal_violations.append(f"static_lookahead_or_parse_error:{exp}:{ast_info['lookahead_smells']}")
        if item["name"] == "/evaluate" and (rec.get("causality") or {}).get("passed") is not True:
            fatal_violations.append(f"prefix_causality_failed:{exp}")

        desc = _extract_code_design_descriptor(code_txt, rec)
        if item["name"] == "/evaluate":
            seen_ast_fps.append(desc["exact_signal_fp"])
        verified_rows.append({
            "experiment": exp,
            "tool": item["name"],
            "kind": rec.get("receipt_kind"),
            "verified": True,
            "status": "ok",
            "code_sha256": item["code"],
            "query_index": item.get("query_index"),
            "metrics": fields(rec, rec),
            "descriptor": desc,
        })

    # 2. Check core verified artifacts (NEVER trusting file presence alone!)
    ok_evals = [r for r in verified_rows if r["verified"] and r["kind"] == "factor_evaluation"]
    ok_bts = [r for r in verified_rows if r["verified"] and r["kind"] == "strategy_backtest"]
    if not ok_evals:
        deficiencies.append("no_verified_factor_evaluation")
    if not ok_bts:
        deficiencies.append("no_verified_strategy_backtest")
    if len(report_text.strip()) < 150:
        deficiencies.append("report_missing_or_trivial_placeholder")
    if len(notes_text.strip()) < 40:
        deficiencies.append("missing_preregistered_notes")
    if not factor_path.is_file():
        deficiencies.append("missing_final_factor_py")

    # 3. Integrate P05-E financial comparison validity directly into acceptance (Section 2 Fix #4!)
    comp_audit = validate_session_comparisons(verified_rows)
    if comp_audit["has_confounded_only"]:
        deficiencies.append("confounded_multi_variable_comparison_detected")
    if task_spec and task_spec.get("kind") == "mechanism_attribution" and not comp_audit["has_valid_matched_comparison"]:
        deficiencies.append("mechanism_task_lacks_matched_single_variable_comparison")

    # 4. Exact report numeric grounding + residualization vs portfolio risk-neutrality distinction
    grounding = _check_report_numeric_grounding(report_text, verified_rows)
    if not grounding["grounded"]:
        deficiencies.append("report_lacks_verified_receipt_numbers")

    distinguishes_resid_vs_portfolio = bool(
        re.search(r"残差|residual", report_text, re.I) and re.search(r"持仓|暴露|exposure|beta", report_text, re.I)
    )
    if task_spec and task_spec.get("kind") == "mechanism_attribution" and not distinguishes_resid_vs_portfolio:
        deficiencies.append("missing_signal_residual_vs_portfolio_exposure_distinction")

    # 5. Check parent claims.json consistency if claims.json exists (never trust blindly!)
    claims_mismatch: list[str] = []
    if claims_path.is_file():
        try:
            cl = read(claims_path)
            if isinstance(cl, dict) and isinstance(cl.get("claims"), list):
                rec_by_exp = {r["experiment"]: r for r in verified_rows if r["verified"]}
                for row in cl["claims"]:
                    if isinstance(row, list) and len(row) == 3:
                        e_id, m_k, val = row
                        actual = (rec_by_exp.get(e_id, {}).get("metrics") or {}).get(m_k)
                        if actual is None or abs(float(actual) - float(val)) > 1e-4:
                            claims_mismatch.append(f"{e_id}.{m_k}:claimed={val},actual={actual}")
        except Exception as exc:
            claims_mismatch.append(f"claims_parse_error:{exc}")
    if claims_mismatch:
        fatal_violations.append("claims_contradict_verified_receipts")

    # 6. Engineering efficiency metrics (Dimension C)
    total_evals = len(seen_ast_fps)
    unique_evals = len(set(seen_ast_fps))
    dup_ratio = round((total_evals - unique_evals) / max(total_evals, 1), 4)
    delivery_events = state.get("delivery", [])
    delivered_summary_count = sum(len(d.get("summaries") or []) for d in delivery_events)

    # 7. Final independent acceptance verdict (strictly distinct from `report_available`!)
    if fatal_violations:
        acceptance_status = "rejected_fatal"
        valid_complete = False
    elif state.get("status") not in ("report_available", "completed"):
        acceptance_status = "incomplete"
        valid_complete = False
    elif deficiencies:
        acceptance_status = "completed_unverified_or_deficient"
        valid_complete = False
    else:
        acceptance_status = "accepted_valid"
        valid_complete = True

    result = {
        "run_id": state["run"],
        "run_mode": run_mode,
        "arm": state.get("arm"),
        "task_id": state.get("task_id", "open"),
        "process_status": state.get("status"),
        "report_file_exists": report_path.is_file(),
        "acceptance_status": acceptance_status,
        "valid_complete": valid_complete,
        "fatal_violations": fatal_violations,
        "deficiencies": deficiencies,
        "claims_mismatch": claims_mismatch,
        "dimensions": {
            "A_autonomy": {
                "unattended_model_driven": run_mode == "autonomous_model_run",
                "effective_iterations": unique_evals,
                "tool_failures": tool_failures,
                "tool_recoveries": tool_recoveries,
                "plan_and_hypothesis_quality": "pending_independent_blind_review",
            },
            "B_financial_correctness": {
                "all_prefix_causality_passed": not any("prefix_causality_failed" in v for v in fatal_violations),
                "all_ast_no_lookahead": not any("static_lookahead" in v for v in fatal_violations),
                "matched_comparisons": comp_audit,
                "distinguishes_residual_vs_portfolio_exposure": distinguishes_resid_vs_portfolio,
                "economic_plausibility": "pending_independent_blind_review",
            },
            "C_engineering_efficiency": {
                "calls": int(state.get("calls", 0)),
                "call_limit": int(state.get("limit", 24)),
                "effective_experiments": unique_evals,
                "total_evaluate_calls": total_evals,
                "duplicate_compute_ratio": dup_ratio,
                "backtest_calls": len(ok_bts),
                "evidence_summaries_delivered": delivered_summary_count,
                "report_citation_rate": grounding["citation_rate"],
                "elapsed_wall_s": float(state.get("elapsed", 0.0)),
                "model_wait_s": float(state.get("model_wait_s", 0.0)),
                "tool_compute_s": round(sum(float(t.get("seconds", 0.0)) for t in state.get("tools", [])), 3),
                "cost_cny": float(state.get("cny", 0.0)),
            },
            "D_research_assets": {
                "has_reproducible_code": factor_path.is_file(),
                "has_preregistered_notes": len(notes_text.strip()) >= 40,
                "verified_receipt_count": len(ok_evals) + len(ok_bts),
                "report_grounded": grounding["grounded"],
                "matched_report_metrics": grounding["matched_metrics"],
                "ready_for_verified_followup": len(ok_evals) + len(ok_bts) > 0 and not fatal_violations,
            },
        },
        "checkpoint_900s": read(root / "checkpoint_900s.json") if (root / "checkpoint_900s.json").is_file() else None,
    }
    save(root / "acceptance.json", result)
    return result


def assert_single_run_mode(records: list[dict[str, Any]], expected_mode: str) -> None:
    """Guard against mixing autonomous, assisted, replay, or deterministic runs in any aggregate table."""
    bad = [r.get("run_mode") for r in records if r.get("run_mode") != expected_mode]
    if bad:
        raise ValueError(f"Mixed run_modes forbidden! Expected {expected_mode!r}, found: {sorted(set(bad))}")
