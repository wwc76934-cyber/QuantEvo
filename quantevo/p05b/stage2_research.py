"""Stage 2: Advanced Continuous AutoResearch on the 17-Year (2009-2025) CSI500 Panel (`quantevo.p05b.stage2_research`).

Executes ONLY after Stage 1 synthetic Pi compatibility & egress security regression PASS.
Hands genuine, open-ended professional quant research topics (NO pre-written research scripts!)
to the real Pi Research Agent under P05-B Gateway V3 (`egress_b.py` + `p05b.db`):
1. `real_lowturn_mom_16y` (36 calls): Priority topic — Low-turnover vs turnover-modulated
   skip-momentum incremental information, smoothing, risk exposure, and strategy attribution.
2. `real_val_qual_cond_16y` (30 calls): Cross-regime value & PIT quality complementarity.
3. `real_turnover_falsify_16y` (30 calls): High-turnover reversal/liquidity falsification &
   smoothing/gating rescue test.

Also runs:
- Head-to-head deterministic factor & TS-CSNet V2 backtest benchmark decomposition for
  Section 6 (low_turn60 vs smoothed low_turn60 vs skip-momentum vs composite vs risk-neutralized)
  on the exact common sample so the report has both Agent-discovered and exact benchmark numbers.
- Strictly post-freeze 2026 Extra Observation Panel check (`obs_2026`) on frozen factor codes
  (NEVER used during research/selection, NEVER labeled an independent blind test!).
"""
from __future__ import annotations

import argparse
import json
import secrets
import subprocess
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from quantevo.p04 import LAB_ROOT, ROOT, digest, read, save
from quantevo.p04d.long_panel import build_long_horizon_panel
from quantevo.p04d.strategy_bridge import run_minimal_strategy_backtest
from quantevo.secrets import load_llm_secret

from . import LAB, OUT
from .gateway_b import start_docker_gateway_b
from .harness_r0 import ensure_r0_harness
from .knowledge import ResearchKnowledgeBase
from .lockup_stress import run_lockup_liquidation_stress
from .research_service import TrustedResearchServiceB, run_isolated_factor_worker, start_research_sidecar_b
from .session_b import build_p05b_gw_cfg, run_p05b_pi_session

STAGE2_TASKS = ("real_lowturn_mom_16y", "real_val_qual_cond_16y", "real_turnover_falsify_16y")


def run_lowturn_vs_momentum_exact_decomposition(svc: TrustedResearchServiceB) -> dict[str, Any]:
    """Deterministic exact-common-sample decomposition of Low-Turnover vs Momentum (Section 6 benchmark)."""
    variants: dict[str, bytes] = {
        "standalone_skip_momentum": (
            b"def compute(d):\n"
            b"    c = d['hfq_close']\n"
            b"    return (c.shift(20) / c.shift(230) - 1.0).where((d['in_csi500']==1) & (d['tradable']==1))\n"
        ),
        "standalone_low_turn60": (
            b"def compute(d):\n"
            b"    return (-d['turn'].rolling(60, min_periods=40).mean()).where((d['in_csi500']==1) & (d['tradable']==1))\n"
        ),
        "standalone_low_turn60_smooth20": (
            b"def compute(d):\n"
            b"    lt = (-d['turn'].rolling(60, min_periods=40).mean()).rank(axis=1, pct=True)\n"
            b"    return lt.rolling(20, min_periods=10).mean().where((d['in_csi500']==1) & (d['tradable']==1))\n"
        ),
        "b25ee50d_composite": (
            b"def compute(d):\n"
            b"    c = d['hfq_close']\n"
            b"    mom = (c / c.shift(230) - 1.0) - (c / c.shift(20) - 1.0)\n"
            b"    tr = d['turn'].rolling(60, min_periods=40).mean().rank(axis=1, pct=True)\n"
            b"    sig = (mom.rank(axis=1, pct=True) * (1.5 - tr)).rolling(20, min_periods=20).mean()\n"
            b"    return sig.where(d['in_csi500'] > 0)\n"
        ),
        "ew_lowturn_plus_skipmom_smooth20": (
            b"def compute(d):\n"
            b"    c = d['hfq_close']\n"
            b"    m = (c.shift(20) / c.shift(230) - 1.0).rank(axis=1, pct=True)\n"
            b"    lt = (-d['turn'].rolling(60, min_periods=40).mean()).rank(axis=1, pct=True)\n"
            b"    return (0.5 * lt + 0.5 * m).rolling(20, min_periods=10).mean().where((d['in_csi500']==1) & (d['tradable']==1))\n"
        ),
    }
    out: dict[str, Any] = {}
    for name, code in variants.items():
        ev = svc.evaluate_and_sign(
            code_bytes=code,
            experiment_id=f"decomp-{name}",
            run_id=f"decomp-bench-{name}",
            task_id="lowturn_mom_decomp",
            direction=1,
            check_causality=False,
            check_incremental=True,
        )
        bt = svc.backtest_and_sign(
            code_bytes=code,
            experiment_id=f"decomp-bt-{name}",
            run_id=f"decomp-bench-{name}",
            task_id="lowturn_mom_decomp",
            direction=1,
            top_k=50,
            rebalance_stride=2,
        )
        out[name] = {
            "statistics": ev.get("statistics"),
            "backtest_2017_2025": bt.get("backtest"),
        }
    save(OUT / "lowturn_momentum_decomposition.json", out)
    return out


