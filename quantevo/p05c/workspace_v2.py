"""Track A3: True Persistent Research Workspace (`retry` / `resume` / `continue`).

Cleanly separates three distinct research lifecycle operations:
1. `retry`: Start a completely fresh attempt on the same objective with a clean workspace and
   full original call budget (archiving previous run separately).
2. `resume`: Hydrate the exact prior workspace files (`factor.py`, `notes.md`, `claims.json`,
   `report.md`, `.qe_archive/experiments.jsonl`, `.qe_archive/backtests.jsonl`, code snapshots),
   enforce **remaining call budget** (`max(0, original_budget - prior_calls_used)`), and inject a
   structured summary of already-completed experiments so the Agent does NOT repeat prior work!
3. `continue`: Start a new follow-up research question building on a completed workspace's
   verified `factor.py`, `notes.md`, `report.md`, and archived receipts with a fresh follow-up budget.
"""
from __future__ import annotations

import hashlib
import json
import secrets
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from quantevo.p04 import ROOT, read, save
from quantevo.p04d.long_panel import build_long_horizon_panel
from quantevo.p05b.research_service import TrustedResearchServiceB, start_research_sidecar_b
from quantevo.p05b.synth_panel import build_synthetic_panel
from quantevo.secrets import load_llm_secret

from . import AGENTS_R0C, LAB, OUT
from .gateway_c5 import start_docker_gateway_c5
from .harness_r0c import ensure_r0c_and_sham
from .memory_v2 import DualMemoryStore
from .session_c5 import build_p05c_gw_cfg, run_p05c_pi_session


def snapshot_digest(folder: Path) -> str:
    """Commit the saved files outside of the mutable agent workspace."""
    result = hashlib.sha256()
    for path in [folder, *sorted(folder.rglob('*'))]:
        if path.is_symlink() or getattr(path, 'is_junction', lambda: False)():
            raise ValueError("linked workspace asset")
        if path.is_file():
            result.update(path.relative_to(folder).as_posix().encode()+b'\0')
            with path.open('rb') as stream:
                result.update(hashlib.file_digest(stream,'sha256').digest())
    return result.hexdigest()


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _build_resume_context(ws_state: dict[str, Any], seed_dir: Path) -> str:
    arch_p = seed_dir / ".qe_archive" / "experiments.jsonl"
    bt_p = seed_dir / ".qe_archive" / "backtests.jsonl"
    exp_lines = []
    if arch_p.is_file():
        for ln in arch_p.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                try:
                    e = json.loads(ln)
                    st = e.get("statistics") or {}
                    exp_lines.append(f"- {e.get('experiment_id')}: file={e.get('file')} ic={st.get('mean')} t={st.get('t10')} hyp={str(e.get('hypothesis'))[:80]}")
                except Exception:
                    pass
    bt_lines = []
    if bt_p.is_file():
        for ln in bt_p.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                try:
                    b = json.loads(ln)
                    f1 = (b.get("backtest") or {}).get("fee_1x") or {}
                    bt_lines.append(f"- {b.get('experiment_id')}: label={b.get('label')} excess={f1.get('Ann_Excess')} turn={f1.get('Ann_OneWay_Turnover')}")
                except Exception:
                    pass
    return (
        "## RESUMED RESEARCH WORKSPACE (DO NOT REPEAT ALREADY-COMPLETED EXPERIMENTS)\n"
        f"Your previous files (`factor.py`, `notes.md`, `.qe_archive/`) have been restored into `/workspace`.\n"
        f"Remaining call budget: {ws_state['remaining_calls']} (of original {ws_state['original_call_budget']}).\n"
        "Completed archived evaluations:\n"
        + ("\n".join(exp_lines) if exp_lines else "- (none)")
        + "\nCompleted archived backtests:\n"
        + ("\n".join(bt_lines) if bt_lines else "- (none)")
        + "\nInspect existing `/workspace/notes.md` and `/workspace/factor.py`, then resume from where work stopped."
    )


