"""Track E (Section 16): Minimal Usable Natural-Language Quant Research CLI & Persistent Workspace.

Usage:
  # Create and execute a persistent natural-language research session:
  python -m quantevo.p05b.workspace_cli run "研究中证500低换手因子的长期增量信息及其对指数增强的价值" --dataset real_16y --model M1_FLASH --calls 24 --budget-cny 3.0

  # Dry-plan workspace creation (zero API cost):
  python -m quantevo.p05b.workspace_cli run "检验高换手反转在双周调仓费用下的衰减" --dataset synthetic --dry-plan

  # Inspect or resume a persistent workspace:
  python -m quantevo.p05b.workspace_cli list
  python -m quantevo.p05b.workspace_cli status <workspace_id>
  python -m quantevo.p05b.workspace_cli resume <workspace_id> --budget-cny 3.0
"""
from __future__ import annotations

import argparse
import hashlib
import json
import secrets
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from quantevo.p04 import ROOT, read, save
from quantevo.p04d.long_panel import build_long_horizon_panel
from quantevo.secrets import load_llm_secret

from . import LAB, OUT
from .gateway_b import start_docker_gateway_b
from .harness_r0 import ensure_r0_harness
from .knowledge import ResearchKnowledgeBase
from .research_service import TrustedResearchServiceB, start_research_sidecar_b
from .session_b import build_p05b_gw_cfg, run_p05b_pi_session
from .synth_panel import build_synthetic_panel


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _workspaces_root() -> Path:
    d = OUT / "workspaces"
    d.mkdir(parents=True, exist_ok=True)
    return d


def create_research_workspace(
    question: str,
    *,
    dataset: str = "real_16y",
    model_key: str = "M1_FLASH",
    direction: int = 1,
    call_budget: int = 24,
    harness_dir: Path | None = None,
) -> tuple[Path, dict[str, Any]]:
    """Create a persistent, resumable research workspace from a natural-language question."""
    if dataset not in ("real_16y", "synthetic"):
        raise ValueError("dataset must be 'real_16y' or 'synthetic'")
    h = hashlib.sha256(question.encode("utf-8")).hexdigest()[:8]
    ws_id = f"ws-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')}-{h}"
    ws_dir = _workspaces_root() / ws_id
    ws_dir.mkdir(parents=True, exist_ok=True)

    r0_dir, _ = ensure_r0_harness(force=False)
    hdir = harness_dir or r0_dir
    kb = ResearchKnowledgeBase(OUT / "knowledge")
    kb_hits = kb.search(question, top_k=3)

    task_obj = {
        "id": ws_id,
        "tier": 4 if dataset == "real_16y" else 3,
        "split": "user_workspace",
        "panel": dataset,
        "direction": int(direction),
        "call_budget": int(call_budget),
        "goal": (
            f"User Research Objective: {question}\n"
            "Autonomously explore the authorized data schema, query `/tools/kb_query.py` for related prior assets, "
            "formulate and pre-register testable hypotheses in notes.md, implement & evaluate causal factors via "
            "`/evaluate.py`, verify strategy turnover and cost sensitivity via `/tools/backtest.py`, and deliver "
            "evidence-backed conclusions (including honest negative/insufficient findings and limitations)."
        ),
    }
    state = {
        "workspace_id": ws_id,
        "created_at": _utc(),
        "updated_at": _utc(),
        "status": "initialized",
        "question": question,
        "dataset": dataset,
        "model_key": model_key,
        "harness_dir": str(hdir),
        "task": task_obj,
        "prior_kb_hits": [x["asset_id"] for x in kb_hits.get("hits", [])],
        "runs": [],
        "latest_summary": None,
    }
    save(ws_dir / "workspace.json", state)
    return ws_dir, state


def format_workspace_report(state: dict[str, Any]) -> str:
    """Render concise user-facing progress / result / failure diagnostics."""
    lines = [
        f"Workspace: {state['workspace_id']}  |  Status: {state['status']}",
        f"Question : {state['question']}",
        f"Dataset  : {state['dataset']}  |  Model: {state['model_key']}  |  Prior KB hits: {state.get('prior_kb_hits')}",
    ]
    latest = state.get("latest_summary")
    if latest:
        ev = latest.get("eval") or {}
        fs = ev.get("final_stats_summary") or {}
        dims = ev.get("dimensions") or {}
        lines.append(
            f"Outcome  : valid={ev.get('valid_research_complete')} | quality_index={ev.get('quality_index')} | "
            f"calls={latest.get('calls_used')}/{latest.get('call_budget')} | cost={latest.get('cost_cny')} CNY"
        )
        lines.append(
            f"Metrics  : days={fs.get('days')} RankIC={fs.get('mean_rank_ic')} NW_t10={fs.get('nw_t10')} "
            f"implied_turn={fs.get('implied_turnover')}"
        )
        lines.append(
            f"6-Dim    : FC={dims.get('financial_correctness',{}).get('score')} "
            f"Depth={dims.get('research_depth',{}).get('score')} "
            f"Evid={dims.get('evidence_utilization',{}).get('score')} "
            f"Strat={dims.get('strategy_research_quality',{}).get('score')} "
            f"Auto={dims.get('research_autonomy',{}).get('score')}"
        )
        if not ev.get("valid_research_complete"):
            lines.append(f"Failure  : {ev.get('failure_modes')}")
            lines.append(f"Retained : {latest.get('run_dir')} (factor.py / notes.md / report.md / archive.json)")
            lines.append("Next Step: Use `workspace_cli resume <workspace_id>` or inspect failure_modes before retrying.")
    return "\n".join(lines)


