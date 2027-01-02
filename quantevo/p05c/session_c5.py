"""P05-C Isolated Pi Research Session Runner (`quantevo.p05c.session_c5`).

Upgrades `quantevo.p05b.session_b` cleanly without modifying P05-B:
1. Enforces hard `DeepSeek-V3.2` ban (`BANNED_MODELS`).
2. Aligns gateway `run_calls == call_budget` (fixes P05-B `21/20` discrepancy).
3. Loads `extensions/qe-harness-p05c.ts` (falling back to `qe-harness-p05b.ts` if present).
4. Supports optional workspace hydration (`seed_workspace_dir`) and continuation context
   (`extra_context_prefix`) for true Resume & Continue (Track A3)!
5. Evaluates every completed session with **Evidence-Based Evaluator V2** (`evaluate_research_run_v2`)
   including full archived `.qe_archive/snapshots/*.py` AST verification!
"""
from __future__ import annotations

import json
import secrets
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

from quantevo.p04 import ROOT, save
from quantevo.p04.gateway_book import classify_run_outcome
from quantevo.p04.trajectory import load_workspace_archive
from quantevo.p04c.runner_c import build_model_gateway_cfg
from quantevo.p05b.cli_tools import materialize_cli_tools
from quantevo.p05b.harness_r0 import hash_harness_dir
from quantevo.p05b.research_service import TrustedResearchServiceB
from quantevo.p05b.session_b import write_schema_metadata
from quantevo.runners.common import hardening, run_container, utc
from quantevo.trace.normalize import pi_steps, pi_summary

from . import AGENTS_R0C, BANNED_MODELS, LAB
from .evaluator_v2 import evaluate_research_run_v2


def _docker(*args: str) -> str:
    return subprocess.check_output(["docker", *args], text=True).strip()


def build_p05c_gw_cfg(
    cfg: dict[str, Any],
    model_key: str,
    *,
    run_calls: int,
    run_cny: float,
    stage_cap_cny: float,
) -> dict[str, Any]:
    m_id = cfg["models"][model_key]["id"]
    if m_id in BANNED_MODELS:
        raise PermissionError(f"P05-C Section 2.4 forbids DeepSeek-V3.2: {m_id}")
    gw = build_model_gateway_cfg(cfg, model_key, run_calls=run_calls, run_cny=run_cny, stage_cap_cny=stage_cap_cny)
    if not gw.get("enable_thinking"):
        gw.pop("enable_thinking", None)
    gw["strict"]["run"]["tokens"] = 1_500_000
    gw["strict"]["block"]["calls"] = 400
    gw["strict"]["block"]["tokens"] = 20_000_000
    gw["strict"]["block"]["cny"] = min(stage_cap_cny, 20.0)
    gw["strict"]["task"]["calls"] = 800
    gw["strict"]["task"]["tokens"] = 40_000_000
    gw["strict"]["global"]["calls"] = 3000
    gw["strict"]["global"]["tokens"] = 120_000_000
    return gw


def load_existing_p05c_run(runs_dir: Path, *, block_id: str, task_id: str, arm_name: str, model_id: str) -> dict[str, Any] | None:
    if not runs_dir.is_dir():
        return None
    for d in sorted(runs_dir.iterdir()):
        rp = d / "run.json"
        if not rp.is_file():
            continue
        try:
            obj = json.loads(rp.read_text(encoding="utf-8"))
        except Exception:
            continue
        if (
            obj.get("block") == block_id
            and obj.get("task") == task_id
            and obj.get("arm") == arm_name
            and obj.get("model") == model_id
            and (obj.get("outcome_class") or {}).get("category") != "infra_failure"
        ):
            return obj
    return None


