"""Unified QuantEvo V1.0 Command-Line Interface (`quantevo` / `python -m quantevo`).

User-facing commands (no need to know internal P01–P05-Y stage codes!):
  quantevo demo       Run zero-API-key, zero-private-data end-to-end synthetic research demo.
  quantevo replay     List or replay the 3 curated real historical research cases offline.
  quantevo verify     Run standalone dual-engine Oracle & prefix-causality verification on a formula pair.
  quantevo research   Launch Mode 2 live LLM autonomous research (hypothesis verification or open exploration).
  quantevo list       List saved V1.0 research runs in the workspace.
  quantevo show       Inspect a saved research run's metrics, formulas, and report path.
  quantevo export     Export a saved research run to Markdown or JSON.
  quantevo audit      Run offline P01–P05-Y consolidation recomputation & V1.0 acceptance self-checks.
  quantevo doctor     Inspect environment, data configuration, API readiness, and offline capability.
  quantevo ui         Launch the integrated QuantEvo local Web/Desktop workbench server.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Sequence

from . import BASELINE_ID_V1, EVALUATOR_VERSION_V1, __version__
from .acceptance import estimate_v1_acceptance_budget, run_offline_acceptance_verification
from .cases import list_curated_cases, replay_curated_case
from .config import QuantEvoConfig
from .consolidation import recompute_historical_consolidation
from .runtime import QuantEvoRuntime


def _print_json(obj: object) -> None:
    print(json.dumps(obj, indent=2, ensure_ascii=False))


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--work-dir", type=Path, default=None, help="Workspace directory for saved runs & logs (default: ./.quantevo)")

    p = argparse.ArgumentParser(
        prog="quantevo",
        parents=[common],
        description=f"QuantEvo V{__version__} — Autonomous Quantitative Research Agent ({BASELINE_ID_V1} / {EVALUATOR_VERSION_V1})",
    )
    p.add_argument("--version", action="version", version=f"QuantEvo {__version__} ({BASELINE_ID_V1} / {EVALUATOR_VERSION_V1})")
    sub = p.add_subparsers(dest="command", required=True)

    # Mode 1: Offline Demo
    p_demo = sub.add_parser("demo", parents=[common], help="Mode 1: Run zero-API-key, zero-private-data end-to-end offline demo.")
    p_demo.add_argument("--question", type=str, default=None, help="Optional custom research question for demo report.")
    p_demo.add_argument("--main", type=str, default="neutral(-rolling_std(safe_div(hfq_close, hfq_open) - 1, 20))")
    p_demo.add_argument("--challenge", type=str, default="neutral(-rolling_std(safe_div(hfq_open, lag(hfq_close, 1)) - 1, 20))")
    p_demo.add_argument("--json", action="store_true", help="Output full machine-readable JSON.")

    # Historical Curated Case Replay
    p_rep = sub.add_parser("replay", parents=[common], help="Mode 1: List or replay the 3 curated real research cases offline.")
    p_rep.add_argument("case_id", nargs="?", default=None, help="Case ID (omit to list all 3 curated cases).")

    # Dual-Engine Formula Verification
    p_ver = sub.add_parser("verify", parents=[common], help="Verify a main & competing factor pair via dual-engine Oracle & prefix causality.")
    p_ver.add_argument("--main", required=True, help="Main factor DSL expression.")
    p_ver.add_argument("--challenge", required=True, help="Competing control factor DSL expression.")
    p_ver.add_argument("--real-panel", action="store_true", help="Use authorized local panel if configured (capped <= 2022-12-30).")

    # Mode 2: Live Autonomous Research
    p_res = sub.add_parser("research", parents=[common], help="Mode 2: Launch live LLM-driven autonomous quantitative research.")
    p_res.add_argument("question", help="Natural-language quantitative research goal or hypothesis.")
    p_res.add_argument("--mode", choices=("auto", "hypothesis", "open"), default="auto", help="Research mode.")
    p_res.add_argument("--budget", type=float, default=None, help="Per-run hard budget ceiling in CNY (default: 1.0).")
    p_res.add_argument("--max-rounds", type=int, default=3, help="Max autonomous research rounds (default: 3).")
    p_res.add_argument("--allow-holdout", action="store_true", help="Allow single-open sealed holdout evaluation.")

    # Query & Export
    sub.add_parser("list", parents=[common], help="List saved V1.0 research runs in the workspace.")
    p_show = sub.add_parser("show", parents=[common], help="Show details of a saved research run.")
    p_show.add_argument("run_id", help="Run ID to inspect.")
    p_exp = sub.add_parser("export", parents=[common], help="Export a saved research run report.")
    p_exp.add_argument("run_id", help="Run ID to export.")
    p_exp.add_argument("--out", type=Path, required=True, help="Destination output file path.")
    p_exp.add_argument("--format", choices=("markdown", "json"), default="markdown")

    # Audit & Doctor
    p_aud = sub.add_parser("audit", parents=[common], help="Run offline P01–P05-Y consolidation recomputation & V1.0 acceptance self-checks.")
    p_aud.add_argument("--out-dir", type=Path, default=None, help="Optional directory to write audited JSON outputs.")
    sub.add_parser("doctor", parents=[common], help="Check environment, data config, API credentials, and offline readiness.")

    # Web / Desktop Client launcher
    p_ui = sub.add_parser("ui", parents=[common], help="Launch the QuantEvo V1.0 local Web/Desktop workbench.")
    p_ui.add_argument("--host", default="127.0.0.1")
    p_ui.add_argument("--port", type=int, default=8765)

    return p


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    cfg = QuantEvoConfig.from_env(work_dir=args.work_dir)
    rt = QuantEvoRuntime(cfg)

    if args.command == "doctor":
        _print_json({
            "quantevo_version": __version__,
            "baseline_id": BASELINE_ID_V1,
            "evaluator_version": EVALUATOR_VERSION_V1,
            "python": sys.version.split()[0],
            "offline_demo_ready": True,
            "live_research_ready": cfg.has_live_credentials() and cfg.has_real_panel(),
            "config": cfg.safe_summary(),
            "next_steps": (
                "Offline Demo works immediately via `quantevo demo`. "
                "For Mode 2 Live Research, copy `.env.example` to `.env`, set QUANTEVO_API_KEY and QUANTEVO_DATA_DIR."
            ),
        })
        return 0

    if args.command == "demo":
        kw = {"main_expr": args.main, "challenge_expr": args.challenge}
        if args.question:
            kw["question"] = args.question
        rec = rt.run_offline_demo(**kw)
        if args.json:
            _print_json(rec)
        else:
            print(f"[QuantEvo V{__version__} · OFFLINE SYNTHETIC DEMO]")
            print(f"  Run ID       : {rec['run_id']}")
            print(f"  Status       : {rec['status']} (Oracle={rec['oracle_verdict']}, PrefixCausality={rec['prefix_causality']['passed']}, Credibility={rec['credibility_audit']['passed']})")
            print(f"  Main Factor  : {rec['selected_formula_main']}")
            print(f"  Competitor   : {rec['selected_formula_challenge']}")
            sf = rec["signed_facts"]
            print(f"  Synthetic IC : main={sf.get('main.mean_ic')} | full_ic={sf.get('main.full_ic')} | challenge={sf.get('challenge.mean_ic')}")
            print(f"  Backtest     : turnover={sf.get('bt.turnover')} | 0x={sf.get('bt.excess_0x')} | 1x={sf.get('bt.excess_1x')} | 2x={sf.get('bt.excess_2x')}")
            print(f"  Report saved : {rec['report_path']}")
            print("  Notice       : Simulated synthetic data ONLY — verifies full pipeline without API keys or private market data.")
        return 0

    if args.command == "replay":
        if not args.case_id:
            _print_json({"mode": "HISTORICAL_REPLAY", "cases": list_curated_cases()})
            return 0
        _print_json(replay_curated_case(args.case_id))
        return 0

    if args.command == "verify":
        _print_json(rt.verify_formula_pair(main_expr=args.main, challenge_expr=args.challenge, use_real_panel=args.real_panel))
        return 0

    if args.command == "research":
        rec = rt.run_live_research(
            question=args.question,
            research_mode=args.mode,
            budget_cny=args.budget,
            max_rounds=args.max_rounds,
            allow_holdout=args.allow_holdout,
        )
        _print_json({
            "run_id": rec["run_id"],
            "mode": rec["mode"],
            "baseline_id": rec["baseline_id"],
            "selected_formula_main": rec["selected_formula_main"],
            "selected_formula_challenge": rec["selected_formula_challenge"],
            "cost_cny": rec["cost_cny"],
            "credibility_audit_v1": rec["credibility_audit_v1"],
            "report_path": rec["report_path"],
        })
        return 0

    if args.command == "list":
        _print_json({"work_dir": str(cfg.work_dir), "runs": rt.list_runs()})
        return 0

    if args.command == "show":
        _print_json(rt.get_run(args.run_id))
        return 0

    if args.command == "export":
        dest = rt.export_run(args.run_id, args.out, fmt=args.format)
        print(f"Exported {args.run_id} -> {dest}")
        return 0

    if args.command == "audit":
        cons = recompute_historical_consolidation()
        acc = run_offline_acceptance_verification(work_dir=cfg.work_dir)
        bud = estimate_v1_acceptance_budget()
        out = {"consolidation": cons, "offline_acceptance": acc, "live_acceptance_budget_estimate": bud}
        if args.out_dir:
            args.out_dir.mkdir(parents=True, exist_ok=True)
            (args.out_dir / "historical_consolidation_v1.json").write_text(json.dumps(cons, indent=2, ensure_ascii=False), encoding="utf-8")
            (args.out_dir / "offline_acceptance_v1.json").write_text(json.dumps(acc, indent=2, ensure_ascii=False), encoding="utf-8")
            (args.out_dir / "live_acceptance_budget_v1.json").write_text(json.dumps(bud, indent=2, ensure_ascii=False), encoding="utf-8")
        _print_json(out)
        return 0 if acc["all_offline_checks_passed"] else 1

    if args.command == "ui":
        import uvicorn
        from apps.server.main import create_app
        app = create_app(data_dir=cfg.work_dir / "ui_data")
        print(f"Starting QuantEvo V{__version__} Web Workbench at http://{args.host}:{args.port} (loopback only)")
        uvicorn.run(app, host=args.host, port=args.port)
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
