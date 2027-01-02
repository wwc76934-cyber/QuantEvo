"""Track E: Round 2B True Cross-Generation Recursive Evolution (`R1_shadow -> R2B_CAND`).

Triggered cleanly after Round 2A (`round2_crossgen`) hit `rejected_static_gate` (`no_files_changed`)
due to oversized full-file JSON reply truncation. Records Round 2A's lesson in `harness_memory.json`,
strictly inherits `agents/p05c/r1_shadow/` (NEVER `R0-C` or `H0`), guides `DeepSeek-V4.1-Flash` to use
surgical incremental `edit_file` diffs, enforces the full 4-Gate Real Node/TS Behavioral Test + HMAC
certificate gate, and if certified, runs a balanced 10-pair AB/BA controlled experiment
(`R1_shadow` vs `R2B_CAND`) on the 5 Selection tasks, updating `rsi_lineage_p05c.json` honestly.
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
from quantevo.p04.proposer import pack_harness_dir
from quantevo.p04d.long_panel import build_long_horizon_panel
from quantevo.p05b.research_service import TrustedResearchServiceB, start_research_sidecar_b
from quantevo.secrets import load_llm_secret

from . import LAB, OUT
from .gateway_c5 import start_docker_gateway_c5
from .memory_v2 import DualMemoryStore
from .rsi_c5 import (
    SEL_TASKS,
    run_controlled_experiment_c5,
    run_novaharness_diagnosis_and_proposer_c5,
)
from .session_c5 import build_p05c_gw_cfg


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run_round2b(
    *,
    research_model_key: str = "R_GLM53F",
    proposer_model_key: str = "P_DSV41",
    budget_cny: float = 31.55,
    n_repeats: int = 2,
) -> dict[str, Any]:
    cfg = read(ROOT / "configs" / "p05c.json")
    r1_shadow_dir = ROOT / "agents" / "p05c" / "r1_shadow"
    if not r1_shadow_dir.is_dir():
        raise RuntimeError("Missing agents/p05c/r1_shadow/ — Round 1 must admit R1_shadow first!")
    _, r1_shadow_hash = pack_harness_dir(r1_shadow_dir)

    r1_ctrl = read(OUT / "controlled_rsi_round1.json")
    r1_cand_runs = [
        read(OUT / "runs_rsi_round1" / x["candidate"]["run_id"] / "run.json")
        for x in r1_ctrl["pairs"]
        if (OUT / "runs_rsi_round1" / x["candidate"]["run_id"] / "run.json").is_file()
    ]

    mem = DualMemoryStore(OUT / "memory")
    mem.upsert(
        {
            "asset_id": "he-p05c-round2a-json-truncation-lesson",
            "category": "harness_experience",
            "epistemic_status": "blocked_before_rollout",
            "title": "Round 2A blocked at static gate (`no_files_changed`): full-file rewrite caused JSON output truncation",
            "research_question": "Why did Round 2A fail static gate?",
            "key_results": {
                "outcome": "rejected_static_gate",
                "error": "no_files_changed (3 unparseable truncated JSON replies)",
                "remedy": "Use small surgical `edit_file` hunks (<= 40 lines each) on `extensions/qe-harness-p05c.ts` instead of huge `write_file` rewrites!",
            },
            "tags": ["p05c", "round2", "proposer_protocol", "surgical_edit"],
        }
    )

    panel_path, man = build_long_horizon_panel(force=False)
    panel_df = pd.read_parquet(panel_path)
    frozen_mem_r2b = mem.freeze_snapshot(LAB / "frozen_mem_r2b")

    rkey_bytes = secrets.token_bytes(32)
    sidecar_auth = secrets.token_hex(24)
    svc = TrustedResearchServiceB(
        panel_df,
        man["panel_sha256"],
        panel_kind="real_16y",
        secret_key=rkey_bytes,
        kb=frozen_mem_r2b,  # type: ignore[arg-type]
        max_queries_per_run=40,
        receipt_ttl_s=1500.0,
    )
    sidecar_srv, sidecar_port = start_research_sidecar_b(svc, internal_auth_token=sidecar_auth, host="0.0.0.0", port=0)

    secret_env = load_llm_secret()
    prop_gw_cfg = build_p05c_gw_cfg(cfg, proposer_model_key, run_calls=24, run_cny=4.0, stage_cap_cny=budget_cny)
    prop_gw_name, prop_gw_handle = start_docker_gateway_c5(
        prop_gw_cfg,
        gateway_image=cfg["gateway_image"],
        ledger_dir=LAB / "ledger",
        tickets_dir=LAB / "tickets",
        secret_env=secret_env,
        port=18330,
        receipt_key_hex=rkey_bytes.hex(),
        allow_synthetic_ids=False,
        stats_sidecar_url=f"http://host.docker.internal:{sidecar_port}",
        stats_sidecar_auth=sidecar_auth,
    )
    res_gw_cfg = build_p05c_gw_cfg(cfg, research_model_key, run_calls=26, run_cny=2.5, stage_cap_cny=budget_cny)
    res_gw_name, res_gw_handle = start_docker_gateway_c5(
        res_gw_cfg,
        gateway_image=cfg["gateway_image"],
        ledger_dir=LAB / "ledger",
        tickets_dir=LAB / "tickets",
        secret_env=secret_env,
        port=18331,
        receipt_key_hex=rkey_bytes.hex(),
        allow_synthetic_ids=False,
        stats_sidecar_url=f"http://host.docker.internal:{sidecar_port}",
        stats_sidecar_auth=sidecar_auth,
    )

    try:
        exp_text = json.dumps(mem.load_harness()[-8:], indent=2, ensure_ascii=False)
        r2b_prop = run_novaharness_diagnosis_and_proposer_c5(
            round_name="round2b_crossgen",
            parent_dir=r1_shadow_dir,
            parent_label="R1_shadow",
            source_runs=r1_cand_runs,
            proposer_model_key=proposer_model_key,
            cfg=cfg,
            gw_handle=prop_gw_handle,
            gw_url="http://127.0.0.1:18330",
            experience_ledger_text=exp_text,
            task_ids_for_cert=list(SEL_TASKS),
            extra_guidance=(
                "## CRITICAL ROUND 2B SURGICAL EDIT RULE (Learned From Round 2A!)\n"
                "- Round 2A failed with `no_files_changed` because attempting a huge rewrite in one tool call caused JSON output truncation!\n"
                "- You MUST use small, targeted `edit_file` calls (<= 45 lines each!) modifying `extensions/qe-harness-p05c.ts` (and optionally a tiny <= 20-line surgical tweak to `base.md`) while PRESERVING `R1_shadow`'s `[evidence-digest]` and Early Smoke Gate intact!\n"
                "- Specifically target `R1_shadow`'s two measured remaining weaknesses from Round 1:\n"
                "  1. `strategy_research_quality` dipped slightly (`-0.05`, `0.725 -> 0.675`) & `evidence_utilization` (`-0.04`): inject a crisp runtime check in `[evidence-digest]` showing distinct backtest `code_sha256` count (`distinct_bts=0/2` -> remind agent to run head-to-head backtest of 2 distinct factor files/versions!) AND exact grounded numbers from `backtests.jsonl` (`Ann_Excess`, `IR`, `TO`, `fee_2x`, `Beta`)!\n"
                "  2. Residual 4/10 timeouts at 780s: trigger an earlier deliverable-save nudge at `elapsed >= 55%` (430s) when `claims.json` or `report.md` is still missing so the agent writes grounded deliverables BEFORE 780s!\n"
                "- Immediately after your small `edit_file`, call `check_candidate` and `run_public_tests` (must pass 4/4 real Docker Node/TS behavioral tests!) and emit `final`."
            ),
        )
        r2b_gate = r2b_prop.get("four_gates_and_hmac") or {}
        r2b_ctrl = None
        r2b_admitted = False
        if r2b_gate.get("passed_all_four_gates") and r2b_gate.get("hmac_certificate_path"):
            cand_rel = (r2b_prop["proposer_result"].get("candidate") or {}).get("candidate_dir")
            cand_dir = (ROOT / cand_rel) if not Path(cand_rel).is_absolute() else Path(cand_rel)
            print(f"[RSI-R2B] 4-Gate + Behavioral + HMAC PASSED! Running {n_repeats*len(SEL_TASKS)}-pair R1_shadow vs R2B_CAND", flush=True)
            r2b_ctrl = run_controlled_experiment_c5(
                round_name="round2b_crossgen",
                parent_label="R1_shadow",
                parent_dir=r1_shadow_dir,
                cand_label="R2B_CAND",
                cand_dir=cand_dir,
                cert_path=Path(r2b_gate["hmac_certificate_path"]),
                task_ids=list(SEL_TASKS),
                n_repeats=n_repeats,
                model_key=research_model_key,
                cfg=cfg,
                svc=svc,
                gw_name=res_gw_name,
                gw_handle=res_gw_handle,
                sham_dir=None,
            )
            r2b_admitted = r2b_ctrl["decision"] == "admitted_dev_shadow_parent"
            mem.upsert(
                {
                    "asset_id": f"he-p05c-round2b-{r2b_gate['candidate_hash'][:8]}",
                    "category": "harness_experience",
                    "epistemic_status": "admitted_shadow_parent" if r2b_admitted else "rejected_candidate",
                    "title": f"P05-C Round 2B Cross-Gen ({cand_dir.name}): delta_vs_R1={r2b_ctrl['summary']['quality_v2_delta']:+.4f}, cost_ratio={r2b_ctrl['summary']['cost_ratio']}",
                    "key_results": {
                        "parent": "R1_shadow",
                        "changed_files": r2b_gate["changed_files"],
                        "quality_v2_delta": r2b_ctrl["summary"]["quality_v2_delta"],
                        "cost_ratio": r2b_ctrl["summary"]["cost_ratio"],
                        "gates": r2b_ctrl["shadow_admission_gates"],
                        "decision": r2b_ctrl["decision"],
                    },
                    "tags": ["p05c", "round2b", "cross_generation", "rsi"],
                }
            )
            if r2b_admitted:
                r2_shadow_dir = ROOT / "agents" / "p05c" / "r2_shadow"
                if r2_shadow_dir.exists():
                    shutil.rmtree(r2_shadow_dir)
                shutil.copytree(cand_dir / "files", r2_shadow_dir)
    finally:
        health = res_gw_handle.health()
        subprocess.run(["docker", "stop", prop_gw_name], capture_output=True)
        subprocess.run(["docker", "stop", res_gw_name], capture_output=True)
        sidecar_srv.shutdown()

    # Update `rsi_lineage_p05c.json` preserving Round 1 & Round 2A honestly!
    lin_p = OUT / "rsi_lineage_p05c.json"
    lineage = read(lin_p) if lin_p.is_file() else {"rounds": []}
    lineage["rounds"] = [r for r in lineage.get("rounds", []) if r.get("round") != "round2b_crossgen"]
    lineage["rounds"].append(
        {
            "round": "round2b_crossgen",
            "parent": "R1_shadow",
            "parent_hash": r1_shadow_hash,
            "proposer_outcome": r2b_prop["proposer_result"].get("outcome"),
            "four_gates_passed": bool(r2b_gate.get("passed_all_four_gates")),
            "changed_files": r2b_gate.get("changed_files"),
            "decision": r2b_ctrl["decision"] if r2b_ctrl else "blocked_pre_rollout",
            "summary": r2b_ctrl["summary"] if r2b_ctrl else None,
        }
    )
    if r2b_admitted and r2b_gate and r2b_ctrl:
        lineage["active_shadow_parent"] = "R2_shadow"
        lineage["cross_generation_recursion_achieved"] = True
        lineage["r2_shadow"] = {
            "dir": "agents/p05c/r2_shadow",
            "hash": r2b_gate["candidate_hash"],
            "parent_hash": r1_shadow_hash,
            "candidate_id": Path(r2b_ctrl["candidate_dir"]).name,
            "quality_v2_delta_vs_r1": r2b_ctrl["summary"]["quality_v2_delta"],
        }
    lineage["gateway_health"] = health
    lineage["updated_utc"] = _utc()
    save(lin_p, lineage)
    return lineage


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--research-model", default="R_GLM53F")
    ap.add_argument("--proposer-model", default="P_DSV41")
    ap.add_argument("--budget-cny", type=float, default=31.55)
    ap.add_argument("--repeats", type=int, default=2)
    args = ap.parse_args()
    res = run_round2b(
        research_model_key=args.research_model,
        proposer_model_key=args.proposer_model,
        budget_cny=args.budget_cny,
        n_repeats=args.repeats,
    )
    print(json.dumps({"active_shadow_parent": res["active_shadow_parent"], "cross_gen": res["cross_generation_recursion_achieved"], "rounds_n": len(res["rounds"])}, indent=2))
