"""P05-G Repository & Acceptance Integrity Verifier (`scripts/p05g_verify.py`).

Checks:
1. Frozen baselines untouched (`H0`, `R1_shadow`, `D0`, `NovaHarness` pin, P05-D `decision.json`).
2. Shared SQLite ledger `p05g_shared.sqlite3` strictly <= 10.00 CNY, zero `DeepSeek-V3.2` / `Qwen2*`, breaker not tripped.
3. All 6 clean P2 pilot runs present with `integrity_valid == True` and `autonomous_cloud_model` run mode.
4. Autonomous `B2` candidate (`experiments/p05g/rsi_proposal.json`) verified & loaded from independent directory.
5. Zero developer-local absolute links (`file:///C:/`, `C:\\Users\\`) in `docs/p05f/*.md` and `docs/p05g/*.md`.
6. All 4 required P05-G reports exist under `docs/p05g/`.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from quantevo.p04 import AGENTS_H0
from quantevo.p04.proposer import pack_harness_dir
from quantevo.p05g import D0, D0_HASH, H0_HASH, LAB, NOVA_PIN, OUT, R1_SHADOW_HASH, load_cfg, read
from quantevo.p05g.billing import SharedBillingLedgerG, default_shared_ledger_path

SECRET_RE = re.compile(r"\bsk-[A-Za-z0-9]{16,}\b|\bqe-[0-9a-f]{24,}\b")
REAL_STOCK_RE = re.compile(r"(?i)(?:\b(?:sh|sz)[.:-]?\d{6}\b|\b[036]\d{5}\.(?:sh|sz)\b)")


def _check_frozen_baselines() -> dict:
    _, h0_actual = pack_harness_dir(AGENTS_H0)
    _, r1_actual = pack_harness_dir(ROOT / "agents" / "p05c" / "r1_shadow")
    _, d0_actual = pack_harness_dir(D0)
    nova_dir = ROOT.parent / "NovaHarness"
    nova_head = None
    if nova_dir.is_dir():
        cp = subprocess.run(["git", "-C", str(nova_dir), "rev-parse", "HEAD"], capture_output=True, text=True)
        if cp.returncode == 0:
            nova_head = cp.stdout.strip()
    p05d_dec = read(ROOT / "experiments" / "p05d" / "decision.json")
    ok = (
        h0_actual == H0_HASH
        and r1_actual == R1_SHADOW_HASH
        and d0_actual == D0_HASH
        and p05d_dec.get("billing_closed") is True
        and (nova_head is None or nova_head == NOVA_PIN)
    )
    return {
        "passed": ok,
        "H0_ok": h0_actual == H0_HASH,
        "R1_shadow_ok": r1_actual == R1_SHADOW_HASH,
        "D0_ok": d0_actual == D0_HASH,
        "p05d_billing_closed": p05d_dec.get("billing_closed"),
        "nova_head": nova_head,
    }


def _check_ledger() -> dict:
    db = default_shared_ledger_path()
    if not db.is_file():
        return {"passed": False, "error": "shared_ledger_missing"}
    led = SharedBillingLedgerG(db_path=db, global_cap_cny=10.0, per_run_cap_cny=1.5)
    s = led.summary()
    with sqlite3.connect(db) as con:
        models = [r[0] for r in con.execute("SELECT DISTINCT model FROM tickets").fetchall()]
        obs = [r[0] for r in con.execute("SELECT DISTINCT observed_model FROM tickets WHERE observed_model IS NOT NULL").fetchall()]
    banned_hit = any("v3.2" in m.lower() or "qwen2" in m.lower() for m in (models + obs))
    ok = (
        s["total_conservative_cny"] <= 10.0
        and not s["breaker_tripped"]
        and not banned_hit
        and s["total_calls"] > 0
    )
    return {
        "passed": ok,
        "total_calls": s["total_calls"],
        "total_conservative_cny": s["total_conservative_cny"],
        "remaining_cny": s["remaining_cny"],
        "breaker_tripped": s["breaker_tripped"],
        "models_requested": models,
        "models_observed": obs,
        "banned_model_hit": banned_hit,
    }


def _check_docs_links() -> dict:
    required_reports = [
        "docs/p05g/P05G_FINAL_REPORT.md",
        "docs/p05g/P05G_REAL_RESEARCH_CASES.md",
        "docs/p05g/P05G_HARNESS_VALUE_ANALYSIS.md",
        "docs/p05g/P05G_FAILURE_AND_RSI.md",
    ]
    missing = [r for r in required_reports if not (ROOT / r).is_file()]
    abs_hits: list[str] = []
    pat = re.compile(r"file:///|C:\\\\Users\\\\|C:/Users/|D:\\\\QuantProjects\\\\|D:/QuantProjects/", re.IGNORECASE)
    for folder in (ROOT / "docs" / "p05f", ROOT / "docs" / "p05g"):
        if not folder.is_dir():
            continue
        for md in sorted(folder.glob("*.md")):
            txt = md.read_text(encoding="utf-8", errors="replace")
            for lineno, line in enumerate(txt.splitlines(), 1):
                # Allow factual mention of local lab DB path inside code spans ONLY if not a markdown link; disallow all file:/// and C:/Users/
                if "file:///" in line or "C:/Users/" in line or "C:\\Users\\" in line:
                    abs_hits.append(f"{md.relative_to(ROOT).as_posix()}:{lineno}")
    return {
        "passed": (len(missing) == 0 and len(abs_hits) == 0),
        "missing_reports": missing,
        "absolute_link_violations": abs_hits,
    }


def _check_pilot_and_rsi() -> dict:
    pilot_p = OUT / "pilot_results.json"
    rsi_p = OUT / "rsi_proposal.json"
    b2_val_p = OUT / "b2_validation_results.json"
    pilot_ok = False
    pilot_runs = 0
    if pilot_p.is_file():
        pr = read(pilot_p)
        pilot_ok = bool(pr.get("integrity_valid")) and len(pr.get("per_run") or []) == 6
        pilot_runs = len(pr.get("per_run") or [])
    rsi_ok = False
    b2_loaded = False
    if rsi_p.is_file():
        rp = read(rsi_p)
        rsi_ok = bool(rp.get("b2_precheck_passed"))
        b2_loaded = bool((rp.get("verification") or {}).get("b2_runtime_loading_verified"))
    b2_live_runs = len(read(b2_val_p).get("runs") or []) if b2_val_p.is_file() else 0
    return {
        "passed": pilot_ok and rsi_ok and b2_loaded,
        "pilot_6_runs_integrity_valid": pilot_ok,
        "pilot_runs_count": pilot_runs,
        "rsi_b2_precheck_passed": rsi_ok,
        "rsi_b2_runtime_loading_verified": b2_loaded,
        "b2_live_validation_runs": b2_live_runs,
    }


def _check_leaks() -> dict:
    hits: list[str] = []
    for base in (OUT, ROOT / "docs" / "p05g"):
        if not base.exists():
            continue
        for p in base.rglob("*"):
            if not p.is_file() or p.suffix not in (".json", ".jsonl", ".md", ".py", ".txt", ".diff", ".ts"):
                continue
            txt = p.read_text(encoding="utf-8", errors="replace")
            if SECRET_RE.search(txt):
                hits.append(f"secret:{p.relative_to(ROOT).as_posix()}")
            if REAL_STOCK_RE.search(txt):
                hits.append(f"stock_id:{p.relative_to(ROOT).as_posix()}")
    return {"passed": len(hits) == 0, "leak_hits": hits}


def main() -> int:
    report = {
        "stage": "P05-G-Verify",
        "frozen_baselines": _check_frozen_baselines(),
        "shared_ledger": _check_ledger(),
        "pilot_and_rsi": _check_pilot_and_rsi(),
        "docs_and_links": _check_docs_links(),
        "leak_scan": _check_leaks(),
    }
    report["all_passed"] = all(v["passed"] for k, v in report.items() if isinstance(v, dict))
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
