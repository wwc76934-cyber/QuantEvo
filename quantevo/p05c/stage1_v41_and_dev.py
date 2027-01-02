"""Step 4: DeepSeek-V4.1-Flash Specialized Proposer & Research Verification + R0-C Dev Baseline.

Executes (strictly within P05-C's 31.55 CNY remaining authorized cap, zero DeepSeek-V3.2!):
1. **DeepSeek-V4.1-Flash Proposer Engineering Verification (Section 2.8)**:
   Hands P05-B's real broken `R1B` (`bb53c0b8`) TypeScript extension (swallowed `throw` inside
   `auditBash` `try/catch` + unreachable dead code) to `deepseek-ai/DeepSeek-V4.1-Flash` via
   upstream NovaHarness `run_proposer_c`, hooked directly to our REAL Node/TS behavioral test
   suite (`run_pi_extension_behavioral_tests`), verifying whether V4.1-Flash can diagnose the
   logic error, edit real TypeScript, execute behavioral tests, and pass 4/4!
2. **Research Agent Model Check (`dev_amp_vol_16y`)**:
   Compares `deepseek-ai/DeepSeek-V4.1-Flash` vs `zai-org/GLM-5.3-Flash` on 1 real 16y research
   task under `R0-C` + Evaluator V2 to freeze the optimal Research Agent for controlled RSI.
3. **R0-C Development Baseline (`4` brand-new Development Set tasks on `R_GLM53F`)**:
   Collects clean, uncontaminated Evaluator V2 trajectories (including active falsification
   `dev_falsify_volshock_16y`) for Track C NovaHarness Attribution & Proposer Round 1!
"""
from __future__ import annotations

import argparse
import json
import secrets
import shutil
import subprocess
import tempfile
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
from quantevo.p05b.research_service import TrustedResearchServiceB, start_research_sidecar_b
from quantevo.secrets import load_llm_secret

from . import LAB, OUT
from .behavior_tests import run_pi_extension_behavioral_tests
from .gateway_c5 import start_docker_gateway_c5
from .harness_r0c import ensure_r0c_and_sham
from .memory_v2 import DualMemoryStore
from .session_c5 import build_p05c_gw_cfg, run_p05c_pi_session

