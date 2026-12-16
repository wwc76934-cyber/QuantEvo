"""Stage 1: Synthetic Pi Compatibility & Strong-Model Screening (`quantevo.p05b.stage1_models`).

Tests real containerized Pi tool-calling sessions (`bash`, `read`, `write`, `edit`) through
P05-B Gateway V3 (`egress_b.py` + `p05b.db`) strictly on the synthetic financial panel
(`SYN0001..SYN0120`, ZERO real financial data) across 4 modern strong models on SiliconFlow:
- `M1_FLASH`: `zai-org/GLM-5.3-Flash`
- `M0_DEEPSEEK`: `deepseek-ai/DeepSeek-V3.2`
- `M3_QWEN38`: `Qwen/Qwen3.8-27B`
- `M4_KIMI_CODE`: `moonshotai/Kimi-K2.7-Code`

Evaluates every session with the 6-Dimension Research Quality Evaluator to empirically select
the best cost-effective Research Agent and high-capability Research / Proposer model.
"""
from __future__ import annotations

import argparse
import secrets
import subprocess
from typing import Any

import pandas as pd

from quantevo.p04 import ROOT, read, save
from quantevo.secrets import load_llm_secret

from . import LAB, OUT
from .gateway_b import start_docker_gateway_b
from .harness_r0 import ensure_r0_harness
from .knowledge import ResearchKnowledgeBase
from .research_service import TrustedResearchServiceB, start_research_sidecar_b
from .session_b import build_p05b_gw_cfg, run_p05b_pi_session
from .synth_panel import build_synthetic_panel

DEFAULT_MODELS = ("M1_FLASH", "M0_DEEPSEEK", "M3_QWEN38", "M4_KIMI_CODE")
DEFAULT_TASKS = ("synth_inc_falsify", "synth_turnover_adapt")


