"""P05-G User-Facing QuantEvo CLI Workbench (`quantevo/p05g/cli.py`).

Uses ONE shared SQLite ledger (`default_shared_ledger_path()`) across probe, research, pilot,
resume, follow, and proposer. Strictly binds `egress_scope` and validates loopback URLs.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import secrets
import sys
from typing import Any

from . import load_cfg, read
from .autonomous import OpenAIChatDriverG, run_connectivity_probe
from .billing import SharedBillingLedgerG, UnlockPolicyG, default_shared_ledger_path, is_strict_loopback_endpoint, preflight_check_g
from .pilot import run_p2_pilot_g
from .runtime import export_research_bundle_g, prepare_followup_g, prepare_session_g, run_session_g, work_dir


def _policy_from_args(args: argparse.Namespace) -> UnlockPolicyG:
    return UnlockPolicyG(
        authorized_paid_cny=float(getattr(args, "authorize_paid_cny", 0.0) or 0.0),
        cost_control_confirmed=bool(getattr(args, "cost_control_confirmed", False)),
        egress_scope_confirmed=bool(getattr(args, "egress_scope_confirmed", False)),
        egress_scope=str(getattr(args, "egress_scope", "none") or "none"),
    )


def _add_unlock_flags(p: argparse.ArgumentParser) -> None:
    p.add_argument("--authorize-paid-cny", type=float, default=0.0)
    p.add_argument("--cost-control-confirmed", action="store_true")
    p.add_argument("--egress-scope-confirmed", action="store_true")
    p.add_argument("--egress-scope", choices=["none", "signed_aggregate_only", "synthetic_only"], default="none")
    p.add_argument("--endpoint", default="")


def main(argv: list[str] | None = None) -> int:
    cfg = load_cfg()
    ap = argparse.ArgumentParser(prog="quantevo", description="QuantEvo Autonomous Quantitative Research Workbench (P05-G)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_res = sub.add_parser("research")
    p_res.add_argument("question")
    p_res.add_argument("--name", default="")
    p_res.add_argument("--arm", choices=["B0", "B1", "S", "B3", "B2"], default="B1")
    p_res.add_argument("--candidate-dir", default="")
    p_res.add_argument("--mode", choices=["autonomous_cloud_model", "autonomous_local_model", "operator_assisted_run"], default="autonomous_cloud_model")
    p_res.add_argument("--model", default="")
    _add_unlock_flags(p_res)

    p_st = sub.add_parser("status")
    p_st.add_argument("name")

    p_rsm = sub.add_parser("resume")
    p_rsm.add_argument("name")
    _add_unlock_flags(p_rsm)

    p_rep = sub.add_parser("report")
    p_rep.add_argument("name")

    p_fol = sub.add_parser("follow")
    p_fol.add_argument("name")
    p_fol.add_argument("question")
    p_fol.add_argument("--child-name", default="")
    _add_unlock_flags(p_fol)

    p_ast = sub.add_parser("assets")
    p_ast.add_argument("name")

    p_exp = sub.add_parser("export")
    p_exp.add_argument("name")
    p_exp.add_argument("--dest", required=True)

    p_pf = sub.add_parser("preflight")
    p_pf.add_argument("--check-catalog", action="store_true")
    _add_unlock_flags(p_pf)

    p_prb = sub.add_parser("probe")
    _add_unlock_flags(p_prb)

    p_pil = sub.add_parser("pilot")
    p_pil.add_argument("action", choices=["preflight", "run"])
    p_pil.add_argument("--check-catalog", action="store_true")
    p_pil.add_argument("--skip-probe", action="store_true")
    _add_unlock_flags(p_pil)

    args = ap.parse_args(argv)

    if args.cmd == "preflight":
        res = preflight_check_g(policy=_policy_from_args(args), check_catalog=args.check_catalog, cfg=cfg)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0 if res["ready_for_paid_cloud_run"] else 2

    if args.cmd == "probe":
        pol = _policy_from_args(args)
        ledger = SharedBillingLedgerG(global_cap_cny=pol.authorized_paid_cny, per_run_cap_cny=float(cfg["billing"]["per_run_cap_cny"]), cfg=cfg)
        res = run_connectivity_probe(policy=pol, ledger=ledger, cfg=cfg)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0 if res["probe_passed"] else 1

    if args.cmd == "pilot":
        pol = _policy_from_args(args)
        if args.action == "preflight":
            res = preflight_check_g(policy=pol, check_catalog=args.check_catalog, cfg=cfg)
            print(json.dumps(res, indent=2, ensure_ascii=False))
            return 0 if res["ready_for_paid_cloud_run"] else 2
        res = run_p2_pilot_g(policy=pol, skip_probe=args.skip_probe, cfg=cfg)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0

    if args.cmd == "research":
        pol = _policy_from_args(args)
        is_local = is_strict_loopback_endpoint(args.endpoint) if args.endpoint else False
        if args.endpoint and not is_local:
            print(f"Non-loopback endpoint rejected: {args.endpoint}", file=sys.stderr)
            return 2
        eff_scope = pol.egress_scope if pol.egress_scope != "none" else ("synthetic_only" if is_local else "none")
        model_id = args.model or (cfg["billing"]["primary_model"] if args.mode == "autonomous_cloud_model" else "local-replay")
        driver = None
        if args.mode in ("autonomous_cloud_model", "autonomous_local_model"):
            ledger = SharedBillingLedgerG(
                db_path=default_shared_ledger_path(),
                global_cap_cny=pol.authorized_paid_cny if not is_local else 0.0,
                per_run_cap_cny=float(cfg["billing"]["per_run_cap_cny"]),
                cfg=cfg,
            )
            driver = OpenAIChatDriverG(
                model_id=model_id,
                ledger=ledger,
                unlock_policy=pol,
                endpoint_url=args.endpoint or None,
                temperature=float(cfg["runtime"]["temperature"]),
                role="research",
                cfg=cfg,
            )
        run_id = args.name or f"qr-{secrets.token_hex(4)}"
        root = prepare_session_g(
            name=run_id,
            question=args.question,
            arm=args.arm,
            run_mode=args.mode,
            egress_scope=eff_scope,
            model_id=model_id,
            candidate_dir=Path(args.candidate_dir) if args.candidate_dir else None,
            cfg=cfg,
        )
        out = run_session_g(root, driver=driver, cfg=cfg)
        print(json.dumps({
            "run_id": run_id,
            "run_mode": out["state"]["run_mode"],
            "egress_scope": out["state"]["egress_scope"],
            "process_status": out["state"]["status"],
            "acceptance_status": out["acceptance"]["acceptance_status"],
            "stages": out["acceptance"]["stages"],
            "calls": out["state"]["calls"],
            "elapsed_s": out["state"]["elapsed"],
            "cny": out["state"]["cny"],
        }, indent=2, ensure_ascii=False))
        return 0

    root = work_dir(args.name)
    if not (root / "state.json").is_file():
        print(f"Session not found: {args.name}", file=sys.stderr)
        return 1
    state = read(root / "state.json")

    if args.cmd == "status":
        acc = read(root / "acceptance.json") if (root / "acceptance.json").is_file() else None
        print(json.dumps({
            "run_id": state["run"],
            "run_mode": state["run_mode"],
            "egress_scope": state.get("egress_scope"),
            "arm": state["arm"],
            "model": state["model"],
            "process_status": state["status"],
            "acceptance_status": state.get("acceptance_status"),
            "stages": (acc or {}).get("stages"),
            "calls_used": state["calls"],
            "calls_remaining": max(0, int(state["limit"]) - int(state["calls"])),
            "elapsed_s": state["elapsed"],
            "cny_spent": state["cny"],
            "cny_remaining": state["remaining_cny"],
            "query_index": state.get("query_index", 0),
            "preregistration": state.get("preregistration"),
            "harness_loading": state.get("harness_loading"),
        }, indent=2, ensure_ascii=False))
        return 0

    if args.cmd == "report":
        rep = root / "workspace" / "report.md"
        if not rep.is_file():
            print("No report.md available yet.", file=sys.stderr)
            return 1
        print(f"=== Control-Plane Acceptance: {state.get('acceptance_status')} (valid={state.get('valid_complete')}, mode={state['run_mode']}) ===\n")
        print(rep.read_text(encoding="utf-8", errors="replace"))
        return 0

    if args.cmd == "assets":
        for p in sorted((root / "workspace").rglob("*")):
            if p.is_file():
                print(p.relative_to(root / "workspace").as_posix())
        return 0

    if args.cmd == "export":
        man = export_research_bundle_g(root, Path(args.dest))
        print(json.dumps(man, indent=2, ensure_ascii=False))
        return 0

    if args.cmd in ("resume", "follow"):
        pol = _policy_from_args(args)
        is_local = is_strict_loopback_endpoint(args.endpoint) if args.endpoint else False
        if args.endpoint and not is_local:
            print(f"Non-loopback endpoint rejected: {args.endpoint}", file=sys.stderr)
            return 2
        target_root = prepare_followup_g(parent_root=root, question=args.question, child_name=args.child_name or None, cfg=cfg) if args.cmd == "follow" else root
        state = read(target_root / "state.json")
        driver = None
        if state["run_mode"] in ("autonomous_cloud_model", "autonomous_local_model"):
            ledger = SharedBillingLedgerG(
                db_path=default_shared_ledger_path(),
                global_cap_cny=pol.authorized_paid_cny if not is_local else 0.0,
                per_run_cap_cny=float(cfg["billing"]["per_run_cap_cny"]),
                cfg=cfg,
            )
            driver = OpenAIChatDriverG(
                model_id=state["model"],
                ledger=ledger,
                unlock_policy=pol,
                endpoint_url=args.endpoint or None,
                temperature=float(cfg["runtime"]["temperature"]),
                role=args.cmd,
                cfg=cfg,
            )
        out = run_session_g(target_root, driver=driver, cfg=cfg)
        print(json.dumps({
            "run_id": target_root.name,
            "process_status": out["state"]["status"],
            "acceptance_status": out["acceptance"]["acceptance_status"],
            "valid_complete": out["acceptance"]["valid_complete"],
        }, indent=2, ensure_ascii=False))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
