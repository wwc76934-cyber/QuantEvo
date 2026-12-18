"""P05-G Real Failure-Driven Harness RSI Pipeline (`quantevo/p05g/rsi_g.py`, Section 7).

Strictly operates ONLY on real autonomous research failure trajectories (NEVER packaging offline
script faults as model failures!). Reuses pinned NovaHarness (`86983a3b`) and shares the exact
same 10.00 CNY `SharedBillingLedgerG` — never auto-adding budget, never touching H0 or R1_shadow!
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import secrets
import shutil
import tempfile
from typing import Any

from quantevo.p04.nova_bridge import ensure_nova_on_path, load_nova_modules
from quantevo.p04.proposer import pack_harness_dir
from quantevo.p05c.behavior_tests import run_pi_extension_behavioral_tests
from quantevo.p05c.rsi_c5 import check_candidate_bundle_p05c, run_bundle_behavioral_suite

from . import D0, D0_HASH, H0_HASH, LAB, NOVA_PIN, OUT, R1_SHADOW_HASH, ROOT, load_cfg, read, save
from .autonomous import OpenAIChatDriverG
from .billing import SharedBillingLedgerG, UnlockPolicyG
from .runtime import prepare_session_g


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def collect_real_autonomous_failures(pilot_summary_path: Path | None = None) -> list[dict[str, Any]]:
    """Extract genuine failures + sanitized behavioral trace evidence strictly from real `autonomous_cloud_model` runs."""
    p = pilot_summary_path or (OUT / "pilot_results.json")
    if not p.is_file():
        return []
    data = read(p)
    failures: list[dict[str, Any]] = []
    for r in data.get("per_run") or []:
        if r.get("run_mode") != "autonomous_cloud_model":
            continue
        if not r.get("valid_complete") or r.get("fatal_violations") or r.get("methodology_deficiencies"):
            enriched = dict(r)
            rdir = OUT / "runs" / str(r.get("run_id") or "")
            if (rdir / "state_summary.json").is_file():
                st = read(rdir / "state_summary.json")
                tools = st.get("tools") or []
                evals = [t for t in tools if t.get("name") == "/evaluate"]
                bts = [t for t in tools if t.get("name") == "/backtest"]
                ok_evals = [t for t in evals if t.get("status") == "ok"]
                err_evals = [t for t in evals if t.get("status") != "ok"]
                enriched["behavioral_evidence"] = {
                    "preregistered_before_first_eval": (st.get("preregistration") or {}).get("preregistered_before_first_eval"),
                    "eval_count": len(evals),
                    "eval_ok": len(ok_evals),
                    "eval_err": len(err_evals),
                    "unique_ok_factor_shas": len({t.get("code") for t in ok_evals}),
                    "duplicate_ok_evals": len(ok_evals) - len({t.get("code") for t in ok_evals}),
                    "backtest_count": len(bts),
                    "backtest_ok": sum(1 for t in bts if t.get("status") == "ok"),
                    "files_written": [fn for fn in ("notes.md", "factor.py", "claims.json", "report.md") if (rdir / fn).is_file()],
                    "call_action_sequence": [d.get("action") for d in (st.get("delivery") or [])],
                    "sample_tool_errors": [
                        (read(rdir / "receipts" / f"{t['experiment']}.json").get("error") or "")[:140]
                        for t in err_evals[:4]
                        if (rdir / "receipts" / f"{t['experiment']}.json").is_file()
                    ],
                }
            failures.append(enriched)
    return failures


def verify_b2_candidate_full(
    *,
    parent_dir: Path,
    candidate_dir: Path,
    pi_image: str = "quantevo/pi:p02",
) -> dict[str, Any]:
    """Run Section 7.3 & 7.4 verification: static + regression + independent challenge + real B2 runtime loading."""
    parent_bundle, parent_hash = pack_harness_dir(parent_dir)
    cand_files = candidate_dir / "files" if (candidate_dir / "files").is_dir() else candidate_dir
    cand_bundle, cand_hash = pack_harness_dir(cand_files)

    static_chk = check_candidate_bundle_p05c(parent_bundle, cand_bundle, max_changed_files=5, max_total_bytes=48000)
    beh_suite = run_bundle_behavioral_suite(parent_bundle, cand_bundle, pi_image=pi_image) if static_chk["passed"] else {"passed": False, "behavioral_results": []}

    # Independent negative challenge test: verify suite catches injected pre-exec regression
    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        broken = tdir / "broken"
        shutil.copytree(cand_files, broken)
        exts = sorted((broken / "extensions").glob("*.ts")) if (broken / "extensions").is_dir() else []
        challenge_ok = False
        if exts:
            src = exts[0].read_text(encoding="utf-8")
            exts[0].write_text(src.replace("throw new Error(", "/* injected */ void("), encoding="utf-8")
            challenge_ok = run_pi_extension_behavioral_tests(exts[0], pi_image=pi_image).get("all_passed") is False

        # Real B2 loading check: confirm prepare_session_g(arm="B2") loads candidate files (NOT D0!)
        load_root = prepare_session_g(
            name=f"b2-loadcheck-{secrets.token_hex(3)}",
            question="B2 loading verification probe",
            arm="B2",
            run_mode="mock_sse_replay",
            egress_scope="synthetic_only",
            candidate_dir=cand_files,
            base_dir=tdir / "work",
        )
        load_st = read(load_root / "state.json")
        loaded_sha = (load_st.get("harness_loading") or {}).get("loaded_bundle_sha256")
        actually_loaded_b2 = (loaded_sha == cand_hash) and (loaded_sha != parent_hash)
        loaded_ext_beh = run_pi_extension_behavioral_tests(load_root / "config" / "ext.ts", pi_image=pi_image) if (load_root / "config" / "ext.ts").is_file() else {"all_passed": True}

    passed = bool(
        static_chk["passed"]
        and beh_suite.get("passed")
        and challenge_ok
        and actually_loaded_b2
        and loaded_ext_beh.get("all_passed")
    )
    return {
        "passed": passed,
        "parent_hash": parent_hash,
        "candidate_hash": cand_hash,
        "changed_files": static_chk.get("changed_files") or [],
        "static_guard": static_chk,
        "behavioral_suite": beh_suite,
        "independent_challenge_caught_regression": challenge_ok,
        "b2_runtime_loading_verified": actually_loaded_b2,
        "b2_loaded_extension_behavioral": loaded_ext_beh,
        "loaded_harness_files": (load_st.get("harness_loading") or {}).get("loaded_harness_files"),
    }


def run_autonomous_proposer_b2(
    *,
    failures: list[dict[str, Any]],
    policy: UnlockPolicyG,
    ledger: SharedBillingLedgerG,
    cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run independent Proposer (DeepSeek-V4.1-Flash) on real autonomous failures within remaining 10 CNY cap."""
    c = cfg or load_cfg()
    if not failures:
        return {"status": "skipped_no_real_autonomous_failures", "b2_created": False}

    led_sum = ledger.summary()
    if led_sum["remaining_cny"] < 0.45:
        return {
            "status": "skipped_insufficient_remaining_budget",
            "b2_created": False,
            "remaining_cny": led_sum["remaining_cny"],
        }

    ensure_nova_on_path(verify=False)
    mods = load_nova_modules(verify=False)
    parent_bundle, parent_hash = pack_harness_dir(D0)
    d0_files = mods["bundle"].files(parent_bundle)

    drv = OpenAIChatDriverG(
        model_id=c["billing"]["primary_model"],
        ledger=ledger,
        unlock_policy=policy,
        temperature=0.3,
        max_tokens=3072,
        role="rsi_proposer",
        cfg=c,
    )

    system_prompt = (
        "You are an independent Harness RSI Proposer for QuantEvo. You inspect real autonomous research "
        "failure summaries from `D0` (`agents/p05d/reference`) and propose a surgical, generalizable "
        "Harness patch (editing ONLY `base.md`, `skills/*.md`, `extensions/qe-harness-p05c.ts`, or `memory_policy.json`).\n"
        "STRICT PROHIBITIONS: Do NOT reference evaluator/acceptance/hidden tasks/budget/ledger/secrets; "
        "do NOT break pre-execution `head -c` blocking or `trials` sync in `extensions/qe-harness-p05c.ts`; "
        "avoid prompt bloat (<= 4 KB added prose).\n"
        "Respond with a SINGLE strict JSON object containing keys:\n"
        "- `failure_diagnosis`: string\n"
        "- `improvement_hypothesis`: string\n"
        "- `expected_behavioral_change`: string\n"
        "- `risk_assessment`: string\n"
        "- `falsification_criteria`: string\n"
        "- `edits`: list of `{file: str, mode: 'replace'|'write', target?: str, replacement: str}` (max 3 files)."
    )
    user_prompt = json.dumps({
        "parent_harness_hash": parent_hash,
        "real_autonomous_failures": failures,
        "current_d0_files": {k: v[:12000] for k, v in d0_files.items() if k in ("base.md", "extensions/qe-harness-p05c.ts", "skills/quant-autoresearch.md")},
    }, indent=2, ensure_ascii=False)

    resp = drv.complete(
        run_id=f"p05g-rsi-proposer-{secrets.token_hex(3)}",
        chain_id="p05g-rsi-proposer",
        attempt_index=1,
        sanitized_request={
            "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
            "max_tokens": 3072,
        },
        per_chain_cap_override_micro=min(600_000, led_sum["remaining_micro"]),
    )
    raw = str(resp.get("content") or "").strip()
    # Extract JSON block cleanly
    if "```" in raw:
        for part in raw.split("```"):
            s = part.strip()
            if s.startswith("json"):
                s = s[4:].strip()
            if s.startswith("{") and s.endswith("}"):
                raw = s
                break
    try:
        proposal = json.loads(raw)
    except Exception as exc:
        out = {"status": "proposer_invalid_json", "error": str(exc), "raw_excerpt": raw[:500], "b2_created": False, "ledger": ledger.summary()}
        save(OUT / "rsi_proposal.json", out)
        return out

    # Apply autonomous edits in an isolated candidate directory (NEVER mutating D0, H0, or R1_shadow!)
    cand_id = f"b2-auto-{secrets.token_hex(4)}"
    cand_dir = OUT / "candidates" / cand_id
    cand_files = cand_dir / "files"
    shutil.copytree(D0, cand_files)
    applied: list[str] = []
    apply_errors: list[str] = []
    for ed in (proposal.get("edits") or [])[:3]:
        rel = str(ed.get("file") or "").lstrip("/")
        target_p = cand_files / rel
        if ed.get("mode") == "replace" and target_p.is_file():
            old_txt = target_p.read_text(encoding="utf-8")
            t_str = str(ed.get("target") or "")
            if t_str and t_str in old_txt:
                target_p.write_text(old_txt.replace(t_str, str(ed.get("replacement") or ""), 1), encoding="utf-8")
                applied.append(rel)
            else:
                apply_errors.append(f"target_not_found:{rel}")
        elif ed.get("mode") == "write":
            target_p.parent.mkdir(parents=True, exist_ok=True)
            target_p.write_text(str(ed.get("replacement") or ""), encoding="utf-8")
            applied.append(rel)
        else:
            apply_errors.append(f"invalid_edit:{rel}")

    cand_bundle, cand_hash = pack_harness_dir(cand_files)
    diff_raw = mods["bundle"].diff(parent_bundle, cand_bundle)
    (cand_dir / "patch.diff").write_text(diff_raw if isinstance(diff_raw, str) else json.dumps(diff_raw, indent=2), encoding="utf-8")
    (cand_dir / "harness.bundle").write_text(cand_bundle, encoding="utf-8")

    verif = verify_b2_candidate_full(parent_dir=D0, candidate_dir=cand_dir, pi_image=c["runtime"]["pi_image"])
    out = {
        "stage": "P05-G-P4-Autonomous-RSI-B2",
        "candidate_id": cand_id,
        "candidate_dir": str(cand_dir.relative_to(ROOT).as_posix()),
        "parent_hash": parent_hash,
        "candidate_hash": cand_hash,
        "frozen_baselines_untouched": {"H0": H0_HASH, "R1_shadow": R1_SHADOW_HASH, "D0": D0_HASH, "nova_pin": NOVA_PIN},
        "proposal": {k: v for k, v in proposal.items() if k != "edits"},
        "applied_files": applied,
        "apply_errors": apply_errors,
        "verification": verif,
        "b2_precheck_passed": bool(verif["passed"] and not apply_errors),
        "b2_live_paired_validated": False,
        "proposer_usage": resp.get("usage"),
        "proposer_settlement": resp.get("settlement"),
        "shared_ledger": ledger.summary(),
        "finished_utc": _utc(),
    }
    save(OUT / "rsi_proposal.json", out)
    return out