def run_stage1_model_screen(
    *,
    models: tuple[str, ...] = DEFAULT_MODELS,
    tasks: tuple[str, ...] = DEFAULT_TASKS,
    budget_cny: float = 50.0,
) -> dict[str, Any]:
    cfg = read(ROOT / "configs" / "p05b.json")
    if budget_cny > float(cfg["authorized_budget_cny"]):
        raise ValueError(f"Requested budget {budget_cny} exceeds authorized {cfg['authorized_budget_cny']}")
    secret_env = load_llm_secret()
    r0_dir, r0_man = ensure_r0_harness(force=False)

    synth_path, synth_meta = build_synthetic_panel(n_days=620, n_stocks=120, seed=int(cfg["seed"]), force=False)
    synth_df = pd.read_parquet(synth_path)

    kb = ResearchKnowledgeBase(OUT / "knowledge")
    rkey_bytes = secrets.token_bytes(32)
    sidecar_auth = secrets.token_hex(24)
    svc = TrustedResearchServiceB(
        synth_df,
        synth_meta["panel_sha256"],
        panel_kind="synthetic",
        secret_key=rkey_bytes,
        kb=kb,
        max_queries_per_run=30,
        receipt_ttl_s=1200.0,
    )
    sidecar_srv, sidecar_port = start_research_sidecar_b(svc, internal_auth_token=sidecar_auth, host="0.0.0.0", port=0)

    results: list[dict[str, Any]] = []
    model_summary: dict[str, Any] = {}
    base_port = 18210
    try:
        for m_idx, mkey in enumerate(models):
            m_info = cfg["models"][mkey]
            run_cny = 3.5 if mkey in ("M4_KIMI_CODE", "M2_GLM53") else 2.0
            gw_cfg = build_p05b_gw_cfg(cfg, mkey, run_calls=22, run_cny=run_cny, stage_cap_cny=budget_cny)
            gw_name, gw_handle = start_docker_gateway_b(
                gw_cfg,
                gateway_image=cfg["gateway_image"],
                ledger_dir=LAB / "ledger",
                tickets_dir=LAB / "tickets",
                secret_env=secret_env,
                port=base_port + m_idx,
                receipt_key_hex=rkey_bytes.hex(),
                allow_synthetic_ids=True,
                stats_sidecar_url=f"http://host.docker.internal:{sidecar_port}",
                stats_sidecar_auth=sidecar_auth,
            )
            m_runs: list[dict[str, Any]] = []
            try:
                for tid in tasks:
                    r = run_p05b_pi_session(
                        cfg=cfg,
                        model_key=mkey,
                        harness_dir=r0_dir,
                        task=cfg["tasks"][tid],
                        block_id="s1-synth",
                        arm_name=f"R0-{mkey}",
                        gateway_container=gw_name,
                        gateway_rt=gw_handle,
                        research_svc=svc,
                        out_runs_dir=OUT / "runs_stage1_synth",
                    )
                    m_runs.append(r)
                    results.append(r)
                    if gw_handle.fatal_breaker():
                        print(f"[STAGE1] Fatal breaker on {mkey}: {gw_handle.fatal_breaker()}", flush=True)
                        break
            finally:
                gw_health = gw_handle.health()
                subprocess.run(["docker", "stop", gw_name], capture_output=True)

            n = len(m_runs)
            valid_n = sum(1 for r in m_runs if r["eval"]["valid_research_complete"])
            avg_q = round(sum(r["eval"]["quality_index"] for r in m_runs) / max(n, 1), 4)
            tot_cost = round(sum(r["cost_cny"] for r in m_runs), 6)
            avg_wall = round(sum(r["wall_s"] for r in m_runs) / max(n, 1), 2)
            pi_compat_ok = all(
                r["calls_used"] > 0 and (r["outcome_class"].get("category") != "infra_failure")
                for r in m_runs
            )
            model_summary[mkey] = {
                "model_id": m_info["id"],
                "pi_streaming_tool_compatible": pi_compat_ok,
                "runs": n,
                "valid_research_complete": valid_n,
                "avg_quality_index": avg_q,
                "avg_dimensions": {
                    dim: round(sum(r["eval"]["dimensions"][dim]["score"] for r in m_runs) / max(n, 1), 4)
                    for dim in (
                        "financial_correctness",
                        "research_depth",
                        "evidence_utilization",
                        "strategy_research_quality",
                        "research_autonomy",
                    )
                },
                "total_cost_cny": tot_cost,
                "avg_wall_s": avg_wall,
                "quality_per_cny": round(avg_q / max(tot_cost / max(n, 1), 0.001), 3),
                "failure_modes": [fm for r in m_runs for fm in r["eval"]["failure_modes"]],
                "gateway_health_after": gw_health,
            }
            if gw_health.get("fatal_breaker"):
                print(f"[STAGE1] Stopping model sweep due to fatal breaker: {gw_health['fatal_breaker']}", flush=True)
                break
    finally:
        sidecar_srv.shutdown()

    out = {
        "stage": "P05b-Stage1-Synthetic-Pi-Model-Screen",
        "r0_manifest": r0_man,
        "synthetic_panel_meta": synth_meta,
        "models_tested": list(models),
        "tasks_tested": list(tasks),
        "model_summary": model_summary,
        "runs": [
            {
                "run_id": r["run_id"],
                "model_key": r["model_key"],
                "model": r["model"],
                "task": r["task"],
                "valid_research_complete": r["eval"]["valid_research_complete"],
                "quality_index": r["eval"]["quality_index"],
                "calls_used": r["calls_used"],
                "cost_cny": r["cost_cny"],
                "wall_s": r["wall_s"],
                "failure_modes": r["eval"]["failure_modes"],
            }
            for r in results
        ],
    }
    save(OUT / "stage1_model_screen.json", out)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="QuantEvo P05-B Stage 1 Synthetic Pi & Strong Model Screen")
    ap.add_argument("--models", default=",".join(DEFAULT_MODELS))
    ap.add_argument("--tasks", default=",".join(DEFAULT_TASKS))
    ap.add_argument("--budget-cny", type=float, default=50.0)
    args = ap.parse_args()
    models = tuple(x.strip() for x in args.models.split(",") if x.strip())
    tasks = tuple(x.strip() for x in args.tasks.split(",") if x.strip())
    res = run_stage1_model_screen(models=models, tasks=tasks, budget_cny=args.budget_cny)
    for k, v in res["model_summary"].items():
        print(
            f"[SUMMARY] {k:12s} ({v['model_id']}): compat={v['pi_streaming_tool_compatible']} "
            f"valid={v['valid_research_complete']}/{v['runs']} q={v['avg_quality_index']:.3f} "
            f"cost={v['total_cost_cny']:.4f}CNY wall={v['avg_wall_s']:.1f}s",
            flush=True,
        )


if __name__ == "__main__":
    main()
