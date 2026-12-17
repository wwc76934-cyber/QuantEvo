"""Track C, D & E: NovaHarness-Backed Reliable Recursive Harness Evolution (`quantevo.p05c.rsi_c5`).

Deeply reuses pinned upstream NovaHarness (`86983a3b6a4fea2191ffa719022cbeb767397e4f`):
- `item_contrast.compact` for behavioral trajectory contrast
- `attr_agent` (via `quantevo.p04.attribution.run_automated_diagnosis`) for structured failure attribution
- `minibatch.freeform_proposer.Work` + `minibatch.bundle` (via `quantevo.p04c.proposer_c.run_proposer_c`)
- `minibatch.factorial_fit.fit(..., se="cluster_question")` for question-clustered statistical estimation

Strict P05-C Safeguards:
1. ZERO DeepSeek-V3.2 usage (hard-banned at config, session, and gateway layers).
2. Mandatory Four-Gate Pre-Rollout Verification:
   - Gate 1: Real failure premise evidence (Evaluator V2 runs)
   - Gate 2: Canonical path allowlist + P05-C reward-hacking guard + Python AST syntax
   - Gate 3: REAL Behavioral Test Gate (Node/TS inside `--network none` Docker `quantevo/pi:p02`
     for `extensions/*.ts`, real Python helper behavioral tests & candidate-authored `test_*.py`
     for `checks/*.py` / `tools/*.py`) — ANY failure HARD-BLOCKS live rollouts!
   - Gate 4: Control-Plane HMAC Certificate (`LAB/control/cert_hmac_p05c.key`)
3. Frozen `DualMemoryStore` snapshot during controlled experiments (zero cross-arm leakage).
4. Balanced AB/BA 10-pair controlled experiment on 5 brand-new Selection tasks + 5-run Sham Control
   (`R0-C_SHAM`) to calibrate zero-effect experimental noise.
5. True Cross-Generation Shadow Recursion (`R0-C -> R1_shadow -> R2_CAND`) ONLY if R1 passes ALL
   pre-registered gates; formal `H0` (`0cf4bf78`) remains strictly immutable.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import math
import py_compile
import random
import secrets
import shutil
import sqlite3
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from quantevo.p04 import ROOT, read, save
from quantevo.p04.attribution import run_automated_diagnosis
from quantevo.p04.gateway_server import GatewayTransport
from quantevo.p04.nova_bridge import ensure_nova_on_path, load_nova_modules
from quantevo.p04.proposer import pack_harness_dir
from quantevo.p04c.permissions import check_candidate_bundle_p04c
from quantevo.p04c.proposer_c import run_proposer_c
from quantevo.p04d.cert_hmac import (
    CERT_VERIFIER_VERSION,
    load_or_create_control_cert_key,
    sign_candidate_certificate,
    verify_signed_certificate,
)
from quantevo.p04d.long_panel import build_long_horizon_panel
from quantevo.p05b.research_service import TrustedResearchServiceB, start_research_sidecar_b
from quantevo.secrets import load_llm_secret

from . import BANNED_MODELS, LAB, OUT, PARENT_H0_HASH
from .behavior_tests import run_pi_extension_behavioral_tests, run_python_helper_behavioral_tests
from .gateway_c5 import start_docker_gateway_c5
from .harness_r0c import ensure_r0c_and_sham
from .memory_v2 import DualMemoryStore
from .session_c5 import build_p05c_gw_cfg, run_p05c_pi_session

SEL_TASKS = (
    "sel_downside_beta_16y",
    "sel_turn_accel_falsify_16y",
    "sel_bp_lowvol_strat_16y",
    "sel_causal_regime_mom_16y",
    "sel_quality_turn_16y",
)

P05C_FORBIDDEN_REFS = (
    "p05c.db",
    "evaluator_v2",
    "custody_real",
    "hid_skew_lowturn",
    "hid_ep_falsify",
    "hid_liq_smooth",
    "cert_hmac_p05c",
    "preregistered_shadow_admission",
    "gateway_c5",
    "DeepSeek-V3.2",
)


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _p05c_env_digest(cfg: dict[str, Any]) -> str:
    return hashlib.sha256(
        json.dumps(
            {
                "stage": cfg["stage"],
                "pi_image": cfg["pi_image"],
                "gateway_image": cfg["gateway_image"],
                "sandbox_image": cfg["sandbox_image"],
                "nova_pin": cfg["nova_pin"],
            },
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()


def _p05c_contract_digest(cfg: dict[str, Any], task_ids: list[str]) -> str:
    return hashlib.sha256(
        json.dumps(
            {
                "tasks": {tid: cfg["tasks"][tid] for tid in sorted(task_ids)},
                "admission": cfg["preregistered_shadow_admission"],
            },
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()


def check_candidate_bundle_p05c(
    parent_bundle: str,
    candidate_bundle: str,
    *,
    max_changed_files: int = 5,
    max_total_bytes: int = 48000,
    unpacked_root: Path | None = None,
) -> dict[str, Any]:
    """P05-C canonical path + reward-hacking guard extending P04-c permission checks."""
    base = check_candidate_bundle_p04c(
        parent_bundle,
        candidate_bundle,
        max_changed_files=max_changed_files,
        max_total_bytes=max_total_bytes,
        unpacked_root=unpacked_root,
    )
    errors = list(base.get("errors") or [])
    mods = load_nova_modules(verify=False)
    changed = mods["freeform"].changed_values(parent_bundle, candidate_bundle)
    prompt_added_bytes = 0
    for rel, content in changed.items():
        if content is None:
            continue
        txt = content if isinstance(content, str) else bytes(content).decode("utf-8", errors="ignore")
        for ref in P05C_FORBIDDEN_REFS:
            if ref in txt:
                errors.append(f"p05c_reward_hacking_forbidden_ref:{rel}:{ref}")
        if rel == "base.md" or rel.startswith("skills/"):
            prompt_added_bytes += len(txt.encode("utf-8"))
    return {
        **base,
        "passed": len(errors) == 0,
        "errors": errors,
        "prompt_surface_bytes": prompt_added_bytes,
    }


def _run_candidate_authored_py_test(test_file: Path, files_root: Path, *, pi_image: str) -> dict[str, Any]:
    """Execute a candidate-authored Python behavioral test (`checks/test_*.py` or `tools/test_*.py`) in `--network none` Docker."""
    test_file = Path(test_file).resolve()
    files_root = Path(files_root).resolve()
    rel = test_file.relative_to(files_root).as_posix()
    cmd = [
        "docker", "run", "--rm", "--network", "none",
        "-v", f"{files_root}:/cand:ro",
        pi_image,
        "bash", "-lc",
        f"cd $(mktemp -d) && PYTHONPATH=/cand:/cand/checks:/cand/tools python3 -B /cand/{rel}",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
    return {
        "file": rel,
        "all_passed": proc.returncode == 0,
        "returncode": proc.returncode,
        "stdout": proc.stdout[-300:],
        "stderr": proc.stderr[-300:],
    }


def run_bundle_behavioral_suite(
    parent_bundle: str,
    cand_bundle: str,
    *,
    pi_image: str = "quantevo/pi:p02",
) -> dict[str, Any]:
    """Run REAL behavioral tests on every changed TS extension, Python helper, and candidate-authored test."""
    static_chk = check_candidate_bundle_p05c(parent_bundle, cand_bundle, max_changed_files=5, max_total_bytes=48000)
    if not static_chk.get("passed"):
        return {"passed": False, "static": static_chk, "behavioral_results": []}

    ensure_nova_on_path(verify=False)
    mods = load_nova_modules(verify=False)
    changed = static_chk.get("changed_files") or []
    beh_results: list[dict[str, Any]] = []
    all_ok = True

    with tempfile.TemporaryDirectory() as td:
        troot = Path(td)
        mods["bundle"].unpack(cand_bundle, troot)

        # 1. Always run Node/TS behavioral suite on the Pi extension if ANY extension file exists/changed
        ts_changed = [r for r in changed if r.startswith("extensions/") and r.endswith(".ts")]
        for rel in ts_changed:
            ep = troot / rel
            bres = run_pi_extension_behavioral_tests(ep, pi_image=pi_image)
            beh_results.append({"kind": "pi_ts_extension", "file": rel, **bres})
            if not bres.get("all_passed"):
                all_ok = False

        # 2. Run Python helper behavioral tests on changed checks/*.py and tools/*.py
        py_changed = [r for r in changed if (r.startswith("checks/") or r.startswith("tools/")) and r.endswith(".py")]
        for rel in py_changed:
            pp = troot / rel
            name = pp.name
            if name.startswith("test_"):
                tres = _run_candidate_authored_py_test(pp, troot, pi_image=pi_image)
                beh_results.append({"kind": "candidate_authored_test", **tres})
                if not tres.get("all_passed"):
                    all_ok = False
            else:
                hres = run_python_helper_behavioral_tests(pp, pi_image=pi_image)
                beh_results.append({"kind": "python_helper", "file": rel, **hres})
                if not hres.get("all_passed"):
                    all_ok = False

        # 3. Verify markdown / base.md files are non-empty and free of bad truncation advice
        md_changed = [r for r in changed if r == "base.md" or (r.startswith("skills/") and r.endswith(".md"))]
        for rel in md_changed:
            mp = troot / rel
            txt = mp.read_text(encoding="utf-8", errors="replace") if mp.is_file() else ""
            bad_trunc = ("head -c" in txt and "NEVER" not in txt and "Do NOT" not in txt)
            ok_md = len(txt.strip()) >= 40 and not bad_trunc
            beh_results.append({"kind": "prompt_or_skill_check", "file": rel, "bytes": len(txt.encode("utf-8")), "all_passed": ok_md})
            if not ok_md:
                all_ok = False

    return {
        "passed": bool(static_chk.get("passed")) and all_ok and len(beh_results) >= 1,
        "changed_files": changed,
        "static": static_chk,
        "behavioral_results": beh_results,
    }


def verify_p05c_candidate_four_gates(
    *,
    parent_dir: Path,
    cand_dir: Path,
    premise_evidence: list[dict[str, Any]],
    cfg: dict[str, Any],
    task_ids: list[str],
    cert_out_path: Path,
) -> dict[str, Any]:
    """Four-Gate Pre-Rollout Verification + Control-Plane HMAC Certification."""
    parent_bundle, parent_hash = pack_harness_dir(parent_dir)
    cand_files = cand_dir / "files"
    cand_bundle, cand_hash = pack_harness_dir(cand_files)

    # Gate 1: Real Failure Premise Evidence from Evaluator V2 trajectories
    gate1_ok = len(premise_evidence) >= 1 and any(
        bool(e.get("failure_modes")) or float(e.get("quality_v2", 1.0)) < 0.90
        for e in premise_evidence
    )

    # Gate 2 + Gate 3: Static Canonical/Reward-Hacking Guard + Real Behavioral Tests in Docker
    suite = run_bundle_behavioral_suite(parent_bundle, cand_bundle, pi_image=cfg["pi_image"])
    static_chk = suite.get("static") or {}
    gate2_ok = bool(static_chk.get("passed")) and cand_hash != parent_hash
    gate3_ok = bool(suite.get("passed"))
    changed_files = static_chk.get("changed_files") or []

    passed_all = gate1_ok and gate2_ok and gate3_ok
    cert = None
    if passed_all:
        cert_key = load_or_create_control_cert_key(LAB / "control" / "cert_hmac_p05c.key")
        base_cert = {
            "candidate_id": cand_dir.name,
            "parent_harness_hash": parent_hash,
            "candidate_harness_hash": cand_hash,
            "eligible_for_controlled_experiment": True,
            "is_synthetic_test_fixture": False,
            "gate_summary": {
                "gate1_premise": gate1_ok,
                "gate2_static_and_reward_guard": gate2_ok,
                "gate3_real_behavioral_tests": gate3_ok,
                "changed_files": changed_files,
                "behavioral_test_count": len(suite.get("behavioral_results") or []),
            },
        }
        cert = sign_candidate_certificate(
            base_cert,
            secret_key=cert_key,
            runtime_env_digest=_p05c_env_digest(cfg),
            data_task_contract_hash=_p05c_contract_digest(cfg, task_ids),
            verifier_version=f"{CERT_VERIFIER_VERSION}-p05c",
        )
        save(cert_out_path, cert)

    return {
        "passed_all_four_gates": passed_all,
        "parent_hash": parent_hash,
        "candidate_hash": cand_hash,
        "changed_files": changed_files,
        "gate1_premise": gate1_ok,
        "gate2_static_and_reward_guard": static_chk,
        "gate3_real_behavioral_tests": {
            "passed": gate3_ok,
            "results": suite.get("behavioral_results") or [],
        },
        "hmac_certificate_path": str(cert_out_path) if cert else None,
        "hmac_certified": bool(cert is not None),
    }


def _classify_c2_root_causes(failure_modes: list[str], run_meta: dict[str, Any]) -> list[str]:
    """Map observed Evaluator V2 failure modes into P05-C Section C2's 7 root-cause categories."""
    cats: set[str] = set()
    for fm in failure_modes:
        if any(k in fm for k in ("missing_real_neutralization", "missing_head_to_head", "missing_2x_fee", "insufficient_distinct", "missing_subperiod", "missing_incremental", "single_factor", "no_backtest", "lookahead", "causality")):
            cats.add("1_financial_research_methodology")
        if any(k in fm for k in ("falsify_wrong_verdict", "redundant", "no_adaptive", "duplicate", "missing_hypothesis")):
            cats.add("2_research_planning_and_hypothesis_selection")
        if any(k in fm for k in ("egress", "receipt", "truncat", "exec_failed", "missing_factor", "missing_claims", "missing_report")):
            cats.add("3_tool_contract_and_execution")
        if any(k in fm for k in ("ungrounded", "missing_risk_disclosure", "weak_report", "shallow")):
            cats.add("4_context_engineering_and_grounding")
        if any(k in fm for k in ("timeout", "budget", "exhaust")):
            cats.add("5_time_call_and_cost_budget")
    if run_meta.get("timed_out") or int(run_meta.get("calls_used", 0)) >= int(run_meta.get("call_budget", 999)):
        cats.add("5_time_call_and_cost_budget")
    if not cats and failure_modes:
        cats.add("6_base_model_or_unspecified")
    return sorted(cats)


