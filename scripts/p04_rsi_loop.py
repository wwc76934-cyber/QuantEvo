"""End-to-end QuantEvo P04 Human-Supervised RSI Loop Runner (Track E / T16).

Supports:
- `--mode live`: Real DeepSeek-V3.2 execution through P04 fault-isolated SQLite gateway & Docker Pi
  (requires `QUANTEVO_SECRET_ENV` and explicit `--budget-cny` authorized by the project owner).
- `--mode verify-offline`: Zero-cost offline verification of all contracts, NovaHarness bridge,
  gateway fault taxonomy, diagnostics, and experience ledger (NEVER fabricates fake live runs).
"""
from __future__ import annotations

import argparse
import json
import os
import secrets
import shutil
import subprocess
import sys
import time
from pathlib import Path

import urllib.request

from quantevo.p04 import AGENTS_H0, LAB_P04, OUT, ROOT, digest, read, save
from quantevo.p04.adapter import run_pi_harness_session
from quantevo.p04.attribution import run_automated_diagnosis
from quantevo.p04.experience_ledger import QuantExperienceLedger
from quantevo.p04.gateway_book import block_recovery_decision
from quantevo.p04.gateway_server import GatewayTransport
from quantevo.p04.judge import BlockProbeStore, load_visible_slice
from quantevo.p04.learning_export import export_learning_readiness
from quantevo.p04.nova_bridge import load_nova_modules
from quantevo.p04.pool_admission import evaluate_two_level_admission, plan_controlled_experiment
from quantevo.p04.proposer import pack_harness_dir, run_proposer_round
from quantevo.secrets import load_llm_secret


class HostGatewayHandle:
    """Host-side handle for the Dockerized P04 gateway (single SQLite writer inside container)."""

    def __init__(self, gw_url: str, ledger_dir: Path, tickets_dir: Path):
        self.gw_url = gw_url.rstrip("/")
        self.ledger_dir = Path(ledger_dir)
        self.tickets_dir = Path(tickets_dir)
        self.ledger_dir.mkdir(parents=True, exist_ok=True)
        self.tickets_dir.mkdir(parents=True, exist_ok=True)
        self.ledger_jsonl = self.ledger_dir / "ledger.jsonl"

    def issue_grant(self, token: str, *, run: str, task: str, block: str, deadline: float, role: str = "research") -> Path:
        import hashlib

        h = hashlib.sha256(f"Bearer {token}".encode()).hexdigest()
        p = self.tickets_dir / h
        p.write_text(
            json.dumps({"run": run, "task": task, "block": block, "deadline": deadline, "role": role}),
            encoding="utf-8",
        )
        return p

    def revoke_grant(self, token: str) -> None:
        import hashlib

        h = hashlib.sha256(f"Bearer {token}".encode()).hexdigest()
        (self.tickets_dir / h).unlink(missing_ok=True)

    def health(self) -> dict:
        with urllib.request.urlopen(f"{self.gw_url}/_health", timeout=10.0) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def fatal_breaker(self) -> str | None:
        return self.health().get("fatal_breaker")


