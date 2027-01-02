"""P05-G Unified Pi Research Runtime (Section 3.2, 3.4 & 7.3).

Fixes ALL remaining P05-F runtime gaps:
1. Control-plane pre-registration event (`preregistration`): captures `notes.md` SHA-256 and
   timestamp strictly BEFORE the first `/evaluate` call (post-hoc `notes.md` cannot pass!).
2. Hard `synthetic_only` data isolation: loads ONLY `build_synthetic_panel` when
   `egress_scope == 'synthetic_only'` (NEVER opening real CSI500 parquet!), and binds `egress_scope`
   into `state.json`, `TrustedResearchServiceB`, and `project_v3` across restarts!
3. Real `B2` Candidate Loading (Section 7.3): loads `base.md`, `skills/*.md`, `extensions/*.ts`,
   and optional `memory_policy.json` from `candidate_dir` (NOT hardcoded `D0`), recording every
   loaded file's SHA-256 and bundle fingerprint into `state.json`!
4. Export re-verification (Section 3.4 #9): `export_research_bundle_g()` re-checks workspace
   snapshot AND re-runs `evaluate_session_acceptance_g()` BEFORE exporting so post-hoc edits
   immediately invalidate stale `accepted_valid`!
5. Strictly enforces the 5 distinct P05-G run modes (`autonomous_cloud_model`,
   `autonomous_local_model`, `mock_sse_replay`, `operator_assisted_run`, `deterministic_pipeline`).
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

from quantevo.p04.proposer import pack_harness_dir
from quantevo.p04c.receipts import verify_receipt
from quantevo.p05b.research_service import PANEL_FIELDS, TrustedResearchServiceB
from quantevo.p05b.synth_panel import build_synthetic_panel
from quantevo.p05c.evaluator_v2 import inspect_factor_ast_evidence
from quantevo.p05c.memory_v2 import DualMemoryStore
from quantevo.p05c.workspace_v2 import snapshot_digest
from quantevo.p05d.evidence import fields

from . import D0, EGRESS_SCOPES, LAB, PANEL, ROOT, RUN_MODES, digest, fingerprint, load_cfg, read, save
from .acceptance import evaluate_session_acceptance_g
from .autonomous import OpenAIChatDriverG
from .delivery_v3 import project_v3

BRIDGE_F = ROOT / "quantevo" / "p05f" / "bridge_f.py"
P05E_TOOL = ROOT / "quantevo" / "p05e" / "tool.py"


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def atomic(path: Path, obj: Any) -> None:
    tmp = path.with_suffix(path.suffix + ".new")
    save(tmp, obj)
    # A Windows reader may open a checkpoint briefly without FILE_SHARE_DELETE.
    for attempt in range(11):
        try:
            tmp.replace(path)
            break
        except PermissionError:
            if os.name != "nt" or attempt == 10:
                raise
            time.sleep(0.05)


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


def _resolve_harness_dir(arm: str, *, candidate_dir: Path | None, cfg: dict[str, Any]) -> Path | None:
    arm_cfg = cfg["arms"][arm]
    if not arm_cfg.get("uses_harness_dir"):
        return None
    if arm == "B2":
        if candidate_dir is None:
            raise ValueError("Arm B2 requires an explicit independent candidate_dir")
        cdir = Path(candidate_dir)
        if (cdir / "files").is_dir():
            cdir = cdir / "files"
        if not cdir.is_dir():
            raise FileNotFoundError(f"B2 candidate directory not found: {cdir}")
        return cdir
    if candidate_dir is not None:
        return Path(candidate_dir)
    rel = arm_cfg.get("default_harness_dir")
    return (ROOT / rel) if rel else D0


def _build_prompt_and_load_harness(
    *,
    question: str,
    arm: str,
    harness_dir: Path | None,
    config_dir: Path,
    egress_scope: str,
    parent_evidence_text: str,
    cfg: dict[str, Any],
) -> tuple[str, dict[str, Any]]:
    arm_cfg = cfg["arms"][arm]
    panel_desc = "synthetic test panel (620d x 120 stocks, synthetic_only)" if egress_scope == "synthetic_only" else "dynamic CSI500 (2009-2025)"
    prompt = (
        f"{question}\n\n"
        "## Execution Environment & Trusted Research Contract\n"
        f"- Market panel: {panel_desc}. Inspect `/data/schema.json` for exact available fields.\n"
        "- Write `/workspace/notes.md` with your pre-registered hypothesis, economic mechanism, and falsification criteria BEFORE running your first `/evaluate.py` call (control plane timestamps pre-registration!).\n"
        "- Write `/workspace/factor.py` exposing `compute(data) -> DataFrame` (dates x securities, strictly causal historical data only).\n"
        "- Evaluate factor: `python3 /evaluate.py --hypothesis \"<concise hypothesis>\"` (fixed direction `+1`; encode negative sign in code).\n"
        "- Run portfolio backtest: `python3 /tools/backtest.py --label \"<label>\"` (biweekly Top-50, 0x/1x/2x fees).\n"
        "- Write `/workspace/claims.json` containing `evidence_citations` (each entry binding `experiment_id`, `metric_name`, `signed_value`, `unit` in `decimal|percent|bps|ratio`, `data_snapshot`, `source_code_hash`, `receipt_fingerprint`), plus `final_experiment_id` and `version_lineage` if multiple versions were tested.\n"
        "- Write `/workspace/report.md` suitable for professional quant researchers (core conclusion, hypothesis, economic mechanism, data/scope, factor formula, experimental design, matched controls, Rank IC & stability, portfolio backtest, risk exposures, turnover & cost, falsification, limitations, next steps) citing exact verified signed receipt numbers.\n"
        "- Negative results, hypothesis rejection, and early stopping when falsified are explicitly encouraged.\n"
    )
    if parent_evidence_text:
        prompt += f"\n## Control-Plane Re-Verified Parent Evidence\n{parent_evidence_text}\n"

    loaded_files: dict[str, str] = {}
    bundle_sha = None
    memory_policy: dict[str, Any] = {"enabled": bool(arm_cfg.get("uses_memory", False)), "top_k": 2}

    if harness_dir is not None:
        _, bundle_sha = pack_harness_dir(harness_dir)
        base_p = harness_dir / "base.md"
        if arm_cfg.get("uses_skills") and base_p.is_file():
            prompt += "\n" + base_p.read_text(encoding="utf-8")
            loaded_files["base.md"] = digest(base_p)
        skills_dir = harness_dir / "skills"
        if arm_cfg.get("uses_skills") and skills_dir.is_dir():
            for sp in sorted(skills_dir.glob("*.md")):
                prompt += "\n" + sp.read_text(encoding="utf-8")
                loaded_files[f"skills/{sp.name}"] = digest(sp)
        if arm_cfg.get("uses_extension"):
            ext_candidates = sorted((harness_dir / "extensions").glob("*.ts")) if (harness_dir / "extensions").is_dir() else []
            if ext_candidates:
                ext_src = ext_candidates[0]
                (config_dir / "ext.ts").write_bytes(ext_src.read_bytes())
                loaded_files[f"extensions/{ext_src.name}"] = digest(ext_src)
        mp_path = harness_dir / "memory_policy.json"
        if mp_path.is_file():
            memory_policy = read(mp_path)
            loaded_files["memory_policy.json"] = digest(mp_path)

    return prompt, {
        "harness_dir": str(harness_dir) if harness_dir else None,
        "loaded_bundle_sha256": bundle_sha,
        "loaded_harness_files": loaded_files,
        "memory_policy": memory_policy,
    }


_KB_LEAK_BLOCKLIST = (
    "lowturn",
    "low_turn",
    "low-turn",
    "low turnover",
    "skip-momentum",
    "skip_mom",
    "b25ee50d",
    "ew_50_50",
    "0.04237",
    "0.04068",
    "open_buy",
    "open-buy",
    "overnight_buy",
    "开盘买压",
    "隔夜买压",
    "p05e",
)


def _sanitize_pilot_memory_g(mem_dir: Path) -> None:
    """Section 5 anti-leakage: strip historical Task-1 / P05-E conclusions, formulas, and results from KB."""
    store = DualMemoryStore(mem_dir)
    fin = store.load_financial()
    clean_fin = []
    for item in fin:
        blob = json.dumps(item, ensure_ascii=False).lower()
        if any(tok in blob for tok in _KB_LEAK_BLOCKLIST):
            continue
        clean_fin.append(item)
    store.fin_path.write_text(json.dumps(clean_fin, indent=2, ensure_ascii=False), encoding="utf-8")


def prepare_session_g(
    *,
    name: str,
    question: str,
    arm: str = "B1",
    run_mode: str = "autonomous_cloud_model",
    egress_scope: str = "signed_aggregate_only",
    model_id: str | None = None,
    task_id: str = "open",
    chain_id: str | None = None,
    candidate_dir: Path | None = None,
    base_dir: Path | None = None,
    parent_evidence_text: str = "",
    extra_state: dict[str, Any] | None = None,
    cfg: dict[str, Any] | None = None,
) -> Path:
    c = cfg or load_cfg()
    if run_mode not in RUN_MODES:
        raise ValueError(f"Unsupported run_mode: {run_mode}")
    if egress_scope not in EGRESS_SCOPES:
        raise ValueError(f"Unsupported egress_scope: {egress_scope}")
    if arm not in c["arms"]:
        raise ValueError(f"Unknown arm: {arm}")

    hdir = _resolve_harness_dir(arm, candidate_dir=candidate_dir, cfg=c)
    root = work_dir(name, base=base_dir)
    root.mkdir(parents=True, exist_ok=False)
    for part in ("workspace", "trace", "config", "requests", "answers", "receipts", "memory"):
        (root / part).mkdir()

    eff_model = model_id or (c["billing"]["primary_model"] if run_mode == "autonomous_cloud_model" else "local-replay")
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

    if egress_scope == "synthetic_only":
        _, sman = build_synthetic_panel(n_days=620, n_stocks=120, seed=50520263, force=False)
        panel_sha = sman["panel_sha256"]
        panel_kind = "synthetic"
        save(config / "schema.json", {"fields": list(PANEL_FIELDS), "period": "synthetic_620d", "market": "synthetic_120_stocks", "panel_sha256": panel_sha})
    else:
        panel_sha = read(ROOT / "experiments/p05a/finance-plan.json")["snapshot"]
        panel_kind = "real_16y"
        save(config / "schema.json", {"fields": list(PANEL_FIELDS), "period": "2009-2025", "market": "dynamic CSI500", "panel_sha256": panel_sha})

    prompt, loaded_meta = _build_prompt_and_load_harness(
        question=question,
        arm=arm,
        harness_dir=hdir,
        config_dir=config,
        egress_scope=egress_scope,
        parent_evidence_text=parent_evidence_text,
        cfg=c,
    )
    (config / "prompt").write_text(prompt, encoding="utf-8")

    if loaded_meta["memory_policy"].get("enabled", False):
        _sanitize_pilot_memory_g(root / "memory")

    state: dict[str, Any] = {
        "run": name,
        "chain_id": chain_id or name,
        "task_id": task_id,
        "arm": arm,
        "run_mode": run_mode,
        "egress_scope": egress_scope,
        "panel_kind": panel_kind,
        "panel_sha256": panel_sha,
        "model": eff_model,
        "question": question,
        "harness_loading": loaded_meta,
        "status": "ready",
        "acceptance_status": "pending",
        "valid_complete": False,
        "calls": 0,
        "limit": int(c["runtime"]["max_calls"]),
        "max_seconds": int(c["runtime"]["max_seconds"]),
        "checkpoint_seconds": int(c["runtime"]["checkpoint_seconds"]),
        "query_index": 0,
        "cny": 0.0,
        "remaining_cny": float(c["billing"]["per_run_cap_cny"]) if run_mode == "autonomous_cloud_model" else 0.0,
        "elapsed": 0.0,
        "model_wait_s": 0.0,
        "preregistration": {
            "first_notes_utc": None,
            "first_notes_sha256": None,
            "first_experiment_utc": None,
            "preregistered_before_first_eval": False,
        },
        "tools": [],
        "verified_history": {},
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


def _docker_command_g(root: Path, cfg: dict[str, Any]) -> list[str]:
    mounts = {
        "/config": root / "config",
        "/trace": root / "trace",
        "/workspace": root / "workspace",
        "/data/schema.json": root / "config/schema.json",
        "/bridge.py": BRIDGE_F,
        "/evaluate.py": P05E_TOOL,
        "/tools/backtest.py": P05E_TOOL,
        "/tools/kb_query.py": P05E_TOOL,
    }
    if cfg.get("h"):
        for path in ("/evaluate.py", "/tools/backtest.py", "/tools/research.py"):
            mounts[path] = ROOT / "quantevo/p05h/tool.py"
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


def _init_trusted_service_g(key: bytes, root: Path, cfg: dict[str, Any], state: dict[str, Any]) -> TrustedResearchServiceB:
    """Section 3.4 #1 & #2: Load ONLY synthetic panel under `synthetic_only`; NEVER load real CSI500!"""
    import pandas as pd
    egress_scope = state.get("egress_scope", "signed_aggregate_only")
    if egress_scope == "synthetic_only":
        spath, sman = build_synthetic_panel(n_days=620, n_stocks=120, seed=50520263, force=False)
        if sman["panel_sha256"] != state["panel_sha256"]:
            raise ValueError("Synthetic panel SHA drift detected")
        df = pd.read_parquet(spath)
        p_kind = "synthetic"
        p_sha = sman["panel_sha256"]
    else:
        p_sha = digest(PANEL)
        if p_sha != state["panel_sha256"]:
            raise ValueError("Real 16y CSI500 panel SHA drift detected")
        df = pd.read_parquet(PANEL)
        p_kind = "real_16y"

    svc = TrustedResearchServiceB(
        df,
        p_sha,
        panel_kind=p_kind,
        secret_key=key,
        kb=DualMemoryStore(root / "memory"),
        max_queries_per_run=int(cfg["runtime"]["max_tool_evals_per_run"]) + 8,
        receipt_ttl_s=float(cfg["runtime"]["receipt_ttl_s"]),
    )
    svc._query_counts[root.name] = int(state.get("query_index", 0))
    return svc


