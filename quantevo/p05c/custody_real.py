"""Track A2: Real Pi Agent Rollout Independent Custody Executor (`quantevo.p05c.custody_real`).

Fixes P05-B `custody_agent.py`'s missing live rollout executor and mock zero usage:
1. `freeze`: pins immutable SHA-256 of the actual Harness directory bundle (`harness.bundle`),
   model spec, hidden task list (`tasks.json`), and input data manifest BEFORE execution.
2. `grade`: verifies out-of-band `--pin <manifest_sha256>`, enforces strict single-shot
   execution (`O_CREAT | O_EXCL` on `execution.jsonl`), unpacks the exact frozen Harness
   bundle into an isolated read-only directory, executes REAL containerized Pi Agent sessions
   (`run_p05c_pi_session`) with real metered `usage.json` tokens/CNY/wall-clock, independently
   evaluates via Evaluator V2, and releases ONLY aggregate metrics (`aggregate_release.json`)
   while keeping per-task traces strictly inside `_custodian_private/`.
3. Honest governance disclosure: when executed on the developer's local machine, explicitly
   records `organizational_isolation: false (developer_hosted_custody_verification)` so a
   developer-run hidden evaluation is NEVER misrepresented as an external organizational blind test!
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import secrets
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from quantevo.p04 import ROOT, read, save
from quantevo.p04.nova_bridge import ensure_nova_on_path, load_nova_modules
from quantevo.p04.proposer import pack_harness_dir
from quantevo.p04d.long_panel import build_long_horizon_panel
from quantevo.p05b.research_service import TrustedResearchServiceB, start_research_sidecar_b
from quantevo.p05b.synth_panel import build_synthetic_panel
from quantevo.secrets import load_llm_secret

from . import BANNED_MODELS, LAB, OUT
from .gateway_c5 import start_docker_gateway_c5
from .memory_v2 import DualMemoryStore
from .session_c5 import build_p05c_gw_cfg, run_p05c_pi_session


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def prepare_and_freeze_custody_case(
    *,
    case_dir: Path,
    harness_dir: Path,
    harness_label: str,
    model_key: str,
    tasks: list[dict[str, Any]],
    panel_kind: str = "real_16y",
) -> dict[str, Any]:
    """Pack a frozen Harness bundle + model spec + hidden tasks and compute immutable manifest SHA-256."""
    cfg = read(ROOT / "configs" / "p05c.json")
    m_id = cfg["models"][model_key]["id"]
    if m_id in BANNED_MODELS:
        raise PermissionError(f"Banned model: {m_id}")

    case_dir = Path(case_dir)
    if case_dir.exists():
        shutil.rmtree(case_dir)
    case_dir.mkdir(parents=True, exist_ok=True)

    bundle_src, h_sha = pack_harness_dir(harness_dir)
    (case_dir / "harness.bundle").write_bytes(bundle_src.encode("utf-8"))
    save(
        case_dir / "harness_meta.json",
        {"harness_label": harness_label, "harness_sha256": h_sha, "source_name": harness_dir.name},
    )
    save(
        case_dir / "model_spec.json",
        {
            "model_key": model_key,
            "model_id": m_id,
            "temperature": cfg["temperature"],
            "panel_kind": panel_kind,
            "pi_image": cfg["pi_image"],
        },
    )
    save(case_dir / "tasks.json", tasks)

    if panel_kind == "real_16y":
        _, man = build_long_horizon_panel(force=False)
        data_pin = {"panel_kind": "real_16y", "panel_sha256": man["panel_sha256"]}
    else:
        _, man = build_synthetic_panel(n_days=620, n_stocks=120, seed=int(cfg["seed"]), force=False)
        data_pin = {"panel_kind": "synthetic", "panel_sha256": man["panel_sha256"]}
    save(case_dir / "data_pin.json", data_pin)

    pinned_files = ("harness.bundle", "harness_meta.json", "model_spec.json", "tasks.json", "data_pin.json")
    manifest = {
        "custody_protocol": "quantevo-p05c-real-pi-custody-v2",
        "frozen_utc": _utc(),
        "files": {f: _sha_file(case_dir / f) for f in pinned_files},
    }
    raw = json.dumps(manifest, sort_keys=True, indent=2, ensure_ascii=False).encode("utf-8")
    m_sha = hashlib.sha256(raw).hexdigest()
    (case_dir / "manifest.json").write_bytes(raw)
    return {"manifest_sha256": m_sha, "manifest": manifest, "case_dir": str(case_dir)}


def grade_custody_case_real_pi(
    case_dir: Path,
    *,
    approved_pin: str,
    budget_cny: float = 31.55,
    port: int = 18350,
    organizational_isolation: bool = False,
) -> dict[str, Any]:
    """Execute REAL containerized Pi Agent rollouts against pinned Harness bundle and emit aggregate-only release."""
    case_dir = Path(case_dir)
    man_p = case_dir / "manifest.json"
    if not man_p.is_file():
        raise FileNotFoundError("manifest.json missing")
    if _sha_file(man_p) != approved_pin:
        raise PermissionError("Manifest SHA-256 mismatch against approved --pin")

    manifest = json.loads(man_p.read_text(encoding="utf-8"))
    for fname, exp_sha in manifest["files"].items():
        fp = case_dir / fname
        if not fp.is_file() or _sha_file(fp) != exp_sha:
            raise PermissionError(f"Pinned file drifted after freeze: {fname}")

    exec_log = case_dir / "execution.jsonl"
    fd = os.open(str(exec_log), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.close(fd)

    def _log(ev: dict[str, Any]) -> None:
        with exec_log.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"ts": _utc(), **ev}, ensure_ascii=False) + "\n")

    cfg = read(ROOT / "configs" / "p05c.json")
    if budget_cny > float(cfg["authorized_budget_cny"]):
        raise ValueError("Budget exceeds authorized P05-C cap")

    h_meta = read(case_dir / "harness_meta.json")
    m_spec = read(case_dir / "model_spec.json")
    tasks = read(case_dir / "tasks.json")
    data_pin = read(case_dir / "data_pin.json")
    model_key = m_spec["model_key"]
    panel_kind = data_pin["panel_kind"]

    # Unpack the exact frozen harness.bundle and verify its live hash matches harness_meta.json!
    priv_dir = case_dir / "_custodian_private"
    priv_dir.mkdir(parents=True, exist_ok=True)
    unpacked_harness = priv_dir / "frozen_harness"
    ensure_nova_on_path(verify=False)
    load_nova_modules(verify=False)["bundle"].unpack((case_dir / "harness.bundle").read_bytes().decode("utf-8"), unpacked_harness)
    _, unpacked_sha = pack_harness_dir(unpacked_harness)
    if unpacked_sha != h_meta["harness_sha256"]:
        raise PermissionError("Unpacked frozen harness hash mismatch!")

    # Load exact pinned dataset
    if panel_kind == "real_16y":
        panel_path, man = build_long_horizon_panel(force=False)
        if man["panel_sha256"] != data_pin["panel_sha256"]:
            raise PermissionError("Real 16y panel drifted after freeze!")
        panel_df = pd.read_parquet(panel_path)
        allow_synth = False
    else:
        panel_path, man = build_synthetic_panel(n_days=620, n_stocks=120, seed=int(cfg["seed"]), force=False)
        if man["panel_sha256"] != data_pin["panel_sha256"]:
            raise PermissionError("Synthetic panel drifted after freeze!")
        panel_df = pd.read_parquet(panel_path)
        allow_synth = True

    _log({"event": "start", "manifest_sha256": approved_pin, "harness_sha256": unpacked_sha, "model": m_spec["model_id"], "n_tasks": len(tasks)})

    # Isolated frozen memory snapshot (zero writeback from hidden eval!)
    base_mem = DualMemoryStore(OUT / "memory")
    frozen_mem = base_mem.freeze_snapshot(priv_dir / "frozen_memory")

    rkey_bytes = secrets.token_bytes(32)
    sidecar_auth = secrets.token_hex(24)
    svc = TrustedResearchServiceB(
        panel_df,
        data_pin["panel_sha256"],
        panel_kind=panel_kind,
        secret_key=rkey_bytes,
        kb=frozen_mem,  # type: ignore[arg-type]
        max_queries_per_run=40,
        receipt_ttl_s=1500.0,
    )
    sidecar_srv, sidecar_port = start_research_sidecar_b(svc, internal_auth_token=sidecar_auth, host="0.0.0.0", port=0)

    max_calls = max(int(t.get("call_budget") or 24) for t in tasks)
    gw_cfg = build_p05c_gw_cfg(cfg, model_key, run_calls=max_calls, run_cny=3.5, stage_cap_cny=budget_cny)
    secret_env = load_llm_secret()
    gw_name, gw_handle = start_docker_gateway_c5(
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

    runs_out: list[dict[str, Any]] = []
    try:
        for t in tasks:
            _log({"event": "task_start", "task_id": t["id"]})
            rm = run_p05c_pi_session(
                cfg=cfg,
                model_key=model_key,
                harness_dir=unpacked_harness,
                task=t,
                block_id=f"custody-{h_meta['harness_label']}",
                arm_name=h_meta["harness_label"],
                gateway_container=gw_name,
                gateway_rt=gw_handle,
                research_svc=svc,
                out_runs_dir=priv_dir / "runs",
                resume_if_exists=False,
            )
            runs_out.append(rm)
            _log(
                {
                    "event": "task_done",
                    "task_id": t["id"],
                    "valid": rm["eval"]["valid_research_complete"],
                    "quality_v2": rm["eval"]["quality_v2"],
                    "cost_cny": rm["cost_cny"],
                    "tokens": rm["total_tokens"],
                    "wall_s": rm["wall_s"],
                }
            )
            if gw_handle.fatal_breaker():
                _log({"event": "fatal_breaker", "reason": gw_handle.fatal_breaker()})
                break
    finally:
        subprocess.run(["docker", "stop", gw_name], capture_output=True)
        sidecar_srv.shutdown()

    n = max(len(runs_out), 1)
    dim_means = {
        d: round(sum(r["eval"]["dimensions"][d]["score"] for r in runs_out) / n, 4)
        for d in ("financial_correctness", "research_depth", "evidence_utilization", "strategy_research_quality", "research_autonomy")
    }
    aggregate = {
        "custody_protocol": "quantevo-p05c-real-pi-custody-v2",
        "real_pi_agent_executed": True,
        "organizational_isolation": bool(organizational_isolation),
        "isolation_disclosure": (
            "Executed by external independent custodian."
            if organizational_isolation
            else "Developer-hosted custody verification on held-out tasks never shown to Proposer or Selection; NOT an externally isolated organizational blind test."
        ),
        "manifest_sha256": approved_pin,
        "harness_label": h_meta["harness_label"],
        "harness_sha256": unpacked_sha,
        "model_id": m_spec["model_id"],
        "panel_kind": panel_kind,
        "evaluated": len(runs_out),
        "passed": sum(1 for r in runs_out if r["eval"]["valid_research_complete"]),
        "fatal_violation_runs": sum(1 for r in runs_out if r["eval"]["fatal_violations"]),
        "mean_quality_v2": round(sum(r["eval"]["quality_v2"] for r in runs_out) / n, 4),
        "mean_dimension_scores": dim_means,
        "real_total_cost_cny": round(sum(r["cost_cny"] for r in runs_out), 6),
        "real_total_tokens": int(sum(r["total_tokens"] for r in runs_out)),
        "real_total_wall_s": round(sum(r["wall_s"] for r in runs_out), 2),
        "released_utc": _utc(),
    }
    save(case_dir / "aggregate_release.json", aggregate)
    _log({"event": "finish", "evaluated": len(runs_out), "passed": aggregate["passed"], "cost_cny": aggregate["real_total_cost_cny"]})
    return aggregate


def main() -> None:
    ap = argparse.ArgumentParser(description="QuantEvo P05-C Real Pi Agent Custody Executor")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_gr = sub.add_parser("grade")
    p_gr.add_argument("case_dir")
    p_gr.add_argument("--pin", required=True)
    p_gr.add_argument("--budget-cny", type=float, default=31.55)
    p_gr.add_argument("--port", type=int, default=18350)
    args = ap.parse_args()
    if args.cmd == "grade":
        print(json.dumps(grade_custody_case_real_pi(Path(args.case_dir), approved_pin=args.pin, budget_cny=args.budget_cny, port=args.port), indent=2))


if __name__ == "__main__":
    main()