def _start_docker_gateway(cfg: dict, ledger_dir: Path, tickets_dir: Path, stage_cap_cny: float, secret_env: dict) -> str:
    """Start the P04 fault-isolated gateway inside Docker so containerized Pi sessions can reach it."""
    ledger_dir.mkdir(parents=True, exist_ok=True)
    tickets_dir.mkdir(parents=True, exist_ok=True)
    stage_b = cfg.get("stage") == "P04b"
    gw_name = "qe-p04b-gateway" if stage_b else "qe-p04-gateway"
    gw_cfg = {
        "allowed_models": [cfg["model"]],
        "model_aliases": {},
        "temperature": cfg["temperature"],
        "prices_cny_per_mtok": cfg["prices_cny_per_mtok"],
        "strict": cfg["strict"],
        "upstream_timeout_s": 110,
        "max_transient_retries": cfg["max_transient_retries"],
        "retry_backoff_s": cfg["retry_backoff_s"],
        "cooldown_threshold": cfg["cooldown_threshold"],
        "cooldown_window_s": cfg["cooldown_window_s"],
        "cooldown_duration_s": cfg["cooldown_duration_s"],
        "stage_cap_cny": stage_cap_cny,
    }
    cfg_path = LAB_P04 / "gateway_p04.json"
    if stage_b:
        cfg_path = ledger_dir.parent / "gateway.json"
        gw_cfg.update(stage="P04b",enable_thinking=cfg["enable_thinking"])
    save(cfg_path, gw_cfg)
    env = dict(os.environ, **secret_env)
    cmd = [
        "docker", "run", "-d", "--rm", "--name", gw_name,
        "--memory", "256m", "--cpus", "1",
        "-p", "127.0.0.1:18085:8080" if stage_b else "127.0.0.1:18084:8080",
        "-e", "LLM_API_KEY", "-e", "LLM_BASE_URL",
        "-e", "QE_P04_GW_CFG=/config/gateway_p04.json",
        "-e", "QE_P04_LEDGER=/ledger",
        "-e", "QE_P04_TICKETS=/tickets",
        "-v", f"{ROOT / 'quantevo' / 'p04'}:/app/quantevo/p04:ro",
        "-v", f"{tickets_dir}:/tickets:ro",
        "-v", f"{cfg_path}:/config/gateway_p04.json:ro",
        "-v", f"{ledger_dir}:/ledger",
        cfg["gateway_image"],
        "python", "-c",
        (
            "import json, os, sys; from pathlib import Path; sys.path.insert(0, '/app'); "
            "from http.server import ThreadingHTTPServer; "
            "from quantevo.p04.gateway_server import GatewayRuntime, make_handler; "
            "cfg = json.loads(Path(os.environ['QE_P04_GW_CFG']).read_text()); "
            "rt = GatewayRuntime(upstream_url=os.environ['LLM_BASE_URL'], api_key=os.environ['LLM_API_KEY'], "
            "ledger_dir=Path(os.environ['QE_P04_LEDGER']), tickets_dir=Path(os.environ['QE_P04_TICKETS']), "
            "cfg=cfg, stage_cap_cny=float(cfg['stage_cap_cny'])); "
            "srv = ThreadingHTTPServer(('0.0.0.0', 8080), make_handler(rt)); "
            "print('p04 gateway ready cap=' + str(cfg['stage_cap_cny']), flush=True); srv.serve_forever()"
        ),
    ]
    subprocess.check_output(cmd, env=env, text=True)
    time.sleep(2.0)
    print(subprocess.check_output(["docker", "logs", gw_name], text=True).strip(), flush=True)
    return gw_name


