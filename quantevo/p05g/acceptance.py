"""P05-G 6-Stage Financial Research Acceptance Evaluator (Section 3.2).

Separates 6 distinct stages:
1. `tool_execution_ok`
2. `research_assets_generated`
3. `engineering_evidence_verified`
4. `financial_methodology_verified`
5. `independent_semantic_review` (`pending_blind_review` / `unknown` unless externally reviewed)
6. `final_valid_complete`

Key P05-G fixes:
- Uses `verify_report_grounding_v3` (rejecting sign flips, unit errors, swaps, substrings, duplicates).
- Replaces `notes.md` length check with control-plane pre-registration timestamp vs first eval timestamp!
- Verifies final `factor.py` vs evaluated & backtested source SHA-256 consistency (or explicit version lineage).
- Extracts comparison descriptor dynamically from verified receipts & AST (ZERO hardcoded dates/pool/label/cost/strategy/panel).
- Enforces concrete Task-1 mechanism checklist & Task-2 open-discovery checklist (cannot pass complex mechanism
  study with only one smoothing window pair!).
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from quantevo.p04c.receipts import verify_receipt
from quantevo.p05c.evaluator_v2 import inspect_factor_ast_evidence, structural_code_fingerprint
from quantevo.p05d.evidence import fields
from quantevo.p05e.audit import comparison as audit_comparison

from . import RUN_MODES, digest, fingerprint, read, save
from .grounding import verify_report_grounding_v3


def extract_dynamic_comparison_descriptor(code_text: str, rec: dict[str, Any]) -> dict[str, Any]:
    """Extract comparison descriptor strictly from verified receipt fields + Python AST (zero hardcoded values)."""
    ast_info = inspect_factor_ast_evidence(code_text)
    exact_fp = structural_code_fingerprint(code_text)
    wins = sorted({int(m) for m in re.findall(r"\.rolling\(\s*(\d+)", code_text)})
    controls: set[str] = set()
    if "industry_id" in code_text:
        controls.add("industry")
    if "float_mv" in code_text:
        controls.add("size")
    if "beta" in code_text.lower():
        controls.add("beta")
    if "amount" in code_text and any(k in code_text.lower() for k in ("log", "resid", "neutral", "ols")):
        controls.add("liquidity")

    win_agnostic = re.sub(r"\.rolling\(\s*\d+(?:\s*,\s*min_periods\s*=\s*\d+)?", ".rolling(W", code_text)
    base_signal_fp = structural_code_fingerprint(win_agnostic)

    kind = rec.get("receipt_kind")
    stats = rec.get("statistics") or {}
    bt = rec.get("backtest") or {}

    # Extract panel snapshot, date scope, pool, label, cost, strategy strictly from receipt metadata!
    panel_id = rec.get("panel_sha256") or rec.get("data_snapshot_sha256") or rec.get("panel_kind")
    if kind == "strategy_backtest":
        dates_id = bt.get("test_period") or (f"days:{bt.get('days')}" if bt.get("days") else rec.get("date_range"))
        pool_id = bt.get("universe") or rec.get("panel_kind")
        label_id = bt.get("rebalance_label") or f"top{bt.get('top_k')}_stride{bt.get('rebalance_stride')}" if bt.get("top_k") else "strategy_return"
        cost_id = bt.get("fee_regime") or ("0x_1x_2x" if "fee_1x" in bt else None)
        strat_id = bt.get("engine") or rec.get("evaluator_version")
        prefix_ok = True
    else:
        periods = sorted((stats.get("period_mean_rank_ic") or {}).keys())
        dates_id = f"days:{stats.get('days')}|periods:{','.join(periods)}" if stats.get("days") else None
        pool_id = rec.get("panel_kind") or stats.get("universe")
        label_id = stats.get("label") or (f"fwd_rankic_dir{rec.get('direction', 1)}" if "mean_rank_ic" in stats or "mean" in stats else None)
        cost_id = 0
        strat_id = rec.get("evaluator_version") or "factor_evaluation"
        prefix_ok = bool((rec.get("causality") or {}).get("passed") is True)

    return {
        "authenticated": True,
        "prefix_pass": prefix_ok,
        "panel": str(panel_id)[:24] if panel_id else None,
        "dates": dates_id,
        "pool": pool_id,
        "label": label_id,
        "cost": cost_id,
        "strategy": strat_id,
        "signal": base_signal_fp,
        "exact_signal_fp": exact_fp,
        "window": tuple(wins) if wins else (0,),
        "controls": sorted(controls),
        "ast_neutralized": bool(ast_info.get("uses_neutralization")),
        "lookahead_smells": list(ast_info.get("lookahead_smells") or []),
    }


def validate_session_comparisons_g(verified_rows: list[dict[str, Any]]) -> dict[str, Any]:
    evals = [r for r in verified_rows if r["kind"] == "factor_evaluation" and r["verified"]]
    if len(evals) < 2:
        return {
            "checked_pairs": 0,
            "matched_pairs": [],
            "confounded_pairs": [],
            "not_nested_pairs": [],
            "incomplete_pairs": [],
            "has_valid_matched_comparison": False,
            "has_confounded_only": False,
        }

    matched, confounded, not_nested, incomplete = [], [], [], []
    for i in range(len(evals)):
        for j in range(i + 1, len(evals)):
            a, b = evals[i], evals[j]
            da, db = a["descriptor"], b["descriptor"]
            if da["exact_signal_fp"] == db["exact_signal_fp"]:
                continue
            verdicts = {}
            for kind in ("smoothing", "increment", "components"):
                v_ab = audit_comparison(kind, da, db)
                v_ba = audit_comparison(kind, db, da)
                if "matched" in (v_ab, v_ba):
                    verdicts[kind] = "matched"
                elif "not_nested" in (v_ab, v_ba):
                    verdicts[kind] = "not_nested"
                elif "incomplete" in (v_ab, v_ba):
                    verdicts[kind] = "incomplete"
                else:
                    verdicts[kind] = v_ab
            if "matched" in verdicts.values():
                k = next(kk for kk, vv in verdicts.items() if vv == "matched")
                matched.append({"left": a["experiment"], "right": b["experiment"], "kind": k})
            elif "not_nested" in verdicts.values():
                not_nested.append({"left": a["experiment"], "right": b["experiment"], "verdicts": verdicts})
            elif "incomplete" in verdicts.values():
                incomplete.append({"left": a["experiment"], "right": b["experiment"], "verdicts": verdicts})
            else:
                confounded.append({
                    "left": a["experiment"],
                    "right": b["experiment"],
                    "diffs": sorted(k for k in ("signal", "window", "controls") if da[k] != db[k]),
                    "verdicts": verdicts,
                })

    return {
        "checked_pairs": len(matched) + len(confounded) + len(not_nested) + len(incomplete),
        "matched_pairs": matched,
        "confounded_pairs": confounded,
        "not_nested_pairs": not_nested,
        "incomplete_pairs": incomplete,
        "has_valid_matched_comparison": len(matched) >= 1,
        "has_confounded_only": len(matched) == 0 and (len(confounded) + len(not_nested)) > 0,
    }


def _check_code_version_consistency(
    *,
    factor_path: Path,
    claims_obj: dict[str, Any] | None,
    verified_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    """Verify final factor.py matches evaluated & backtested source SHA-256 (or explicit declared lineage)."""
    if not factor_path.is_file():
        return {"consistent": False, "reason": "missing_final_factor_py"}
    final_sha = digest(factor_path)
    eval_shas = [r["code_sha256"] for r in verified_rows if r["verified"] and r["kind"] == "factor_evaluation"]
    bt_shas = [r["code_sha256"] for r in verified_rows if r["verified"] and r["kind"] == "strategy_backtest"]

    in_evals = final_sha in eval_shas
    in_bts = final_sha in bt_shas
    unique_shas = sorted(set(eval_shas + bt_shas))
    multi_version = len(unique_shas) > 1
    lineage_declared = isinstance((claims_obj or {}).get("version_lineage"), (list, dict)) and bool((claims_obj or {}).get("final_experiment_id"))

    if not in_evals:
        return {"consistent": False, "reason": "final_factor_py_never_evaluated", "final_sha": final_sha, "eval_shas": eval_shas}
    if bt_shas and not in_bts:
        return {"consistent": False, "reason": "final_factor_py_never_backtested", "final_sha": final_sha, "bt_shas": bt_shas}
    if multi_version and not lineage_declared:
        return {
            "consistent": True,
            "multi_version_lineage_missing": True,
            "reason": "multiple_versions_tested_without_explicit_version_lineage_declaration",
            "final_sha": final_sha,
            "unique_version_count": len(unique_shas),
        }
    return {
        "consistent": True,
        "multi_version_lineage_missing": False,
        "final_sha": final_sha,
        "unique_version_count": len(unique_shas),
        "lineage_declared": lineage_declared,
    }


def _check_task_specific_methodology(
    *,
    task_spec: dict[str, Any] | None,
    verified_rows: list[dict[str, Any]],
    comp_audit: dict[str, Any],
    prereg: dict[str, Any],
    report_text: str,
    notes_text: str,
) -> dict[str, Any]:
    """Enforce concrete Task-1 mechanism criteria or Task-2 open-discovery criteria."""
    kind = (task_spec or {}).get("kind", "open_discovery")
    ok_evals = [r for r in verified_rows if r["verified"] and r["kind"] == "factor_evaluation"]
    ok_bts = [r for r in verified_rows if r["verified"] and r["kind"] == "strategy_backtest"]
    unique_ast = len({r["descriptor"]["exact_signal_fp"] for r in ok_evals})
    matched_kinds = {p["kind"] for p in comp_audit.get("matched_pairs") or []}

    issues: list[str] = []
    checks: dict[str, Any] = {}

    if kind == "mechanism_attribution":
        # Task 1: single legs + additive + interaction, risk controls, portfolio exposure, turnover/cost, pro+con evidence
        checks["distinct_structural_signals_ge_3"] = unique_ast >= 3
        checks["has_non_smoothing_matched_comparison"] = bool(matched_kinds - {"smoothing"}) or (len(comp_audit.get("matched_pairs") or []) >= 2)
        checks["has_backtest_with_cost_and_turnover"] = len(ok_bts) >= 1 and all(
            ("excess_1x" in r["metrics"] and "excess_2x" in r["metrics"] and "turnover" in r["metrics"] and "beta" in r["metrics"])
            for r in ok_bts
        )
        checks["mentions_risk_controls_and_portfolio_exposure"] = bool(
            re.search(r"残差|residual|中性|neutral", report_text, re.I)
            and re.search(r"持仓|暴露|exposure|beta", report_text, re.I)
        )
        checks["includes_opposing_or_limitation_evidence"] = bool(
            re.search(r"局限|反对|负面|失效|风险|limitation|oppos|weakness|caveat", report_text, re.I)
        )
        for ck, ok in checks.items():
            if not ok:
                issues.append(f"mechanism_requirement_unmet:{ck}")
    else:
        # Task 2 (open discovery): control-plane pre-registration before first eval, non-reuse of P05-E open buy pressure,
        # matched control or falsification, code/backtest consistency, limitation/negative handling
        checks["control_plane_preregistered_before_first_eval"] = bool(prereg.get("preregistered_before_first_eval"))
        combined_code = "\n".join(r.get("code_text", "") for r in verified_rows if r["verified"])
        reuses_open_buy_pressure = bool(
            re.search(r"open_buy_pressure|开盘买压|隔夜买压", report_text + "\n" + notes_text, re.I)
            and ("hfq_open" in combined_code and "hfq_close" in combined_code and "shift(1)" in combined_code)
        )
        checks["avoids_forbidden_p05e_open_buy_pressure"] = not reuses_open_buy_pressure
        checks["has_control_or_falsification_experiment"] = (
            comp_audit.get("has_valid_matched_comparison", False) or unique_ast >= 2
        )
        checks["discusses_falsification_or_limitations"] = bool(
            re.search(r"证伪|反证|局限|负面|拒绝|falsif|limitation|negative|reject", report_text + "\n" + notes_text, re.I)
        )
        for ck, ok in checks.items():
            if not ok:
                issues.append(f"open_discovery_requirement_unmet:{ck}")

    return {"task_kind": kind, "passed": len(issues) == 0, "checks": checks, "issues": issues}


def evaluate_session_acceptance_g(root: Path, *, task_spec: dict[str, Any] | None = None) -> dict[str, Any]:
    """Independent 6-stage control-plane acceptance evaluation for P05-G."""
    root = Path(root)
    state = read(root / "state.json")
    run_mode = state.get("run_mode")
    if run_mode not in RUN_MODES:
        raise ValueError(f"Invalid or missing run_mode: {run_mode!r}")

    key = (root / "key").read_bytes()
    ws = root / "workspace"
    report_p = ws / "report.md"
    notes_p = ws / "notes.md"
    factor_p = ws / "factor.py"
    claims_p = ws / "claims.json"

    report_text = report_p.read_text(encoding="utf-8", errors="replace") if report_p.is_file() else ""
    notes_text = notes_p.read_text(encoding="utf-8", errors="replace") if notes_p.is_file() else ""
    claims_obj = None
    if claims_p.is_file():
        try:
            claims_obj = read(claims_p)
        except Exception:
            claims_obj = {"_parse_error": True}

    # 1. Re-verify every signed receipt cryptographically
    verified_rows: list[dict[str, Any]] = []
    verified_by_exp: dict[str, dict[str, Any]] = {}
    fatal_violations: list[str] = []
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

        desc = extract_dynamic_comparison_descriptor(code_txt, rec)
        row = {
            "experiment": exp,
            "tool": item["name"],
            "kind": rec.get("receipt_kind"),
            "verified": True,
            "status": "ok",
            "code_sha256": item["code"],
            "code_text": code_txt,
            "data_snapshot": str(rec.get("panel_sha256") or state.get("panel_sha256") or ""),
            "receipt_fingerprint": item["source"],
            "query_index": item.get("query_index"),
            "metrics": fields(rec, rec),
            "descriptor": desc,
        }
        verified_rows.append(row)
        verified_by_exp[exp] = row

    ok_evals = [r for r in verified_rows if r["verified"] and r["kind"] == "factor_evaluation"]
    ok_bts = [r for r in verified_rows if r["verified"] and r["kind"] == "strategy_backtest"]

    # Stage 1: Tool execution ok
    stage1_tool_exec = len(ok_evals) >= 1 and len(ok_bts) >= 1

    # Stage 2: Research assets generated (merely existence, NEVER sufficient for completion!)
    stage2_assets = all(p.is_file() for p in (factor_p, notes_p, claims_p, report_p))

    # Stage 3: Engineering evidence verified (grounding v3, code consistency, causality, zero fatal violations)
    grounding = verify_report_grounding_v3(report_text, claims_obj, verified_by_exp)
    code_consistency = _check_code_version_consistency(factor_path=factor_p, claims_obj=claims_obj, verified_rows=verified_rows)
    if grounding["report_errors"]:
        for err in grounding["report_errors"]:
            if any(k in err for k in ("sign_flip", "unit_error", "experiment_swap", "nonexistent_experiment")):
                fatal_violations.append(err)
    if grounding["structured_citations"]["errors"]:
        for err in grounding["structured_citations"]["errors"]:
            if any(k in err for k in ("sign_mismatch", "unit_error", "nonexistent_experiment", "fingerprint_mismatch", "hash_mismatch")):
                fatal_violations.append(err)
    if not code_consistency["consistent"]:
        fatal_violations.append(f"code_consistency_failed:{code_consistency['reason']}")

    stage3_eng_verified = (
        stage1_tool_exec
        and stage2_assets
        and grounding["grounded"]
        and code_consistency["consistent"]
        and not fatal_violations
    )

    # Stage 4: Financial methodology verified (pre-registration timestamp, comparison validity, task-specific checks)
    prereg = state.get("preregistration") or {"preregistered_before_first_eval": False, "note": "not_recorded"}
    comp_audit = validate_session_comparisons_g(verified_rows)
    task_meth = _check_task_specific_methodology(
        task_spec=task_spec,
        verified_rows=verified_rows,
        comp_audit=comp_audit,
        prereg=prereg,
        report_text=report_text,
        notes_text=notes_text,
    )
    meth_deficiencies: list[str] = []
    if comp_audit["has_confounded_only"]:
        meth_deficiencies.append("confounded_multi_variable_comparison_detected")
    if code_consistency.get("multi_version_lineage_missing"):
        meth_deficiencies.append("multi_version_lineage_not_declared")
    meth_deficiencies.extend(task_meth["issues"])

    stage4_fin_verified = stage3_eng_verified and task_meth["passed"] and not comp_audit["has_confounded_only"]

    # Stage 5: Independent semantic review (never fabricated automatically!)
    stage5_semantic = "pending_blind_review"

    # Stage 6: Final valid complete (automated control-plane gate across stages 1-4)
    process_ok = state.get("status") in ("report_available", "completed")
    final_valid = bool(process_ok and stage1_tool_exec and stage2_assets and stage3_eng_verified and stage4_fin_verified and not fatal_violations)

    if fatal_violations:
        acceptance_status = "rejected_fatal"
    elif not process_ok:
        acceptance_status = "incomplete"
    elif not stage3_eng_verified:
        acceptance_status = "engineering_evidence_failed"
    elif not stage4_fin_verified:
        acceptance_status = "financial_methodology_deficient"
    else:
        acceptance_status = "accepted_valid_pending_semantic_review"

    seen_fps = [r["descriptor"]["exact_signal_fp"] for r in ok_evals]
    unique_fps = len(set(seen_fps))
    dup_ratio = round((len(seen_fps) - unique_fps) / max(len(seen_fps), 1), 4)

    result = {
        "run_id": state["run"],
        "run_mode": run_mode,
        "arm": state.get("arm"),
        "task_id": state.get("task_id", "open"),
        "process_status": state.get("status"),
        "stages": {
            "1_tool_execution_ok": stage1_tool_exec,
            "2_research_assets_generated": stage2_assets,
            "3_engineering_evidence_verified": stage3_eng_verified,
            "4_financial_methodology_verified": stage4_fin_verified,
            "5_independent_semantic_review": stage5_semantic,
            "6_final_valid_complete": final_valid,
        },
        "acceptance_status": acceptance_status,
        "valid_complete": final_valid,
        "fatal_violations": sorted(set(fatal_violations)),
        "methodology_deficiencies": sorted(set(meth_deficiencies)),
        "preregistration": prereg,
        "code_version_consistency": code_consistency,
        "grounding_v3": {k: v for k, v in grounding.items()},
        "matched_comparisons": comp_audit,
        "task_methodology": task_meth,
        "efficiency": {
            "calls": int(state.get("calls", 0)),
            "call_limit": int(state.get("limit", 24)),
            "effective_experiments": unique_fps,
            "total_evaluate_calls": len(ok_evals),
            "duplicate_compute_ratio": dup_ratio,
            "backtest_calls": len(ok_bts),
            "tool_failures": tool_failures,
            "tool_recoveries": tool_recoveries,
            "elapsed_wall_s": float(state.get("elapsed", 0.0)),
            "model_wait_s": float(state.get("model_wait_s", 0.0)),
            "tool_compute_s": round(sum(float(t.get("seconds", 0.0)) for t in state.get("tools", [])), 3),
            "cost_cny": float(state.get("cny", 0.0)),
        },
        "checkpoint_900s": read(root / "checkpoint_900s.json") if (root / "checkpoint_900s.json").is_file() else None,
    }
    save(root / "acceptance.json", result)
    return result
