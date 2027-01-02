"""P4 User-Facing Single-Command QuantEvo Research Workbench CLI (`quantevo/p05f/cli.py`).

Usage:
    python -m quantevo research "研究中证500股票中低换手与动量组合的收益来源，并验证其独立预测价值"
    python -m quantevo status <run_id>
    python -m quantevo resume <run_id>
    python -m quantevo report <run_id>
    python -m quantevo follow <run_id> "追问问题"
    python -m quantevo assets <run_id>
    python -m quantevo export <run_id> --dest <output_dir>
    python -m quantevo preflight [--check-catalog]
    python -m quantevo pilot preflight|run [...]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import secrets
import sys
from typing import Any

from . import LAB, load_cfg, read
from .autonomous import OpenAIChatDriver
from .billing import BillingLedgerF, UnlockPolicy, preflight_check
from .pilot import run_p1_pilot
from .runtime import export_research_bundle, prepare_followup, prepare_session, run_session, work_dir


def _policy_from_args(args: argparse.Namespace) -> UnlockPolicy:
    return UnlockPolicy(
        authorized_paid_cny=float(getattr(args, "authorize_paid_cny", 0.0) or 0.0),
        provider_cap_confirmed=bool(getattr(args, "provider_cap_confirmed", False)),
        egress_scope_confirmed=bool(getattr(args, "egress_scope_confirmed", False)),
        egress_scope=str(getattr(args, "egress_scope", "none") or "none"),
    )


def _add_unlock_flags(p: argparse.ArgumentParser) -> None:
    p.add_argument("--authorize-paid-cny", type=float, default=0.0, help="Explicit owner-authorized paid CNY cap (e.g. 10.0)")
    p.add_argument("--provider-cap-confirmed", action="store_true", help="Confirm SiliconFlow spend cap / deterministic bound")
    p.add_argument("--egress-scope-confirmed", action="store_true", help="Confirm permitted derived-stats egress scope")
    p.add_argument("--egress-scope", choices=["none", "signed_aggregate_only", "synthetic_only"], default="none")
    p.add_argument("--endpoint", default="", help="Optional local OpenAI-compatible HTTP endpoint (e.g. http://127.0.0.1:8080/v1)")


def main(argv: list[str] | None = None) -> int:
    cfg = load_cfg()
    ap = argparse.ArgumentParser(prog="quantevo", description="QuantEvo Autonomous Quantitative Research Workbench (P05-F)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    # 1. `research "<question>"` — single-command unattended autonomous research
    p_res = sub.add_parser("research", help="Start an autonomous quantitative research study from a natural-language question")
    p_res.add_argument("question", help="Natural-language quantitative research question")
    p_res.add_argument("--name", default="", help="Optional session ID (auto-generated if omitted)")
    p_res.add_argument("--arm", choices=["B0", "B1", "S", "B3"], default="B1")
    p_res.add_argument("--mode", choices=["autonomous_model_run", "operator_assisted_run"], default="autonomous_model_run")
    p_res.add_argument("--model", default="", help="Override model ID (default: DeepSeek-V4.1-Flash)")
    _add_unlock_flags(p_res)

    # 2. `status <run_id>`
    p_st = sub.add_parser("status", help="Inspect session progress, hypotheses, experiments, remaining resources, and acceptance")
    p_st.add_argument("name")

    # 3. `resume <run_id>`
    p_rsm = sub.add_parser("resume", help="Resume an interrupted session with continuous query_index and verified receipts")
    p_rsm.add_argument("name")
    _add_unlock_flags(p_rsm)

    # 4. `report <run_id>`
    p_rep = sub.add_parser("report", help="Print the research report with control-plane acceptance banner")
    p_rep.add_argument("name")

    # 5. `follow <run_id> "<question>"`
    p_fol = sub.add_parser("follow", help="Ask a follow-up question backed by re-verified parent receipts")
    p_fol.add_argument("name")
    p_fol.add_argument("question")
    p_fol.add_argument("--child-name", default="")
    _add_unlock_flags(p_fol)

    # 6. `assets <run_id>`
    p_ast = sub.add_parser("assets", help="List all reproducible research assets in a session")
    p_ast.add_argument("name")

    # 7. `export <run_id> --dest <dir>`
    p_exp = sub.add_parser("export", help="Export reproducible Python code, sanitized receipts, notes, and report")
    p_exp.add_argument("name")
    p_exp.add_argument("--dest", required=True)

    # 8. `preflight`
    p_pf = sub.add_parser("preflight", help="Check billing, model catalog, and data egress readiness")
    p_pf.add_argument("--check-catalog", action="store_true", help="Run zero-billing GET /v1/models check against SiliconFlow")
    _add_unlock_flags(p_pf)

    # 9. `pilot`
    p_pil = sub.add_parser("pilot", help="Manage P1 6-run Harness Value Validation pilot")
    p_pil.add_argument("action", choices=["preflight", "run"])
    p_pil.add_argument("--check-catalog", action="store_true")
    _add_unlock_flags(p_pil)

    args = ap.parse_args(argv)

    if args.cmd == "preflight":
        res = preflight_check(policy=_policy_from_args(args), check_catalog=args.check_catalog, cfg=cfg)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0 if res["ready_for_paid_cloud_run"] else 2

    if args.cmd == "pilot":
        pol = _policy_from_args(args)
        if args.action == "preflight":
            res = preflight_check(policy=pol, check_catalog=args.check_catalog, cfg=cfg)
            print(json.dumps(res, indent=2, ensure_ascii=False))
            return 0 if res["ready_for_paid_cloud_run"] else 2
        res = run_p1_pilot(policy=pol, endpoint_url=args.endpoint or None, cfg=cfg)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0

    if args.cmd == "research":
        pol = _policy_from_args(args)
        model_id = args.model or (cfg["billing"]["primary_model"] if args.mode == "autonomous_model_run" else "local-replay")
        is_local = bool(args.endpoint and (args.endpoint.startswith("http://127.0.0.1") or args.endpoint.startswith("http://localhost")))
        driver = None
        if args.mode == "autonomous_model_run":
            if not is_local:
                pf = preflight_check(policy=pol, check_catalog=False, cfg=cfg)
                if not pf["ready_for_paid_cloud_run"]:
                    print(json.dumps(pf, indent=2, ensure_ascii=False), file=sys.stderr)
                    return 2
            ledger = BillingLedgerF(
                global_cap_cny=pol.authorized_paid_cny if not is_local else 0.0,
                per_run_cap_cny=float(cfg["billing"]["per_run_cap_cny"]),
                cfg=cfg,
            )
            driver = OpenAIChatDriver(
                model_id=model_id,
                ledger=ledger,
                unlock_policy=pol,
                endpoint_url=args.endpoint or None,
                temperature=float(cfg["runtime"]["temperature"]),
                cfg=cfg,
            )
        run_id = args.name or f"qr-{secrets.token_hex(4)}"
        root = prepare_session(
            name=run_id,
            question=args.question,
            arm=args.arm,
            run_mode=args.mode,
            model_id=model_id,
            cfg=cfg,
        )
        print(f"Started session: {run_id} (arm={args.arm}, mode={args.mode}, model={model_id})", flush=True)
        out = run_session(root, driver=driver, cfg=cfg)
        print(json.dumps({
            "run_id": run_id,
            "process_status": out["state"]["status"],
            "acceptance_status": out["acceptance"]["acceptance_status"],
            "valid_complete": out["acceptance"]["valid_complete"],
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
        out: dict[str, Any] = {
            "run_id": state["run"],
            "run_mode": state["run_mode"],
            "arm": state["arm"],
            "model": state["model"],
            "question": state["question"],
            "process_status": state["status"],
            "acceptance_status": state.get("acceptance_status"),
            "valid_complete": state.get("valid_complete"),
            "calls_used": state["calls"],
            "calls_remaining": max(0, int(state["limit"]) - int(state["calls"])),
            "elapsed_s": state["elapsed"],
            "seconds_remaining": round(max(0.0, float(state["max_seconds"]) - float(state["elapsed"])), 2),
            "cny_spent": state["cny"],
            "cny_remaining": state["remaining_cny"],
            "query_index": state.get("query_index", 0),
            "experiments": [
                {"experiment": t["experiment"], "tool": t["name"], "status": t["status"], "hypothesis": t.get("hypothesis"), "label": t.get("label")}
                for t in state.get("tools", [])
            ],
            "checkpoint_900s": read(root / "checkpoint_900s.json") if (root / "checkpoint_900s.json").is_file() else None,
        }
        if acc:
            out["deficiencies"] = acc.get("deficiencies")
            out["fatal_violations"] = acc.get("fatal_violations")
        print(json.dumps(out, indent=2, ensure_ascii=False))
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
        man = export_research_bundle(root, Path(args.dest))
        print(json.dumps(man, indent=2, ensure_ascii=False))
        return 0

    if args.cmd in ("resume", "follow"):
        pol = _policy_from_args(args)
        is_local = bool(args.endpoint and (args.endpoint.startswith("http://127.0.0.1") or args.endpoint.startswith("http://localhost")))
        target_root = root
        if args.cmd == "follow":
            target_root = prepare_followup(
                parent_root=root,
                question=args.question,
                child_name=args.child_name or None,
                cfg=cfg,
            )
            state = read(target_root / "state.json")
            print(f"Created follow-up session: {target_root.name} (parent={root.name})", flush=True)

        driver = None
        if state["run_mode"] == "autonomous_model_run":
            if not is_local:
                pf = preflight_check(policy=pol, check_catalog=False, cfg=cfg)
                if not pf["ready_for_paid_cloud_run"]:
                    print(json.dumps(pf, indent=2, ensure_ascii=False), file=sys.stderr)
                    return 2
            ledger = BillingLedgerF(
                global_cap_cny=pol.authorized_paid_cny if not is_local else 0.0,
                per_run_cap_cny=float(cfg["billing"]["per_run_cap_cny"]),
                cfg=cfg,
            )
            driver = OpenAIChatDriver(
                model_id=state["model"],
                ledger=ledger,
                unlock_policy=pol,
                endpoint_url=args.endpoint or None,
                temperature=float(cfg["runtime"]["temperature"]),
                cfg=cfg,
            )
        out = run_session(target_root, driver=driver, cfg=cfg)
        print(json.dumps({
            "run_id": target_root.name,
            "process_status": out["state"]["status"],
            "acceptance_status": out["acceptance"]["acceptance_status"],
            "valid_complete": out["acceptance"]["valid_complete"],
            "query_index": out["state"]["query_index"],
        }, indent=2, ensure_ascii=False))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