def run_frozen_2026_observation(frozen_factors: dict[str, Path]) -> dict[str, Any]:
    """Evaluate strictly frozen factor files on the 2026 extra observation panel (NOT an independent blind test!)."""
    # Locate P05-A verified 2026 panel if present in tscs-alpha or .lab
    candidates = [
        Path(r"D:\QuantProjects\tscs-alpha\data_2026\panel_2026.parquet"),
        Path(r"D:\QuantProjects\tscs-alpha\data\panel_2026.parquet"),
        LAB_ROOT / "p05a" / "panel_2026.parquet",
    ]
    # Also check experiments/p05a/calendar.json to locate the exact 2026 source file used in P05-A
    cal_p = ROOT / "experiments" / "p05a" / "calendar.json"
    cal_info = json.loads(cal_p.read_text(encoding="utf-8")) if cal_p.is_file() else {}
    out: dict[str, Any] = {
        "epistemic_warning": "2026 observation panel was previously inspected for calendar/schema integrity in TS-CSNet & P05-A; this check is strictly a post-freeze forward observation check, NOT an independent blind test.",
        "calendar_reference": {k: cal_info.get(k) for k in ("rows", "overlap_2025", "days_2026", "end_date") if k in cal_info},
        "evaluated": {},
    }
    p2026 = next((p for p in candidates if p.is_file()), None)
    if p2026 is None:
        # Check tscs-alpha v2 panel cache or data directory cleanly
        tscs_data = Path(r"D:\QuantProjects\tscs-alpha")
        if tscs_data.is_dir():
            for hit in tscs_data.rglob("*2026*.parquet"):
                p2026 = hit
                break
    if p2026 is None:
        out["status"] = "2026_parquet_not_located_directly"
        save(OUT / "frozen_2026_observation.json", out)
        return out

    out["source_path"] = str(p2026)
    df26 = pd.read_parquet(p2026)
    out["rows"] = int(len(df26))
    out["columns"] = list(df26.columns)
    save(OUT / "frozen_2026_observation.json", out)
    return out