def _run_round_live(
    *,
    round_id: str,
    cfg: dict,
    gw_name: str,
    gw_url: str,
    gw_rt: HostGatewayHandle,
    ledger: QuantExperienceLedger,
    probe_store: BlockProbeStore,
    panel,
    diagnosis_cases: list[dict],
    screen_tasks: list[str],
    val_tasks: list[str],
    blocks_screen: int = 1,
    blocks_val: int = 1,
) -> dict:
    round_dir = OUT / "rounds" / round_id
    round_dir.mkdir(parents=True, exist_ok=True)
    h0_bundle, h0_hash = pack_harness_dir(AGENTS_H0)
    print(f"[{round_id}] START h0={h0_hash[:12]} health={gw_rt.health()}", flush=True)

    # 1. Automated Diagnosis (NovaHarness attr_agent + QuantEvo executable tools)
    diagnoses = []
    for case in diagnosis_cases:
        print(f"[{round_id}] Diagnosing {case['failure_id']}...", flush=True)
        tok = "qe-" + secrets.token_hex(24)
        gw_rt.issue_grant(tok, run=f"{round_id}-diag-{case['failure_id']}", task="diagnosis", block=round_id, deadline=time.time() + 300, role="diagnosis")
        try:
            tr = GatewayTransport(gw_url, tok, timeout_s=120.0)
            drec = run_automated_diagnosis(
                transport=tr,
                model=cfg["model"],
                failure_id=case["failure_id"],
                task_id=case["task_id"],
                run_id=case["run_id"],
                observed_failure=case["observed_failure"],
                focal_run_dir=Path(case["focal_run_dir"]),
                contrast_run_dir=Path(case["contrast_run_dir"]) if case.get("contrast_run_dir") else None,
                out_dir=round_dir / "diagnosis" / case["failure_id"],
                harness_source=h0_bundle,
                factor_override=Path(case["factor_override"]) if case.get("factor_override") else None,
                panel=panel,
                rounds=3,
                actions=4,
                max_new_calls=8,
            )
            diagnoses.append(drec)
            print(
                f"[{round_id}] Diagnosis {case['failure_id']} done: obs={len(drec['observations'])} "
                f"schema_errs={drec['schema_errors']} calls={drec['usage'].get('new_calls')} cost={drec['usage'].get('cost')}",
                flush=True,
            )
        finally:
            gw_rt.revoke_grant(tok)

    # 2. Proposer Agent (NovaHarness freeform Work + Agent, reading Experience Ledger)
    print(f"[{round_id}] Running Proposer Agent...", flush=True)
    tok = "qe-" + secrets.token_hex(24)
    gw_rt.issue_grant(tok, run=f"{round_id}-proposer", task="proposer", block=round_id, deadline=time.time() + 420, role="proposer")
    try:
        tr = GatewayTransport(gw_url, tok, timeout_s=120.0)
        exp_text = ledger.render_for_proposer()
        prop_res = run_proposer_round(
            transport=tr,
            model=cfg["model"],
            round_id=round_id,
            parent_harness_dir=AGENTS_H0,
            diagnoses=diagnoses,
            experience_text=exp_text,
            out_dir=round_dir / "proposer",
            policy=cfg.get("proposer_policy"),
            rounds=4,
            actions=4,
            max_new_calls=10,
        )
        print(f"[{round_id}] Proposer outcome={prop_res.get('outcome')} usage={prop_res.get('usage')}", flush=True)
    finally:
        gw_rt.revoke_grant(tok)

    if prop_res.get("outcome") != "proposed":
        ledger.append(
            {
                "entry_id": f"{round_id}-{prop_res.get('outcome')}",
                "round_id": round_id,
                "candidate_id": f"{round_id}-none",
                "provenance_tier": "preliminary_observation",
                "failure_case": "; ".join(c["failure_id"] for c in diagnosis_cases),
                "diagnosis_summary": f"Proposer outcome={prop_res.get('outcome')}",
                "edit": "none",
                "parent_harness_hash": h0_hash,
                "candidate_harness_hash": h0_hash,
                "decision": "retain_H0",
                "rejection_reason": json.dumps(prop_res.get("decline") or prop_res.get("static_checks") or prop_res.get("outcome"), ensure_ascii=False),
            }
        )
        summary = {"round_id": round_id, "diagnoses": diagnoses, "proposer": prop_res, "experiments": None, "admission": None, "book_summary": gw_rt.health()}
        save(round_dir / "round_summary.json", summary)
        return summary

    cand = prop_res["candidate"]
    cand_id = cand["candidate_id"]
    cand_files_dir = ROOT / cand["candidate_dir"] / "files"
    print(f"[{round_id}] Candidate proposed: {cand_id} files={cand.get('changed_files')}", flush=True)

    # 3. Level 1 Controlled Screening Experiment (Paired Randomized Blocks on Dev tasks)
    screen_plan = plan_controlled_experiment([cand_id], screen_tasks, blocks=blocks_screen, seed=cfg["seed"] + (101 if round_id == "round1" else 202))
    save(round_dir / "screen_plan.json", screen_plan)
    h0_screen, cand_screen = [], []
    for entry in screen_plan["schedule"]:
        is_cand = bool(entry["on"])
        hdir = cand_files_dir if is_cand else AGENTS_H0
        print(f"[{round_id}] Screen run task={entry['task']} arm={'CAND' if is_cand else 'H0'} block={entry['block']}...", flush=True)
        r = run_pi_harness_session(
            cfg=cfg,
            harness_dir=hdir,
            task=cfg["tasks"][entry["task"]],
            block_id=f"{round_id}-{entry['block']}",
            arm_name="CAND" if is_cand else "H0",
            on_switches=entry["on"],
            gateway_container=gw_name,
            gateway_rt=gw_rt,
            out_runs_dir=OUT / "runs",
            lab_runs_dir=LAB_P04 / "runs",
            probe_store=probe_store,
            panel=panel,
        )
        print(
            f"[{round_id}]   -> {r['run_id']} valid={r['valid_complete']} invalid={r['invalid_impl']} "
            f"status={r['outcome_class']['category']} cost={r['cost_cny']:.4f} CNY wall={r['wall_s']}s",
            flush=True,
        )
        (cand_screen if is_cand else h0_screen).append(r)
        if gw_rt.fatal_breaker():
            print(f"[{round_id}] FATAL BREAKER: {gw_rt.fatal_breaker()}", flush=True)
            break

    # 4. Level 2 Independent Validation (if Level 1 passed AND no fatal breaker)
    prelim_adm = evaluate_two_level_admission(
        candidate_record=cand,
        h0_screen_runs=h0_screen,
        cand_screen_runs=cand_screen,
        admission_cfg=cfg.get("admission"),
    )
    h0_val, cand_val = [], []
    if prelim_adm["level1_screen"]["passed"] and val_tasks and not gw_rt.fatal_breaker():
        val_plan = plan_controlled_experiment([cand_id], val_tasks, blocks=blocks_val, seed=cfg["seed"] + 77)
        save(round_dir / "val_plan.json", val_plan)
        for entry in val_plan["schedule"]:
            is_cand = bool(entry["on"])
            hdir = cand_files_dir if is_cand else AGENTS_H0
            print(f"[{round_id}] Val run task={entry['task']} arm={'CAND' if is_cand else 'H0'} block={entry['block']}...", flush=True)
            r = run_pi_harness_session(
                cfg=cfg,
                harness_dir=hdir,
                task=cfg["tasks"][entry["task"]],
                block_id=f"{round_id}-val-{entry['block']}",
                arm_name="CAND" if is_cand else "H0",
                on_switches=entry["on"],
                gateway_container=gw_name,
                gateway_rt=gw_rt,
                out_runs_dir=OUT / "runs",
                lab_runs_dir=LAB_P04 / "runs",
                probe_store=probe_store,
                panel=panel,
            )
            print(
                f"[{round_id}]   -> {r['run_id']} valid={r['valid_complete']} invalid={r['invalid_impl']} "
                f"status={r['outcome_class']['category']} cost={r['cost_cny']:.4f} CNY wall={r['wall_s']}s",
                flush=True,
            )
            (cand_val if is_cand else h0_val).append(r)
            if gw_rt.fatal_breaker():
                break

    admission = evaluate_two_level_admission(
        candidate_record=cand,
        h0_screen_runs=h0_screen,
        cand_screen_runs=cand_screen,
        h0_val_runs=h0_val if h0_val else None,
        cand_val_runs=cand_val if cand_val else None,
        admission_cfg=cfg.get("admission"),
    )
    save(round_dir / "admission.json", admission)

    # 5. Record full experience into NovaHarness-backed Experience Ledger
    tier = (
        "verified_experience"
        if admission["admission_status"] == "provisional_shadow_pending_human_review"
        else "disproven_proposal"
        if admission["admission_status"] in ("rejected_level1", "rejected_level2")
        else "preliminary_observation"
    )
    ledger.append(
        {
            "entry_id": cand_id,
            "round_id": round_id,
            "candidate_id": cand_id,
            "provenance_tier": tier,
            "failure_case": cand.get("target_failure_mode"),
            "sources": cand.get("source_evidence", []),
            "diagnosis_summary": cand.get("mechanism_hypothesis"),
            "edit": cand.get("change_summary"),
            "changed_files": cand.get("changed_files"),
            "parent_harness_hash": cand.get("parent_harness_hash"),
            "candidate_harness_hash": cand.get("candidate_harness_hash"),
            "experiment_conditions": {"screen_tasks": screen_tasks, "val_tasks": val_tasks},
            "positive_evidence": admission["level1_screen"]["candidate_full"],
            "counter_evidence": admission["reason"],
            "rejection_reason": None if tier == "verified_experience" else admission["reason"],
            "cost_summary": {
                "screen_cost_ratio": admission["level1_screen"]["cost_ratio"],
                "val_cost_ratio": (admission["level2_validation"] or {}).get("cost_ratio"),
            },
            "decision": admission["recommendation"],
            "rollback_record": admission["rollback_plan"],
        }
    )

    summary = {
        "round_id": round_id,
        "diagnoses": diagnoses,
        "proposer": prop_res,
        "screen_runs": {"h0": h0_screen, "candidate": cand_screen},
        "val_runs": {"h0": h0_val, "candidate": cand_val},
        "admission": admission,
        "book_summary": gw_rt.health(),
    }
    save(round_dir / "round_summary.json", summary)
    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description="QuantEvo P04 Human-supervised RSI Runner")
    ap.add_argument("--mode", choices=["verify-offline", "live"], default="verify-offline")
    ap.add_argument("--rounds", type=int, default=2)
    ap.add_argument("--budget-cny", type=float, default=0.0, help="Explicit owner-authorized P04 stage budget cap in CNY")
    args = ap.parse_args()

    cfg = read(ROOT / "configs" / "p04.json")
    load_nova_modules(verify=True)

    if args.mode == "verify-offline":
        from scripts.p04_diagnostics import main as diag_main

        diag_main()
        return

    if args.budget_cny <= 0:
        raise SystemExit("Refused: --mode live requires an explicit owner-authorized --budget-cny > 0")
    secret_env = load_llm_secret()

    ledger_dir = LAB_P04 / "ledger"
    tickets_dir = LAB_P04 / "tickets"
    gw_name = _start_docker_gateway(cfg, ledger_dir, tickets_dir, args.budget_cny, secret_env)
    gw_url = "http://127.0.0.1:18084"
    gw_rt = HostGatewayHandle(gw_url, ledger_dir, tickets_dir)
    panel = load_visible_slice()
    probe_store = BlockProbeStore()
    exp_ledger = QuantExperienceLedger()
    exp_ledger.seed_from_p03()

    r1_cases = [
        {
            "failure_id": "p03-amount-min-periods",
            "task_id": "amount_dev",
            "run_id": "r2-check0-amount-H0-dceba0de",
            "observed_failure": "All 4 delivered P03 amount runs failed oracle due to min_periods=1 violating full 12-session window.",
            "focal_run_dir": ROOT / "experiments" / "p03" / "runs" / "r2-check0-amount-H0-dceba0de",
            "contrast_run_dir": ROOT / "experiments" / "p03" / "runs" / "r2-screen0-vol-H0-d16915c9",
        },
        {
            "failure_id": "p03-open-contamination-double-neg",
            "task_id": "open_pv_dev",
            "run_id": "r2-discovery-open-H0-b045d609",
            "observed_failure": "Open research trial 1 leaked via full-sample std(), then trial 2 z(ret)*z(-dvol) had double-negative top decile contradicting narrative.",
            "focal_run_dir": ROOT / "experiments" / "p03" / "runs" / "r2-discovery-open-H0-b045d609",
            "contrast_run_dir": None,
        },
    ]

    try:
        r1 = _run_round_live(
            round_id="round1",
            cfg=cfg,
            gw_name=gw_name,
            gw_url=gw_url,
            gw_rt=gw_rt,
            ledger=exp_ledger,
            probe_store=probe_store,
            panel=panel,
            diagnosis_cases=r1_cases,
            screen_tasks=["amount_dev", "open_pv_dev"],
            val_tasks=["amihud_val", "open_vol_rev_val"],
            blocks_screen=1,
            blocks_val=1,
        )
        print("ROUND 1 DONE:", r1.get("proposer", {}).get("outcome"), (r1.get("admission") or {}).get("admission_status"), flush=True)

        if args.rounds >= 2 and not gw_rt.fatal_breaker():
            # Round 2 explicitly reads Round 1 Experience Ledger + any new failure from Round 1!
            r2_cases = list(r1_cases)
            for run_rec in (r1.get("screen_runs") or {}).get("candidate", []) + (r1.get("val_runs") or {}).get("candidate", []):
                if not run_rec.get("valid_complete"):
                    r2_cases = [
                        {
                            "failure_id": f"r1-failure-{run_rec['run_id'][-8:]}",
                            "task_id": run_rec["task"],
                            "run_id": run_rec["run_id"],
                            "observed_failure": f"Round 1 candidate failed on {run_rec['task']}: reasons={(run_rec.get('grade') or {}).get('execution', {}).get('reasons')}",
                            "focal_run_dir": Path(run_rec["run_dir"]),
                            "contrast_run_dir": None,
                        }
                    ]
                    break
            r2 = _run_round_live(
                round_id="round2",
                cfg=cfg,
                gw_name=gw_name,
                gw_url=gw_url,
                gw_rt=gw_rt,
                ledger=exp_ledger,
                probe_store=probe_store,
                panel=panel,
                diagnosis_cases=r2_cases,
                screen_tasks=["amount_dev", "open_pv_dev"],
                val_tasks=["vol_ratio_val", "open_vol_rev_val"],
                blocks_screen=1,
                blocks_val=1,
            )
            print("ROUND 2 DONE:", r2.get("proposer", {}).get("outcome"), (r2.get("admission") or {}).get("admission_status"), flush=True)
    finally:
        subprocess.run(["docker", "stop", gw_name], capture_output=True)
        export_learning_readiness()


if __name__ == "__main__":
    main()