def run_p05c_pi_session(
    *,
    cfg: dict[str, Any],
    model_key: str,
    harness_dir: Path,
    task: dict[str, Any],
    block_id: str,
    arm_name: str,
    gateway_container: str,
    gateway_rt,
    research_svc: TrustedResearchServiceB,
    out_runs_dir: Path,
    call_budget: int | None = None,
    resume_if_exists: bool = True,
    seed_workspace_dir: Path | None = None,
    extra_context_prefix: str = "",
) -> dict[str, Any]:
    """Execute one isolated containerized Pi session and grade via Evidence-Based Evaluator V2."""
    m_info = cfg["models"][model_key]
    model_id = m_info["id"]
    if model_id in BANNED_MODELS:
        raise PermissionError(f"P05-C Section 2.4 forbids DeepSeek-V3.2: {model_id}")

    if resume_if_exists:
        prev = load_existing_p05c_run(out_runs_dir, block_id=block_id, task_id=task["id"], arm_name=arm_name, model_id=model_id)
        if prev is not None:
            print(
                f"[P05C-RESUMED] {prev['run_id']} valid={prev['eval']['valid_research_complete']} "
                f"q2={prev['eval']['quality_v2']:.3f} cost={prev['cost_cny']:.4f}",
                flush=True,
            )
            return prev

    from quantevo.p05d.quota import bind, reconcile
    original=int(task.get("call_budget",24))
    eff_calls=original if call_budget is None else min(original,int(call_budget))
    if eff_calls<=0:
        raise ValueError("no_remaining_calls")
    # Safe `r<hex>` suffix guarantees zero false-positive `SH-<6digits>` regex collisions
    run_id = f"p05c-{block_id}-{task['id']}-{arm_name}-r{secrets.token_hex(4)}"
    base = LAB / "runs" / run_id
    out = out_runs_dir / run_id
    ws, trace, ad, schema_dir = base / "workspace", base / "trace", base / "agent", base / "data_meta"
    for d in (ws, trace, schema_dir):
        d.mkdir(parents=True, exist_ok=True)
    if seed_workspace_dir and Path(seed_workspace_dir).is_dir():
        for item in Path(seed_workspace_dir).iterdir():
            dst_item = ws / item.name
            if item.is_dir():
                shutil.copytree(item, dst_item, dirs_exist_ok=True)
            elif item.is_file():
                shutil.copy2(item, dst_item)

    shutil.copytree(ROOT / "agents" / "pi" / "agent-dir", ad)
    models_json = json.loads((ad / "models.json").read_text(encoding="utf-8"))
    spec = models_json["providers"]["qe"]["models"][0]
    spec.update(
        id=model_id,
        name=model_id,
        contextWindow=int(m_info.get("effective_context_cap", 131072)),
        maxTokens=int(m_info.get("visible_output_cap", 4096)),
        cost={"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0},
    )
    save(ad / "models.json", models_json)

    write_schema_metadata(research_svc, schema_dir)
    cli_paths = materialize_cli_tools(LAB / "cli_tools")

    base_md = (harness_dir / "base.md").read_text(encoding="utf-8")
    skill_texts: list[str] = []
    skills_dir = harness_dir / "skills"
    if skills_dir.is_dir():
        for sp in sorted(skills_dir.glob("*.md")):
            txt = sp.read_text(encoding="utf-8").strip()
            if txt:
                skill_texts.append(f"\n--- Skill: {sp.name} ---\n{txt}")

    extra_mounts: list[str] = []
    extra_hints: list[str] = []
    checks_dir = harness_dir / "checks"
    if checks_dir.is_dir():
        for cp in sorted(checks_dir.glob("*.py")):
            extra_mounts.extend(["-v", f"{cp.resolve()}:/checks/{cp.name}:ro"])
            extra_hints.append(f"/checks/{cp.name}")
    htools_dir = harness_dir / "tools"
    if htools_dir.is_dir():
        for tp in sorted(htools_dir.glob("*.py")):
            if tp.name in ("backtest.py", "kb_query.py"):
                continue
            extra_mounts.extend(["-v", f"{tp.resolve()}:/tools/{tp.name}:ro"])
            extra_hints.append(f"/tools/{tp.name}")

    prompt = (
        (extra_context_prefix + "\n\n" if extra_context_prefix else "")
        + f"## Research Task ({task['id']}, Tier {task.get('tier', 2)})\n"
        + f"{task['goal']}\n"
        + f"Assigned direction: {task['direction']}\n"
        + f"Model call budget: {eff_calls} requests maximum.\n\n"
        + f"{base_md}"
        + "".join(skill_texts)
        + (f"\nAdditional harness helper scripts: {', '.join(extra_hints)}\n" if extra_hints else "")
    )

    ext_file = harness_dir / "extensions" / "qe-harness-p05c.ts"
    if not ext_file.is_file():
        ext_file = harness_dir / "extensions" / "qe-harness-p05b.ts"
    if not ext_file.is_file():
        ext_file = AGENTS_R0C / "extensions" / "qe-harness-p05c.ts"

    token = "qe-" + secrets.token_hex(32)
    wall_s = int(cfg.get("wall_s", 780))
    deadline = time.time() + float(wall_s)
    ledger_db=gateway_rt.ledger_dir / "p05c.db"
    bind(ledger_db,run_id,task["id"],eff_calls,family=task.get("budget_family"),original=original)
    gateway_rt.issue_grant(token, run=run_id, task=task["id"], block=block_id, deadline=deadline, role="research")

    net = f"qep5c-{secrets.token_hex(6)}-{run_id.lower()[-18:]}"
    _docker("network", "create", "--internal", net)
    try:
        _docker("network", "connect", "--alias", "qe-gateway", net, gateway_container)
        args = [
            "--network", net,
            *hardening(),
            "-e", "QE_RUN_KEY=" + token,
            "-e", "QE_DATA=/data",
            "-e", "HOME=/home/agent",
            "-e", f"QE_WALL_BUDGET_S={wall_s}",
            "-e", f"QE_BASH_TIMEOUT_S={int(cfg.get('bash_timeout_s', 60))}",
            "-e", f"QE_CALL_BUDGET={eff_calls}",
            "-v", f"{cli_paths['evaluate'].resolve()}:/evaluate.py:ro",
            "-v", f"{cli_paths['backtest'].resolve()}:/tools/backtest.py:ro",
            "-v", f"{cli_paths['kb_query'].resolve()}:/tools/kb_query.py:ro",
            "-v", f"{schema_dir.resolve()}:/data:ro",
            "-v", f"{ext_file.resolve()}:/opt/ext/qe-harness-p05c.ts:ro",
            "-v", f"{ws.resolve()}:/workspace",
            "-v", f"{trace.resolve()}:/trace",
            "-v", f"{ad.resolve()}:/home/agent/.pi/agent",
            *extra_mounts,
            cfg["pi_image"],
            "pi", "--mode", "json", "--session-dir", "/trace/sessions",
            "--provider", "qe", "--model", model_id,
            "--tools", "read,bash,edit,write", "-ns", "-nc", "--no-mcp", "--offline",
            "-e", "/opt/ext/qe-harness-p05c.ts",
            prompt,
        ]
        rc, timed_out, seconds = run_container(args, net, base / "events.jsonl", base / "stderr.log", wall_s)
    finally:
        gateway_rt.revoke_grant(token)
        try:
            _docker("network", "disconnect", net, gateway_container)
        except Exception:
            pass
        try:
            _docker("network", "rm", net)
        except Exception:
            pass

    time.sleep(0.4)
    usage_rows = []
    if gateway_rt.ledger_jsonl.is_file():
        for ln in gateway_rt.ledger_jsonl.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            if r.get("run") == run_id:
                usage_rows.append(r)

    norm_sess = base / "normalized.jsonl"
    if (base / "events.jsonl").is_file():
        with norm_sess.open("w", encoding="utf-8") as dst:
            for ln in (base / "events.jsonl").read_text(encoding="utf-8", errors="replace").splitlines():
                try:
                    ev = json.loads(ln)
                except ValueError:
                    continue
                if ev.get("type") == "message_end" and isinstance(ev.get("message"), dict):
                    m = ev["message"]
                    dst.write(json.dumps({"type": "message", "timestamp": m.get("timestamp"), "message": m}) + "\n")
    steps = pi_steps(norm_sess) if norm_sess.is_file() else []
    tsum = pi_summary(steps)

    delivered = all((ws / f).is_file() for f in ("factor.py", "report.md", "claims.json"))
    outcome_class = classify_run_outcome(usage_rows, delivered=delivered, rc=rc, timed_out=timed_out, errors=tsum["errors"])
    archive = load_workspace_archive(ws)

    # Load actual snapshot source code for Evaluator V2 AST structural diversity verification
    snap_sources: dict[str, str] = {}
    snaps_dir = ws / ".qe_archive" / "snapshots"
    if snaps_dir.is_dir():
        for e in archive.get("tracked_experiments") or []:
            sha = str(e.get("code_sha256") or "")
            sp = snaps_dir / f"{sha[:16]}.py"
            if sha and sp.is_file():
                snap_sources[sha] = sp.read_text(encoding="utf-8", errors="replace")

    bt_rows = []
    bt_log = ws / ".qe_archive" / "backtests.jsonl"
    if bt_log.is_file():
        for ln in bt_log.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                try:
                    bt_rows.append(json.loads(ln))
                except Exception:
                    pass
    kb_rows = []
    if research_svc.kb.query_log_path.is_file():
        for ln in research_svc.kb.query_log_path.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                try:
                    obj = json.loads(ln)
                    if obj.get("run_id") == run_id:
                        kb_rows.append(obj)
                except Exception:
                    pass

    out.mkdir(parents=True, exist_ok=True)
    for fname in ("factor.py", "claims.json", "report.md", "notes.md"):
        src = ws / fname
        if src.is_file() and not src.is_symlink() and src.stat().st_size < 120000 and token.encode() not in src.read_bytes():
            (out / fname).write_bytes(src.read_bytes())
    # Copy archived code snapshots safely into out/.qe_archive/snapshots/ for reproducible V2 re-scoring
    if snap_sources:
        out_snaps = out / ".qe_archive" / "snapshots"
        out_snaps.mkdir(parents=True, exist_ok=True)
        for sha, code_txt in snap_sources.items():
            if token not in code_txt and len(code_txt) < 60000:
                (out_snaps / f"{sha[:16]}.py").write_text(code_txt, encoding="utf-8")

    save(out / "archive.json", archive)
    save(out / "backtests.json", bt_rows)
    save(out / "kb_queries.json", kb_rows)
    save(out / "usage.json", usage_rows)
    save(out / "events.json", [{k: v for k, v in s.items() if k in ("i", "ts", "kind", "tool", "id", "ok")} for s in steps])

    final_receipt = None
    if (out / "factor.py").is_file():
        final_receipt = research_svc.evaluate_and_sign(
            code_bytes=(out / "factor.py").read_bytes(),
            experiment_id="independent-final-grade-v2",
            run_id=f"grade-{run_id}",
            task_id=task["id"],
            direction=int(task.get("direction", 1)),
            check_causality=True,
            check_incremental=True,
        )
        save(out / "final_receipt.json", final_receipt)
        from quantevo.p05d.witness import witness
        save(out / "evidence_v31.json", witness(out / "factor.py", final_receipt, research_svc.secret_key,
            f"grade-{run_id}", task["id"]))

    eval_res = evaluate_research_run_v2(
        run_dir=out,
        task={**task, "call_budget": eff_calls},
        final_receipt=final_receipt,
        usage_rows=usage_rows,
        wall_s=seconds,
        outcome_category=outcome_class.get("category", "unknown"),
        code_snapshots_override=snap_sources,
    )
    save(out / "eval.json", eval_res)

    bash_audit = []
    ba_p = ws / ".qe_archive" / "bash_audit.jsonl"
    if ba_p.is_file():
        for ln in ba_p.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                try:
                    bash_audit.append(json.loads(ln))
                except Exception:
                    pass
    save(out / "bash_audit.json", bash_audit)
    pre_exec_blocks = sum(1 for b in bash_audit if b.get("blocked_pre_exec"))
    used_extra_checks = any(
        ("/checks/" in str(b.get("cmd_head", ""))) or any(h in str(b.get("cmd_head", "")) for h in extra_hints)
        for b in bash_audit
    )

    bill=reconcile(ledger_db,run_id)
    cost_cny=bill["conservative_cny"]
    run_meta = {
        "run_id": run_id,
        "block": block_id,
        "task": task["id"],
        "tier": int(task.get("tier", 2)),
        "arm": arm_name,
        "model_key": model_key,
        "model": model_id,
        "harness_dir": harness_dir.name,
        "harness_sha256": hash_harness_dir(harness_dir),
        "call_budget": eff_calls,
        "calls_used": bill["attempts"],
        "ledger_budget":bill,
        "gateway_events":len(usage_rows),
        "cost_cny": cost_cny,
        "total_tokens": int(sum(int(r.get("total_tokens") or 0) for r in usage_rows)),
        "wall_s": round(seconds, 2),
        "rc": rc,
        "timed_out": timed_out,
        "delivered": delivered,
        "used_extra_checks": used_extra_checks,
        "pre_exec_blocks": pre_exec_blocks,
        "outcome_class": outcome_class,
        "eval": eval_res,
        "run_dir": str(out),
        "workspace_dir": str(ws),
        "finished_utc": utc(),
    }
    save(out / "run.json", run_meta)
    print(
        f"[P05C] {run_id} model={model_key} valid={eval_res['valid_research_complete']} "
        f"q2={eval_res['quality_v2']:.3f} calls={bill['attempts']}/{eff_calls} "
        f"cost={cost_cny:.4f} pre_blk={pre_exec_blocks} fails={eval_res['failure_modes'][:3]}",
        flush=True,
    )
    return run_meta