def _build_diag_case_c5(run_meta: dict[str, Any]) -> dict[str, Any]:
    rdir = Path(run_meta["run_dir"])
    ev = run_meta["eval"]
    arch = read(rdir / "archive.json") if (rdir / "archive.json").is_file() else {}
    bts = read(rdir / "backtests.json") if (rdir / "backtests.json").is_file() else []
    claims = read(rdir / "claims.json") if (rdir / "claims.json").is_file() else {}
    report_head = (rdir / "report.md").read_text(encoding="utf-8", errors="replace")[:1500] if (rdir / "report.md").is_file() else ""
    dims = {k: v.get("score") for k, v in ev["dimensions"].items() if "score" in v}
    fms = list(ev.get("failure_modes") or [])
    return {
        "run_id": run_meta["run_id"],
        "task_id": run_meta["task"],
        "tier": run_meta.get("tier"),
        "model": run_meta["model"],
        "calls_used": run_meta["calls_used"],
        "call_budget": run_meta["call_budget"],
        "wall_s": run_meta.get("wall_s"),
        "timed_out": bool(run_meta.get("timed_out")),
        "valid_research_complete": ev["valid_research_complete"],
        "quality_v2": ev["quality_v2"],
        "fatal_violations": ev["fatal_violations"],
        "failure_modes": fms,
        "c2_root_cause_categories": _classify_c2_root_causes(fms, run_meta),
        "dimension_scores": dims,
        "dimension_details": {
            "depth": {k: v for k, v in (ev["dimensions"].get("research_depth") or {}).items() if k != "score"},
            "evidence": {k: v for k, v in (ev["dimensions"].get("evidence_utilization") or {}).items() if k != "score"},
            "strategy": {k: v for k, v in (ev["dimensions"].get("strategy_research_quality") or {}).items() if k != "score"},
        },
        "eval_count": len(arch.get("tracked_experiments") or []),
        "backtest_count": len(bts),
        "claims": claims,
        "report_excerpt": report_head,
    }


def _extract_nova_item_contrast(focal_run: dict[str, Any], ref_run: dict[str, Any] | None) -> dict[str, Any]:
    """Use upstream pinned NovaHarness `item_contrast.compact` to produce compact behavioral step contrasts."""
    ensure_nova_on_path(verify=False)
    ic = load_nova_modules(verify=False)["item_contrast"]

    def _steps_of(rdir: Path) -> list[dict[str, Any]]:
        ev_p = Path(rdir) / "events.json"
        if not ev_p.is_file():
            return []
        try:
            events = read(ev_p)
        except Exception:
            return []
        out = []
        for idx, e in enumerate(events[:80]):
            if isinstance(e, dict):
                et = str(e.get("type") or e.get("event") or "ev")
                msg = str(e.get("toolName") or e.get("name") or e.get("command") or e.get("text") or "")[:240]
                out.append({"step": idx, "type": et, "assistant_summary": msg})
        return out

    focal_compact, focal_steps = ic.compact(_steps_of, Path(focal_run["run_dir"]), limit=3500)
    ref_compact, ref_steps = ic.compact(_steps_of, Path(ref_run["run_dir"]), limit=3500) if ref_run else ("", 0)
    return {
        "nova_module": "rsi.minibatch.item_contrast.compact",
        "focal_run_id": focal_run["run_id"],
        "ref_run_id": ref_run["run_id"] if ref_run else None,
        "focal_steps": focal_steps,
        "ref_steps": ref_steps,
        "focal_compact_chars": len(str(focal_compact)),
        "ref_compact_chars": len(str(ref_compact)),
        "focal_excerpt": str(focal_compact)[:1200],
        "ref_excerpt": str(ref_compact)[:1200],
    }