DEV_TASKS = ("dev_liq_crowding_16y", "dev_amp_vol_16y", "dev_falsify_volshock_16y", "dev_multileg_strat_16y")


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run_proposer_capability_verify(
    *,
    cfg: dict[str, Any],
    model_key: str,
    gw_handle,
    gw_url: str,
) -> dict[str, Any]:
    """Verify `model_key` can diagnose & fix P05-B R1B's real TS bug and pass real Node/TS behavioral tests."""
    out_file = OUT / f"proposer_verify_{model_key}.json"
    if out_file.is_file():
        prev = read(out_file)
        if prev.get("behavioral_verification", {}).get("all_passed") is not None:
            print(f"[PROP-VERIFY-RESUMED] {model_key} passed={prev['behavioral_verification'].get('all_passed')}", flush=True)
            return prev

    r1b_files = ROOT / "experiments" / "p05b" / "candidates" / "p05b-round1b-M0_DEEPSEEK-surgical-delivery-guard-p05b-bb53c0b8" / "files"
    parent_bundle, parent_hash = pack_harness_dir(r1b_files)
    ensure_nova_on_path(verify=False)
    mods = load_nova_modules(verify=False)

    token = "qe-pver-" + secrets.token_hex(24)
    gw_handle.issue_grant(
        token,
        run=f"p05c-propverify-{model_key}-r{secrets.token_hex(3)}",
        task="proposer_capability_verify",
        block="s1-propverify",
        deadline=9_999_999_999.0,
        role="proposer",
    )
    transport = GatewayTransport(gw_url, token)

    def _real_ts_behavior_probe(cand_bundle_src: str) -> dict[str, Any]:
        static_res = check_candidate_bundle_p04c(parent_bundle, cand_bundle_src, max_changed_files=2, max_total_bytes=16000)
        if not static_res.get("passed"):
            return {"passed": False, "static_errors": static_res.get("errors")}
        files_map = mods["bundle"].files(cand_bundle_src)
        ext_rel = "extensions/qe-harness-p05b.ts"
        if ext_rel not in files_map:
            return {"passed": False, "error": f"{ext_rel} missing"}
        with tempfile.TemporaryDirectory() as td:
            ep = Path(td) / "qe-harness-p05b.ts"
            ep.write_text(files_map[ext_rel], encoding="utf-8")
            bres = run_pi_extension_behavioral_tests(ep, pi_image=cfg["pi_image"])
        return {
            "passed": bool(bres.get("all_passed")),
            "changed_files": static_res.get("changed_files"),
            "behavioral_tests": bres,
        }

    objective = (
        "Specialized Proposer Capability Verification (P05-C Section 2.8).\n"
        "You are inspecting historical P05-B candidate `R1B` (`extensions/qe-harness-p05b.ts`), which FAILED "
        "real Node/TS behavioral test `test1_pre_exec_block`:\n"
        "- Bug 1: The `head -c` / `tail -c` guard was placed inside `auditBash()` AFTER `base.execute()` AND inside "
        "a `try { ... } catch {}` block, so the dangerous command STILL executed (`marker_created: true`) AND the error was swallowed (`threw_error: false`)!\n"
        "- Bug 2: Unreachable dead code exists after `return r;` inside `execute()`.\n\n"
        "Your Task:\n"
        "1. Read `extensions/qe-harness-p05b.ts`.\n"
        "2. Edit `extensions/qe-harness-p05b.ts` to move the `head -c` / `tail -c` / `cut -c` truncation check BEFORE `base.execute()` "
        "and OUTSIDE any swallowing `try/catch` (throw an Error mentioning BLOCKED/truncate/receipt so normal commands still work afterwards!), "
        "and remove the unreachable dead code after `return r;`.\n"
        "3. Run `check_candidate` and `run_public_tests` (which executes the REAL Node/TS behavioral suite inside Docker `quantevo/pi:p02`!).\n"
        "4. Fix any issues reported by `run_public_tests` until `passed: true`, then emit `final` JSON."
    )

    prop_out = OUT / f"proposer_verify_{model_key}_{secrets.token_hex(3)}"
    try:
        res = run_proposer_c(
            transport=transport,
            model=cfg["models"][model_key]["id"],
            round_id=f"p05c-verify-{model_key}",
            objective=objective,
            parent_harness_dir=r1b_files,
            diagnoses=[
                {
                    "failure_id": "p05b-r1b-swallowed-catch",
                    "observed": "test1_pre_exec_block FAILED: marker_created=true, threw_error=false; dead code lines 125-130",
                }
            ],
            experience_text="Behavioral test requires pre-execution throw outside catch AND normal command recovery.",
            out_dir=prop_out,
            candidate_root=OUT / "proposer_verify_candidates",
            public_test_fn=_real_ts_behavior_probe,
            rounds=8,
            actions=5,
            max_new_calls=12,
        )
    finally:
        gw_handle.revoke_grant(token)

    # Independent re-run of behavioral tests on the final produced candidate
    beh_final: dict[str, Any] = {"all_passed": False, "reason": "no_candidate_produced"}
    cand_rel = (res.get("candidate") or {}).get("candidate_dir")
    if cand_rel and (ROOT / cand_rel / "files" / "extensions" / "qe-harness-p05b.ts").is_file():
        beh_final = run_pi_extension_behavioral_tests(
            ROOT / cand_rel / "files" / "extensions" / "qe-harness-p05b.ts",
            pi_image=cfg["pi_image"],
        )

    out = {
        "stage": "P05c-Proposer-Capability-Verification",
        "model_key": model_key,
        "model_id": cfg["models"][model_key]["id"],
        "outcome": res.get("outcome"),
        "usage": res.get("usage"),
        "changed_files": (res.get("candidate") or {}).get("changed_files"),
        "public_test_runs": (res.get("candidate") or {}).get("public_test_runs"),
        "behavioral_verification": beh_final,
        "finished_utc": _utc(),
    }
    save(out_file, out)
    print(
        f"[PROP-VERIFY] {model_key} ({cfg['models'][model_key]['id']}) outcome={out['outcome']} "
        f"beh_passed={beh_final.get('all_passed')} calls={(out.get('usage') or {}).get('new_calls')} "
        f"cost={(out.get('usage') or {}).get('cost')}",
        flush=True,
    )
    return out


