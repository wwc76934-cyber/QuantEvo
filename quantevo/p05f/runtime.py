"""P05-F Unified Pi Research Runtime (`quantevo/p05f/runtime.py`).

Addresses ALL 5 P05-E pre-requisite fixes cleanly without modifying historical P05-E files:
1. Monotonic `query_index` persisted in `state.json` and restored into `svc._query_counts[run_id]`
   across restarts (zero duplicate query_index after resume).
2. `prepare_followup()` cryptographically re-verifies ALL parent receipts (HMAC + code SHA + AST +
   causality), flags any parent `claims.json` discrepancies, writes `prior/verified_parent_evidence.json`,
   and injects re-verified parent metrics into the child prompt (never trusting parent `claims.json`).
3. Separates process `status` (`report_available` / `interrupted` / `exhausted`) from independent
   control-plane `acceptance_status` (`accepted_valid` / `completed_unverified_or_deficient` / `rejected_fatal`).
4. Runs `evaluate_session_acceptance()` (including P05-E `comparison()` matched-control check) at session end.
5. Supports unattended `autonomous_model_run` (via `OpenAIChatDriver`), `operator_assisted_run`, and
   `scripted_replay`, with 900s intermediate checkpointing, 1200s ceiling, expired-TTL resume continuity
   via `project_v2`, atomic `BillingLedgerF`, and full asset export!
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import time
from typing import Any, Callable

from quantevo.p04c.receipts import verify_receipt
from quantevo.p05b.research_service import PANEL_FIELDS, TrustedResearchServiceB
from quantevo.p05c.evaluator_v2 import inspect_factor_ast_evidence
from quantevo.p05c.memory_v2 import DualMemoryStore
from quantevo.p05c.workspace_v2 import snapshot_digest
from quantevo.p05d.evidence import fields

from . import D0, LAB, OUT, PANEL, ROOT, RUN_MODES, digest, fingerprint, load_cfg, read, save
from .acceptance import evaluate_session_acceptance
from .autonomous import OpenAIChatDriver
from .billing import BillingLedgerF, UnlockPolicy
from .delivery_v2 import project_v2

HERE = Path(__file__).parent
P05E_TOOL = ROOT / "quantevo" / "p05e" / "tool.py"


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def atomic(path: Path, obj: Any) -> None:
    tmp = path.with_suffix(path.suffix + ".new")
    save(tmp, obj)
    tmp.replace(path)


def work_dir(name: str, *, base: Path | None = None) -> Path:
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", name):
        raise ValueError(f"Invalid work id: {name!r}")
    return (base or (LAB / "work")) / name


@contextmanager
def exclusive(root: Path):
    root.mkdir(parents=True, exist_ok=True)
    with (root / "lock").open("a+b") as f:
        f.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def _build_prompt(question: str, arm: str, *, arm_cfg: dict[str, Any], parent_evidence_text: str = "") -> str:
    """Build clean, competitive prompt for B0 (Minimal Strong Pi) vs B1/S/B3/B2 (QuantEvo Harness)."""
    base_contract = (
        f"{question}\n\n"
        "## Execution Environment & Trusted Tools\n"
        "- Inspect `/data/schema.json` for available historical CSI500 panel fields (2009-2025, dynamic membership).\n"
        "- Write `/workspace/factor.py` defining `compute(data) -> DataFrame` (dates x securities, causal historical data only).\n"
        "- Evaluate factor: `python3 /evaluate.py --hypothesis \"<concise hypothesis>\"` (fixed direction `+1`; encode negative sign inside code).\n"
        "- Run portfolio backtest: `python3 /tools/backtest.py --label \"<label>\"` (TS-CSNet V2 biweekly Top-50, 0x/1x/2x fees).\n"
        "- Save `/workspace/notes.md` (pre-registered hypothesis, design, decisions), `/workspace/claims.json`, and `/workspace/report.md` (with exact verified receipt numbers, risk/cost analysis, and limitations).\n"
        "- Negative findings, hypothesis rejection, and early stopping when falsified are explicitly encouraged.\n"
    )
    if parent_evidence_text:
        base_contract += f"\n## Control-Plane Re-Verified Parent Evidence\n{parent_evidence_text}\n"

    if arm_cfg.get("uses_skills"):
        base_contract += "\n" + (D0 / "base.md").read_text(encoding="utf-8")
        for sp in sorted((D0 / "skills").glob("*.md")):
            base_contract += "\n" + sp.read_text(encoding="utf-8")
    return base_contract


def prepare_session(
    *,
    name: str,
    question: str,
    arm: str = "B1",
    run_mode: str = "autonomous_model_run",
    model_id: str | None = None,
    task_id: str = "open",
    chain_id: str | None = None,
    base_dir: Path | None = None,
    parent_evidence_text: str = "",
    extra_state: dict[str, Any] | None = None,
    cfg: dict[str, Any] | None = None,
) -> Path:
    """Initialize an isolated P05-F research workspace & immutable config digest."""
    c = cfg or load_cfg()
    if run_mode not in RUN_MODES:
        raise ValueError(f"Unsupported run_mode: {run_mode}")
    if arm not in c["arms"]:
        raise ValueError(f"Unknown arm: {arm}")
    arm_cfg = c["arms"][arm]
    if arm == "B2" and not arm_cfg.get("candidate_path"):
        raise ValueError("Arm B2 is unavailable until RSI autonomously generates and pre-checks a candidate")

    root = work_dir(name, base=base_dir)
    root.mkdir(parents=True, exist_ok=False)
    for part in ("workspace", "trace", "config", "requests", "answers", "receipts", "memory"):
        (root / part).mkdir()

    eff_model = model_id or (c["billing"]["primary_model"] if run_mode == "autonomous_model_run" else "local-replay")
    config = root / "config"
    spec = read(ROOT / "agents/pi/agent-dir/models.json")["providers"]["qe"]
    spec.update(baseUrl="http://127.0.0.1:8199/v1", apiKey="offline", authHeader=False)
    spec["models"][0].update(
        id=eff_model,
        name=eff_model,
        samplingParams={"temperature": c["runtime"]["temperature"]},
        cost={"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0},
    )
    save(config / "models.json", {"providers": {"qe": spec}})
    save(config / "schema.json", {"fields": list(PANEL_FIELDS), "period": "2009-2025", "market": "dynamic CSI500"})

    prompt = _build_prompt(question, arm, arm_cfg=arm_cfg, parent_evidence_text=parent_evidence_text)
    if arm_cfg.get("uses_d0_extension"):
        (config / "ext.ts").write_bytes((D0 / "extensions/qe-harness-p05c.ts").read_bytes())
    (config / "prompt").write_text(prompt, encoding="utf-8")

    # Isolated memory copy for B1/S/B3/B2 (never shared writable across arms, zero P05-E leakage!)
    if arm_cfg.get("uses_memory"):
        # Initialize clean isolated DualMemoryStore (seeded from verified P05-C seeds only, NOT P05-E study!)
        DualMemoryStore(root / "memory")

    state: dict[str, Any] = {
        "run": name,
        "chain_id": chain_id or name,
        "task_id": task_id,
        "arm": arm,
        "run_mode": run_mode,
        "model": eff_model,
        "question": question,
        "status": "ready",
        "acceptance_status": "pending",
        "calls": 0,
        "limit": int(c["runtime"]["max_calls"]),
        "max_seconds": int(c["runtime"]["max_seconds"]),
        "checkpoint_seconds": int(c["runtime"]["checkpoint_seconds"]),
        "query_index": 0,  # Fix #1: persisted monotonic query_index across restarts!
        "cny": 0.0,
        "remaining_cny": float(c["billing"]["per_run_cap_cny"]) if run_mode == "autonomous_model_run" else 0.0,
        "elapsed": 0.0,
        "model_wait_s": 0.0,
        "tools": [],
        "verified_history": {},  # Fix #5: immutable control-plane verified receipt registry for TTL-safe resume!
        "nonces": {},
        "delivery": [],
        "config": snapshot_digest(config),
        "created_utc": _utc(),
    }
    if extra_state:
        state.update(extra_state)
    atomic(root / "state.json", state)
    (root / "key").write_bytes(secrets.token_bytes(32))
    return root


def _docker_command(root: Path, cfg: dict[str, Any]) -> list[str]:
    mounts = {
        "/config": root / "config",
        "/trace": root / "trace",
        "/workspace": root / "workspace",
        "/data/schema.json": root / "config/schema.json",
        "/bridge.py": HERE / "bridge_f.py",
        "/evaluate.py": P05E_TOOL,
        "/tools/backtest.py": P05E_TOOL,
        "/tools/kb_query.py": P05E_TOOL,
    }
    rt = cfg["runtime"]
    args = [
        "docker", "run", "--rm", "--pull=never", "-i",
        "--network", "none", "--read-only",
        "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
        "--memory", "1g", "--pids-limit", "96", "--cpus", "2",
        "--tmpfs", "/tmp:size=160m", "--log-driver", "none",
        "-e", "HOME=/tmp/home",
        "-e", f"QE_BASH_TIMEOUT_S={int(rt['bash_timeout_s'])}",
        "-e", f"QE_CALL_BUDGET={int(rt['max_calls'])}",
        "-e", f"QE_WALL_BUDGET_S={int(rt['max_seconds'])}",
    ]
    for dest, p in mounts.items():
        args += ["-v", str(p.resolve()) + ":" + dest + ("" if dest in ("/trace", "/workspace") else ":ro")]
    return args + [rt["pi_image"], "python3", "-u", "/bridge.py"]


def _init_trusted_service(key: bytes, root: Path, cfg: dict[str, Any], prior_query_index: int) -> TrustedResearchServiceB:
    import pandas as pd
    sha = digest(PANEL)
    if sha != read(ROOT / "experiments/p05a/finance-plan.json")["snapshot"]:
        raise ValueError("Real 16y CSI500 panel SHA drift detected")
    svc = TrustedResearchServiceB(
        pd.read_parquet(PANEL),
        sha,
        panel_kind="real_16y",
        secret_key=key,
        kb=DualMemoryStore(root / "memory"),
        max_queries_per_run=int(cfg["runtime"]["max_tool_evals_per_run"]) + 8,
        receipt_ttl_s=float(cfg["runtime"]["receipt_ttl_s"]),
    )
    # Fix #1: restore exact monotonic query_index from persisted state!
    svc._query_counts[root.name] = int(prior_query_index)
    return svc


def _capture_900s_checkpoint(root: Path, state: dict[str, Any], elapsed_s: float) -> None:
    cp_path = root / "checkpoint_900s.json"
    if cp_path.is_file():
        return
    ws = root / "workspace"
    report_p = ws / "report.md"
    notes_p = ws / "notes.md"
    factor_p = ws / "factor.py"
    atomic(
        cp_path,
        {
            "captured_at_elapsed_s": round(elapsed_s, 2),
            "calls_so_far": state["calls"],
            "tools_completed": len(state["tools"]),
            "report_exists": report_p.is_file(),
            "report_bytes": report_p.stat().st_size if report_p.is_file() else 0,
            "notes_exists": notes_p.is_file(),
            "factor_exists": factor_p.is_file(),
            "captured_utc": _utc(),
        },
    )


def _checkpoint(root: Path, state: dict[str, Any]) -> None:
    state["snapshot"] = snapshot_digest(root / "workspace")
    state["history"] = snapshot_digest(root / "trace")
    atomic(root / "state.json", state)


def verify_parent_evidence_for_followup(parent_root: Path) -> dict[str, Any]:
    """Section 2 Fix #2: Cryptographically re-verify EVERY parent receipt before follow-up!

    Never trusts parent `claims.json` blindly — flags any discrepancy between parent `claims.json`
    and re-verified control-plane receipts!
    """
    p_state = read(parent_root / "state.json")
    if "snapshot" in p_state and snapshot_digest(parent_root / "workspace") != p_state["snapshot"]:
        raise ValueError("Parent workspace drifted after completion")
    p_key = (parent_root / "key").read_bytes()

    verified_items: list[dict[str, Any]] = []
    for item in p_state.get("tools", []):
        exp = item["experiment"]
        rec_p = parent_root / "receipts" / f"{exp}.json"
        code_p = parent_root / "receipts" / f"{exp}.py"
        if not rec_p.is_file() or not code_p.is_file():
            continue
        rec = read(rec_p)
        code_txt = code_p.read_text(encoding="utf-8", errors="replace")
        ok_sig, reason = verify_receipt(
            rec,
            p_key,
            expected_run_id=p_state["run"],
            expected_task_id=p_state.get("task_id", "open"),
            now=float(rec.get("expires_at", 0)) - 1.0,
        )
        ok_hash = (
            fingerprint(rec) == item.get("source")
            and digest(code_p) == item.get("code")
            and digest(code_p).startswith(str(rec.get("factor_code_sha256") or ""))
        )
        ast_info = inspect_factor_ast_evidence(code_txt)
        prefix_ok = True if item["name"] != "/evaluate" else ((rec.get("causality") or {}).get("passed") is True)
        if ok_sig and ok_hash and rec.get("status") == "ok" and ast_info["parse_ok"] and not ast_info["lookahead_smells"] and prefix_ok:
            verified_items.append({
                "experiment": exp,
                "tool": item["name"],
                "kind": rec.get("receipt_kind"),
                "code_sha256": item["code"],
                "hypothesis": item.get("hypothesis"),
                "label": item.get("label"),
                "metrics": fields(rec, rec),
                "source_fingerprint": item["source"],
            })

    # Explicitly audit parent's self-reported claims.json against re-verified receipts!
    claims_discrepancies: list[str] = []
    claims_p = parent_root / "workspace" / "claims.json"
    if claims_p.is_file():
        try:
            cl = read(claims_p)
            by_exp = {x["experiment"]: x["metrics"] for x in verified_items}
            if isinstance(cl, dict) and isinstance(cl.get("claims"), list):
                for entry in cl["claims"]:
                    if isinstance(entry, list) and len(entry) == 3:
                        e_id, m_k, claimed_v = entry
                        actual_v = (by_exp.get(e_id) or {}).get(m_k)
                        if actual_v is None or abs(float(actual_v) - float(claimed_v)) > 1e-4:
                            claims_discrepancies.append(
                                f"PARENT_CLAIMS_UNVERIFIED:{e_id}.{m_k} claimed={claimed_v} vs verified_receipt={actual_v}"
                            )
        except Exception as exc:
            claims_discrepancies.append(f"PARENT_CLAIMS_PARSE_ERROR:{exc}")

    return {
        "parent_run": p_state["run"],
        "parent_question": p_state["question"],
        "parent_snapshot": p_state.get("snapshot"),
        "parent_acceptance_status": p_state.get("acceptance_status"),
        "reverified_receipts": verified_items,
        "claims_discrepancies": claims_discrepancies,
        "reverified_utc": _utc(),
    }


def prepare_followup(
    *,
    parent_root: Path,
    question: str,
    child_name: str | None = None,
    run_mode: str | None = None,
    model_id: str | None = None,
    base_dir: Path | None = None,
    cfg: dict[str, Any] | None = None,
) -> Path:
    """Create a follow-up child session carrying control-plane RE-VERIFIED parent receipts."""
    p_state = read(parent_root / "state.json")
    if p_state["status"] not in ("report_available", "completed"):
        raise ValueError(f"Parent session not completed: {p_state['status']}")
    verified_pkg = verify_parent_evidence_for_followup(parent_root)

    # Render concise control-plane verified parent evidence directly into child decision context
    lines = [f"Parent run `{verified_pkg['parent_run']}` (question: {verified_pkg['parent_question']}):"]
    for it in verified_pkg["reverified_receipts"]:
        lines.append(f"- `{it['experiment']}` ({it['kind']}, sha={it['code_sha256'][:12]}): {json.dumps(it['metrics'], ensure_ascii=False)}")
    if verified_pkg["claims_discrepancies"]:
        lines.append("WARNING — Parent `claims.json` discrepancies detected by control plane (DO NOT TRUST parent claims.json; rely ONLY on verified receipts above):")
        for d in verified_pkg["claims_discrepancies"]:
            lines.append(f"  * {d}")
    parent_evidence_text = "\n".join(lines)

    cname = child_name or f"{parent_root.name}-f-{secrets.token_hex(3)}"
    child_root = prepare_session(
        name=cname,
        question=question,
        arm=p_state["arm"],
        run_mode=run_mode or p_state["run_mode"],
        model_id=model_id or p_state["model"],
        task_id=p_state.get("task_id", "open"),
        chain_id=p_state.get("chain_id", p_state["run"]),
        base_dir=base_dir or parent_root.parent,
        parent_evidence_text=parent_evidence_text,
        extra_state={"parent": p_state["run"], "prior_snapshot": p_state.get("snapshot")},
        cfg=cfg,
    )
    prior_dir = child_root / "workspace" / "prior"
    prior_dir.mkdir(exist_ok=True)
    # Copy reproducible artifacts (`factor.py`, `notes.md`, `report.md`) PLUS control-plane verified evidence
    # (NEVER copying untrusted `claims.json` as authoritative!)
    for fname in ("factor.py", "notes.md", "report.md"):
        src = parent_root / "workspace" / fname
        if src.is_file() and not src.is_symlink():
            (prior_dir / fname).write_bytes(src.read_bytes())
    save(prior_dir / "verified_parent_evidence.json", verified_pkg)
    return child_root


def run_session(
    root: Path,
    *,
    driver: OpenAIChatDriver | None = None,
    fixture: Callable[[int, dict[str, Any]], dict[str, Any]] | None = None,
    service_factory: Callable[[bytes, Path, dict[str, Any], int], Any] | None = None,
    task_spec: dict[str, Any] | None = None,
    cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Execute or resume a P05-F Pi research session (autonomous, assisted, or scripted_replay)."""
    c = cfg or load_cfg()
    with exclusive(root):
        return _run_session_locked(
            root,
            driver=driver,
            fixture=fixture,
            service_factory=service_factory,
            task_spec=task_spec,
            cfg=c,
        )