def _observe_preregistration(root: Path, state: dict[str, Any]) -> None:
    """Control-plane observation of `notes.md` strictly BEFORE first `/evaluate`."""
    pr = state.setdefault("preregistration", {
        "first_notes_utc": None,
        "first_notes_sha256": None,
        "first_experiment_utc": None,
        "preregistered_before_first_eval": False,
    })
    notes_p = root / "workspace" / "notes.md"
    if pr.get("first_notes_utc") is None and notes_p.is_file() and notes_p.stat().st_size > 0:
        if state.get("arm") in ("L", "M", "N", "T", "O"):
            from quantevo.p05l.design import validate
            from quantevo.p05i.control import getfile
            if state["arm"] in ("M", "N", "T", "O"):
                from quantevo.p05m.contract import validate as validate_m
                problem = validate_m(getfile(notes_p), state["question"], strict=state.get("method_scope_v2", False))
            else:
                problem = validate(getfile(notes_p))
            if problem:
                state["plan_error"] = problem
                return
            state.pop("plan_error", None)
        if state.get("pair_preview") and not state.get("candidate_ready"):
            return
        pr["first_notes_utc"] = _utc()
        pr["first_notes_sha256"] = digest(notes_p)
        if pr.get("first_experiment_utc") is None:
            pr["preregistered_before_first_eval"] = True


