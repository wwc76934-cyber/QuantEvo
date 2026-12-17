"""Track G: Controlled Two-Memory Behavioral Transfer Verification (`quantevo.p05c.memory_transfer_exp`).

Tests whether the Research Agent ACTUALLY changes research behavior and improves outcomes
when given Financial Research Memory + Harness Evolution Memory (`Memory-ON`) versus an
empty knowledge base (`Memory-OFF`) — NOT merely logging KB query calls!

Measures behavioral transfer metrics on paired tasks:
- `kb_queries` (whether agent queried memory)
- `eval_count` & `redundant_trials` (reduced duplicate experimentation?)
- `calls_used` & `cost_cny` (more efficient budget utilization?)
- `verdict_ok` & `quality_v2` (better falsification/incremental hypothesis quality?)
"""
from __future__ import annotations

import argparse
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
from quantevo.secrets import load_llm_secret

from . import LAB, OUT
from .gateway_c5 import start_docker_gateway_c5
from .harness_r0c import ensure_r0c_and_sham
from .memory_v2 import DualMemoryStore
from .session_c5 import build_p05c_gw_cfg, run_p05c_pi_session

TRANSFER_TASKS = ("dev_falsify_volshock_16y", "sel_turn_accel_falsify_16y", "dev_multileg_strat_16y")


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _make_empty_memory_store(dest: Path) -> DualMemoryStore:
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "financial_memory.json").write_text("[]", encoding="utf-8")
    (dest / "harness_memory.json").write_text("[]", encoding="utf-8")
    return DualMemoryStore(dest, read_only=True)