def _run_session_locked(
    root: Path,
    *,
    driver: OpenAIChatDriver | None,
    fixture: Callable[[int, dict[str, Any]], dict[str, Any]] | None,
    service_factory: Callable[[bytes, Path, dict[str, Any], int], Any] | None,
    task_spec: dict[str, Any] | None,
    cfg: dict[str, Any],
) -> dict[str, Any]:
    s = read(root / "state.json")
    if s["status"] not in ("ready", "interrupted") or s["calls"] >= s["limit"]:
        raise ValueError(f"Session not ready/resumable: status={s['status']} calls={s['calls']}/{s['limit']}")
    if s["config"] != snapshot_digest(root / "config"):
        raise ValueError("Configuration drifted after session creation")
    if "snapshot" in s and (
        s["snapshot"] != snapshot_digest(root / "workspace")
        or s["history"] != snapshot_digest(root / "trace")
    ):
        raise ValueError("Workspace or trace drifted before resume")

    arm_cfg = cfg["arms"][s["arm"]]
    use_digest = bool(arm_cfg.get("uses_verified_digest", True))
    use_memory = bool(arm_cfg.get("uses_memory", True))
    key = (root / "key").read_bytes()
    issued = {t["source"]: t["code"] for t in s["tools"] if "source" in t}
    seen = {k: tuple(v) for k, v in s.get("nonces", {}).items()}
    verified_history = dict(s.get("verified_history") or {})
    allowed_models = {s["model"], "local-replay"}

    svc = None
    s["status"] = "running"
    atomic(root / "state.json", s)
    start = time.monotonic()
    max_s = float(s.get("max_seconds", cfg["runtime"]["max_seconds"]))
    cp_s = float(s.get("checkpoint_seconds", cfg["runtime"]["checkpoint_seconds"]))

    stderr_fh = (root / "stderr").open("ab")
    proc = subprocess.Popen(_docker_command(root, cfg), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=stderr_fh)
    try:
        assert proc.stdout is not None and proc.stdin is not None
        for line in proc.stdout:
            endpoint, body = json.loads(line)
            elapsed_total = float(s.get("elapsed", 0.0)) + (time.monotonic() - start)
            if elapsed_total >= cp_s:
                _capture_900s_checkpoint(root, s, elapsed_total)

            if endpoint == "/v1/chat/completions":
                if s["calls"] >= s["limit"] or elapsed_total >= max_s:
                    s["status"] = "exhausted"
                    answer: dict[str, Any] = {"interrupt": True}
                else:
                    clean, evidence = project_v2(
                        body,
                        key,
                        s["run"],
                        s.get("task_id", "open"),
                        seen,
                        issued,
                        allowed_models=allowed_models,
                        digest=use_digest,
                        verified_history=verified_history,
                    )
                    s["nonces"] = {k: list(v) for k, v in seen.items()}
                    s["verified_history"] = verified_history
                    s["calls"] += 1
                    n = s["calls"]
                    req_p = root / "requests" / f"{n}.json"
                    atomic(req_p, clean)
                    received = read(req_p)
                    for ident, item in evidence.items():
                        message = next(m for m in received["messages"] if m.get("tool_call_id") == ident)
                        assert json.loads(message["content"])["verified_summary"] == item
                    entry: dict[str, Any] = {
                        "call": n,
                        "request": fingerprint(received),
                        "summaries": list(evidence.values()),
                        "tools": [m.get("tool_call_id") for m in received["messages"] if m["role"] == "tool"],
                    }
                    s.setdefault("delivery", []).append(entry)
                    atomic(root / "state.json", s)

                    dest = root / "answers" / f"{n}.json"
                    if driver is not None:
                        # Autonomous unattended LLM call (cloud or local HTTP OpenAI-SSE server!)
                        s["status"] = "awaiting_model"
                        atomic(root / "state.json", s)
                        answer = driver.complete(
                            run_id=s["run"],
                            chain_id=s["chain_id"],
                            attempt_index=n,
                            sanitized_request=received,
                        )
                        s["model_wait_s"] = round(float(s.get("model_wait_s", 0.0)) + float(answer.get("model_wait_s", 0.0)), 3)
                        led_sum = driver.ledger.summary(chain_id=s["chain_id"])
                        s["cny"] = led_sum["total_conservative_cny"]
                        s["remaining_cny"] = led_sum["remaining_cny"]
                        atomic(dest, answer)
                    elif fixture is not None:
                        answer = fixture(n, received)
                        atomic(dest, answer)
                    else:
                        s["status"] = "awaiting_local_decision"
                        atomic(root / "state.json", s)
                        while not dest.exists() and (float(s.get("elapsed", 0.0)) + time.monotonic() - start) < max_s:
                            time.sleep(0.35)
                        answer = read(dest) if dest.exists() else {"interrupt": True}

                    s["status"] = "running"
                    if "name" in answer and "id" not in answer:
                        answer["id"] = f"localcall{n}"
                    if answer.get("tool_calls"):
                        entry["action"] = [tc["function"]["name"] for tc in answer["tool_calls"]]
                    else:
                        entry["action"] = answer.get("name", "interrupt" if answer.get("interrupt") else "response")
                    atomic(root / "state.json", s)

            elif endpoint == "/kb_query":
                if not use_memory:
                    answer = {"error": "memory not enabled for this arm"}
                else:
                    answer = DualMemoryStore(root / "memory").search(body.get("query", ""), category="financial_knowledge", top_k=2)

            elif endpoint in ("/evaluate", "/backtest"):
                max_tools = int(cfg["runtime"]["max_tool_evals_per_run"])
                if len(s["tools"]) >= max_tools or len(body.get("code", "")) > 30000 or int(body.get("direction", 1)) != 1:
                    answer = {"error": "tool_scope_or_direction_violation"}
                else:
                    code_bytes = body["code"].encode("utf-8")
                    sha = hashlib.sha256(code_bytes).hexdigest()
                    exp = f"exp{len(s['tools']) + 1}"
                    if not code_bytes.strip():
                        answer = {"error": "empty factor"}
                    else:
                        t_tool = time.monotonic()
                        if svc is None:
                            maker = service_factory or _init_trusted_service
                            svc = maker(key, root, cfg, int(s.get("query_index", 0)))
                        fn = svc.evaluate_and_sign if endpoint == "/evaluate" else svc.backtest_and_sign
                        answer = fn(
                            code_bytes=code_bytes,
                            experiment_id=exp,
                            run_id=s["run"],
                            task_id=s.get("task_id", "open"),
                            direction=1,
                        )
                        # Fix #1: Persist monotonic query_index strictly from service counter!
                        q_idx = int(answer.get("query_index") or (int(s.get("query_index", 0)) + 1))
                        s["query_index"] = max(int(s.get("query_index", 0)), q_idx)
                        source = fingerprint(answer)
                        issued[source] = sha
                        save(root / "receipts" / f"{exp}.json", answer)
                        (root / "receipts" / f"{exp}.py").write_bytes(code_bytes)
                        s["tools"].append({
                            "name": endpoint,
                            "experiment": exp,
                            "query_index": q_idx,
                            "code": sha,
                            "status": answer.get("status"),
                            "source": source,
                            "seconds": round(time.monotonic() - t_tool, 3),
                            "hypothesis": body.get("hypothesis", ""),
                            "label": body.get("label", ""),
                            "direction": 1,
                        })
                        atomic(root / "state.json", s)
            else:
                raise PermissionError(f"Unknown bridge endpoint: {endpoint}")

            proc.stdin.write((json.dumps(answer, ensure_ascii=False) + "\n").encode("utf-8"))
            proc.stdin.flush()

        rc = proc.wait(timeout=20)
        if s["status"] != "exhausted":
            s["status"] = "interrupted" if (rc or not (root / "workspace/report.md").is_file()) else "report_available"
    finally:
        if proc.poll() is None:
            try:
                if proc.stdin:
                    proc.stdin.close()
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
        stderr_fh.close()
        if s["status"] in ("running", "awaiting_model", "awaiting_local_decision"):
            s["status"] = "interrupted"
        s["elapsed"] = round(float(s.get("elapsed", 0.0)) + (time.monotonic() - start), 2)
        _checkpoint(root, s)

    # Fix #3 & #4: Independently evaluate acceptance (separating `report_available` from `accepted_valid`!)
    acc = evaluate_session_acceptance(root, task_spec=task_spec)
    s["acceptance_status"] = acc["acceptance_status"]
    s["valid_complete"] = acc["valid_complete"]
    _checkpoint(root, s)
    return {"state": s, "acceptance": acc}