def _capture_900s_checkpoint(root: Path, state: dict[str, Any], elapsed_s: float) -> None:
    cp_path = root / "checkpoint_900s.json"
    if cp_path.is_file():
        return
    ws = root / "workspace"
    atomic(
        cp_path,
        {
            "captured_at_elapsed_s": round(elapsed_s, 2),
            "calls_so_far": state["calls"],
            "tools_completed": len(state["tools"]),
            "report_exists": (ws / "report.md").is_file(),
            "report_bytes": (ws / "report.md").stat().st_size if (ws / "report.md").is_file() else 0,
            "notes_exists": (ws / "notes.md").is_file(),
            "factor_exists": (ws / "factor.py").is_file(),
            "claims_exists": (ws / "claims.json").is_file(),
            "captured_utc": _utc(),
        },
    )


def _checkpoint(root: Path, state: dict[str, Any]) -> None:
    state["snapshot"] = snapshot_digest(root / "workspace")
    state["history"] = snapshot_digest(root / "trace")
    atomic(root / "state.json", state)


def verify_parent_evidence_g(parent_root: Path) -> dict[str, Any]:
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
        ok_sig, _ = verify_receipt(rec, p_key, expected_run_id=p_state["run"], expected_task_id=p_state.get("task_id", "open"), now=float(rec.get("expires_at", 0)) - 1.0)
        ok_hash = fingerprint(rec) == item.get("source") and digest(code_p) == item.get("code") and digest(code_p).startswith(str(rec.get("factor_code_sha256") or ""))
        ast_info = inspect_factor_ast_evidence(code_txt)
        prefix_ok = True if item["name"] != "/evaluate" else ((rec.get("causality") or {}).get("passed") is True)
        if ok_sig and ok_hash and rec.get("status") == "ok" and ast_info["parse_ok"] and not ast_info["lookahead_smells"] and prefix_ok:
            verified_items.append({
                "experiment": exp,
                "tool": item["name"],
                "kind": rec.get("receipt_kind"),
                "code_sha256": item["code"],
                "data_snapshot": p_state.get("panel_sha256"),
                "metrics": fields(rec, rec),
                "source_fingerprint": item["source"],
            })
    return {
        "parent_run": p_state["run"],
        "parent_question": p_state["question"],
        "parent_egress_scope": p_state.get("egress_scope"),
        "reverified_receipts": verified_items,
        "reverified_utc": _utc(),
    }