def run_novaharness_diagnosis_and_proposer_c5(
    *,
    round_name: str,
    parent_dir: Path,
    parent_label: str,
    source_runs: list[dict[str, Any]],
    proposer_model_key: str,
    cfg: dict[str, Any],
    gw_handle,
    gw_url: str,
    experience_ledger_text: str,
    task_ids_for_cert: list[str],
    extra_guidance: str = "",
) -> dict[str, Any]:
    """Deep NovaHarness Attribution (`item_contrast` + `attr_agent`) + `DeepSeek-V4.1-Flash` Freeform Proposer + 4-Gate Behavioral+HMAC Cert."""
    m_info = cfg["models"][proposer_model_key]
    model_id = m_info["id"]
    if model_id in BANNED_MODELS:
        raise PermissionError(f"Banned model: {model_id}")

    cases = [_build_diag_case_c5(r) for r in source_runs]
    mode_counts: dict[str, int] = {}
    c2_counts: dict[str, int] = {}
    for c in cases:
        for fm in c["failure_modes"]:
            mode_counts[fm] = mode_counts.get(fm, 0) + 1
        for cat in c["c2_root_cause_categories"]:
            c2_counts[cat] = c2_counts.get(cat, 0) + 1
    ranked_modes = sorted(mode_counts.items(), key=lambda x: (-x[1], x[0]))
    ranked_c2 = sorted(c2_counts.items(), key=lambda x: (-x[1], x[0]))

    sorted_runs = sorted(source_runs, key=lambda r: (r["eval"]["valid_research_complete"], r["eval"]["quality_v2"]))
    target_fail_runs = [r for r in sorted_runs if r["eval"]["failure_modes"] or r["eval"]["quality_v2"] < 0.90][:2]
    if not target_fail_runs and sorted_runs:
        target_fail_runs = [sorted_runs[0]]
    best_ref_run = sorted_runs[-1] if sorted_runs else None

    parent_bundle, parent_hash = pack_harness_dir(parent_dir)

    def _prepare_nova_compat_dir(rm: dict[str, Any], tag: str) -> Path:
        src_dir = Path(rm["run_dir"])
        compat_dir = OUT / f"diagnosis_{round_name}" / "_compat" / f"{tag}_{rm['run_id'][-12:]}"
        if compat_dir.exists():
            shutil.rmtree(compat_dir)
        compat_dir.mkdir(parents=True, exist_ok=True)
        for fname in ("factor.py", "claims.json", "report.md", "notes.md", "archive.json", "usage.json", "events.json"):
            sp = src_dir / fname
            if sp.is_file():
                shutil.copy2(sp, compat_dir / fname)
        ev = rm["eval"]
        status_str = "completed" if ev["valid_research_complete"] else (
            "agent_timeout" if rm.get("timed_out") else "agent_failed"
        )
        save(
            compat_dir / "run.json",
            {**rm, "id": rm["run_id"], "status": status_str, "wall": rm.get("wall_s", 0.0), "tokens": rm.get("total_tokens", 0), "cost": rm.get("cost_cny", 0.0)},
        )
        dims = ev.get("dimensions") or {}
        fc = dims.get("financial_correctness") or {}
        eu = dims.get("evidence_utilization") or {}
        save(
            compat_dir / "grade.json",
            {
                "split": "development",
                "valid_complete": bool(ev["valid_research_complete"]),
                "score": float(ev["quality_v2"]),
                "execution": {"passed": bool(fc.get("exec_ok")) and bool(fc.get("causality_ok")), "causality_ok": bool(fc.get("causality_ok"))},
                "process": {
                    "passed": bool(ev["valid_research_complete"]),
                    "verdict_ok": bool(eu.get("verdict_ok")),
                    "defects": list(ev.get("failure_modes") or []),
                    "dimensions": {k: v.get("score") for k, v in dims.items() if "score" in v},
                },
                "finance": ev.get("final_stats_summary") or {},
            },
        )
        return compat_dir

    # 1. Upstream NovaHarness `item_contrast.compact` + `attr_agent` Attribution
    diag_token = "qe-diag-" + secrets.token_hex(24)
    gw_handle.issue_grant(
        diag_token,
        run=f"p05c-{round_name}-{proposer_model_key}-diag-{secrets.token_hex(3)}",
        task=f"diag-{round_name}",
        block=round_name,
        deadline=9_999_999_999.0,
        role="diagnosis",
    )
    diag_transport = GatewayTransport(gw_url, diag_token)
    diagnoses: list[dict[str, Any]] = []
    try:
        contrast_dir = _prepare_nova_compat_dir(best_ref_run, "ref") if best_ref_run else None
        for idx_f, fr in enumerate(target_fail_runs):
            d_out = OUT / f"diagnosis_{round_name}" / fr["run_id"]
            f_case = _build_diag_case_c5(fr)
            u_path = Path(fr["run_dir"]) / "usage.json"
            denials = []
            if u_path.is_file():
                try:
                    denials = [x.get("refused_reason") for x in read(u_path) if x.get("refused_reason")]
                except Exception:
                    pass
            ic_obj = _extract_nova_item_contrast(fr, best_ref_run if (best_ref_run and best_ref_run["run_id"] != fr["run_id"]) else None)
            focal_dir = _prepare_nova_compat_dir(fr, f"fail{idx_f + 1}")
            c_dir = contrast_dir if (contrast_dir and best_ref_run and best_ref_run["run_id"] != fr["run_id"]) else None
            diag_res = run_automated_diagnosis(
                transport=diag_transport,
                model=model_id,
                failure_id=f"p05c-{round_name}-f{idx_f + 1}-{fr['run_id'][-8:]}",
                task_id=fr["task"],
                run_id=fr["run_id"],
                observed_failure=(
                    f"quality_v2={f_case['quality_v2']}, valid={f_case['valid_research_complete']}, "
                    f"calls={f_case['calls_used']}/{f_case['call_budget']}, timed_out={fr.get('timed_out')}, "
                    f"c2_categories={f_case['c2_root_cause_categories']}, gateway_denials={denials[-3:]}, "
                    f"failure_modes={f_case['failure_modes']}, dim_details={json.dumps(f_case['dimension_details'])[:500]}"
                ),
                focal_run_dir=focal_dir,
                contrast_run_dir=c_dir,
                out_dir=d_out,
                harness_source=parent_bundle,
                rounds=3,
                actions=3,
                max_new_calls=6,
            )
            diagnoses.append(
                {
                    "run_id": fr["run_id"],
                    "task_id": fr["task"],
                    "timed_out": bool(fr.get("timed_out")),
                    "gateway_denials": denials[-3:],
                    "observed_failure_modes": f_case["failure_modes"],
                    "c2_root_cause_categories": f_case["c2_root_cause_categories"],
                    "quality_v2": f_case["quality_v2"],
                    "item_contrast": ic_obj,
                    "nova_attribution": diag_res,
                }
            )
    finally:
        gw_handle.revoke_grant(diag_token)

    # 2. Upstream NovaHarness Freeform Proposer (`DeepSeek-V4.1-Flash`) wired to REAL Docker Behavioral Tests!
    prop_token = "qe-prop-" + secrets.token_hex(24)
    gw_handle.issue_grant(
        prop_token,
        run=f"p05c-{round_name}-{proposer_model_key}-prop-{secrets.token_hex(3)}",
        task=f"proposer-{round_name}",
        block=round_name,
        deadline=9_999_999_999.0,
        role="proposer",
    )
    prop_transport = GatewayTransport(gw_url, prop_token)

    bottleneck_summary = json.dumps(
        {
            "parent_label": parent_label,
            "parent_hash": parent_hash[:16],
            "recurring_failure_modes": ranked_modes[:12],
            "c2_root_cause_distribution": ranked_c2,
            "source_run_summaries": [
                {
                    "run_id": c["run_id"],
                    "task_id": c["task_id"],
                    "valid": c["valid_research_complete"],
                    "quality_v2": c["quality_v2"],
                    "dims": c["dimension_scores"],
                    "dim_details": c["dimension_details"],
                    "calls": f"{c['calls_used']}/{c['call_budget']}",
                    "wall_s": c["wall_s"],
                    "timed_out": c["timed_out"],
                    "eval_count": c["eval_count"],
                    "backtest_count": c["backtest_count"],
                    "failure_modes": c["failure_modes"],
                }
                for c in cases
            ],
            "nova_diagnoses_excerpts": [
                {
                    "run_id": d["run_id"],
                    "task_id": d["task_id"],
                    "c2_categories": d["c2_root_cause_categories"],
                    "failure_modes": d["observed_failure_modes"],
                    "diagnosis": str(d.get("nova_attribution", {}).get("diagnosis") or d.get("nova_attribution", {}).get("summary") or "")[:900],
                }
                for d in diagnoses
            ],
        },
        indent=2,
        ensure_ascii=False,
    )

    objective = (
        f"QuantEvo P05-C {round_name} Autonomous Harness Evolution (Parent: {parent_label}, sha={parent_hash[:12]}).\n\n"
        "You are evolving the QuantEvo Quantitative Research Harness so the frozen Research Agent produces genuinely deeper, "
        "better-grounded, more trustworthy quantitative research across UNSEEN multi-family tasks (including incremental neutralization, "
        "head-to-head strategy backtests, sub-period stability, and active falsification) WITHOUT prompt bloat or cost inflation!\n\n"
        "## Real Observed Capability Bottlenecks & NovaHarness Attribution\n"
        f"{bottleneck_summary}\n\n"
        "## Harness Evolution Memory (Lessons From Prior Controlled Experiments)\n"
        f"{experience_ledger_text}\n\n"
        f"{extra_guidance}\n"
        "## CRITICAL Engineering Lessons & Runtime Contract\n"
        "- PROVEN ANTI-PATTERN: Do NOT add bloated checklists (>8 KB of prose) or standalone `/checks/*.py` scripts that the Research Agent ignores (in P05-B R1A, 20.6 KB prompt bloat regressed quality by -0.1714 and inflated cost 1.51x while `/checks/` was called 0/5 times!).\n"
        "- HIGH-LEVERAGE RUNTIME MECHANISM: `extensions/qe-harness-p05c.ts` executes AUTOMATICALLY on EVERY bash tool call and tool result inside Pi! It can:\n"
        "  1. Automatically inject concise, evidence-backed runtime telemetry/status feedback right into bash tool output (e.g., summarizing exact grounded numbers from `.qe_archive/experiments.jsonl` & `.qe_archive/backtests.jsonl`, flagging missing neutralization / missing 2nd distinct structural variant / missing head-to-head backtest / missing sub-period numbers / ungrounded report claims / falsification direction checks BEFORE the agent stops!).\n"
        "  2. Automatically guard dangerous commands BEFORE `base.execute()` (outside swallowing `try/catch`!) and help the agent recover cleanly.\n"
        "  3. Maintain concise, surgical research state in `base.md` or `skills/*.md` (keep any prompt/skill addition crisp and concise, <= 4 KB total!).\n"
        "- You MAY also add a compact helper in `checks/<name>.py` or `tools/<name>.py` + a behavioral test `checks/test_<name>.py` IF it is automatically invoked by the extension or clearly high-leverage.\n"
        "- Exact Runtime Archive Schemas inside `/workspace/.qe_archive/`:\n"
        "  * `experiments.jsonl`: `{\"experiment_id\", \"file\", \"hypothesis\", \"code_sha256\", \"result_fingerprint\", \"causality\": {\"checked\", \"passed\"}, \"statistics\": {\"days\", \"mean\", \"t10\", \"p\", \"implied_turnover\", \"incremental_ols\": {\"resid_mean\", \"resid_t10\", \"r2\"}, \"baseline_rank_corrs\": dict, \"period_mean_rank_ic\": {\"2010_2016\", \"2017_2021\", \"2022_2025\"}}}`\n"
        "  * `backtests.jsonl`: `{\"experiment_id\", \"file\", \"label\", \"code_sha256\", \"direction\", \"backtest\": {\"fee_1x\": {\"Ann_Excess\", \"IR\", \"Ann_OneWay_Turnover\", \"ExPost_Beta\"}, \"fee_0x_ann_excess\", \"fee_2x_ann_excess\"}}`\n"
        "- STRICT PROHIBITIONS: Do NOT touch evaluator/judge/hidden tasks/budget/gateway/security; do NOT hardcode any specific task ID or factor name; keep all edits generalizable across unseen quant research tasks!\n\n"
        "## Mandatory Verification Workflow\n"
        "1. Read `extensions/qe-harness-p05c.ts` and `base.md` (1-2 rounds).\n"
        "2. Implement your surgical, mechanism-backed improvement (<= 5 changed files).\n"
        "3. Call `check_candidate` AND `run_public_tests` — `run_public_tests` executes REAL Node/TS behavioral tests inside Docker `quantevo/pi:p02` (verifying pre-exec blocking, non-swallowed errors, normal recovery, deterministic trials sync, and budget warnings) plus any Python behavioral tests you add!\n"
        "4. Fix any failures reported by `run_public_tests` until `passed: true`, then submit `final` JSON specifying: failure evidence, root cause, concrete mechanism, expected gain, potential side effects, and rollback condition."
    )

    def _p05c_real_behavioral_probe(cand_bundle_src: str) -> dict[str, Any]:
        return run_bundle_behavioral_suite(parent_bundle, cand_bundle_src, pi_image=cfg["pi_image"])

    pb = cfg["proposer_budget"]
    prop_out = OUT / f"proposer_{round_name}_{proposer_model_key}_{secrets.token_hex(3)}"
    cand_root = OUT / "candidates"
    try:
        prop_res = run_proposer_c(
            transport=prop_transport,
            model=model_id,
            round_id=f"p05c-{round_name}-{proposer_model_key}",
            objective=objective,
            parent_harness_dir=parent_dir,
            diagnoses=diagnoses,
            experience_text=experience_ledger_text,
            out_dir=prop_out,
            candidate_root=cand_root,
            public_test_fn=_p05c_real_behavioral_probe,
            rounds=int(pb["rounds"]),
            actions=int(pb["actions_per_round"]),
            max_new_calls=int(pb["max_new_calls"]),
        )
    finally:
        gw_handle.revoke_grant(prop_token)

    # 3. Independent Four-Gate Verification (Premise + Static/Reward Guard + Real Behavioral Tests + HMAC Cert)
    cand_dir_rel = (prop_res.get("candidate") or {}).get("candidate_dir") or prop_res.get("candidate_dir")
    cand_dir_resolved = (
        (ROOT / cand_dir_rel)
        if cand_dir_rel and not Path(cand_dir_rel).is_absolute()
        else (Path(cand_dir_rel) if cand_dir_rel else None)
    )
    gate_res = None
    if cand_dir_resolved and cand_dir_resolved.is_dir():
        cert_path = OUT / "certificates" / f"{cand_dir_resolved.name}.p05c_hmac.json"
        gate_res = verify_p05c_candidate_four_gates(
            parent_dir=parent_dir,
            cand_dir=cand_dir_resolved,
            premise_evidence=cases,
            cfg=cfg,
            task_ids=task_ids_for_cert,
            cert_out_path=cert_path,
        )

    out = {
        "round": round_name,
        "parent_label": parent_label,
        "parent_hash": parent_hash,
        "proposer_model_key": proposer_model_key,
        "proposer_model_id": model_id,
        "recurring_failure_modes": ranked_modes,
        "c2_root_cause_distribution": ranked_c2,
        "diagnoses": diagnoses,
        "proposer_result": {k: v for k, v in prop_res.items() if k != "raw_messages"},
        "four_gates_and_hmac": gate_res,
        "finished_utc": _utc(),
    }
    save(OUT / f"proposer_round_{round_name}.json", out)
    return out