def run_memory_transfer_experiment(
    *,
    research_model_key: str = "R_GLM53F",
    budget_cny: float = 31.55,
    harness_dir: Path | None = None,
    harness_label: str = "R0-C",
) -> dict[str, Any]:
    cfg = read(ROOT / "configs" / "p05c.json")
    if harness_dir is None:
        harness_dir, _, _, _ = ensure_r0c_and_sham(force=False)

    panel_path, man = build_long_horizon_panel(force=False)
    panel_df = pd.read_parquet(panel_path)

    mem_on = DualMemoryStore(OUT / "memory").freeze_snapshot(LAB / "mem_transfer_on")
    mem_off = _make_empty_memory_store(LAB / "mem_transfer_off")

    rkey_bytes = secrets.token_bytes(32)
    sidecar_auth = secrets.token_hex(24)
    svc = TrustedResearchServiceB(
        panel_df,
        man["panel_sha256"],
        panel_kind="real_16y",
        secret_key=rkey_bytes,
        kb=mem_on,  # type: ignore[arg-type]
        max_queries_per_run=40,
        receipt_ttl_s=1500.0,
    )
    sidecar_srv, sidecar_port = start_research_sidecar_b(svc, internal_auth_token=sidecar_auth, host="0.0.0.0", port=0)

    secret_env = load_llm_secret()
    gw_cfg = build_p05c_gw_cfg(cfg, research_model_key, run_calls=26, run_cny=2.5, stage_cap_cny=budget_cny)
    gw_name, gw_handle = start_docker_gateway_c5(
        gw_cfg,
        gateway_image=cfg["gateway_image"],
        ledger_dir=LAB / "ledger",
        tickets_dir=LAB / "tickets",
        secret_env=secret_env,
        port=18360,
        receipt_key_hex=rkey_bytes.hex(),
        allow_synthetic_ids=False,
        stats_sidecar_url=f"http://host.docker.internal:{sidecar_port}",
        stats_sidecar_auth=sidecar_auth,
    )

    pairs: list[dict[str, Any]] = []
    runs_dir = OUT / "runs_memory_transfer"
    try:
        for idx, tid in enumerate(TRANSFER_TASKS):
            task = cfg["tasks"][tid]
            order = "OFF_FIRST" if idx % 2 == 0 else "ON_FIRST"
            blk = f"mem-p{idx}"

            def _run_arm(arm: str, kb_obj: DualMemoryStore) -> dict[str, Any]:
                svc.kb = kb_obj  # type: ignore[assignment]
                return run_p05c_pi_session(
                    cfg=cfg,
                    model_key=research_model_key,
                    harness_dir=harness_dir,
                    task=task,
                    block_id=blk,
                    arm_name=arm,
                    gateway_container=gw_name,
                    gateway_rt=gw_handle,
                    research_svc=svc,
                    out_runs_dir=runs_dir,
                )

            if order == "OFF_FIRST":
                r_off = _run_arm("MEM_OFF", mem_off)
                r_on = _run_arm("MEM_ON", mem_on)
            else:
                r_on = _run_arm("MEM_ON", mem_on)
                r_off = _run_arm("MEM_OFF", mem_off)

            def _extract_beh(rm: dict[str, Any]) -> dict[str, Any]:
                ev = rm["eval"]
                rd = ev["dimensions"]["research_depth"]
                eu = ev["dimensions"]["evidence_utilization"]
                ra = ev["dimensions"]["research_autonomy"]
                rdir = Path(rm["run_dir"])
                kb_p = rdir / "kb_queries.json"
                kb_q = len(read(kb_p)) if kb_p.is_file() else int(rm.get("kb_queries", 0))
                tot_ev = int(ra.get("total_evals", rd.get("eval_count", 0)))
                sub_h = int(ra.get("substantive_hyp_count", rd.get("unique_ast_fingerprints", 0)))
                red_t = max(0, tot_ev - sub_h)
                return {
                    "run_id": rm["run_id"],
                    "valid": ev["valid_research_complete"],
                    "quality_v2": ev["quality_v2"],
                    "kb_queries": kb_q,
                    "eval_count": tot_ev,
                    "unique_ast": sub_h,
                    "redundant_trials": red_t,
                    "non_redundant_ratio": float(ra.get("non_redundant_ratio", 0.0)),
                    "verdict_ok": bool(eu.get("verdict_ok")),
                    "calls_used": int(rm["calls_used"]),
                    "cost_cny": float(rm["cost_cny"]),
                }

            b_off = _extract_beh(r_off)
            b_on = _extract_beh(r_on)
            pairs.append(
                {
                    "task_id": tid,
                    "order": order,
                    "mem_off": b_off,
                    "mem_on": b_on,
                    "quality_v2_delta": round(b_on["quality_v2"] - b_off["quality_v2"], 4),
                    "calls_delta": b_on["calls_used"] - b_off["calls_used"],
                    "redundant_trials_delta": b_on["redundant_trials"] - b_off["redundant_trials"],
                    "cost_delta_cny": round(b_on["cost_cny"] - b_off["cost_cny"], 6),
                }
            )
            if gw_handle.fatal_breaker():
                break
    finally:
        health = gw_handle.health()
        subprocess.run(["docker", "stop", gw_name], capture_output=True)
        sidecar_srv.shutdown()

    n = max(len(pairs), 1)
    summary = {
        "n_pairs": len(pairs),
        "mem_off_mean_quality_v2": round(sum(p["mem_off"]["quality_v2"] for p in pairs) / n, 4),
        "mem_on_mean_quality_v2": round(sum(p["mem_on"]["quality_v2"] for p in pairs) / n, 4),
        "quality_v2_delta": round(sum(p["quality_v2_delta"] for p in pairs) / n, 4),
        "mem_on_kb_queries_total": sum(p["mem_on"]["kb_queries"] for p in pairs),
        "mem_off_redundant_total": sum(p["mem_off"]["redundant_trials"] for p in pairs),
        "mem_on_redundant_total": sum(p["mem_on"]["redundant_trials"] for p in pairs),
        "mem_off_calls_total": sum(p["mem_off"]["calls_used"] for p in pairs),
        "mem_on_calls_total": sum(p["mem_on"]["calls_used"] for p in pairs),
        "mem_off_cost_cny": round(sum(p["mem_off"]["cost_cny"] for p in pairs), 6),
        "mem_on_cost_cny": round(sum(p["mem_on"]["cost_cny"] for p in pairs), 6),
        "behavioral_transfer_observed": any(
            (p["mem_on"]["kb_queries"] > 0 and (p["quality_v2_delta"] > 0.01 or p["redundant_trials_delta"] < 0 or p["calls_delta"] < 0))
            for p in pairs
        ),
    }

    out = {
        "stage": "P05c-TrackG-DualMemory-Behavioral-Transfer",
        "harness_label": harness_label,
        "model_key": research_model_key,
        "model_id": cfg["models"][research_model_key]["id"],
        "financial_memory_count": len(mem_on.load_financial()),
        "harness_memory_count": len(mem_on.load_harness()),
        "summary": summary,
        "pairs": pairs,
        "gateway_health": health,
        "finished_utc": _utc(),
    }
    save(OUT / "memory_transfer_experiment.json", out)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--research-model", default="R_GLM53F")
    ap.add_argument("--budget-cny", type=float, default=31.55)
    args = ap.parse_args()
    res = run_memory_transfer_experiment(research_model_key=args.research_model, budget_cny=args.budget_cny)
    print(json.dumps(res["summary"], indent=2))