def prepare_followup_g(
    *,
    parent_root: Path,
    question: str,
    child_name: str | None = None,
    cfg: dict[str, Any] | None = None,
) -> Path:
    p_state = read(parent_root / "state.json")
    if p_state["status"] not in ("report_available", "completed"):
        raise ValueError(f"Parent session not completed: {p_state['status']}")
    vpkg = verify_parent_evidence_g(parent_root)
    lines = [f"Parent run `{vpkg['parent_run']}` (egress_scope={vpkg['parent_egress_scope']}):"]
    for it in vpkg["reverified_receipts"]:
        lines.append(f"- `{it['experiment']}` ({it['kind']}, sha={it['code_sha256'][:12]}, fp={it['source_fingerprint'][:12]}): {json.dumps(it['metrics'], ensure_ascii=False)}")
    cname = child_name or f"{parent_root.name}-f-{secrets.token_hex(3)}"
    hdir = Path(p_state["harness_loading"]["harness_dir"]) if (p_state.get("harness_loading") or {}).get("harness_dir") else None
    child_root = prepare_session_g(
        name=cname,
        question=question,
        arm=p_state["arm"],
        run_mode=p_state["run_mode"],
        egress_scope=p_state["egress_scope"],  # Inherit parent egress_scope strictly!
        model_id=p_state["model"],
        task_id=p_state.get("task_id", "open"),
        chain_id=p_state.get("chain_id", p_state["run"]),
        candidate_dir=hdir,
        base_dir=parent_root.parent,
        parent_evidence_text="\n".join(lines),
        extra_state={"parent": p_state["run"], "prior_snapshot": p_state.get("snapshot")},
        cfg=cfg,
    )
    prior_dir = child_root / "workspace" / "prior"
    prior_dir.mkdir(exist_ok=True)
    for fname in ("factor.py", "notes.md", "report.md"):
        src = parent_root / "workspace" / fname
        if src.is_file() and not src.is_symlink():
            (prior_dir / fname).write_bytes(src.read_bytes())
    save(prior_dir / "verified_parent_evidence.json", vpkg)
    return child_root


