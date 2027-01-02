"""Isolated Personal Budget Ledger & Controlled Subprocess Runner (`apps/server/personal_runner.py`).

Strictly isolated from P05-O research mainline & ledgers:
- Uses `apps/server/data/personal_lab/ledger/personal.sqlite3` (NEVER `.lab/p05o/`).
- Uses `apps/server/data/personal_lab/runs/<slug>/` (NEVER `experiments/`).
- Paid execution remains fail-closed by default (`enabled=False`, `cap_cny=0.0`)
  until the user explicitly enables & configures a personal cap.
- Supports real subprocess execution, graceful pause sentinel (`pause`), resume from
  checkpoint, and real-time incremental SSE streaming from `events.jsonl` & `state.json`.
"""
from __future__ import annotations

import asyncio
from contextlib import closing
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import subprocess
import sys
from typing import Any, AsyncIterator


SLUG_RE = re.compile(r"^[a-z][a-z0-9-]{1,45}$")


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _read_json(path: Path) -> Any:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except Exception:
        return None


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


class PersonalBudgetManager:
    """Manages an independent personal SQLite budget ledger & opt-in config."""

    def __init__(self, personal_lab_dir: Path):
        self.lab_dir = Path(personal_lab_dir)
        self.lab_dir.mkdir(parents=True, exist_ok=True)
        self.config_path = self.lab_dir / "budget_config.json"
        self.ledger_dir = self.lab_dir / "ledger"
        self.ledger_dir.mkdir(parents=True, exist_ok=True)
        self.ledger_path = self.ledger_dir / "personal.sqlite3"
        self._ensure_ledger()

    def _ensure_ledger(self) -> None:
        with closing(sqlite3.connect(self.ledger_path, timeout=15)) as db, db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS tickets (
                    ticket_id TEXT PRIMARY KEY,
                    run_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    reserved_micro INTEGER NOT NULL DEFAULT 0,
                    charged_micro INTEGER NOT NULL DEFAULT 0,
                    state TEXT NOT NULL DEFAULT 'settled',
                    created_utc TEXT NOT NULL
                )"""
            )

    def get_config(self) -> dict[str, Any]:
        cfg = _read_json(self.config_path) or {}
        env_allow = os.environ.get("QUANTEVO_UI_ALLOW_PERSONAL_PAID", "").strip() == "1"
        try:
            env_cap = float(os.environ.get("QUANTEVO_UI_PERSONAL_BUDGET_CNY", "0") or 0.0)
        except ValueError:
            env_cap = 0.0

        enabled = bool(cfg.get("enabled", False)) or (env_allow and env_cap > 0)
        cap_cny = float(cfg.get("cap_cny", 0.0))
        if env_allow and env_cap > 0 and cap_cny <= 0:
            cap_cny = env_cap
        per_run = float(cfg.get("per_run_default_cny", 1.0))
        return {
            "enabled": enabled and cap_cny > 0,
            "cap_cny": round(max(0.0, cap_cny), 2),
            "per_run_default_cny": round(min(1.5, max(0.1, per_run)), 2),
            "updated_utc": cfg.get("updated_utc"),
        }

    def update_config(
        self,
        *,
        enabled: bool,
        cap_cny: float,
        per_run_default_cny: float | None = None,
    ) -> dict[str, Any]:
        if cap_cny < 0.0 or cap_cny > 200.0:
            raise ValueError("个人账本预算上限须在 ¥0.00 至 ¥200.00 之间。")
        if enabled and cap_cny < 0.25:
            raise ValueError("开启个人实时研究时，个人预算上限至少为 ¥0.25。")
        cur = self.get_config()
        per_run = cur["per_run_default_cny"] if per_run_default_cny is None else float(per_run_default_cny)
        if not (0.10 <= per_run <= 1.50):
            raise ValueError("单次默认研究预算须在 ¥0.10 至 ¥1.50 之间。")
        payload = {
            "enabled": bool(enabled),
            "cap_cny": round(float(cap_cny), 2),
            "per_run_default_cny": round(float(per_run), 2),
            "updated_utc": _utc(),
        }
        _write_json(self.config_path, payload)
        return self.get_status()

    def get_status(self) -> dict[str, Any]:
        cfg = self.get_config()
        self._ensure_ledger()
        tickets = 0
        spent_micro = 0
        try:
            with closing(sqlite3.connect(self.ledger_path, timeout=10)) as db:
                row = db.execute("SELECT COUNT(*), COALESCE(SUM(charged_micro), 0) FROM tickets").fetchone()
                if row:
                    tickets = int(row[0] or 0)
                    spent_micro = int(row[1] or 0)
        except Exception:
            pass
        spent_cny = round(spent_micro / 1e6, 4)
        remaining_cny = round(max(0.0, cfg["cap_cny"] - spent_cny), 4)
        return {
            **cfg,
            "spent_cny": spent_cny,
            "remaining_cny": remaining_cny,
            "tickets": tickets,
            "ledger_name": self.ledger_path.name,
            "isolated_from_p05o": True,
        }


def _personal_status_info(status: str, detail: str = "") -> dict[str, Any]:
    mapping: dict[str, tuple[str, str, str]] = {
        "queued": ("排队启动中", "info", "个人隔离研究任务已排队，正在准备执行上下文。"),
        "running": ("正在运行中", "info", "独立个人研究进程正在执行，支持实时事件流监控与安全暂停。"),
        "pausing": ("正在安全暂停", "warning", "已发送安全暂停信号，等待当前原子步骤落盘后停止（不会强杀破坏证据）。"),
        "paused": ("已暂停（可恢复）", "warning", "研究已在安全检查点暂停，保留已完成步骤与剩余预算，可随时点击恢复继续。"),
        "completed": ("个人研究完成", "success", "独立个人研究已完成并生成可核查记录。"),
        "failed": ("运行失败", "danger", detail or "独立个人研究执行失败，请展开过程日志排查原因。"),
    }
    label, tone, expl = mapping.get(status, ("状态未知", "neutral", detail or "未知状态"))
    return {"code": f"personal_{status}", "label": label, "tone": tone, "explanation": expl}


class PersonalJobManager:
    """Runs and monitors isolated personal research jobs under `personal_lab/runs/`."""

    def __init__(
        self,
        repo_root: Path,
        personal_lab_dir: Path,
        budget: PersonalBudgetManager,
        *,
        worker_cmd_builder: Any = None,
    ):
        self.repo_root = Path(repo_root)
        self.lab_dir = Path(personal_lab_dir)
        self.runs_dir = self.lab_dir / "runs"
        self.runs_dir.mkdir(parents=True, exist_ok=True)
        self.budget = budget
        self._worker_cmd_builder = worker_cmd_builder
        self._procs: dict[str, subprocess.Popen[Any]] = {}

    def _run_dir(self, slug: str) -> Path:
        if not SLUG_RE.fullmatch(slug):
            raise ValueError(f"不合法的个人任务编号：{slug}")
        return self.runs_dir / slug

    def _append_event(self, run_dir: Path, event: dict[str, Any]) -> None:
        ev_file = run_dir / "events.jsonl"
        with ev_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(event, ensure_ascii=False) + "\n")

    def _read_events(self, run_dir: Path) -> list[dict[str, Any]]:
        ev_file = run_dir / "events.jsonl"
        if not ev_file.is_file():
            return []
        out: list[dict[str, Any]] = []
        for ln in ev_file.read_text(encoding="utf-8", errors="replace").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                out.append(json.loads(ln))
            except Exception:
                continue
        return out

    def _refresh_process_state(self, slug: str, run_dir: Path) -> dict[str, Any]:
        meta = _read_json(run_dir / "meta.json") or {}
        state = _read_json(run_dir / "state.json") or {}
        proc = self._procs.get(slug)
        if proc is not None:
            rc = proc.poll()
            if rc is not None:
                self._procs.pop(slug, None)
                cur_status = state.get("status") or meta.get("status")
                if cur_status in ("queued", "running", "pausing"):
                    if (run_dir / "pause").exists():
                        state["status"] = "paused"
                    elif rc == 0:
                        state["status"] = "completed"
                    else:
                        state["status"] = "failed"
                        err_txt = ""
                        err_log = run_dir / "stderr.log"
                        if err_log.is_file():
                            err_txt = err_log.read_text(encoding="utf-8", errors="replace").strip()[-320:]
                        state["error"] = err_txt or f"worker exited with code {rc}"
                    state["updated_utc"] = _utc()
                    _write_json(run_dir / "state.json", state)
        elif (state.get("status") in ("queued", "running", "pausing")):
            # Process is no longer tracked (e.g. server restarted)
            if (run_dir / "pause").exists():
                state["status"] = "paused"
            else:
                state["status"] = "paused"
                state["error"] = "服务重启后未检测到运行中子进程，已切换为可恢复状态。"
            state["updated_utc"] = _utc()
            _write_json(run_dir / "state.json", state)
        return state

    def start_run(
        self,
        *,
        question: str,
        mode: str,
        harness: str,
        model: str,
        budget_cny: float,
        attachments: list[dict[str, Any]] | None = None,
        slug: str | None = None,
    ) -> dict[str, Any]:
        bstat = self.budget.get_status()
        if not bstat["enabled"]:
            raise PermissionError("个人独立预算未开启，已安全拦截真实付费研究。")
        if bstat["remaining_cny"] < budget_cny:
            raise PermissionError(
                f"个人账本剩余额度不足（剩余 ¥{bstat['remaining_cny']:.2f}，本次申请 ¥{budget_cny:.2f}）。"
            )

        run_slug = slug or f"u-{secrets.token_hex(4)}"
        run_dir = self._run_dir(run_slug)
        run_dir.mkdir(parents=True, exist_ok=True)
        now = _utc()
        att_list = attachments or []
        meta = {
            "id": f"personal:{run_slug}",
            "slug": run_slug,
            "stage": "personal",
            "title": question.strip()[:34] + ("…" if len(question.strip()) > 34 else ""),
            "question": question.strip(),
            "mode": mode,
            "harness": harness,
            "model": model,
            "budget_cny": float(budget_cny),
            "attachments": att_list,
            "created_utc": now,
        }
        state = {
            "status": "running",
            "calls": 0,
            "cost_cny": 0.0,
            "seconds": 0.0,
            "updated_utc": now,
            "error": None,
        }
        _write_json(run_dir / "meta.json", meta)
        _write_json(run_dir / "state.json", state)
        (run_dir / "pause").unlink(missing_ok=True)
        self._append_event(
            run_dir,
            {
                "id": f"ev-{secrets.token_hex(3)}",
                "step": 1,
                "title": "已创建隔离个人研究任务并绑定个人账本",
                "tool": "personal_controller",
                "status": "ok",
                "seconds": 0.0,
                "tokens": None,
                "cost_cny": 0.0,
                "summary": f"隔离账本 {self.budget.ledger_path.name} · 预算上限 ¥{budget_cny:.2f} · 方案 {harness}",
                "experiments": [],
                "detail": {"mode": mode, "harness": harness, "attachments": [a.get("filename") for a in att_list]},
                "time_utc": now,
            },
        )
        self._spawn_worker(run_slug, run_dir, resume=False)
        return self.get_run_detail(f"personal:{run_slug}")  # type: ignore[return-value]

    def _spawn_worker(self, slug: str, run_dir: Path, *, resume: bool) -> None:
        if self._worker_cmd_builder is not None:
            cmd = self._worker_cmd_builder(run_dir, resume)
        else:
            cmd = [
                sys.executable,
                "-m",
                "apps.server.personal_worker",
                "--run-dir",
                str(run_dir),
                "--lab-dir",
                str(self.lab_dir),
                "--ledger",
                str(self.budget.ledger_path),
                "--cap",
                str(self.budget.get_config()["cap_cny"]),
            ]
            if resume:
                cmd.append("--resume")

        env = os.environ.copy()
        # Explicitly scrub P05-O authorization env vars so child can NEVER touch P05-O
        for k in list(env.keys()):
            if k.upper().startswith(("P05O_", "P05N_", "P05M_", "P05K_")):
                env.pop(k, None)
        env["QUANTEVO_PERSONAL_LAB"] = str(self.lab_dir)

        out_fh = (run_dir / "stdout.log").open("ab")
        err_fh = (run_dir / "stderr.log").open("ab")
        proc = subprocess.Popen(
            cmd,
            cwd=str(self.repo_root),
            env=env,
            stdout=out_fh,
            stderr=err_fh,
        )
        out_fh.close()
        err_fh.close()
        self._procs[slug] = proc

    def pause_run(self, run_id: str) -> dict[str, Any]:
        slug = run_id.split(":", 1)[1] if ":" in run_id else run_id
        run_dir = self._run_dir(slug)
        if not (run_dir / "meta.json").is_file():
            raise FileNotFoundError(f"未找到个人研究：{run_id}")
        state = self._refresh_process_state(slug, run_dir)
        if state.get("status") not in ("queued", "running"):
            raise RuntimeError(f"当前状态为「{state.get('status')}」，无需暂停。")
        (run_dir / "pause").write_text(_utc(), encoding="utf-8")
        state["status"] = "pausing"
        state["updated_utc"] = _utc()
        _write_json(run_dir / "state.json", state)
        self._append_event(
            run_dir,
            {
                "id": f"ev-{secrets.token_hex(3)}",
                "step": len(self._read_events(run_dir)) + 1,
                "title": "已发出安全暂停指令（等待当前步骤落盘）",
                "tool": "pause_sentinel",
                "status": "ok",
                "seconds": None,
                "tokens": None,
                "cost_cny": state.get("cost_cny"),
                "summary": "已写入 pause 标记，进程将在安全检查点退出并保留所有中间成果",
                "experiments": [],
                "detail": {"sentinel": "pause"},
                "time_utc": _utc(),
            },
        )
        return self.get_run_detail(f"personal:{slug}")  # type: ignore[return-value]

    def resume_run(self, run_id: str) -> dict[str, Any]:
        slug = run_id.split(":", 1)[1] if ":" in run_id else run_id
        run_dir = self._run_dir(slug)
        meta = _read_json(run_dir / "meta.json")
        if not meta:
            raise FileNotFoundError(f"未找到个人研究：{run_id}")
        state = self._refresh_process_state(slug, run_dir)
        if state.get("status") not in ("paused", "failed"):
            raise RuntimeError(f"当前状态为「{state.get('status')}」，仅暂停或中断的任务可恢复。")
        bstat = self.budget.get_status()
        if not bstat["enabled"] or bstat["remaining_cny"] <= 0:
            raise PermissionError("个人账本未启用或剩余额度已耗尽，无法恢复。")
        (run_dir / "pause").unlink(missing_ok=True)
        state["status"] = "running"
        state["error"] = None
        state["updated_utc"] = _utc()
        _write_json(run_dir / "state.json", state)
        self._append_event(
            run_dir,
            {
                "id": f"ev-{secrets.token_hex(3)}",
                "step": len(self._read_events(run_dir)) + 1,
                "title": "正在从历史检查点恢复个人研究",
                "tool": "resume_controller",
                "status": "ok",
                "seconds": None,
                "tokens": None,
                "cost_cny": state.get("cost_cny"),
                "summary": "已清除暂停标记并重启隔离研究进程（保留已完成步骤与账本记录）",
                "experiments": [],
                "detail": {"resumed": True},
                "time_utc": _utc(),
            },
        )
        self._spawn_worker(slug, run_dir, resume=True)
        return self.get_run_detail(f"personal:{slug}")  # type: ignore[return-value]

    def list_runs(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        if not self.runs_dir.is_dir():
            return out
        for d in sorted(self.runs_dir.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            if not d.is_dir() or not (d / "meta.json").is_file():
                continue
            det = self.get_run_detail(f"personal:{d.name}")
            if det:
                out.append({
                    k: det[k]
                    for k in (
                        "id",
                        "stage",
                        "stage_label",
                        "slug",
                        "featured",
                        "title",
                        "question",
                        "arm",
                        "mode",
                        "model",
                        "status_raw",
                        "status_info",
                        "valid_complete",
                        "verdict",
                        "calls",
                        "seconds",
                        "cost_cny",
                        "has_report",
                        "experiment_count",
                        "checks",
                        "key_metrics",
                        "errors",
                        "source_reason",
                        "origin",
                    )
                })
        return out

    def get_run_detail(self, run_id: str) -> dict[str, Any] | None:
        if not run_id.startswith("personal:"):
            return None
        slug = run_id.split(":", 1)[1]
        if not SLUG_RE.fullmatch(slug):
            return None
        run_dir = self.runs_dir / slug
        meta = _read_json(run_dir / "meta.json")
        if not meta:
            return None
        state = self._refresh_process_state(slug, run_dir)
        status = str(state.get("status") or "paused")
        status_info = _personal_status_info(status, str(state.get("error") or ""))
        events = self._read_events(run_dir)
        report_file = run_dir / "report.md"
        report_md = report_file.read_text(encoding="utf-8", errors="replace") if report_file.is_file() else ""
        code_files: list[dict[str, Any]] = []
        for idx, fname in enumerate(("exp1.py", "exp2.py", "signals.py"), 1):
            fp = run_dir / fname
            if fp.is_file():
                code_files.append({
                    "id": f"code-{idx}",
                    "filename": fname,
                    "label": fname,
                    "role": "main" if fname in ("exp1.py", "signals.py") else "challenge",
                    "language": "python",
                    "content": fp.read_text(encoding="utf-8", errors="replace"),
                })

        cost_val = round(float(state.get("cost_cny") or 0.0), 4)
        err_list = [str(state["error"])] if state.get("error") else []
        km_base = {
            "mean_ic": None,
            "nw_t10": None,
            "full_ic": None,
            "full_ctrl_t10": None,
            "excess_1x": None,
            "excess_0x": None,
            "excess_2x": None,
            "turnover": None,
            "ir": None,
            "sharpe": None,
            "beta": None,
        }
        if isinstance(state.get("key_metrics"), dict):
            km_base.update(state["key_metrics"])

        return {
            "id": f"personal:{slug}",
            "stage": "personal",
            "stage_label": "个人隔离研究",
            "slug": slug,
            "featured": False,
            "title": meta["title"],
            "question": meta["question"],
            "arm": meta["harness"],
            "harness": meta["harness"],
            "mode": meta["mode"],
            "model": meta["model"],
            "status_raw": status,
            "status_info": status_info,
            "valid_complete": status == "completed",
            "verdict": state.get("verdict") or "none",
            "cost_cny": cost_val,
            "seconds": round(float(state.get("seconds") or 0.0), 1),
            "calls": int(state.get("calls") or 0),
            "has_report": bool(report_md),
            "report_is_draft": False,
            "experiment_count": len(state.get("experiments") or []),
            "checks": {},
            "key_metrics": km_base,
            "errors": err_list,
            "source_reason": None,
            "updated_utc": state.get("updated_utc") or meta.get("created_utc"),
            "origin": "live",
            "can_pause": status in ("queued", "running"),
            "can_resume": status in ("paused", "failed"),
            "attachments": meta.get("attachments") or [],
            "panel_sha256": state.get("panel_sha256"),
            "roles": state.get("roles") or {},
            "preregistration": {},
            "cost_breakdown": {
                "research_cny": cost_val,
                "reference_cny": 0.0,
                "draft_cny": 0.0,
                "final_cny": 0.0,
                "total_cny": cost_val,
            },
            "validity_separation": {
                "factor_signal_valid": False,
                "strategy_tradable_profitable": False,
                "research_audit_passed": status == "completed",
                "summary_note": status_info["explanation"],
            },
            "plan": {
                "format": "json",
                "raw": json.dumps({"hypothesis": meta["question"], "mode": meta["mode"], "harness": meta["harness"]}, ensure_ascii=False, indent=2),
                "structured": {
                    "hypothesis": meta["question"],
                    "target": "open(t+6)/open(t+1)-1（隔离个人研究）",
                    "sample": "中证500动态历史面板 (2009–2025)",
                },
            },
            "experiments": state.get("experiments") or [],
            "events": events,
            "charts": state.get("charts") or {
                "period_ic": None,
                "incremental_controls": None,
                "risk_exposure": None,
                "cost_scenarios": None,
                "has_daily_nav": False,
                "nav_notice": "个人研究完成组合回测后将自动生成实证图表，并支持零费用本地逐日净值复算。",
            },
            "code_files": code_files,
            "report_md": report_md or None,
            "discussion_raw": None,
            "evidence": {
                "checks": [],
                "gates": [],
                "failure_reasons": err_list,
                "finance_audit": None,
                "semantic_audit": None,
                "source_audit": None,
                "replication": None,
                "reference": None,
                "recheck": None,
                "recovery": None,
                "raw_audit_summary": {"ledger": self.budget.ledger_path.name, "isolated_from_p05o": True},
            },
            "provenance": {
                "archive_path": f"apps/server/data/personal_lab/runs/{slug}",
                "readonly": False,
                "p05o_isolated": True,
            },
        }

    async def stream_events(self, run_id: str) -> AsyncIterator[str]:
        slug = run_id.split(":", 1)[1]
        run_dir = self._run_dir(slug)
        sent = 0
        yield f"event: meta\ndata: {json.dumps({'run_id': run_id, 'origin': 'personal_live'}, ensure_ascii=False)}\n\n"
        while True:
            state = self._refresh_process_state(slug, run_dir)
            events = self._read_events(run_dir)
            while sent < len(events):
                yield f"event: step\ndata: {json.dumps(events[sent], ensure_ascii=False)}\n\n"
                sent += 1
            yield f"event: status\ndata: {json.dumps({'status': state.get('status'), 'calls': state.get('calls', 0), 'cost_cny': state.get('cost_cny', 0.0), 'seconds': state.get('seconds', 0.0)}, ensure_ascii=False)}\n\n"
            if state.get("status") not in ("queued", "running", "pausing"):
                yield f"event: complete\ndata: {json.dumps({'run_id': run_id, 'status': state.get('status'), 'total_events': sent}, ensure_ascii=False)}\n\n"
                break
            await asyncio.sleep(0.35)