def export_research_bundle(root: Path, dest: Path) -> dict[str, Any]:
    """Export sanitized, reproducible code, receipts (without secrets/HMAC keys), notes, and report."""
    root = Path(root)
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    state = read(root / "state.json")
    acc = read(root / "acceptance.json") if (root / "acceptance.json").is_file() else evaluate_session_acceptance(root)

    exported_files: list[str] = []
    for fname in ("factor.py", "notes.md", "report.md", "claims.json"):
        sp = root / "workspace" / fname
        if sp.is_file() and not sp.is_symlink():
            shutil.copy2(sp, dest / fname)
            exported_files.append(fname)

    rec_out = dest / "receipts"
    rec_out.mkdir(exist_ok=True)
    for item in state.get("tools", []):
        exp = item["experiment"]
        rp = root / "receipts" / f"{exp}.json"
        cp = root / "receipts" / f"{exp}.py"
        if rp.is_file():
            rec = read(rp)
            sanitized = {k: v for k, v in rec.items() if k not in ("nonce", "hmac_sha256")}
            save(rec_out / f"{exp}.json", sanitized)
            exported_files.append(f"receipts/{exp}.json")
        if cp.is_file():
            shutil.copy2(cp, rec_out / f"{exp}.py")
            exported_files.append(f"receipts/{exp}.py")

    manifest = {
        "run_id": state["run"],
        "run_mode": state["run_mode"],
        "arm": state["arm"],
        "model": state["model"],
        "question": state["question"],
        "process_status": state["status"],
        "acceptance_status": acc["acceptance_status"],
        "valid_complete": acc["valid_complete"],
        "calls": state["calls"],
        "elapsed_s": state["elapsed"],
        "cny": state["cny"],
        "exported_files": sorted(exported_files),
        "exported_utc": _utc(),
    }
    save(dest / "export_manifest.json", manifest)
    save(dest / "acceptance.json", acc)
    return manifest