def run_session_g(
    root: Path,
    *,
    driver: OpenAIChatDriverG | None = None,
    fixture: Callable[[int, dict[str, Any]], dict[str, Any]] | None = None,
    task_spec: dict[str, Any] | None = None,
    cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    c = cfg or load_cfg()
    with exclusive(root):
        return _run_session_locked_g(root, driver=driver, fixture=fixture, task_spec=task_spec, cfg=c)


def _run_session_locked_g(
    root: Path,
    *,
    driver: OpenAIChatDriverG | None,
    fixture: Callable[[int, dict[str, Any]], dict[str, Any]] | None,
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
    mem_pol = (s.get("harness_loading") or {}).get("memory_policy") or {"enabled": bool(arm_cfg.get("uses_memory", False)), "top_k": 2}
    use_memory = bool(mem_pol.get("enabled", False))
    egress_scope = s.get("egress_scope", "signed_aggregate_only")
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
    proc = subprocess.Popen(_docker_command_g(root, cfg), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=stderr_fh)
    try:
        assert proc.stdout is not None and proc.stdin is not None
        for line in proc.stdout:
            endpoint, body = json.loads(line)
            _observe_preregistration(root, s)
            elapsed_total = float(s.get("elapsed", 0.0)) + (time.monotonic() - start)
            if elapsed_total >= cp_s:
                _capture_900s_checkpoint(root, s, elapsed_total)

            if endpoint == "/v1/chat/completions":
                if cfg.get("i"):
                    if cfg.get("k"):
                        from quantevo.p05k.recovery import checkpoint
                        if s["arm"] in ("L", "M", "N", "T", "O"):
                            from quantevo.p05l.recovery import checkpoint
                    elif cfg.get("j"):
                        from quantevo.p05j.review import checkpoint
                    else:
                        from quantevo.p05i.control import checkpoint
                    checkpoint(root, s, elapsed_total)
                    elapsed_total = float(s.get("elapsed", 0.0)) + (time.monotonic() - start)
                if cfg.get("k") and (root / "pause").exists() and not s.get("submitted"):
                    s["paused"] = True
                    answer = {"interrupt": True}
                elif cfg.get("i") and s.get("submitted") and elapsed_total < max_s:
                    # Local terminal acknowledgement only. Never inject a research answer.
                    answer = {"content": "Submission received for independent verification."}
                elif s["calls"] >= s["limit"] or elapsed_total >= max_s or s.get("draft_stop"):
                    s["status"] = "exhausted"
                    answer: dict[str, Any] = {"interrupt": True}
                else:
                    try:
                        clean, evidence = project_v3(
                            body,
                            key,
                            s["run"],
                            s.get("task_id", "open"),
                            seen,
                            issued,
                            egress_scope=egress_scope,
                            allowed_models=allowed_models,
                            digest=use_digest,
                            verified_history=verified_history,
                        )
                        if cfg.get("k"):
                            from quantevo.p05k.recovery import project
                            if s["arm"] in ("L", "M", "N", "T", "O"):
                                from quantevo.p05l.recovery import project
                            packet = project(root, s, clean, elapsed_total)
                        elif cfg.get("i"):
                            from quantevo.p05i.control import project
                            packet = project(root, s, clean, elapsed_total)
                        elif cfg.get("h"):
                            from quantevo.p05h.controller import project
                            packet = project(root, s, clean, elapsed_total)
                    except (ValueError, PermissionError) as exc:
                        s["status"] = "egress_blocked"
                        s["stop_reason"] = f"{type(exc).__name__}: {exc}"
                        atomic(root / "state.json", s)
                        answer = {"interrupt": True}
                        proc.stdin.write((json.dumps(answer, ensure_ascii=False) + "\n").encode("utf-8"))
                        proc.stdin.flush()
                        continue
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
                    if cfg.get("h"):
                        entry["summaries"] = packet
                    s.setdefault("delivery", []).append(entry)
                    atomic(root / "state.json", s)

                    dest = root / "answers" / f"{n}.json"
                    if driver is not None:
                        s["status"] = "awaiting_model"
                        atomic(root / "state.json", s)
                        try:
                            answer = driver.complete(
                                run_id=s["run"],
                                chain_id=s["chain_id"],
                                attempt_index=n,
                                sanitized_request=received,
                            )
                        except PermissionError as exc:
                            s["status"] = "budget_stopped"
                            s["stop_reason"] = f"PermissionError: {exc}"
                            led_sum = driver.ledger.summary(chain_id=s["chain_id"])
                            s["cny"] = led_sum["total_conservative_cny"]
                            s["remaining_cny"] = led_sum["remaining_cny"]
                            atomic(root / "state.json", s)
                            if led_sum.get("breaker_tripped"):
                                raise
                            answer = {"interrupt": True}
                        else:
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

                    if not (cfg.get("h") and s["status"] == "budget_stopped"):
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
                    answer = DualMemoryStore(root / "memory").search(
                        body.get("query", ""),
                        category="financial_knowledge",
                        top_k=int(mem_pol.get("top_k", 2)),
                    )

            elif endpoint == "/research" and cfg.get("h"):
                if cfg.get("k"):
                    from quantevo.p05k.recovery import dispatch
                    if s["arm"] in ("L", "M", "N", "T", "O"):
                        from quantevo.p05l.recovery import dispatch
                elif cfg.get("i"):
                    from quantevo.p05i.control import dispatch
                else:
                    from quantevo.p05h.controller import dispatch
                if s["arm"]=="O":
                    from quantevo.p05o.native import dispatch
                answer, svc = dispatch(root, s, cfg, body, svc, elapsed_total)
                atomic(root / "state.json", s)
            elif endpoint in ("/evaluate", "/backtest") and not cfg.get("h"):
                _observe_preregistration(root, s)
                if s["preregistration"].get("first_experiment_utc") is None:
                    s["preregistration"]["first_experiment_utc"] = _utc()
                max_tools = int(cfg["runtime"]["max_tool_evals_per_run"])
                if not isinstance(body, dict) or len(s["tools"]) >= max_tools or len(str(body.get("code") or "")) > 30000 or int(body.get("direction", 1)) != 1:
                    answer = {"error": "tool_scope_or_direction_violation"}
                else:
                    code_bytes = str(body.get("code") or "").encode("utf-8")
                    sha = hashlib.sha256(code_bytes).hexdigest()
                    exp = f"exp{len(s['tools']) + 1}"
                    if not code_bytes.strip():
                        answer = {"error": "empty factor"}
                    else:
                        t_tool = time.monotonic()
                        if svc is None:
                            svc = _init_trusted_service_g(key, root, cfg, s)
                        fn = svc.evaluate_and_sign if endpoint == "/evaluate" else svc.backtest_and_sign
                        answer = fn(
                            code_bytes=code_bytes,
                            experiment_id=exp,
                            run_id=s["run"],
                            task_id=s.get("task_id", "open"),
                            direction=1,
                        )
                        import gc as _gc
                        _gc.collect()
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
                            "panel_kind": s["panel_kind"],
                            "status": answer.get("status"),
                            "source": source,
                            "seconds": round(time.monotonic() - t_tool, 3),
                            "hypothesis": body.get("hypothesis", ""),
                            "label": body.get("label", ""),
                            "direction": 1,
                        })
                        atomic(root / "state.json", s)
            else:
                answer = {"fault": 403}

            proc.stdin.write((json.dumps(answer, ensure_ascii=False) + "\n").encode("utf-8"))
            proc.stdin.flush()

        rc = proc.wait(timeout=20)
        if cfg.get("k") and s.pop("paused", False):
            s["status"] = "interrupted"
        elif s["status"] not in ("exhausted", "budget_stopped", "egress_blocked"):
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
        _observe_preregistration(root, s)
        _checkpoint(root, s)

    if cfg.get("i"):
        from quantevo.p05i.control import finish
        acc = finish(root, s)
    elif cfg.get("h"):
        from quantevo.p05h.grade import assess
        acc = assess(root)
    else:
        acc = evaluate_session_acceptance_g(root, task_spec=task_spec)
    s["acceptance_status"] = acc["acceptance_status"]
    s["valid_complete"] = acc["valid_complete"]
    _checkpoint(root, s)
    return {"state": s, "acceptance": acc}