def execute_workspace(ws_dir: Path, *, budget_cny: float, port: int = 18290) -> dict[str, Any]:
    cfg = read(ROOT / "configs" / "p05b.json")
    if budget_cny <= 0 or budget_cny > float(cfg["authorized_budget_cny"]):
        raise ValueError(f"budget_cny must be in (0, {cfg['authorized_budget_cny']}]")
    state = read(ws_dir / "workspace.json")
    secret_env = load_llm_secret()
    kb = ResearchKnowledgeBase(OUT / "knowledge")

    if state["dataset"] == "real_16y":
        panel_path, man = build_long_horizon_panel(force=False)
        panel_df = pd.read_parquet(panel_path)
        panel_sha = man["panel_sha256"]
        allow_synth = False
    else:
        panel_path, man = build_synthetic_panel(n_days=620, n_stocks=120, seed=int(cfg["seed"]), force=False)
        panel_df = pd.read_parquet(panel_path)
        panel_sha = man["panel_sha256"]
        allow_synth = True

    rkey_bytes = secrets.token_bytes(32)
    sidecar_auth = secrets.token_hex(24)
    svc = TrustedResearchServiceB(
        panel_df,
        panel_sha,
        panel_kind=state["dataset"],
        secret_key=rkey_bytes,
        kb=kb,
        max_queries_per_run=40,
        receipt_ttl_s=1200.0,
    )
    sidecar_srv, sidecar_port = start_research_sidecar_b(svc, internal_auth_token=sidecar_auth, host="0.0.0.0", port=0)
    mkey = state["model_key"]
    task = state["task"]
    gw_cfg = build_p05b_gw_cfg(
        cfg,
        mkey,
        run_calls=int(task["call_budget"]) + 2,
        run_cny=min(budget_cny, 5.0),
        stage_cap_cny=float(cfg["authorized_budget_cny"]),
    )
    gw_name, gw_handle = start_docker_gateway_b(
        gw_cfg,
        gateway_image=cfg["gateway_image"],
        ledger_dir=LAB / "ledger",
        tickets_dir=LAB / "tickets",
        secret_env=secret_env,
        port=port,
        receipt_key_hex=rkey_bytes.hex(),
        allow_synthetic_ids=allow_synth,
        stats_sidecar_url=f"http://host.docker.internal:{sidecar_port}",
        stats_sidecar_auth=sidecar_auth,
    )

    state["status"] = "running"
    state["updated_at"] = _utc()
    save(ws_dir / "workspace.json", state)
    try:
        r = run_p05b_pi_session(
            cfg=cfg,
            model_key=mkey,
            harness_dir=Path(state["harness_dir"]),
            task=task,
            block_id=f"ws-{len(state['runs']) + 1}",
            arm_name=f"WS-{mkey}",
            gateway_container=gw_name,
            gateway_rt=gw_handle,
            research_svc=svc,
            out_runs_dir=ws_dir / "runs",
            resume_if_exists=False,
        )
        state["runs"].append(r["run_id"])
        state["latest_summary"] = r
        state["status"] = "completed_valid" if r["eval"]["valid_research_complete"] else "completed_with_gaps"
        state["updated_at"] = _utc()
        save(ws_dir / "workspace.json", state)
        return state
    except Exception as exc:
        state["status"] = "failed"
        state["error"] = f"{type(exc).__name__}: {exc}"
        state["updated_at"] = _utc()
        save(ws_dir / "workspace.json", state)
        raise
    finally:
        subprocess.run(["docker", "stop", gw_name], capture_output=True)
        sidecar_srv.shutdown()


def main() -> None:
    ap = argparse.ArgumentParser(description="QuantEvo Natural-Language Research Workspace CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_run = sub.add_parser("run", help="Create and run (or dry-plan) a natural-language research task")
    p_run.add_argument("question", help="Natural-language quantitative research question")
    p_run.add_argument("--dataset", default="real_16y", choices=("real_16y", "synthetic"))
    p_run.add_argument("--model", default="M1_FLASH")
    p_run.add_argument("--direction", type=int, default=1, choices=(-1, 1))
    p_run.add_argument("--calls", type=int, default=24)
    p_run.add_argument("--budget-cny", type=float, default=3.0)
    p_run.add_argument("--dry-plan", action="store_true", help="Create persistent workspace without API calls")

    sub.add_parser("list", help="List saved research workspaces")

    p_st = sub.add_parser("status", help="Show workspace status and diagnostics")
    p_st.add_argument("workspace_id")

    p_res = sub.add_parser("resume", help="Run a follow-up / recovery pass in an existing workspace")
    p_res.add_argument("workspace_id")
    p_res.add_argument("--budget-cny", type=float, default=3.0)

    args = ap.parse_args()
    if args.cmd == "run":
        ws_dir, state = create_research_workspace(
            args.question,
            dataset=args.dataset,
            model_key=args.model,
            direction=args.direction,
            call_budget=args.calls,
        )
        if not args.dry_plan:
            state = execute_workspace(ws_dir, budget_cny=args.budget_cny)
        print(format_workspace_report(state))
    elif args.cmd == "list":
        for d in sorted(_workspaces_root().iterdir()):
            wp = d / "workspace.json"
            if wp.is_file():
                st = read(wp)
                print(f"{st['workspace_id']}  [{st['status']}]  {st['dataset']}  {st['question'][:60]}")
    elif args.cmd == "status":
        ws_dir = _workspaces_root() / args.workspace_id
        print(format_workspace_report(read(ws_dir / "workspace.json")))
    elif args.cmd == "resume":
        ws_dir = _workspaces_root() / args.workspace_id
        state = execute_workspace(ws_dir, budget_cny=args.budget_cny)
        print(format_workspace_report(state))


if __name__ == "__main__":
    main()