def _build_continue_context(parent_ws: dict[str, Any], follow_up_question: str) -> str:
    latest = parent_ws.get("latest_run") or {}
    fs = (latest.get("eval") or {}).get("final_stats_summary") or {}
    return (
        "## CONTINUATION FROM PRIOR COMPLETED RESEARCH WORKSPACE\n"
        f"Parent Workspace: {parent_ws['workspace_id']}\n"
        f"Prior Question  : {parent_ws['question']}\n"
        f"Prior Final Stats: days={fs.get('days')} RankIC={fs.get('mean_rank_ic')} NW_t10={fs.get('nw_t10')} implied_turn={fs.get('implied_turnover')}\n"
        "Prior `factor.py`, `notes.md`, `report.md`, and `.qe_archive/` are copied into `/workspace/prior_state/` (and `/workspace/notes.md`).\n"
        f"NEW FOLLOW-UP OBJECTIVE: {follow_up_question}\n"
        "Build directly upon the prior verified evidence without redundantly re-running identical baseline trials."
    )


class PersistentWorkspaceManager:
    """Manages persistent P05-C research workspaces with distinct Retry / Resume / Continue semantics."""

    def __init__(self, root_dir: Path | None = None):
        self.root = Path(root_dir) if root_dir else (OUT / "workspaces_v2")
        self.root.mkdir(parents=True, exist_ok=True)

    def create(
        self,
        question: str,
        *,
        dataset: str = "real_16y",
        model_key: str = "R_GLM53F",
        direction: int = 1,
        call_budget: int = 24,
        harness_dir: Path | None = None,
    ) -> tuple[Path, dict[str, Any]]:
        ensure_r0c_and_sham(force=False)
        h = hashlib.sha256(question.encode("utf-8")).hexdigest()[:8]
        ws_id = f"ws5c-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')}-{h}"
        ws_id += '-' + secrets.token_hex(4)
        ws_dir = self.root / ws_id
        (ws_dir / "state").mkdir(parents=True, exist_ok=False)
        state = {
            "workspace_id": ws_id,
            "mode_history": ["create"],
            "created_at": _utc(),
            "updated_at": _utc(),
            "status": "initialized",
            "question": question,
            "dataset": dataset,
            "model_key": model_key,
            "direction": int(direction),
            "original_call_budget": int(call_budget),
            "calls_consumed_total": 0,
            "remaining_calls": int(call_budget),
            "harness_dir": str(harness_dir or AGENTS_R0C),
            "runs": [],
            "latest_run": None,
            "parent_workspace_id": None,
        }
        save(ws_dir / "workspace.json", state)
        return ws_dir, state

    def prepare_execution_plan(
        self,
        ws_id: str,
        *,
        mode: str,
        follow_up_question: str = "",
        follow_up_calls: int = 20,
    ) -> dict[str, Any]:
        """Pure state-transition planner verifying Retry vs Resume vs Continue semantics (unit-testable offline!)."""
        if mode not in ("retry", "resume", "continue"):
            raise ValueError(f"Unknown mode: {mode}")
        ws_dir = self.root / ws_id
        state = read(ws_dir / "workspace.json")
        saved_state_dir = ws_dir / "state"
        if mode!='retry' and 'snapshot_sha256' in state and snapshot_digest(saved_state_dir)!=state['snapshot_sha256']:
            raise ValueError("workspace snapshot drift")

        if mode == "retry":
            return {
                "mode": "retry",
                "target_ws_dir": ws_dir,
                "seed_workspace_dir": None,  # clean slate!
                "call_budget": int(state["original_call_budget"]),
                "extra_context_prefix": "",
                "question": state["question"],
            }

        if mode == "resume":
            rem = max(0, int(state["original_call_budget"]) - int(state["calls_consumed_total"]))
            if rem <= 0:
                raise ValueError("no_remaining_calls")
            state["remaining_calls"] = rem
            return {
                "mode": "resume",
                "target_ws_dir": ws_dir,
                "seed_workspace_dir": saved_state_dir,  # restores exact prior files & .qe_archive!
                "call_budget": rem,
                "extra_context_prefix": _build_resume_context(state, saved_state_dir),
                "question": state["question"],
            }

        # mode == "continue": creates a child workspace inheriting prior verified assets + new follow-up objective
        if not follow_up_question.strip():
            raise ValueError("continue mode requires non-empty follow_up_question")
        child_dir, child_state = self.create(
            follow_up_question,
            dataset=state["dataset"],
            model_key=state["model_key"],
            direction=int(state["direction"]),
            call_budget=int(follow_up_calls),
            harness_dir=Path(state["harness_dir"]),
        )
        child_state["parent_workspace_id"] = ws_id
        child_state["mode_history"] = [f"continue_from:{ws_id}"]
        # Copy prior state into child_dir/state/prior_state/ AND preserve notes.md
        prior_dst = child_dir / "state" / "prior_state"
        if saved_state_dir.is_dir():
            shutil.copytree(saved_state_dir, prior_dst, dirs_exist_ok=True)
            if (saved_state_dir / "notes.md").is_file():
                shutil.copy2(saved_state_dir / "notes.md", child_dir / "state" / "notes.md")
        child_state["snapshot_sha256"] = snapshot_digest(child_dir/"state")
        save(child_dir / "workspace.json", child_state)
        return {
            "mode": "continue",
            "target_ws_dir": child_dir,
            "seed_workspace_dir": child_dir / "state",
            "call_budget": int(follow_up_calls),
            "extra_context_prefix": _build_continue_context(state, follow_up_question),
            "question": follow_up_question,
        }

    def snapshot_run_into_state(self, ws_dir: Path, run_meta: dict[str, Any], *, mode: str) -> dict[str, Any]:
        """Persist workspace files & archive after a live or simulated run so Resume/Continue can hydrate cleanly."""
        state = read(ws_dir / "workspace.json")
        if any(r["run_id"]==run_meta["run_id"] for r in state["runs"]):
            return state
        if type(run_meta.get("calls_used")) is not int or run_meta["calls_used"]<0:
            raise ValueError("unknown call count")
        ws_live = Path(run_meta["workspace_dir"])
        state_dir = ws_dir / "state"
        for name in ("factor.py","claims.json","report.md","notes.md",".qe_archive"):
            src = ws_live / name
            if src.exists() or src.is_symlink():
                snapshot_digest(src)
        if mode == "retry" and state_dir.exists():
            shutil.rmtree(state_dir)
        state_dir.mkdir(parents=True, exist_ok=True)
        for name in ("factor.py", "claims.json", "report.md", "notes.md"):
            sp = ws_live / name
            if sp.is_file():
                shutil.copy2(sp, state_dir / name)
        arch_src = ws_live / ".qe_archive"
        if arch_src.is_dir():
            shutil.copytree(arch_src, state_dir / ".qe_archive", dirs_exist_ok=True)

        if mode == "retry":
            state["calls_consumed_total"] = int(run_meta.get("calls_used") or 0)
        else:
            state["calls_consumed_total"] = int(state.get("calls_consumed_total") or 0) + int(run_meta.get("calls_used") or 0)
        state["remaining_calls"] = max(0, int(state["original_call_budget"]) - state["calls_consumed_total"])
        state["runs"].append({"run_id": run_meta["run_id"], "mode": mode, "calls": run_meta.get("calls_used"), "valid": (run_meta.get("eval") or {}).get("valid_research_complete")})
        state["mode_history"].append(mode)
        state["latest_run"] = run_meta
        state["snapshot_sha256"] = snapshot_digest(state_dir)
        state["status"] = "completed_valid" if (run_meta.get("eval") or {}).get("valid_research_complete") else "paused_or_incomplete"
        state["updated_at"] = _utc()
        save(ws_dir / "workspace.json", state)
        return state