def export_research_bundle_g(root: Path, dest: Path, *, task_spec: dict[str, Any] | None = None) -> dict[str, Any]:
    """Section 3.4 #9: Re-check workspace snapshot & re-run acceptance BEFORE exporting!"""
    root = Path(root)
    dest = Path(dest)
    state = read(root / "state.json")
    cur_snap = snapshot_digest(root / "workspace")
    workspace_drifted = ("snapshot" in state) and (cur_snap != state["snapshot"])

    # Always re-evaluate live workspace rather than trusting stale cached acceptance.json!
    acc = evaluate_session_acceptance_g(root, task_spec=task_spec)
    if workspace_drifted:
        acc["workspace_drifted_after_completion"] = True
        acc["valid_complete"] = False
        acc["acceptance_status"] = "invalidated_workspace_drift_after_completion"
        acc["stages"]["6_final_valid_complete"] = False

    dest.mkdir(parents=True, exist_ok=True)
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
            save(rec_out / f"{exp}.json", {k: v for k, v in rec.items() if k not in ("nonce", "hmac_sha256")})
            exported_files.append(f"receipts/{exp}.json")
        if cp.is_file():
            shutil.copy2(cp, rec_out / f"{exp}.py")
            exported_files.append(f"receipts/{exp}.py")

    manifest = {
        "run_id": state["run"],
        "run_mode": state["run_mode"],
        "egress_scope": state.get("egress_scope"),
        "arm": state["arm"],
        "model": state["model"],
        "workspace_drifted_after_completion": workspace_drifted,
        "acceptance_status": acc["acceptance_status"],
        "valid_complete": acc["valid_complete"],
        "exported_files": sorted(exported_files),
        "exported_utc": _utc(),
    }
    save(dest / "export_manifest.json", manifest)
    save(dest / "acceptance.json", acc)
    return manifest
