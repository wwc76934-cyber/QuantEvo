"""Isolated Personal Research Worker CLI (`apps/server/personal_worker.py`).

Launched as a dedicated fresh Python subprocess by `PersonalJobManager`.
Redirects `quantevo.p05k` / `quantevo.p05l` / `quantevo.p05o` globals strictly into the
personal isolated lab directory & personal SQLite ledger before executing any model call.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import secrets
import sys
import time


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _write_json(path: Path, data: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def _append_event(run_dir: Path, title: str, tool: str, summary: str, status: str = "ok", cost_cny: float | None = None) -> None:
    ev_file = run_dir / "events.jsonl"
    existing = len(ev_file.read_text(encoding="utf-8", errors="replace").splitlines()) if ev_file.is_file() else 0
    ev = {
        "id": f"ev-{secrets.token_hex(3)}",
        "step": existing + 1,
        "title": title,
        "tool": tool,
        "status": status,
        "seconds": None,
        "tokens": None,
        "cost_cny": cost_cny,
        "summary": summary,
        "experiments": [],
        "detail": {},
        "time_utc": _utc(),
    }
    with ev_file.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(ev, ensure_ascii=False) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="QuantEvo isolated personal research worker")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--lab-dir", required=True)
    parser.add_argument("--ledger", required=True)
    parser.add_argument("--cap", type=float, required=True)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()

    run_dir = Path(args.run_dir).resolve()
    lab_dir = Path(args.lab_dir).resolve()
    ledger_path = Path(args.ledger).resolve()

    # Ironclad guard: refuse if ledger or lab directory ever points into `.lab/p05o`
    for p in (run_dir, lab_dir, ledger_path):
        norm = str(p).replace("\\", "/").lower()
        if "/.lab/p05o" in norm or "/experiments/p05" in norm:
            raise RuntimeError(f"Isolation violation refused: {p}")

    meta = json.loads((run_dir / "meta.json").read_text(encoding="utf-8"))
    state = json.loads((run_dir / "state.json").read_text(encoding="utf-8"))
    t0 = time.monotonic()

    try:
        # Redirect quantevo p05k/p05l namespaces strictly to personal lab BEFORE importing pilot
        from quantevo import p05k, p05l

        p05k.LAB = p05l.LAB = lab_dir
        p05k.OUT = p05l.OUT = lab_dir / "out"
        p05k.RUNS = lab_dir / "runs"
        p05k.DB = ledger_path
        p05k.CAP = p05l.CAP = float(args.cap)
        (lab_dir / "out").mkdir(parents=True, exist_ok=True)

        # Build safe prompt including any uploaded attachment metadata (never raw CSV rows)
        question = meta["question"]
        att_notes = []
        for att in meta.get("attachments") or []:
            an = att.get("analysis") or {}
            att_notes.append(f"- 附件 {att.get('filename')}: {an.get('summary', '')}")
        if att_notes:
            question = question + "\n\n附带本地研究上下文摘要：\n" + "\n".join(att_notes)

        from quantevo.p05g.autonomous import OpenAIChatDriverG
        from quantevo.p05g.billing import SharedBillingLedgerG, UnlockPolicyG
        from quantevo.p05g.runtime import prepare_session_g, run_session_g, snapshot_digest
        from quantevo.p05k.pilot import config as base_config, prompt as build_prompt, safe
        from quantevo.p05o import native as o_native

        # Desktop: chat spend counts against the same cap, and the key stays in Credential Manager.
        desk_db = lab_dir.parent / "desktop.sqlite3"
        if desk_db.is_file():
            import sqlite3

            con = sqlite3.connect(desk_db, timeout=15)
            chat = con.execute("SELECT COALESCE(SUM(MAX(charged_micro, CASE state WHEN 'reserved' THEN reserved_micro ELSE 0 END)),0) FROM calls").fetchone()[0]
            con.close()
            args.cap = max(0.0, args.cap - chat / 1e6)
        if os.name == "nt" and not os.environ.get("QUANTEVO_SECRET_ENV"):
            from apps.server.desktop import CredentialStore
            import quantevo.p05g.autonomous as driver_module

            key = CredentialStore().get()
            if key:
                base_url = base_config()["billing"]["provider_base_url"]
                driver_module.load_llm_secret = lambda: {"LLM_BASE_URL": base_url, "LLM_API_KEY": key}

        if (run_dir / "pause").exists():
            state["status"] = "paused"
            state["updated_utc"] = _utc()
            _write_json(run_dir / "state.json", state)
            return 0

        cfg = base_config()
        cfg["billing"]["authorized_paid_cny"] = float(args.cap)
        ledger = SharedBillingLedgerG(
            ledger_path,
            global_cap_cny=float(args.cap),
            per_run_cap_cny=float(meta["budget_cny"]),
            cfg=cfg,
        )
        driver = OpenAIChatDriverG(
            model_id=meta["model"],
            ledger=ledger,
            cfg=cfg,
            unlock_policy=UnlockPolicyG(float(args.cap), True, True, "signed_aggregate_only"),
            role="research",
            temperature=0.4,
        )

        session_root = run_dir / "engine"
        if not args.resume or not (session_root / "state.json").is_file():
            text = safe(build_prompt(question, meta["harness"], meta["mode"], float(meta["budget_cny"])))
            session_root = prepare_session_g(
                name="engine",
                question=question,
                arm=meta["harness"],
                base_dir=run_dir,
                cfg=cfg,
                model_id=meta["model"],
                task_id=meta["slug"],
                extra_state=dict(
                    mechanism=False,
                    strict_sample=True,
                    inference_checks=True,
                    j=True,
                    k=True,
                    prefix_claim_check=True,
                    mode=meta["mode"],
                    chain_cap=float(meta["budget_cny"]),
                    remaining_cny=float(meta["budget_cny"]),
                    workbench=True,
                ),
            )
            (session_root / "config" / "prompt").write_text(text, encoding="utf-8")
            st = json.loads((session_root / "state.json").read_text(encoding="utf-8"))
            if meta["harness"] == "O":
                st["pair_preview"] = True
                o_native.install(session_root)
            st.update(metric_sign_guard=True, method_scope_v2=True)
            st["config"] = snapshot_digest(session_root / "config")
            _write_json(session_root / "state.json", st)
        else:
            if meta["harness"] == "O":
                o_native.enable()

        _append_event(
            run_dir,
            "正在运行隔离研究智能体（独立个人账本）",
            "quantevo_engine",
            f"模型 {meta['model']} · 方案 {meta['harness']} · 上限 ¥{meta['budget_cny']:.2f}",
        )

        res = run_session_g(session_root, driver=driver, cfg=cfg)
        eng_state = res.get("state") or {}
        spent = round(float(ledger.summary().get("spent_cny") or 0.0), 4)
        elapsed = round(time.monotonic() - t0, 1)

        # Mirror report if generated
        ws_report = session_root / "workspace" / "report.md"
        if ws_report.is_file():
            (run_dir / "report.md").write_text(ws_report.read_text(encoding="utf-8", errors="replace"), encoding="utf-8")

        final_status = "paused" if (run_dir / "pause").exists() or eng_state.get("status") == "interrupted" else "completed"
        state.update(
            {
                "status": final_status,
                "calls": int(eng_state.get("calls") or 0),
                "cost_cny": spent,
                "seconds": round(float(state.get("seconds") or 0.0) + elapsed, 1),
                "updated_utc": _utc(),
            }
        )
        _write_json(run_dir / "state.json", state)
        _append_event(
            run_dir,
            "个人研究已安全暂停" if final_status == "paused" else "个人研究执行结束",
            "quantevo_engine",
            f"状态 {final_status} · 调用 {state['calls']} 次 · 累计消耗 ¥{spent:.4f}",
            cost_cny=spent,
        )
        return 0
    except Exception as exc:
        state["status"] = "failed"
        state["error"] = f"{type(exc).__name__}: {exc}"[:360]
        state["updated_utc"] = _utc()
        _write_json(run_dir / "state.json", state)
        _append_event(run_dir, "个人研究执行异常中止", "quantevo_engine", state["error"], status="error")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
