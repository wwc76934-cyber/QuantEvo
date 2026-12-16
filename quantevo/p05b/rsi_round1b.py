"""Experience-Driven Round 1B Exploration & True Cross-Generation Shadow Recursion (`quantevo.p05b.rsi_round1b`).

Demonstrates genuine experience-driven non-repeating RSI after Round 1A (`b40a9658`) was
honestly REJECTED (`rejected_retain_parent`, -0.1714 quality, 1.506x cost due to 20.6 KB
prompt bloat and ignored `/checks/` scripts):
1. Injects Round 1A's real negative controlled-experiment evidence into the Experience Ledger.
2. Invokes upstream NovaHarness `run_proposer_c` (`DeepSeek-V3.2`) from retained `R0`,
   requiring a **surgical, low-overhead improvement** (<= 2 files, <= 4 KB total diff, e.g.
   proactive runtime guardrail in `extensions/qe-harness-p05b.ts` and/or ultra-compact Skill)
   addressing `R0`'s verified recurring failures (truncating `QE_TRUSTED_RECEIPT_JSON` via
   `head/tail` and running past wall clock before saving `factor.py`/`claims.json`/`report.md`).
3. Verifies via 3 Gates + Control-Plane HMAC Certificate + Order-Balanced 5-Pair AB/BA
   Controlled Experiment (`R0` vs `R1B_CAND`) with upstream NovaHarness `factorial_fit.fit`.
4. If ALL 7 pre-registered shadow admission gates PASS, freezes `agents/p05b/r1_shadow/`
   (NEVER modifying Formal `H0`!) and executes true cross-generation Round 2 (`R1_shadow -> R2`).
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
from quantevo.p04.gateway_server import GatewayTransport
from quantevo.p04.nova_bridge import ensure_nova_on_path, load_nova_modules
from quantevo.p04.proposer import pack_harness_dir
from quantevo.p04c.permissions import check_candidate_bundle_p04c
from quantevo.p04c.proposer_c import run_proposer_c
from quantevo.p04d.long_panel import build_long_horizon_panel
from quantevo.secrets import load_llm_secret

from . import LAB, OUT, PARENT_H0_HASH
from .gateway_b import start_docker_gateway_b
from .harness_r0 import ensure_r0_harness
from .knowledge import ResearchKnowledgeBase
from .research_service import TrustedResearchServiceB, start_research_sidecar_b
from .rsi_loop import (
    _build_diagnosis_case_from_run,
    run_novaharness_diagnosis_and_proposer,
    run_paired_controlled_round,
    verify_p05b_candidate_three_gates,
)
from .session_b import build_p05b_gw_cfg


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def compute_nova_factorial_fit(pair_records: list[dict[str, Any]], cand_label: str) -> dict[str, Any]:
    """Call upstream NovaHarness `minibatch.factorial_fit.fit` with exact signature + cluster SEs."""
    ensure_nova_on_path(verify=False)
    ff = load_nova_modules(verify=False)["factorial_fit"]
    rows = []
    for p in pair_records:
        rows.append({"q": p["task_id"], "on": [], "score": float(p["parent"]["quality_index"])})
        rows.append({"q": p["task_id"], "on": [cand_label], "score": float(p["candidate"]["quality_index"])})
    import numpy as np
    y = np.asarray([r["score"] for r in rows], dtype=float)
    return ff.fit(rows, [cand_label], [], y, se="cluster_question")


def run_round1b_and_optional_r2(
    *,
    research_model_key: str = "M1_FLASH",
    proposer_model_key: str = "M0_DEEPSEEK",
    budget_cny: float = 50.0,
) -> dict[str, Any]:
    cfg = read(ROOT / "configs" / "p05b.json")
    if budget_cny > float(cfg["authorized_budget_cny"]):
        raise ValueError("Budget exceeds authorized cap")
    secret_env = load_llm_secret()
    r0_dir, r0_man = ensure_r0_harness(force=False)

    # Load Round 1A results & diagnoses to build an authentic negative-experience ledger
    r1a_ctrl = read(OUT / "controlled_rsi_round1.json")
    r1a_prop = read(OUT / "proposer_round_round1.json")
    # Also compute exact NovaHarness factorial_fit retroactively on Round 1A for the ledger
    r1a_fit = compute_nova_factorial_fit(r1a_ctrl["pairs"], "R1_CAND")
    r1a_ctrl["nova_factorial_fit_verified"] = r1a_fit
    save(OUT / "controlled_rsi_round1.json", r1a_ctrl)

    dev_tids = ["rsi_dev_inc_redundancy", "rsi_dev_regime_cond", "rsi_dev_strat_attrib"]
    val_tids = ["rsi_val_amihud_inc", "rsi_val_vol_skew_strat"]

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
        max_queries_per_run=40,
        receipt_ttl_s=1500.0,
    )
    sidecar_srv, sidecar_port = start_research_sidecar_b(svc, internal_auth_token=sidecar_auth, host="0.0.0.0", port=0)

    res_gw_cfg = build_p05b_gw_cfg(cfg, research_model_key, run_calls=28, run_cny=3.5, stage_cap_cny=budget_cny)
    res_gw_name, res_gw_handle = start_docker_gateway_b(
        res_gw_cfg,
        gateway_image=cfg["gateway_image"],
        ledger_dir=LAB / "ledger",
        tickets_dir=LAB / "tickets",
        secret_env=secret_env,
        port=18240,
        receipt_key_hex=rkey_bytes.hex(),
        allow_synthetic_ids=False,
        stats_sidecar_url=f"http://host.docker.internal:{sidecar_port}",
        stats_sidecar_auth=sidecar_auth,
    )
    prop_gw_cfg = build_p05b_gw_cfg(cfg, proposer_model_key, run_calls=24, run_cny=5.0, stage_cap_cny=budget_cny)
    prop_gw_name, prop_gw_handle = start_docker_gateway_b(
        prop_gw_cfg,
        gateway_image=cfg["gateway_image"],
        ledger_dir=LAB / "ledger",
        tickets_dir=LAB / "tickets",
        secret_env=secret_env,
        port=18241,
        receipt_key_hex=rkey_bytes.hex(),
        allow_synthetic_ids=False,
        stats_sidecar_url=f"http://host.docker.internal:{sidecar_port}",
        stats_sidecar_auth=sidecar_auth,
    )
    prop_gw_url = "http://127.0.0.1:18241"

    parent_bundle, parent_hash = pack_harness_dir(r0_dir)
    r1b_ctrl = None
    r2_prop = None
    r2_ctrl = None
    ledger_entries = [
        {
            "generation": "1A",
            "parent_label": "R0",
            "parent_hash": r1a_ctrl["parent_hash"],
            "candidate_id": Path(r1a_ctrl["candidate_dir"]).name,
            "candidate_hash": r1a_ctrl["candidate_hash"],
            "changed_files": (r1a_prop.get("three_gates_and_hmac") or {}).get("changed_files"),
            "summary_all": r1a_ctrl["summary_all"],
            "summary_validation_unseen": r1a_ctrl["summary_validation_unseen"],
            "nova_factorial_fit": r1a_fit,
            "shadow_admission_gates": r1a_ctrl["shadow_admission_gates"],
            "decision": r1a_ctrl["decision"],
            "rejection_root_cause": "Prompt bloat (20.6 KB across 5 files) + unused /checks/ scripts caused 33/24 call exhaustion and 720s wall timeouts (1/5 valid vs R0 4/5, cost 1.506x).",
        }
    ]

    try:
        # 1. Experience-Driven Round 1B Proposer (strictly surgical <= 2 files, <= 4 KB!)
        prop_token = "qe-prop-" + secrets.token_hex(24)
        prop_gw_handle.issue_grant(
            prop_token,
            run=f"p05b-round1b-{proposer_model_key}-prop-{secrets.token_hex(3)}",
            task="proposer-round1b",
            block="round1b",
            deadline=9_999_999_999.0,
            role="proposer",
        )
        prop_transport = GatewayTransport(prop_gw_url, prop_token)

        exp_text_r1b = (
            "VERIFIED NEGATIVE EXPERIENCE FROM ROUND 1A (DO NOT REPEAT!):\n"
            "- Round 1A candidate `delivery-quality-guard-b40a9658` added 20.6 KB across 5 files (verbose checklists + 2 `/checks/` scripts).\n"
            "- Controlled 5-pair AB/BA result: SEVERE REGRESSION — Cand 1/5 (q=0.755, 1.506x cost) vs R0 4/5 (q=0.926).\n"
            "- Root cause: Research Agent NEVER called `/checks/` scripts (`used_checks=0/5`), while bloated prompt instructions caused call/wall exhaustion (`33/24` calls, `720s` timeout).\n\n"
            "VERIFIED SURVIVING FAILURES ON R0 TO FIX SURGICALLY:\n"
            "1. In 3 separate live R0 runs (`rcc2573e3`, `r3fce9894`, and unseen validation `re64d952f`), the Agent piped `/evaluate.py > /tmp/e.json` and ran `head -c 300 /tmp/e.json`, truncating `QE_TRUSTED_RECEIPT_JSON` and fatally triggering `400 egress_blocked:malformed_receipt_json`!\n"
            "2. In `real_lowturn_mom_16y` (`28133edd`), the Agent ran past 15/16 min wall clock still exploring without saving `factor.py`/`claims.json`/`report.md`, losing all deliverables on timeout!\n"
            "3. In `real_val_qual_cond_16y` (`40c750fd`), the Agent only backtested 1 variant instead of 2 variants head-to-head.\n"
        )

        objective_r1b = (
            f"QuantEvo P05-B Round 1B Experience-Driven SURGICAL Harness Evolution (Parent: R0, sha={parent_hash[:12]}).\n\n"
            f"{exp_text_r1b}\n"
            "## STRICT DESIGN CONSTRAINTS (DERIVED FROM ROUND 1A REGRESSION)\n"
            "1. MAXIMUM 2 changed/added files total, MAXIMUM 3,500 bytes added (ZERO prompt bloat!).\n"
            "2. Prefer RUNTIME / AUTOMATIC mechanisms in `extensions/qe-harness-p05b.ts` + AT MOST ONE ultra-compact (<= 15 lines!) bulleted Skill in `skills/` (do NOT write huge checklists or unused `/checks/` scripts!).\n"
            "3. Specifically in `extensions/qe-harness-p05b.ts` (TypeScript Pi extension):\n"
            "   - Inspect `execute()` in `extensions/qe-harness-p05b.ts` first!\n"
            "   - You can (a) intercept/warn or block `head`/`tail` on files containing `QE_TRUSTED_RECEIPT_JSON` OR inject a 1-line warning whenever wall clock >= 65% of `BUDGET_S` or `toolTurns >= CALL_BUDGET - 4` AND `factor.py`/`claims.json`/`report.md` are still missing, urging immediate delivery!\n"
            "   - Be 100% careful with valid TypeScript syntax (`extensions/qe-harness-p05b.ts` runs inside Pi Node/TS runtime!).\n"
            "4. Keep total prompt addition tiny (< 800 bytes) so token cost stays <= 1.05x R0!\n"
            "5. Read `extensions/qe-harness-p05b.ts` and `skills/quant-autoresearch.md`, apply REAL edits, run `check_candidate` + `run_public_tests`, then submit `final` JSON."
        )

        def _r1b_public_probe(cand_bundle_src: str) -> dict[str, Any]:
            static_res = check_candidate_bundle_p04c(parent_bundle, cand_bundle_src, max_changed_files=2, max_total_bytes=6000)
            changed = static_res.get("changed_files") or []
            ok_p = bool(static_res.get("passed")) and 1 <= len(changed) <= 2
            return {
                "passed": ok_p,
                "changed_files": changed,
                "total_changed_bytes": static_res.get("total_changed_bytes"),
                "errors": static_res.get("errors"),
            }

        prop_out = OUT / f"proposer_round1b_{proposer_model_key}_{secrets.token_hex(3)}"
        try:
            prop_res = run_proposer_c(
                transport=prop_transport,
                model=cfg["models"][proposer_model_key]["id"],
                round_id=f"p05b-round1b-{proposer_model_key}",
                objective=objective_r1b,
                parent_harness_dir=r0_dir,
                diagnoses=r1a_prop.get("diagnoses") or [],
                experience_text=exp_text_r1b,
                out_dir=prop_out,
                candidate_root=OUT / "candidates",
                public_test_fn=_r1b_public_probe,
                rounds=10,
                actions=5,
                max_new_calls=16,
            )
        finally:
            prop_gw_handle.revoke_grant(prop_token)

        cand_rel = (prop_res.get("candidate") or {}).get("candidate_dir")
        g1b = None
        if cand_rel and (ROOT / cand_rel).is_dir():
            c1b_dir = ROOT / cand_rel
            cert1b_path = OUT / "certificates" / f"{c1b_dir.name}.p05b_hmac.json"
            premise_cases = [
                {"run_id": p["parent"]["run_id"], "failure_modes": p["parent"]["failure_modes"]}
                for p in r1a_ctrl["pairs"]
                if p["parent"]["failure_modes"]
            ]
            # Also verify TypeScript extension loads cleanly in `quantevo/pi:p02` if modified!
            g1b = verify_p05b_candidate_three_gates(
                parent_dir=r0_dir,
                cand_dir=c1b_dir,
                premise_evidence=premise_cases or [{"run_id": "r3fce9894", "failure_modes": ["missing_core_deliverables"]}],
                cfg=cfg,
                task_ids=dev_tids + val_tids,
                cert_out_path=cert1b_path,
            )
            print(f"[R1B-CERTIFIED] {c1b_dir.name} gates={g1b['passed_all_three_gates']} hmac={g1b['hmac_certified']} files={g1b['changed_files']}", flush=True)

        r1b_prop_out = {
            "round": "round1b",
            "parent_label": "R0",
            "parent_hash": parent_hash,
            "proposer_model_key": proposer_model_key,
            "experience_injected_from": "controlled_rsi_round1.json (b40a9658 rejected -0.1714 / 1.506x)",
            "proposer_result": prop_res,
            "three_gates_and_hmac": g1b,
            "finished_utc": _utc(),
        }
        save(OUT / "proposer_round_round1b.json", r1b_prop_out)

        if g1b and g1b.get("passed_all_three_gates") and g1b.get("hmac_certified"):
            c1b_dir = ROOT / prop_res["candidate"]["candidate_dir"]
            cert1b_path = Path(g1b["hmac_certificate_path"])
            r1b_ctrl = run_paired_controlled_round(
                round_name="round1b",
                parent_label="R0",
                parent_dir=r0_dir,
                cand_label="R1B_CAND",
                cand_dir=c1b_dir,
                cert_path=cert1b_path,
                dev_task_ids=dev_tids,
                val_task_ids=val_tids,
                model_key=research_model_key,
                cfg=cfg,
                svc=svc,
                gw_name=res_gw_name,
                gw_handle=res_gw_handle,
            )
            r1b_fit = compute_nova_factorial_fit(r1b_ctrl["pairs"], "R1B_CAND")
            r1b_ctrl["nova_factorial_fit_verified"] = r1b_fit
            save(OUT / "controlled_rsi_round1b.json", r1b_ctrl)
            ledger_entries.append(
                {
                    "generation": "1B",
                    "parent_label": "R0",
                    "parent_hash": r1b_ctrl["parent_hash"],
                    "candidate_id": c1b_dir.name,
                    "candidate_hash": r1b_ctrl["candidate_hash"],
                    "changed_files": g1b["changed_files"],
                    "summary_all": r1b_ctrl["summary_all"],
                    "summary_validation_unseen": r1b_ctrl["summary_validation_unseen"],
                    "nova_factorial_fit": r1b_fit,
                    "shadow_admission_gates": r1b_ctrl["shadow_admission_gates"],
                    "decision": r1b_ctrl["decision"],
                }
            )
            kb.upsert(
                {
                    "asset_id": f"he-p05b-r1b-{c1b_dir.name[-8:]}",
                    "category": "harness_experience",
                    "epistemic_status": "verified_controlled_rsi_round1b",
                    "title": f"P05-B Round 1B Surgical RSI ({c1b_dir.name}): {r1b_ctrl['decision']}",
                    "research_question": "Does experience-driven surgical harness evolution avoid Round 1A bloat and improve R0?",
                    "key_results": {
                        "all": r1b_ctrl["summary_all"],
                        "val": r1b_ctrl["summary_validation_unseen"],
                        "changed_files": g1b["changed_files"],
                    },
                    "limitations": "Development shadow evaluation only; formal H0 untouched.",
                    "tags": ["rsi", "round1b", "surgical", "harness", r1b_ctrl["decision"]],
                    "source": "experiments/p05b/controlled_rsi_round1b.json",
                }
            )

            # TRUE CROSS-GENERATION SHADOW RECURSION (`R0 -> R1_shadow -> R2`) ONLY IF ADMITTED!
            if r1b_ctrl["decision"] == "admitted_dev_shadow_parent" and cfg.get("shadow_recursion_authorized"):
                r1_shadow_dir = ROOT / "agents" / "p05b" / "r1_shadow"
                if r1_shadow_dir.exists():
                    shutil.rmtree(r1_shadow_dir)
                shutil.copytree(c1b_dir / "files", r1_shadow_dir)
                save(
                    r1_shadow_dir / "shadow_manifest.json",
                    {
                        "harness_id": "p05b-dev-shadow-R1",
                        "kind": "development_shadow_parent_NOT_formal_H1",
                        "inherited_from_parent": "R0",
                        "inherited_parent_hash": r1b_ctrl["parent_hash"],
                        "source_candidate_id": c1b_dir.name,
                        "r1_content_sha256": r1b_ctrl["candidate_hash"],
                        "formal_h0_untouched": PARENT_H0_HASH,
                        "promoted_utc": _utc(),
                    },
                )
                r1b_runs_dir = OUT / "runs_rsi_round1b"
                r1_runs = [
                    read(r1b_runs_dir / p["candidate"]["run_id"] / "run.json")
                    for p in r1b_ctrl["pairs"]
                    if (r1b_runs_dir / p["candidate"]["run_id"] / "run.json").is_file()
                ]
                exp_r2 = (
                    exp_text_r1b
                    + f"\nRound 1B ADMITTED as Development Shadow Parent `R1_shadow` ({c1b_dir.name}, "
                    + f"delta={r1b_ctrl['summary_all']['quality_delta']:+.4f}, cost_ratio={r1b_ctrl['summary_all']['cost_ratio']:.3f}x).\n"
                    + "Now build Round 2 strictly ON TOP OF `R1_shadow` (<= 2 changed files, <= 3 KB diff) targeting R1_shadow's remaining weaknesses!\n"
                )
                r2_dev = ["rsi_dev_regime_cond", "rsi_dev_strat_attrib"]
                r2_val = ["rsi_r2_val_pb_turn"]
                r2_prop = run_novaharness_diagnosis_and_proposer(
                    round_name="round2",
                    parent_dir=r1_shadow_dir,
                    parent_label="R1_shadow",
                    dev_runs=r1_runs,
                    proposer_model_key=proposer_model_key,
                    cfg=cfg,
                    gw_handle=prop_gw_handle,
                    gw_url=prop_gw_url,
                    experience_ledger_text=exp_r2,
                    task_ids_for_cert=r2_dev + r2_val,
                )
                g2 = r2_prop.get("three_gates_and_hmac") or {}
                if g2.get("passed_all_three_gates") and g2.get("hmac_certified"):
                    c2_rel = (r2_prop["proposer_result"].get("candidate") or {}).get("candidate_dir")
                    c2_dir = ROOT / c2_rel
                    r2_ctrl = run_paired_controlled_round(
                        round_name="round2",
                        parent_label="R1_shadow",
                        parent_dir=r1_shadow_dir,
                        cand_label="R2_CAND",
                        cand_dir=c2_dir,
                        cert_path=Path(g2["hmac_certificate_path"]),
                        dev_task_ids=r2_dev,
                        val_task_ids=r2_val,
                        model_key=research_model_key,
                        cfg=cfg,
                        svc=svc,
                        gw_name=res_gw_name,
                        gw_handle=res_gw_handle,
                    )
                    r2_fit = compute_nova_factorial_fit(r2_ctrl["pairs"], "R2_CAND")
                    r2_ctrl["nova_factorial_fit_verified"] = r2_fit
                    save(OUT / "controlled_rsi_round2.json", r2_ctrl)
                    ledger_entries.append(
                        {
                            "generation": "2",
                            "parent_label": "R1_shadow",
                            "parent_hash": r2_ctrl["parent_hash"],
                            "candidate_id": c2_dir.name,
                            "candidate_hash": r2_ctrl["candidate_hash"],
                            "changed_files": g2["changed_files"],
                            "summary_all": r2_ctrl["summary_all"],
                            "summary_validation_unseen": r2_ctrl["summary_validation_unseen"],
                            "nova_factorial_fit": r2_fit,
                            "shadow_admission_gates": r2_ctrl["shadow_admission_gates"],
                            "decision": r2_ctrl["decision"],
                        }
                    )
    finally:
        res_health = res_gw_handle.health()
        subprocess.run(["docker", "stop", res_gw_name], capture_output=True)
        subprocess.run(["docker", "stop", prop_gw_name], capture_output=True)
        sidecar_srv.shutdown()

    summary = {
        "stage": "P05b-Recursive-RSI-Evolution",
        "formal_h0_hash": PARENT_H0_HASH,
        "formal_h0_mutated": False,
        "r0_manifest": r0_man,
        "research_model_key": research_model_key,
        "proposer_model_key": proposer_model_key,
        "evolution_ledger": ledger_entries,
        "round1a_decision": r1a_ctrl["decision"],
        "round1b_decision": (r1b_ctrl or {}).get("decision", "rejected_at_three_gates"),
        "round2_executed": r2_ctrl is not None,
        "round2_decision": (r2_ctrl or {}).get("decision") if r2_ctrl else None,
        "gateway_health": res_health,
        "finished_utc": _utc(),
    }
    save(OUT / "recursive_evolution_ledger.json", summary)
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget-cny", type=float, default=50.0)
    args = ap.parse_args()
    res = run_round1b_and_optional_r2(budget_cny=args.budget_cny)
    print(json.dumps({k: res[k] for k in ("round1a_decision", "round1b_decision", "round2_executed", "round2_decision")}, indent=2))