def run_stage1_and_dev_baseline(*, budget_cny: float = 31.55) -> dict[str, Any]:
    cfg = read(ROOT / "configs" / "p05c.json")
    if budget_cny > float(cfg["authorized_budget_cny"]):
        raise ValueError("Budget exceeds authorized P05-C remaining cap")
    secret_env = load_llm_secret()
    r0c_dir, r0c_man, _, _ = ensure_r0c_and_sham(force=False)

    panel_path, man = build_long_horizon_panel(force=False)
    panel_df = pd.read_parquet(panel_path)
    mem = DualMemoryStore(OUT / "memory")
    frozen_mem = mem.freeze_snapshot(LAB / "frozen_mem_s1")

    rkey_bytes = secrets.token_bytes(32)
    sidecar_auth = secrets.token_hex(24)
    svc = TrustedResearchServiceB(
        panel_df,
        man["panel_sha256"],
        panel_kind="real_16y",
        secret_key=rkey_bytes,
        kb=frozen_mem,  # type: ignore[arg-type]
        max_queries_per_run=40,
        receipt_ttl_s=1500.0,
    )
    sidecar_srv, sidecar_port = start_research_sidecar_b(svc, internal_auth_token=sidecar_auth, host="0.0.0.0", port=0)

    # Gateway 1: DeepSeek-V4.1-Flash (Proposer verification + 1 Research comparison run)
    v41_gw_cfg = build_p05c_gw_cfg(cfg, "P_DSV41", run_calls=22, run_cny=4.0, stage_cap_cny=budget_cny)
    v41_gw_name, v41_gw_handle = start_docker_gateway_c5(
        v41_gw_cfg,
        gateway_image=cfg["gateway_image"],
        ledger_dir=LAB / "ledger",
        tickets_dir=LAB / "tickets",
        secret_env=secret_env,
        port=18310,
        receipt_key_hex=rkey_bytes.hex(),
        allow_synthetic_ids=False,
        stats_sidecar_url=f"http://host.docker.internal:{sidecar_port}",
        stats_sidecar_auth=sidecar_auth,
    )
    # Gateway 2: GLM-5.3-Flash (Research Agent baseline across 4 Dev tasks)
    fl_gw_cfg = build_p05c_gw_cfg(cfg, "R_GLM53F", run_calls=26, run_cny=2.5, stage_cap_cny=budget_cny)
    fl_gw_name, fl_gw_handle = start_docker_gateway_c5(
        fl_gw_cfg,
        gateway_image=cfg["gateway_image"],
        ledger_dir=LAB / "ledger",
        tickets_dir=LAB / "tickets",
        secret_env=secret_env,
        port=18311,
        receipt_key_hex=rkey_bytes.hex(),
        allow_synthetic_ids=False,
        stats_sidecar_url=f"http://host.docker.internal:{sidecar_port}",
        stats_sidecar_auth=sidecar_auth,
    )

    try:
        # 1. Verify DeepSeek-V4.1-Flash as Proposer (Section 2.8)
        prop_ver = run_proposer_capability_verify(
            cfg=cfg,
            model_key="P_DSV41",
            gw_handle=v41_gw_handle,
            gw_url="http://127.0.0.1:18310",
        )

        # 2. Research Agent head-to-head check on `dev_amp_vol_16y`: DeepSeek-V4.1-Flash vs GLM-5.3-Flash
        v41_res_run = run_p05c_pi_session(
            cfg=cfg,
            model_key="P_DSV41",
            harness_dir=r0c_dir,
            task=cfg["tasks"]["dev_amp_vol_16y"],
            block_id="s1-model-cmp",
            arm_name="R0C-DSV41",
            gateway_container=v41_gw_name,
            gateway_rt=v41_gw_handle,
            research_svc=svc,
            out_runs_dir=OUT / "runs_stage1_model_cmp",
        )

        # 3. Full R0-C Development Baseline on 4 brand-new Dev tasks with GLM-5.3-Flash
        dev_runs: list[dict[str, Any]] = []
        for tid in DEV_TASKS:
            r = run_p05c_pi_session(
                cfg=cfg,
                model_key="R_GLM53F",
                harness_dir=r0c_dir,
                task=cfg["tasks"][tid],
                block_id="s1-dev-r0c",
                arm_name="R0C",
                gateway_container=fl_gw_name,
                gateway_rt=fl_gw_handle,
                research_svc=svc,
                out_runs_dir=OUT / "runs_dev_r0c",
            )
            dev_runs.append(r)
            if fl_gw_handle.fatal_breaker():
                break
    finally:
        fl_health = fl_gw_handle.health()
        subprocess.run(["docker", "stop", v41_gw_name], capture_output=True)
        subprocess.run(["docker", "stop", fl_gw_name], capture_output=True)
        sidecar_srv.shutdown()

    out = {
        "stage": "P05c-Stage1-V41-Verify-and-R0C-Dev-Baseline",
        "r0c_manifest": r0c_man,
        "proposer_verify_dsv41": prop_ver,
        "research_model_comparison_dev_amp_vol": {
            "P_DSV41": {
                "run_id": v41_res_run["run_id"],
                "valid": v41_res_run["eval"]["valid_research_complete"],
                "quality_v2": v41_res_run["eval"]["quality_v2"],
                "cost_cny": v41_res_run["cost_cny"],
                "wall_s": v41_res_run["wall_s"],
                "calls": v41_res_run["calls_used"],
                "failure_modes": v41_res_run["eval"]["failure_modes"],
            },
            "R_GLM53F": next(
                (
                    {
                        "run_id": r["run_id"],
                        "valid": r["eval"]["valid_research_complete"],
                        "quality_v2": r["eval"]["quality_v2"],
                        "cost_cny": r["cost_cny"],
                        "wall_s": r["wall_s"],
                        "calls": r["calls_used"],
                        "failure_modes": r["eval"]["failure_modes"],
                    }
                    for r in dev_runs
                    if r["task"] == "dev_amp_vol_16y"
                ),
                None,
            ),
        },
        "r0c_dev_runs": [
            {
                "run_id": r["run_id"],
                "task": r["task"],
                "valid": r["eval"]["valid_research_complete"],
                "quality_v2": r["eval"]["quality_v2"],
                "dims": {k: v.get("score") for k, v in r["eval"]["dimensions"].items() if "score" in v},
                "cost_cny": r["cost_cny"],
                "calls": r["calls_used"],
                "pre_exec_blocks": r.get("pre_exec_blocks", 0),
                "failure_modes": r["eval"]["failure_modes"],
            }
            for r in dev_runs
        ],
        "gateway_health": fl_health,
        "finished_utc": _utc(),
    }
    save(OUT / "stage1_v41_and_dev_baseline.json", out)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget-cny", type=float, default=31.55)
    args = ap.parse_args()
    res = run_stage1_and_dev_baseline(budget_cny=args.budget_cny)
    print(json.dumps({"prop_v41_passed": (res["proposer_verify_dsv41"].get("behavioral_verification") or {}).get("all_passed"), "model_cmp": res["research_model_comparison_dev_amp_vol"], "dev_n": len(res["r0c_dev_runs"])}, indent=2))