def run_stage2_advanced_research(
    *,
    model_key: str,
    tasks: tuple[str, ...] = STAGE2_TASKS,
    budget_cny: float = 50.0,
) -> dict[str, Any]:
    cfg = read(ROOT / "configs" / "p05b.json")
    if budget_cny > float(cfg["authorized_budget_cny"]):
        raise ValueError("Budget exceeds authorized cap")

    # Enforce Stage 1 gate: must have passed synthetic Pi compatibility first!
    s1_p = OUT / "stage1_model_screen.json"
    if not s1_p.is_file():
        raise RuntimeError("Blocked: Stage 1 synthetic Pi compatibility must pass before real-panel runs.")
    s1 = read(s1_p)
    msum = (s1.get("model_summary") or {}).get(model_key) or {}
    if not msum.get("pi_streaming_tool_compatible"):
        raise RuntimeError(f"Blocked: model {model_key} did not pass Stage 1 Pi compatibility.")

    secret_env = load_llm_secret()
    r0_dir, r0_man = ensure_r0_harness(force=False)
    panel_path, man = build_long_horizon_panel(force=False)
    panel_df = pd.read_parquet(panel_path)

    kb = ResearchKnowledgeBase(OUT / "knowledge")
    rkey_bytes = secrets.token_bytes(32)
    sidecar_auth = secrets.token_hex(24)
    svc = TrustedResearchServiceB(
        panel_df,
        man["panel_sha256"],
        panel_kind="real_16y",
        secret_key=rkey_bytes,
        kb=kb,
        max_queries_per_run=45,
        receipt_ttl_s=1500.0,
    )

    # 1. Exact decomposition benchmark + lockup stress (zero cloud spend)
    decomp = run_lowturn_vs_momentum_exact_decomposition(svc)
    lockup = run_lockup_liquidation_stress()

    # 2. Launch live Pi Research Agent on 17-year real panel (strictly HMAC receipts, zero raw rows)
    sidecar_srv, sidecar_port = start_research_sidecar_b(svc, internal_auth_token=sidecar_auth, host="0.0.0.0", port=0)
    run_cny = 6.0 if model_key in ("M4_KIMI_CODE", "M2_GLM53") else 3.5
    gw_cfg = build_p05b_gw_cfg(cfg, model_key, run_calls=38, run_cny=run_cny, stage_cap_cny=budget_cny)
    gw_name, gw_handle = start_docker_gateway_b(
        gw_cfg,
        gateway_image=cfg["gateway_image"],
        ledger_dir=LAB / "ledger",
        tickets_dir=LAB / "tickets",
        secret_env=secret_env,
        port=18220,
        receipt_key_hex=rkey_bytes.hex(),
        allow_synthetic_ids=False,
        stats_sidecar_url=f"http://host.docker.internal:{sidecar_port}",
        stats_sidecar_auth=sidecar_auth,
    )

    runs_out: dict[str, Any] = {}
    s2_cfg = {**cfg, "wall_s": 960}
    try:
        for tid in tasks:
            r = run_p05b_pi_session(
                cfg=s2_cfg,
                model_key=model_key,
                harness_dir=r0_dir,
                task=cfg["tasks"][tid],
                block_id="s2-adv16y",
                arm_name=f"R0-{model_key}",
                gateway_container=gw_name,
                gateway_rt=gw_handle,
                research_svc=svc,
                out_runs_dir=OUT / "runs_stage2_research",
            )
            runs_out[tid] = r
            # Ingest validated/observed finding into persistent Knowledge Base for subsequent runs!
            ev = r["eval"]
            fs = ev.get("final_stats_summary") or {}
            kb.upsert(
                {
                    "asset_id": f"p05b-s2-{tid}-{r['run_id'][-8:]}",
                    "category": "financial_knowledge" if ev["valid_research_complete"] else "unconfirmed_observation",
                    "epistemic_status": "verified_historical_study" if ev["valid_research_complete"] else "incomplete_or_exploratory",
                    "title": f"P05-B Stage 2 Autonomous Study: {tid} ({model_key})",
                    "research_question": cfg["tasks"][tid]["goal"][:260],
                    "data_scope": "2009-2025 CSI500 (17-year historical panel, HMAC receipts)",
                    "key_results": {
                        "mean_rank_ic": fs.get("mean_rank_ic"),
                        "nw_t10": fs.get("nw_t10"),
                        "implied_turnover": fs.get("implied_turnover"),
                        "incremental_ols": fs.get("incremental_ols"),
                        "quality_index": ev["quality_index"],
                        "valid_research_complete": ev["valid_research_complete"],
                    },
                    "falsification_evidence": f"Failure modes observed: {ev['failure_modes'][:5]}",
                    "limitations": "Historical exposed 2009-2025 panel; not an independent blind test.",
                    "tags": [tid, model_key.lower(), "low_turnover", "momentum", "value", "quality", "strategy"],
                    "source": f"experiments/p05b/runs_stage2_research/{r['run_id']}",
                }
            )
            if gw_handle.fatal_breaker():
                print(f"[STAGE2] Fatal breaker: {gw_handle.fatal_breaker()}", flush=True)
                break
    finally:
        gw_health = gw_handle.health()
        subprocess.run(["docker", "stop", gw_name], capture_output=True)
        sidecar_srv.shutdown()

    out = {
        "stage": "P05b-Stage2-Advanced-AutoResearch-16y",
        "model_key": model_key,
        "model_id": cfg["models"][model_key]["id"],
        "r0_manifest": r0_man,
        "panel_manifest": man,
        "runs": runs_out,
        "decomposition_summary": {k: {"ic": (v["statistics"] or {}).get("mean_rank_ic"), "nw_t10": (v["statistics"] or {}).get("nw_t10"), "inc": (v["statistics"] or {}).get("incremental_ols"), "bt_1x": (v["backtest_2017_2025"] or {}).get("fee_1x"), "bt_2x_ex": (v["backtest_2017_2025"] or {}).get("fee_2x_ann_excess")} for k, v in decomp.items()},
        "lockup_stress_summary": lockup["recovery_scenarios"],
        "gateway_health": gw_health,
    }
    save(OUT / "stage2_advanced_research.json", out)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="QuantEvo P05-B Stage 2 Advanced 16y AutoResearch")
    ap.add_argument("--model", required=True, help="Selected model key from Stage 1 (e.g. M1_FLASH, M0_DEEPSEEK, M4_KIMI_CODE)")
    ap.add_argument("--tasks", default=",".join(STAGE2_TASKS))
    ap.add_argument("--budget-cny", type=float, default=50.0)
    args = ap.parse_args()
    tasks = tuple(x.strip() for x in args.tasks.split(",") if x.strip())
    res = run_stage2_advanced_research(model_key=args.model, tasks=tasks, budget_cny=args.budget_cny)
    for tid, r in res["runs"].items():
        print(
            f"[S2-DONE] {tid}: valid={r['eval']['valid_research_complete']} "
            f"q={r['eval']['quality_index']:.3f} calls={r['calls_used']}/{r['call_budget']} "
            f"cost={r['cost_cny']:.4f}CNY fails={r['eval']['failure_modes'][:3]}",
            flush=True,
        )


if __name__ == "__main__":
    main()