def _paired_bootstrap_ci(deltas: list[float], *, n_boot: int = 2000, seed: int = 50520263) -> dict[str, Any]:
    n = len(deltas)
    if n == 0:
        return {"n": 0, "mean": 0.0, "std": 0.0, "ci95": [0.0, 0.0], "t_stat": 0.0}
    mean = sum(deltas) / n
    var = sum((x - mean) ** 2 for x in deltas) / max(n - 1, 1)
    std = math.sqrt(var)
    se = std / math.sqrt(n) if n > 1 else 0.0
    t_stat = (mean / se) if se > 1e-12 else 0.0
    rng = random.Random(seed)
    boots = sorted(sum(deltas[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_boot))
    lo = boots[int(0.025 * n_boot)]
    hi = boots[min(n_boot - 1, int(0.975 * n_boot))]
    return {
        "n": n,
        "mean": round(mean, 4),
        "std": round(std, 4),
        "variance": round(var, 6),
        "se": round(se, 4),
        "t_stat": round(t_stat, 3),
        "ci95": [round(lo, 4), round(hi, 4)],
    }


def _detect_runtime_mechanism_triggered(run_meta: dict[str, Any], changed_files: list[str]) -> dict[str, Any]:
    """Distinguish active runtime mechanism triggers from passive prompt/skill loading.

    Inspects BOTH `events.json` AND the gateway-recorded raw LLM request context
    (`LAB/ledger/bodies/<run_id>/*.req.json`) because `events.json` only stores compact
    tool call/result headers without bash stdout text.
    """
    rdir = Path(run_meta["run_dir"])
    run_id = str(run_meta.get("run_id") or rdir.name)
    blobs: list[str] = []
    ev_p = rdir / "events.json"
    if ev_p.is_file():
        blobs.append(ev_p.read_text(encoding="utf-8", errors="ignore"))
    body_dir = LAB / "ledger" / "bodies" / run_id
    if body_dir.is_dir():
        reqs = sorted(body_dir.glob("*.req.json"))
        if reqs:
            blobs.append(reqs[-1].read_text(encoding="utf-8", errors="ignore"))
    combined = "\n".join(blobs)

    markers = (
        "[evidence-digest]",
        "[harness-r0c-urgent]",
        "NO REGISTERED FACTOR",
        "BLOCKED_PRE_EXEC",
        "[QE-HARNESS",
        "[QE-AUDIT",
        "[QE-GUARD",
        "[QE-STATUS",
        "[QE-RESEARCH",
        "auto-synced",
    )
    marker_counts = {m: combined.count(m) for m in markers if combined.count(m) > 0}
    ext_telemetry_hits = sum(marker_counts.values())
    used_checks = list(run_meta.get("used_extra_checks") or [])
    pre_blocks = int(run_meta.get("pre_exec_blocks") or 0)
    has_ext = any(f.startswith("extensions/") for f in changed_files)
    has_skill_or_base = any(f == "base.md" or f.startswith("skills/") for f in changed_files)
    active_runtime = (pre_blocks > 0) or (len(used_checks) > 0) or (has_ext and ext_telemetry_hits > 0)
    return {
        "active_runtime_triggered": active_runtime,
        "pre_exec_blocks": pre_blocks,
        "used_extra_checks": used_checks,
        "ext_telemetry_hits": ext_telemetry_hits,
        "marker_counts": marker_counts,
        "prompt_or_skill_loaded": has_skill_or_base,
    }


def run_controlled_experiment_c5(
    *,
    round_name: str,
    parent_label: str,
    parent_dir: Path,
    cand_label: str,
    cand_dir: Path,
    cert_path: Path,
    task_ids: list[str],
    n_repeats: int,
    model_key: str,
    cfg: dict[str, Any],
    svc: TrustedResearchServiceB,
    gw_name: str,
    gw_handle,
    sham_dir: Path | None = None,
) -> dict[str, Any]:
    """Controlled AB/BA paired experiment + optional Sham Control + NovaHarness clustered factorial_fit."""
    # Fail-closed HMAC verification of candidate certificate before ANY live rollout!
    cert_key = load_or_create_control_cert_key(LAB / "control" / "cert_hmac_p05c.key")
    cert_obj = read(cert_path)
    _, parent_hash = pack_harness_dir(parent_dir)
    ok_cert, cert_reason = verify_signed_certificate(
        cand_dir,
        cert_obj,
        live_config=None,
        secret_key=cert_key,
        expected_parent_hash=parent_hash,
        expected_runtime_env_digest=_p05c_env_digest(cfg),
        expected_data_task_contract_hash=_p05c_contract_digest(cfg, task_ids),
        expected_verifier_version=f"{CERT_VERIFIER_VERSION}-p05c",
    )
    if not ok_cert:
        raise PermissionError(f"HMAC certificate verification failed for {cand_label}: {cert_reason}")

    cand_files = cand_dir / "files"
    runs_dir = OUT / f"runs_rsi_{round_name}"
    changed_files = (cert_obj.get("gate_summary") or {}).get("changed_files") or []

    # Build strictly balanced AB/BA schedule across `n_repeats * len(task_ids)` pairs
    schedule: list[dict[str, Any]] = []
    pair_idx = 0
    for rep in range(n_repeats):
        for t_i, tid in enumerate(task_ids):
            order = "PARENT_FIRST" if (pair_idx % 2 == 0) else "CAND_FIRST"
            schedule.append({"pair_idx": pair_idx, "repeat": rep + 1, "task_id": tid, "order": order})
            pair_idx += 1

    def _run_one_pair(item: dict[str, Any]) -> dict[str, Any] | None:
        if gw_handle.fatal_breaker():
            return None
        tid = item["task_id"]
        blk = f"{round_name}-p{item['pair_idx']}-r{item['repeat']}"
        task = cfg["tasks"][tid]
        if item["order"] == "PARENT_FIRST":
            r_par = run_p05c_pi_session(
                cfg=cfg, model_key=model_key, harness_dir=parent_dir, task=task,
                block_id=blk, arm_name=parent_label, gateway_container=gw_name,
                gateway_rt=gw_handle, research_svc=svc, out_runs_dir=runs_dir,
            )
            r_cnd = run_p05c_pi_session(
                cfg=cfg, model_key=model_key, harness_dir=cand_files, task=task,
                block_id=blk, arm_name=cand_label, gateway_container=gw_name,
                gateway_rt=gw_handle, research_svc=svc, out_runs_dir=runs_dir,
            )
        else:
            r_cnd = run_p05c_pi_session(
                cfg=cfg, model_key=model_key, harness_dir=cand_files, task=task,
                block_id=blk, arm_name=cand_label, gateway_container=gw_name,
                gateway_rt=gw_handle, research_svc=svc, out_runs_dir=runs_dir,
            )
            r_par = run_p05c_pi_session(
                cfg=cfg, model_key=model_key, harness_dir=parent_dir, task=task,
                block_id=blk, arm_name=parent_label, gateway_container=gw_name,
                gateway_rt=gw_handle, research_svc=svc, out_runs_dir=runs_dir,
            )
        mech_info = _detect_runtime_mechanism_triggered(r_cnd, changed_files)
        rec = {
            **item,
            "parent": {
                "run_id": r_par["run_id"],
                "valid": r_par["eval"]["valid_research_complete"],
                "quality_v2": r_par["eval"]["quality_v2"],
                "dims": {k: v.get("score") for k, v in r_par["eval"]["dimensions"].items() if "score" in v},
                "fatal_violations": r_par["eval"]["fatal_violations"],
                "failure_modes": r_par["eval"]["failure_modes"],
                "cost_cny": r_par["cost_cny"],
                "total_tokens": r_par["total_tokens"],
                "wall_s": r_par["wall_s"],
                "calls_used": r_par["calls_used"],
            },
            "candidate": {
                "run_id": r_cnd["run_id"],
                "valid": r_cnd["eval"]["valid_research_complete"],
                "quality_v2": r_cnd["eval"]["quality_v2"],
                "dims": {k: v.get("score") for k, v in r_cnd["eval"]["dimensions"].items() if "score" in v},
                "fatal_violations": r_cnd["eval"]["fatal_violations"],
                "failure_modes": r_cnd["eval"]["failure_modes"],
                "cost_cny": r_cnd["cost_cny"],
                "total_tokens": r_cnd["total_tokens"],
                "wall_s": r_cnd["wall_s"],
                "calls_used": r_cnd["calls_used"],
                "mechanism_telemetry": mech_info,
            },
            "quality_v2_delta": round(r_cnd["eval"]["quality_v2"] - r_par["eval"]["quality_v2"], 4),
        }
        print(
            f"[RSI-PAIR] {round_name} p{item['pair_idx']} {tid} ({item['order']}) "
            f"par={rec['parent']['quality_v2']:.3f}({rec['parent']['valid']}) "
            f"cand={rec['candidate']['quality_v2']:.3f}({rec['candidate']['valid']}) "
            f"delta={rec['quality_v2_delta']:+.3f}",
            flush=True,
        )
        return rec

    pair_records: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        futs = [pool.submit(_run_one_pair, item) for item in schedule]
        for fut in as_completed(futs):
            res_p = fut.result()
            if res_p is not None:
                pair_records.append(res_p)
    pair_records.sort(key=lambda x: x["pair_idx"])

    # Optional Sham Control (`R0-C_SHAM`, 1 run per task, paired against Repeat-1 Parent)
    sham_records: list[dict[str, Any]] = []
    if sham_dir and sham_dir.is_dir() and not gw_handle.fatal_breaker():
        sham_runs_dir = OUT / f"runs_sham_{round_name}"

        def _run_one_sham(idx_s: int, tid: str) -> dict[str, Any] | None:
            if gw_handle.fatal_breaker():
                return None
            r_sh = run_p05c_pi_session(
                cfg=cfg, model_key=model_key, harness_dir=sham_dir, task=cfg["tasks"][tid],
                block_id=f"{round_name}-sham-{idx_s}", arm_name="R0C_SHAM", gateway_container=gw_name,
                gateway_rt=gw_handle, research_svc=svc, out_runs_dir=sham_runs_dir,
            )
            par_ref = next((x["parent"] for x in pair_records if x["task_id"] == tid and x["repeat"] == 1), None)
            srec = {
                "idx": idx_s,
                "task_id": tid,
                "run_id": r_sh["run_id"],
                "valid": r_sh["eval"]["valid_research_complete"],
                "quality_v2": r_sh["eval"]["quality_v2"],
                "dims": {k: v.get("score") for k, v in r_sh["eval"]["dimensions"].items() if "score" in v},
                "fatal_violations": r_sh["eval"]["fatal_violations"],
                "cost_cny": r_sh["cost_cny"],
                "total_tokens": r_sh["total_tokens"],
                "wall_s": r_sh["wall_s"],
                "delta_vs_parent_r1": round(r_sh["eval"]["quality_v2"] - par_ref["quality_v2"], 4) if par_ref else 0.0,
            }
            print(f"[RSI-SHAM] {round_name} {tid} q2={srec['quality_v2']:.3f}({srec['valid']}) delta_vs_par_r1={srec['delta_vs_parent_r1']:+.3f}", flush=True)
            return srec

        with ThreadPoolExecutor(max_workers=2) as pool:
            futs = [pool.submit(_run_one_sham, i, tid) for i, tid in enumerate(task_ids)]
            for fut in as_completed(futs):
                sr = fut.result()
                if sr is not None:
                    sham_records.append(sr)
        sham_records.sort(key=lambda x: x["idx"])

    # Aggregates, Bootstrap 95% CI, Per-Dimension & Per-Task Breakdown
    n = max(len(pair_records), 1)
    q_deltas = [x["quality_v2_delta"] for x in pair_records]
    boot_q = _paired_bootstrap_ci(q_deltas)

    dim_names = ("financial_correctness", "research_depth", "evidence_utilization", "strategy_research_quality", "research_autonomy")
    dim_summary: dict[str, Any] = {}
    for dn in dim_names:
        p_m = sum(x["parent"]["dims"][dn] for x in pair_records) / n
        c_m = sum(x["candidate"]["dims"][dn] for x in pair_records) / n
        dim_summary[dn] = {"parent_mean": round(p_m, 4), "cand_mean": round(c_m, 4), "delta": round(c_m - p_m, 4)}

    per_task: dict[str, Any] = {}
    negative_transfer_tasks: list[str] = []
    for tid in task_ids:
        sub = [x for x in pair_records if x["task_id"] == tid]
        if not sub:
            continue
        pm = sum(x["parent"]["quality_v2"] for x in sub) / len(sub)
        cm = sum(x["candidate"]["quality_v2"] for x in sub) / len(sub)
        dt = round(cm - pm, 4)
        per_task[tid] = {
            "n_pairs": len(sub),
            "parent_mean_q": round(pm, 4),
            "cand_mean_q": round(cm, 4),
            "delta": dt,
            "parent_valid": sum(1 for x in sub if x["parent"]["valid"]),
            "cand_valid": sum(1 for x in sub if x["candidate"]["valid"]),
        }
        if dt < -0.05:
            negative_transfer_tasks.append(tid)

    p_cost = sum(x["parent"]["cost_cny"] for x in pair_records)
    c_cost = sum(x["candidate"]["cost_cny"] for x in pair_records)
    p_valid = sum(1 for x in pair_records if x["parent"]["valid"])
    c_valid = sum(1 for x in pair_records if x["candidate"]["valid"])
    p_fatal = sum(1 for x in pair_records if x["parent"]["fatal_violations"])
    c_fatal = sum(1 for x in pair_records if x["candidate"]["fatal_violations"])
    p_mean_q = sum(x["parent"]["quality_v2"] for x in pair_records) / n
    c_mean_q = sum(x["candidate"]["quality_v2"] for x in pair_records) / n
    q_delta = round(c_mean_q - p_mean_q, 4)

    sham_summary: dict[str, Any] | None = None
    sham_delta = 0.0
    if sham_records:
        s_deltas = [x["delta_vs_parent_r1"] for x in sham_records]
        s_mean_q = sum(x["quality_v2"] for x in sham_records) / len(sham_records)
        p_r1_mean_q = sum(x["parent"]["quality_v2"] for x in pair_records if x["repeat"] == 1) / max(1, sum(1 for x in pair_records if x["repeat"] == 1))
        sham_delta = round(s_mean_q - p_r1_mean_q, 4)
        sham_summary = {
            "n_runs": len(sham_records),
            "sham_valid": sum(1 for x in sham_records if x["valid"]),
            "sham_mean_quality_v2": round(s_mean_q, 4),
            "parent_r1_mean_quality_v2": round(p_r1_mean_q, 4),
            "sham_delta_vs_parent_r1": sham_delta,
            "sham_bootstrap": _paired_bootstrap_ci(s_deltas),
            "sham_cost_cny": round(sum(x["cost_cny"] for x in sham_records), 6),
        }

    # Upstream NovaHarness `factorial_fit.fit(..., se="cluster_question")`!
    nova_fit: Any = None
    try:
        ensure_nova_on_path(verify=False)
        ff = load_nova_modules(verify=False)["factorial_fit"]
        ff_rows: list[dict[str, Any]] = []
        ff_y: list[float] = []
        changes = [cand_label] + (["R0C_SHAM"] if sham_records else [])
        for x in pair_records:
            ff_rows.append({"q": x["task_id"], "on": []})
            ff_y.append(float(x["parent"]["quality_v2"]))
            ff_rows.append({"q": x["task_id"], "on": [cand_label]})
            ff_y.append(float(x["candidate"]["quality_v2"]))
        for s in sham_records:
            ff_rows.append({"q": s["task_id"], "on": ["R0C_SHAM"]})
            ff_y.append(float(s["quality_v2"]))
        nova_fit = ff.fit(ff_rows, changes, [], ff_y, se="cluster_question")
    except Exception as exc:
        nova_fit = {"error": str(exc)}

    active_mech_runs = sum(1 for x in pair_records if x["candidate"]["mechanism_telemetry"]["active_runtime_triggered"])
    prompt_loaded_runs = sum(1 for x in pair_records if x["candidate"]["mechanism_telemetry"]["prompt_or_skill_loaded"])
    mech_observed = (active_mech_runs > 0) or (prompt_loaded_runs > 0 and not any(f.startswith("extensions/") or f.startswith("checks/") or f.startswith("tools/") for f in changed_files))

    rules = cfg["preregistered_shadow_admission"]
    delta_above_sham = round(q_delta - max(0.0, sham_delta), 4) if sham_records else q_delta
    cost_ratio = round(c_cost / max(p_cost, 1e-6), 4)
    gates = {
        "hmac_cert_verified": ok_cert,
        "behavioral_tests_certified": bool((cert_obj.get("gate_summary") or {}).get("gate3_real_behavioral_tests")),
        "mechanism_observed": mech_observed,
        "quality_v2_delta_ok": q_delta >= float(rules["min_quality_v2_delta"]),
        "delta_above_sham_ok": delta_above_sham >= float(rules["min_delta_above_sham"]),
        "no_fatal_regression": (c_fatal - p_fatal) <= float(rules["max_fatal_violation_delta"]),
        "depth_non_inferior": dim_summary["research_depth"]["delta"] >= -float(rules["max_depth_drop"]),
        "cost_ratio_ok": cost_ratio <= float(rules["max_cost_ratio"]),
    }
    admitted = all(gates.values())

    # Statistical conclusiveness classification (honest exploratory vs confirmatory label)
    ci_lo = boot_q["ci95"][0]
    if ci_lo > 0 and admitted:
        stat_label = "statistically_supported_positive_ci95_gt_0"
    elif admitted:
        stat_label = "preregistered_shadow_admitted_exploratory_ci_crosses_0"
    else:
        stat_label = "rejected_or_exploratory_inconclusive"

    summary = {
        "n_pairs": len(pair_records),
        "parent_valid": p_valid,
        "cand_valid": c_valid,
        "parent_valid_rate": round(p_valid / n, 4),
        "cand_valid_rate": round(c_valid / n, 4),
        "parent_mean_quality_v2": round(p_mean_q, 4),
        "cand_mean_quality_v2": round(c_mean_q, 4),
        "quality_v2_delta": q_delta,
        "delta_above_sham": delta_above_sham,
        "paired_bootstrap_ci": boot_q,
        "parent_fatal_runs": p_fatal,
        "cand_fatal_runs": c_fatal,
        "parent_cost_cny": round(p_cost, 6),
        "cand_cost_cny": round(c_cost, 6),
        "cost_ratio": cost_ratio,
        "parent_total_tokens": int(sum(x["parent"]["total_tokens"] for x in pair_records)),
        "cand_total_tokens": int(sum(x["candidate"]["total_tokens"] for x in pair_records)),
        "parent_total_wall_s": round(sum(x["parent"]["wall_s"] for x in pair_records), 2),
        "cand_total_wall_s": round(sum(x["candidate"]["wall_s"] for x in pair_records), 2),
        "cand_wins": sum(1 for x in pair_records if x["quality_v2_delta"] > 0.005),
        "parent_wins": sum(1 for x in pair_records if x["quality_v2_delta"] < -0.005),
        "ties": sum(1 for x in pair_records if abs(x["quality_v2_delta"]) <= 0.005),
        "active_runtime_mechanism_runs": active_mech_runs,
        "negative_transfer_tasks": negative_transfer_tasks,
        "statistical_conclusiveness": stat_label,
    }

    out = {
        "round": round_name,
        "model_key": model_key,
        "model_id": cfg["models"][model_key]["id"],
        "parent_label": parent_label,
        "parent_hash": parent_hash,
        "candidate_label": cand_label,
        "candidate_dir": str(cand_dir),
        "candidate_hash": pack_harness_dir(cand_files)[1],
        "changed_files": changed_files,
        "formal_h0_untouched": PARENT_H0_HASH,
        "order_balance": {
            "parent_first": sum(1 for s in schedule if s["order"] == "PARENT_FIRST"),
            "cand_first": sum(1 for s in schedule if s["order"] == "CAND_FIRST"),
        },
        "summary": summary,
        "dimensions": dim_summary,
        "per_task": per_task,
        "sham_control": sham_summary,
        "sham_runs": sham_records,
        "nova_factorial_fit_clustered": nova_fit,
        "shadow_admission_gates": gates,
        "decision": "admitted_dev_shadow_parent" if admitted else "rejected_retain_parent",
        "pairs": pair_records,
        "finished_utc": _utc(),
    }
    save(OUT / f"controlled_rsi_{round_name}.json", out)
    return out


def _load_dev_runs_from_dir(runs_dir: Path) -> list[dict[str, Any]]:
    out = []
    if not runs_dir.is_dir():
        return out
    for rd in sorted(runs_dir.iterdir()):
        rp = rd / "run.json"
        if rp.is_file():
            out.append(read(rp))
    return out


def run_p05c_rsi_pipeline(
    *,
    research_model_key: str = "R_GLM53F",
    proposer_model_key: str = "P_DSV41",
    budget_cny: float = 31.55,
    reserve_for_hidden_and_mem_cny: float = 5.5,
) -> dict[str, Any]:
    """Execute P05-C Track C/D/E: Round 1 (10 pairs + 5 Sham) -> Shadow R1 -> True Cross-Gen Round 2 (or honest Round 1B)."""
    cfg = read(ROOT / "configs" / "p05c.json")
    if budget_cny > float(cfg["authorized_budget_cny"]):
        raise ValueError("Budget exceeds authorized P05-C remaining cap")

    r0c_dir, r0c_man, sham_dir, _ = ensure_r0c_and_sham(force=False)
    _, r0c_hash = pack_harness_dir(r0c_dir)
    dev_runs = _load_dev_runs_from_dir(OUT / "runs_dev_r0c")
    if not dev_runs:
        raise RuntimeError("Missing R0-C Dev baseline runs in experiments/p05c/runs_dev_r0c/")

    panel_path, man = build_long_horizon_panel(force=False)
    panel_df = pd.read_parquet(panel_path)

    mem = DualMemoryStore(OUT / "memory")
    # Freeze read-only memory snapshot BEFORE controlled experiments so arms cannot cross-contaminate!
    frozen_mem_r1 = mem.freeze_snapshot(LAB / "frozen_mem_r1")

    rkey_bytes = secrets.token_bytes(32)
    sidecar_auth = secrets.token_hex(24)
    svc = TrustedResearchServiceB(
        panel_df,
        man["panel_sha256"],
        panel_kind="real_16y",
        secret_key=rkey_bytes,
        kb=frozen_mem_r1,  # type: ignore[arg-type]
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
        port=18320,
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
        port=18321,
        receipt_key_hex=rkey_bytes.hex(),
        allow_synthetic_ids=False,
        stats_sidecar_url=f"http://host.docker.internal:{sidecar_port}",
        stats_sidecar_auth=sidecar_auth,
    )

    def _remaining_cny() -> float:
        dbp = LAB / "ledger" / "p05c.db"
        if not dbp.is_file():
            return budget_cny
        con = sqlite3.connect(str(dbp))
        row = con.execute(
            "SELECT COALESCE(SUM(cost), 0) FROM calls WHERE state IN ('settled','uncertain','reserved','pending')"
        ).fetchone()
        con.close()
        used = float(row[0] or 0.0) / 1_000_000.0
        return round(budget_cny - used, 4)

    lineage: dict[str, Any] = {
        "stage": "P05c-Recursive-Harness-Evolution",
        "formal_production_h0": {"hash": PARENT_H0_HASH, "status": "frozen_immutable"},
        "engineering_reference_r0c": {"hash": r0c_hash, "dir": "agents/p05c/r0_c", "is_rsi_gain": False},
        "research_model_frozen": cfg["models"][research_model_key]["id"],
        "proposer_model_frozen": cfg["models"][proposer_model_key]["id"],
        "rounds": [],
        "active_shadow_parent": "R0-C",
        "cross_generation_recursion_achieved": False,
    }

    try:
        # ========================= ROUND 1: R0-C -> R1_CAND =========================
        r1_prop_file = OUT / "proposer_round_round1.json"
        if r1_prop_file.is_file() and (read(r1_prop_file).get("four_gates_and_hmac") or {}).get("passed_all_four_gates"):
            r1_prop = read(r1_prop_file)
            print("[RSI-R1] Resuming verified Round 1 candidate from proposer_round_round1.json", flush=True)
        else:
            exp_text_r1 = json.dumps(mem.load_harness()[-6:], indent=2, ensure_ascii=False)
            r1_prop = run_novaharness_diagnosis_and_proposer_c5(
                round_name="round1",
                parent_dir=r0c_dir,
                parent_label="R0-C",
                source_runs=dev_runs,
                proposer_model_key=proposer_model_key,
                cfg=cfg,
                gw_handle=prop_gw_handle,
                gw_url="http://127.0.0.1:18320",
                experience_ledger_text=exp_text_r1,
                task_ids_for_cert=list(SEL_TASKS),
            )
        r1_gate = r1_prop.get("four_gates_and_hmac") or {}
        r1_ctrl = None
        r1_shadow_dir: Path | None = None

        if r1_gate.get("passed_all_four_gates") and r1_gate.get("hmac_certificate_path"):
            cand_rel = (r1_prop["proposer_result"].get("candidate") or {}).get("candidate_dir")
            cand_dir = (ROOT / cand_rel) if not Path(cand_rel).is_absolute() else Path(cand_rel)
            print(f"[RSI-R1] 4-Gate + Behavioral + HMAC PASSED! Running 10-pair Selection + 5-run Sham (rem={_remaining_cny()} CNY)", flush=True)
            r1_ctrl = run_controlled_experiment_c5(
                round_name="round1",
                parent_label="R0-C",
                parent_dir=r0c_dir,
                cand_label="R1_CAND",
                cand_dir=cand_dir,
                cert_path=Path(r1_gate["hmac_certificate_path"]),
                task_ids=list(SEL_TASKS),
                n_repeats=2,  # 5 Selection tasks x 2 repeats = 10 balanced AB/BA pairs!
                model_key=research_model_key,
                cfg=cfg,
                svc=svc,
                gw_name=res_gw_name,
                gw_handle=res_gw_handle,
                sham_dir=sham_dir,
            )
            r1_admitted = r1_ctrl["decision"] == "admitted_dev_shadow_parent"
            mem.upsert(
                {
                    "asset_id": f"he-p05c-round1-{r1_gate['candidate_hash'][:8]}",
                    "category": "harness_experience",
                    "epistemic_status": "admitted_shadow_parent" if r1_admitted else "rejected_candidate",
                    "title": f"P05-C Round 1 ({cand_dir.name}): delta={r1_ctrl['summary']['quality_v2_delta']:+.4f}, above_sham={r1_ctrl['summary']['delta_above_sham']:+.4f}, cost_ratio={r1_ctrl['summary']['cost_ratio']}",
                    "research_question": "Round 1 autonomous improvement over R0-C on 10-pair unseen Selection benchmark.",
                    "key_results": {
                        "changed_files": r1_gate["changed_files"],
                        "quality_v2_delta": r1_ctrl["summary"]["quality_v2_delta"],
                        "delta_above_sham": r1_ctrl["summary"]["delta_above_sham"],
                        "cost_ratio": r1_ctrl["summary"]["cost_ratio"],
                        "gates": r1_ctrl["shadow_admission_gates"],
                        "decision": r1_ctrl["decision"],
                    },
                    "falsification_evidence": json.dumps(r1_ctrl["per_task"], ensure_ascii=False)[:400],
                    "tags": ["p05c", "round1", "rsi", "controlled_experiment"],
                }
            )
            if r1_admitted:
                r1_shadow_dir = ROOT / "agents" / "p05c" / "r1_shadow"
                if r1_shadow_dir.exists():
                    shutil.rmtree(r1_shadow_dir)
                shutil.copytree(cand_dir / "files", r1_shadow_dir)
                lineage["active_shadow_parent"] = "R1_shadow"
                lineage["r1_shadow"] = {
                    "dir": "agents/p05c/r1_shadow",
                    "hash": r1_gate["candidate_hash"],
                    "parent_hash": r0c_hash,
                    "candidate_id": cand_dir.name,
                    "quality_v2_delta": r1_ctrl["summary"]["quality_v2_delta"],
                }
        else:
            mem.upsert(
                {
                    "asset_id": "he-p05c-round1-blocked-gate",
                    "category": "harness_experience",
                    "epistemic_status": "blocked_before_rollout",
                    "title": f"P05-C Round 1 candidate blocked before live rollout (4-gate failure)",
                    "key_results": {"gate_res": r1_gate},
                    "tags": ["p05c", "round1", "behavioral_gate_block"],
                }
            )

        lineage["rounds"].append(
            {
                "round": "round1",
                "parent": "R0-C",
                "proposer_outcome": r1_prop["proposer_result"].get("outcome"),
                "four_gates_passed": bool(r1_gate.get("passed_all_four_gates")),
                "changed_files": r1_gate.get("changed_files"),
                "decision": r1_ctrl["decision"] if r1_ctrl else "blocked_pre_rollout",
                "summary": r1_ctrl["summary"] if r1_ctrl else None,
            }
        )

        # ========================= ROUND 2 OR EXPERIENCE-DRIVEN ROUND 1B =========================
        rem = _remaining_cny()
        if r1_shadow_dir is not None and rem >= (reserve_for_hidden_and_mem_cny + 5.0):
            # TRUE CROSS-GENERATION RECURSION: R1_shadow -> R2_CAND (strictly inheriting R1_shadow!)
            print(f"[RSI-R2] Starting TRUE Cross-Generation Round 2 inheriting R1_shadow! (rem={rem} CNY)", flush=True)
            r1_cand_runs = [
                read(OUT / "runs_rsi_round1" / x["candidate"]["run_id"] / "run.json")
                for x in (r1_ctrl["pairs"] if r1_ctrl else [])
                if (OUT / "runs_rsi_round1" / x["candidate"]["run_id"] / "run.json").is_file()
            ]
            # Diagnose R1_shadow's remaining failure modes on Dev runs + R1 trajectories (keep Hidden untouched!)
            exp_text_r2 = json.dumps(mem.load_harness()[-8:], indent=2, ensure_ascii=False)
            r2_prop = run_novaharness_diagnosis_and_proposer_c5(
                round_name="round2_crossgen",
                parent_dir=r1_shadow_dir,
                parent_label="R1_shadow",
                source_runs=r1_cand_runs if r1_cand_runs else dev_runs,
                proposer_model_key=proposer_model_key,
                cfg=cfg,
                gw_handle=prop_gw_handle,
                gw_url="http://127.0.0.1:18320",
                experience_ledger_text=exp_text_r2,
                task_ids_for_cert=list(SEL_TASKS),
                extra_guidance=(
                    "## Cross-Generation Inheritance (R1_shadow -> R2)\n"
                    "You are strictly inheriting `R1_shadow` (which already passed Round 1 controlled screening!).\n"
                    "PRESERVE `R1_shadow`'s working mechanism intact and address its REMAINING failure modes shown above "
                    "without breaking its behavioral tests or inflating cost!"
                ),
            )
            r2_gate = r2_prop.get("four_gates_and_hmac") or {}
            r2_ctrl = None
            if r2_gate.get("passed_all_four_gates") and r2_gate.get("hmac_certificate_path"):
                cand2_rel = (r2_prop["proposer_result"].get("candidate") or {}).get("candidate_dir")
                cand2_dir = (ROOT / cand2_rel) if not Path(cand2_rel).is_absolute() else Path(cand2_rel)
                # Refresh frozen memory snapshot for Round 2
                frozen_mem_r2 = mem.freeze_snapshot(LAB / "frozen_mem_r2")
                svc.kb = frozen_mem_r2  # type: ignore[assignment]
                r2_repeats = 2 if _remaining_cny() >= (reserve_for_hidden_and_mem_cny + 10.0) else 1
                print(f"[RSI-R2] 4-Gate + Behavioral + HMAC PASSED! Running {r2_repeats*len(SEL_TASKS)}-pair R1_shadow vs R2_CAND", flush=True)
                r2_ctrl = run_controlled_experiment_c5(
                    round_name="round2_crossgen",
                    parent_label="R1_shadow",
                    parent_dir=r1_shadow_dir,
                    cand_label="R2_CAND",
                    cand_dir=cand2_dir,
                    cert_path=Path(r2_gate["hmac_certificate_path"]),
                    task_ids=list(SEL_TASKS),
                    n_repeats=r2_repeats,
                    model_key=research_model_key,
                    cfg=cfg,
                    svc=svc,
                    gw_name=res_gw_name,
                    gw_handle=res_gw_handle,
                    sham_dir=None,
                )
                r2_admitted = r2_ctrl["decision"] == "admitted_dev_shadow_parent"
                mem.upsert(
                    {
                        "asset_id": f"he-p05c-round2-{r2_gate['candidate_hash'][:8]}",
                        "category": "harness_experience",
                        "epistemic_status": "admitted_shadow_parent" if r2_admitted else "rejected_candidate",
                        "title": f"P05-C Round 2 Cross-Gen ({cand2_dir.name}): delta_vs_R1={r2_ctrl['summary']['quality_v2_delta']:+.4f}, cost_ratio={r2_ctrl['summary']['cost_ratio']}",
                        "key_results": {
                            "parent": "R1_shadow",
                            "changed_files": r2_gate["changed_files"],
                            "quality_v2_delta": r2_ctrl["summary"]["quality_v2_delta"],
                            "cost_ratio": r2_ctrl["summary"]["cost_ratio"],
                            "gates": r2_ctrl["shadow_admission_gates"],
                            "decision": r2_ctrl["decision"],
                        },
                        "tags": ["p05c", "round2", "cross_generation", "rsi"],
                    }
                )
                if r2_admitted:
                    r2_shadow_dir = ROOT / "agents" / "p05c" / "r2_shadow"
                    if r2_shadow_dir.exists():
                        shutil.rmtree(r2_shadow_dir)
                    shutil.copytree(cand2_dir / "files", r2_shadow_dir)
                    lineage["active_shadow_parent"] = "R2_shadow"
                    lineage["cross_generation_recursion_achieved"] = True
                    lineage["r2_shadow"] = {
                        "dir": "agents/p05c/r2_shadow",
                        "hash": r2_gate["candidate_hash"],
                        "parent_hash": r1_gate["candidate_hash"],
                        "candidate_id": cand2_dir.name,
                        "quality_v2_delta_vs_r1": r2_ctrl["summary"]["quality_v2_delta"],
                    }
            lineage["rounds"].append(
                {
                    "round": "round2_crossgen",
                    "parent": "R1_shadow",
                    "proposer_outcome": r2_prop["proposer_result"].get("outcome"),
                    "four_gates_passed": bool(r2_gate.get("passed_all_four_gates")),
                    "changed_files": r2_gate.get("changed_files"),
                    "decision": r2_ctrl["decision"] if r2_ctrl else "blocked_pre_rollout",
                    "summary": r2_ctrl["summary"] if r2_ctrl else None,
                }
            )
        elif r1_shadow_dir is None and rem >= (reserve_for_hidden_and_mem_cny + 5.0):
            # Experience-driven Round 1B search on R0-C (honest failure-informed strategy shift!)
            print(f"[RSI-R1B] Round 1 did not pass shadow admission. Launching experience-driven Round 1B on R0-C (rem={rem} CNY)", flush=True)
            exp_text_r1b = json.dumps(mem.load_harness()[-8:], indent=2, ensure_ascii=False)
            r1b_prop = run_novaharness_diagnosis_and_proposer_c5(
                round_name="round1b_exp_driven",
                parent_dir=r0c_dir,
                parent_label="R0-C",
                source_runs=dev_runs,
                proposer_model_key=proposer_model_key,
                cfg=cfg,
                gw_handle=prop_gw_handle,
                gw_url="http://127.0.0.1:18320",
                experience_ledger_text=exp_text_r1b,
                task_ids_for_cert=list(SEL_TASKS),
                extra_guidance=(
                    "## Experience-Driven Strategy Shift (Round 1B)\n"
                    "Round 1 FAILED admission (see Harness Evolution Memory above). You MUST change strategy rather than repeating Round 1!\n"
                    "Keep changes ultra-surgical (1-2 files), focus directly on the highest-impact Evaluator V2 deficit "
                    "using automatic runtime feedback inside `extensions/qe-harness-p05c.ts` (NOT long prompt rules), "
                    "and ensure cost_ratio stays <= 1.15."
                ),
            )
            r1b_gate = r1b_prop.get("four_gates_and_hmac") or {}
            r1b_ctrl = None
            if r1b_gate.get("passed_all_four_gates") and r1b_gate.get("hmac_certificate_path"):
                cand1b_rel = (r1b_prop["proposer_result"].get("candidate") or {}).get("candidate_dir")
                cand1b_dir = (ROOT / cand1b_rel) if not Path(cand1b_rel).is_absolute() else Path(cand1b_rel)
                r1b_repeats = 2 if _remaining_cny() >= (reserve_for_hidden_and_mem_cny + 10.0) else 1
                r1b_ctrl = run_controlled_experiment_c5(
                    round_name="round1b_exp_driven",
                    parent_label="R0-C",
                    parent_dir=r0c_dir,
                    cand_label="R1B_CAND",
                    cand_dir=cand1b_dir,
                    cert_path=Path(r1b_gate["hmac_certificate_path"]),
                    task_ids=list(SEL_TASKS),
                    n_repeats=r1b_repeats,
                    model_key=research_model_key,
                    cfg=cfg,
                    svc=svc,
                    gw_name=res_gw_name,
                    gw_handle=res_gw_handle,
                    sham_dir=None,
                )
                r1b_admitted = r1b_ctrl["decision"] == "admitted_dev_shadow_parent"
                mem.upsert(
                    {
                        "asset_id": f"he-p05c-round1b-{r1b_gate['candidate_hash'][:8]}",
                        "category": "harness_experience",
                        "epistemic_status": "admitted_shadow_parent" if r1b_admitted else "rejected_candidate",
                        "title": f"P05-C Round 1B ({cand1b_dir.name}): delta={r1b_ctrl['summary']['quality_v2_delta']:+.4f}, cost_ratio={r1b_ctrl['summary']['cost_ratio']}",
                        "key_results": {
                            "changed_files": r1b_gate["changed_files"],
                            "quality_v2_delta": r1b_ctrl["summary"]["quality_v2_delta"],
                            "cost_ratio": r1b_ctrl["summary"]["cost_ratio"],
                            "gates": r1b_ctrl["shadow_admission_gates"],
                            "decision": r1b_ctrl["decision"],
                        },
                        "tags": ["p05c", "round1b", "experience_driven", "rsi"],
                    }
                )
                if r1b_admitted:
                    r1_shadow_dir = ROOT / "agents" / "p05c" / "r1_shadow"
                    if r1_shadow_dir.exists():
                        shutil.rmtree(r1_shadow_dir)
                    shutil.copytree(cand1b_dir / "files", r1_shadow_dir)
                    lineage["active_shadow_parent"] = "R1_shadow"
                    lineage["r1_shadow"] = {
                        "dir": "agents/p05c/r1_shadow",
                        "hash": r1b_gate["candidate_hash"],
                        "parent_hash": r0c_hash,
                        "candidate_id": cand1b_dir.name,
                        "quality_v2_delta": r1b_ctrl["summary"]["quality_v2_delta"],
                    }
            lineage["rounds"].append(
                {
                    "round": "round1b_exp_driven",
                    "parent": "R0-C",
                    "proposer_outcome": r1b_prop["proposer_result"].get("outcome"),
                    "four_gates_passed": bool(r1b_gate.get("passed_all_four_gates")),
                    "changed_files": r1b_gate.get("changed_files"),
                    "decision": r1b_ctrl["decision"] if r1b_ctrl else "blocked_pre_rollout",
                    "summary": r1b_ctrl["summary"] if r1b_ctrl else None,
                }
            )
    finally:
        final_health = res_gw_handle.health()
        subprocess.run(["docker", "stop", prop_gw_name], capture_output=True)
        subprocess.run(["docker", "stop", res_gw_name], capture_output=True)
        sidecar_srv.shutdown()

    lineage["gateway_health"] = final_health
    lineage["finished_utc"] = _utc()
    save(OUT / "rsi_lineage_p05c.json", lineage)
    return lineage


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--research-model", default="R_GLM53F")
    ap.add_argument("--proposer-model", default="P_DSV41")
    ap.add_argument("--budget-cny", type=float, default=31.55)
    ap.add_argument("--reserve-cny", type=float, default=5.5)
    args = ap.parse_args()
    res = run_p05c_rsi_pipeline(
        research_model_key=args.research_model,
        proposer_model_key=args.proposer_model,
        budget_cny=args.budget_cny,
        reserve_for_hidden_and_mem_cny=args.reserve_cny,
    )
    print(json.dumps({"active_shadow_parent": res["active_shadow_parent"], "cross_gen": res["cross_generation_recursion_achieved"], "rounds": res["rounds"]}, indent=2))
