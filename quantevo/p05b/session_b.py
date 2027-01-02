"""P05-B Isolated Pi Research Session Runner (`quantevo.p05b.session_b`).

Key security & architectural upgrades over P04-d:
1. Pi container NEVER mounts raw real financial parquet files — ONLY `/data/schema.json`
   (column names, date span, stock count, definitions — zero rows, zero stock codes).
2. All factor computation & strategy backtesting runs host-side inside credential-less,
   no-network Docker workers via `TrustedResearchServiceB` + P05-A `slices.physical`.
3. Runs real Pi (`--mode json --provider qe --tools read,bash,edit,write`) through P05-B
   Gateway V3 (`egress_b.py` + isolated `p05b.db`).
4. Evaluates every completed session with the 6-Dimension Research Quality Evaluator
   (`quantevo.p05b.evaluator.evaluate_research_run`) using an independent final recomputation.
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
from quantevo.runners.common import hardening, run_container, utc
from quantevo.trace.normalize import pi_steps, pi_summary

from . import LAB
from .cli_tools import materialize_cli_tools
from .evaluator import evaluate_research_run
from .harness_r0 import hash_harness_dir
from .research_service import TrustedResearchServiceB


def _docker(*args: str) -> str:
    return subprocess.check_output(["docker", *args], text=True).strip()


def build_p05b_gw_cfg(
    cfg: dict[str, Any],
    model_key: str,
    *,
    run_calls: int,
    run_cny: float,
    stage_cap_cny: float,
) -> dict[str, Any]:
    gw = build_model_gateway_cfg(cfg, model_key, run_calls=run_calls, run_cny=run_cny, stage_cap_cny=stage_cap_cny)
    if not gw.get("enable_thinking"):
        gw.pop("enable_thinking", None)
    gw["strict"]["run"]["tokens"] = 1_500_000
    gw["strict"]["block"]["calls"] = 300
    gw["strict"]["block"]["tokens"] = 18_000_000
    gw["strict"]["block"]["cny"] = min(stage_cap_cny, 25.0)
    gw["strict"]["task"]["calls"] = 600
    gw["strict"]["task"]["tokens"] = 30_000_000
    gw["strict"]["global"]["calls"] = 2500
    gw["strict"]["global"]["tokens"] = 100_000_000
    return gw


def write_schema_metadata(svc: TrustedResearchServiceB, dest_dir: Path) -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    schema = {
        "panel_kind": svc.panel_kind,
        "date_start": str(svc.dates.min().date()),
        "date_end": str(svc.dates.max().date()),
        "n_trading_days": int(len(svc.dates)),
        "n_stocks": int(len(svc.codes)),
        "fields": list(svc.fields),
        "field_notes": {
            "hfq_open/hfq_close/hfq_high/hfq_low": "Backward-adjusted OHLC prices (use ONLY past data)",
            "volume/amount": "Daily trading volume and turnover amount",
            "turn": "Daily turnover rate (%)",
            "pe_ttm/pb_mrq/ps_ttm": "Daily historical valuation ratios",
            "float_mv": "Daily float market capitalization",
            "tradable": "1 if tradable on date t, else 0",
            "in_csi500": "1 if active universe member on date t, else 0",
            "industry_id": "Historical PIT Shenwan Level-1 industry integer ID (or synthetic sector 1..10)",
            "roe/gross_margin/np_yoy/cfo_per_share": "PIT pub_date-aligned quarterly fundamentals (2014-2025 on real panel)",
        },
        "target_label": "5-day open-to-open forward return: open[t+6]/open[t+1] - 1 (computed strictly host-side)",
        "baseline_controls_in_receipt": ["ret5", "vol10", "low_turn60", "mom_230_20", "log_float_mv", "industry_id", "rolling_beta60"],
        "security_note": "Raw panel rows are NOT mounted in /workspace. Use /evaluate.py and /tools/backtest.py for signed aggregate receipts.",
    }
    p = dest_dir / "schema.json"
    p.write_text(json.dumps(schema, indent=2, ensure_ascii=False), encoding="utf-8")
    return p


def load_existing_p05b_run(runs_dir: Path, *, block_id: str, task_id: str, arm_name: str, model_id: str) -> dict[str, Any] | None:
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


def run_p05b_pi_session(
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
) -> dict[str, Any]:
    """Run one real containerized Pi AutoResearch session under P05-B Gateway V3 + TrustedResearchServiceB."""
    m_info = cfg["models"][model_key]
    model_id = m_info["id"]
    if resume_if_exists:
        prev = load_existing_p05b_run(out_runs_dir, block_id=block_id, task_id=task["id"], arm_name=arm_name, model_id=model_id)
        if prev is not None:
            print(
                f"[P05B-RESUMED] {prev['run_id']} valid={prev['eval']['valid_research_complete']} "
                f"q={prev['eval']['quality_index']:.3f} cost={prev['cost_cny']:.4f}",
                flush=True,
            )
            return prev

    eff_calls = int(call_budget or task.get("call_budget") or 24)
    run_id = f"p05b-{block_id}-{task['id']}-{arm_name}-r{secrets.token_hex(4)}"
    base = LAB / "runs" / run_id
    out = out_runs_dir / run_id
    ws, trace, ad, schema_dir = base / "workspace", base / "trace", base / "agent", base / "data_meta"
    for d in (ws, trace, schema_dir):
        d.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / "agents" / "pi" / "agent-dir", ad)

    # Configure Pi provider model spec dynamically for the selected strong model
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

    # Assemble prompt from harness `base.md` + `skills/*.md` + any harness `checks/` & `tools/`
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
            extra_mounts.extend(["-v", f"{cp}:/checks/{cp.name}:ro"])
            extra_hints.append(f"/checks/{cp.name}")
    htools_dir = harness_dir / "tools"
    if htools_dir.is_dir():
        for tp in sorted(htools_dir.glob("*.py")):
            if tp.name in ("backtest.py", "kb_query.py"):
                continue
            extra_mounts.extend(["-v", f"{tp}:/tools/{tp.name}:ro"])
            extra_hints.append(f"/tools/{tp.name}")

    prompt = (
        f"## Research Task ({task['id']}, Tier {task.get('tier', 2)})\n"
        f"{task['goal']}\n"
        f"Assigned direction: {task['direction']}\n"
        f"Model call budget: {eff_calls} requests maximum (plan your iterations and reserve the final 2-3 calls for verification & final deliverables).\n\n"
        f"{base_md}"
        + "".join(skill_texts)
        + (f"\nAdditional harness helper scripts available: {', '.join(extra_hints)}\n" if extra_hints else "")
    )

    ext_file = harness_dir / "extensions" / "qe-harness-p05b.ts"
    if not ext_file.is_file():
        ext_file = ROOT / "agents" / "p05b" / "r0" / "extensions" / "qe-harness-p05b.ts"

    token = "qe-" + secrets.token_hex(32)
    wall_s = int(cfg.get("wall_s", 720))
    deadline = time.time() + float(wall_s)
    gateway_rt.issue_grant(token, run=run_id, task=task["id"], block=block_id, deadline=deadline, role="research")

    net = "qep5b-" + run_id.lower()[:42]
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
            "-v", f"{cli_paths['evaluate']}:/evaluate.py:ro",
            "-v", f"{cli_paths['backtest']}:/tools/backtest.py:ro",
            "-v", f"{cli_paths['kb_query']}:/tools/kb_query.py:ro",
            "-v", f"{schema_dir}:/data:ro",
            "-v", f"{ext_file}:/opt/ext/qe-harness-p05b.ts:ro",
            "-v", f"{ws}:/workspace",
            "-v", f"{trace}:/trace",
            "-v", f"{ad}:/home/agent/.pi/agent",
            *extra_mounts,
            cfg["pi_image"],
            "pi", "--mode", "json", "--session-dir", "/trace/sessions",
            "--provider", "qe", "--model", model_id,
            "--tools", "read,bash,edit,write", "-ns", "-nc", "--no-mcp", "--offline",
            "-e", "/opt/ext/qe-harness-p05b.ts",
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

    time.sleep(0.5)
    usage_rows = []
    if gateway_rt.ledger_jsonl.is_file():
        for ln in gateway_rt.ledger_jsonl.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            if r.get("run") == run_id:
                usage_rows.append(r)

    # Normalize Pi JSON stream events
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

    # Collect backtests & KB queries from workspace / host KB log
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

    # Copy sanitized public workspace deliverables into `experiments/p05b/.../<run_id>/`
    out.mkdir(parents=True, exist_ok=True)
    for fname in ("factor.py", "claims.json", "report.md", "notes.md"):
        src = ws / fname
        if src.is_file() and not src.is_symlink() and src.stat().st_size < 120000 and token.encode() not in src.read_bytes():
            (out / fname).write_bytes(src.read_bytes())
    save(out / "archive.json", archive)
    save(out / "backtests.json", bt_rows)
    save(out / "kb_queries.json", kb_rows)
    save(out / "usage.json", usage_rows)
    save(out / "events.json", [{k: v for k, v in s.items() if k in ("i", "ts", "kind", "tool", "id", "ok")} for s in steps])

    # Independent host-side final factor evaluation (never trusting claims.json!)
    final_receipt = None
    if (out / "factor.py").is_file():
        final_receipt = research_svc.evaluate_and_sign(
            code_bytes=(out / "factor.py").read_bytes(),
            experiment_id="independent-final-grade",
            run_id=f"grade-{run_id}",
            task_id=task["id"],
            direction=int(task.get("direction", 1)),
            check_causality=True,
            check_incremental=True,
        )
        save(out / "final_receipt.json", final_receipt)

    eval_res = evaluate_research_run(
        run_dir=out,
        task={**task, "call_budget": eff_calls},
        final_receipt=final_receipt,
        usage_rows=usage_rows,
        wall_s=seconds,
        outcome_category=outcome_class.get("category", "unknown"),
    )
    save(out / "eval.json", eval_res)

    # Check if any harness-added check/tool was executed during bash calls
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
    used_extra_checks = any(
        ("/checks/" in str(b.get("cmd_head", ""))) or any(h in str(b.get("cmd_head", "")) for h in extra_hints)
        for b in bash_audit
    )

    cost_cny = round(sum(float(r.get("cost_cny") or 0.0) for r in usage_rows), 6)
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
        "calls_used": len(usage_rows),
        "cost_cny": cost_cny,
        "total_tokens": int(sum(int(r.get("total_tokens") or 0) for r in usage_rows)),
        "wall_s": round(seconds, 2),
        "rc": rc,
        "timed_out": timed_out,
        "delivered": delivered,
        "used_extra_checks": used_extra_checks,
        "outcome_class": outcome_class,
        "eval": eval_res,
        "run_dir": str(out),
        "finished_utc": utc(),
    }
    save(out / "run.json", run_meta)
    print(
        f"[P05B] {run_id} model={model_key} valid={eval_res['valid_research_complete']} "
        f"q={eval_res['quality_index']:.3f} calls={len(usage_rows)}/{eff_calls} "
        f"cost={cost_cny:.4f} fails={eval_res['failure_modes'][:3]}",
        flush=True,
    )
    return run_meta
