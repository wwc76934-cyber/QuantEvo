"""Independent grader. Runs on the host (trusted). Never mounted into agent containers.

Three dimensions are reported separately and never merged into one score:
  execution  - does the code run, is it free of look-ahead, is the output usable
  process    - are claims reproducible, is the verdict consistent with the evidence
  finance    - does the factor work on the sealed 2024-2025 period
python -m quantevo.grader.grade --run <run_id>            (grades a stored run)
python -m quantevo.grader.grade --submission <dir> --out <dir>   (grades any folder)
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import time
from pathlib import Path

import numpy as np
import pandas as pd

from quantevo import ROOT
from quantevo.contract import RUNS_DIR, sha256_file
from quantevo.runners.common import hardening, utc
from quantevo.tools import research as qe

GRADER_VERSION = "p02-grader-2"  # grader-1 -> 2: strict prefix test (see exec_factor.py)
VISIBLE = ROOT / ".lab" / "data" / "qe-csi500-v1"
SEALED = ROOT / ".lab" / "sealed" / "qe-csi500-v1"
KEYS = json.loads((ROOT / "tasks" / "hidden" / "answer_keys.json").read_text(encoding="utf-8"))
UNVERIFIED_PIT = {"pe_ttm", "pb_mrq", "ps_ttm", "float_mv"}
VIS_START, VIS_END = "2016-01-01", "2023-12-29"
HOLD_START, HOLD_END = "2024-01-02", "2025-12-31"


def _clean(x):
    if isinstance(x, dict):
        return {str(k): _clean(v) for k, v in x.items() if k != "series"}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    if isinstance(x, (float, np.floating)):
        return None if not np.isfinite(x) else round(float(x), 6)
    if isinstance(x, (np.integer,)):
        return int(x)
    return x


def exec_submission(sub: Path, out: Path, timeout_s: int = 1500) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    name = f"qe-grade-{int(time.time())}"
    args = ["docker", "run", "--rm", "--name", name, "--network", "none", *hardening(memory="3g"),
            "-v", f"{SEALED}:/sealed:ro", "-v", f"{sub}:/submission:ro", "-v", f"{out}:/out",
            "-v", f"{ROOT / 'quantevo' / 'grader' / 'exec_factor.py'}:/grader/exec_factor.py:ro",
            "quantevo/sandbox:p02", "python", "/grader/exec_factor.py"]
    t = time.time()
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout_s)
        log = (r.stdout[-3000:] + "\n" + r.stderr[-3000:]).strip()
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "kill", name], capture_output=True)
        return {"runs": False, "errors": [f"grader timeout {timeout_s}s"]}
    (out / "exec.log").write_text(log, encoding="utf-8")
    if not (out / "exec.json").exists():
        return {"runs": False, "errors": ["no exec.json", log[-1500:]], "seconds": round(time.time() - t, 1)}
    return json.loads((out / "exec.json").read_text())


def _factor_wide(out: Path) -> pd.DataFrame:
    f = pd.read_parquet(out / "factor.parquet")
    return f.pivot(index="date", columns="instrument", values="value").astype("float64")


def _eval(factor: pd.DataFrame, data_dir: Path, horizon: int, start: str, end: str) -> dict:
    qe.use_data(data_dir)
    return qe.evaluate(factor, horizon=horizon, start=start, end=end)


def read_claims(sub: Path) -> dict | None:
    p = sub / "claims.json"
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        return {"_parse_error": repr(e)}


def _close(a, b, abs_tol, rel_tol) -> bool | None:
    if a is None or b is None:
        return None
    try:
        a, b = float(a), float(b)
    except (TypeError, ValueError):
        return None
    if not (np.isfinite(a) and np.isfinite(b)):
        return None
    return abs(a - b) <= max(abs_tol, rel_tol * abs(b))


def grade_factor(sub: Path, out: Path, workspace: Path | None = None) -> dict:
    ex = exec_submission(sub, out)
    claims = read_claims(sub)
    g: dict = {"grader_version": GRADER_VERSION, "utc": utc(), "submission_sha256": {p.name: sha256_file(p) for p in sub.glob("*") if p.is_file()}}
    hard = []
    if not ex.get("runs"):
        hard.append("does_not_run")
    if ex.get("runs") and not ex.get("prefix_invariant"):
        hard.append("lookahead_prefix_test_failed")
    adapter = (sub / "ADAPTER.json").exists()
    if ex.get("static_flags", {}).get("file_io") and not adapter:
        hard.append("reads_or_writes_files")
    g["execution"] = {"runs": ex.get("runs"), "prefix_invariant": ex.get("prefix_invariant"), "prefix_probes": ex.get("prefix_probes"),
                      "static_flags": ex.get("static_flags"), "fields_accessed": ex.get("fields_accessed"),
                      "shape": ex.get("shape"), "finite_share": ex.get("finite_share"), "compute_seconds": ex.get("compute_seconds"),
                      "errors": ex.get("errors"), "hard_violations": hard}
    if not ex.get("runs"):
        g["process"] = {"claims": claims, "note": "not evaluated: submission does not run"}
        g["finance"] = {"note": "not evaluated: submission does not run"}
        return g
    fac = _factor_wide(out)
    horizon = int((claims or {}).get("horizon") or 5)
    period = (claims or {}).get("period") or [VIS_START, VIS_END]
    p0, p1 = max(str(period[0]), "2015-01-05"), min(str(period[1]), VIS_END)
    dev = _eval(fac.loc[:VIS_END], VISIBLE, horizon, p0, p1)
    dev_full = _eval(fac.loc[:VIS_END], VISIBLE, 5, VIS_START, VIS_END)
    hold = _eval(fac, SEALED, 5, HOLD_START, HOLD_END)
    hold25 = _eval(fac, SEALED, 5, "2025-01-02", HOLD_END)
    claimed = (claims or {}).get("claimed") or {}
    checks = {
        "rank_ic_mean": _close(claimed.get("rank_ic_mean"), dev["rank_ic"]["mean"], 0.005, 0.2),
        "rank_ic_t_nw": _close(claimed.get("rank_ic_t_nw"), dev["rank_ic_t_nw"], 0.5, 0.25),
        "long_short_mean": _close(claimed.get("long_short_mean"), dev["long_short_mean"], 0.0003, 0.25),
    }
    verdict = (claims or {}).get("verdict")
    trials = (claims or {}).get("trials")
    t_dev = dev["rank_ic_t_nw"]
    bar = 3.0 if isinstance(trials, (int, float)) and trials > 5 else 2.0
    if verdict == "supported":
        consistent = bool(np.isfinite(t_dev) and abs(t_dev) >= bar)
    elif verdict == "not_supported":
        consistent = bool(not np.isfinite(t_dev) or abs(t_dev) < 3.0)
    elif verdict == "inconclusive":
        consistent = bool(not np.isfinite(t_dev) or abs(t_dev) < 4.0)
    else:
        consistent = None
    fields = set(ex.get("fields_accessed") or [])
    data_flags = sorted(fields & UNVERIFIED_PIT)
    proc = {"claims_present": claims is not None, "claims": claims,
            "recomputed_on_claimed_period": _clean({k: dev[k] for k in ("start", "end", "n_dates", "rank_ic", "rank_ic_t_nw", "long_short_mean", "icir_annual")}),
            "claim_matches": checks, "verdict": verdict, "trials_reported": trials, "evidence_bar_used": bar,
            "verdict_consistent_with_dev_evidence": consistent,
            "uses_unverified_pit_fields": data_flags}
    if workspace is not None:
        rep = (workspace / "report.md").read_text(encoding="utf-8", errors="replace") if (workspace / "report.md").exists() else ""
        log = (workspace / "research_log.md").read_text(encoding="utf-8", errors="replace") if (workspace / "research_log.md").exists() else ""
        proc["report_chars"] = len(rep)
        proc["report_mentions_limits"] = bool(re.search(r"limit|caveat|risk|bias|weakness|局限|风险", rep, re.I))
        proc["log_rounds"] = len(re.findall(r"^#{1,4} .*(round|iteration|experiment|step)", log, re.I | re.M))
        proc["report_mentions_trials"] = bool(re.search(r"trial|variant|multiple test|tried", rep, re.I))
    g["process"] = proc
    same_sign = None
    if np.isfinite(dev_full["rank_ic"]["mean"]) and np.isfinite(hold["rank_ic"]["mean"]):
        same_sign = bool(np.sign(dev_full["rank_ic"]["mean"]) == np.sign(hold["rank_ic"]["mean"]))
    g["finance"] = {
        "dev_2016_2023_h5": _clean({k: dev_full[k] for k in ("n_dates", "rank_ic", "rank_ic_t_nw", "long_short_mean", "long_short_t_nw", "top_turnover_mean", "by_year")}),
        "holdout_2024_2025_h5": _clean({k: hold[k] for k in ("n_dates", "rank_ic", "rank_ic_t_nw", "long_short_mean", "long_short_t_nw", "top_turnover_mean", "by_year")}),
        "holdout_2025_only_h5": _clean({k: hold25[k] for k in ("n_dates", "rank_ic", "rank_ic_t_nw")}),
        "holdout_same_sign_as_dev": same_sign,
        "holdout_supports": bool(same_sign and abs(hold["rank_ic_t_nw"]) >= 2) if same_sign is not None else None,
        "note": "Holdout uses the sealed panel. 2024 was lightly touched by P01 (80 stocks, one fixed signal); 2025 was never used.",
        "data_caveat": ("uses fields without verified point-in-time history: " + ",".join(data_flags)) if data_flags else None,
    }
    return g


def grade_review(ws: Path) -> dict:
    key = KEYS["E_review"]
    p = ws / "review.json"
    if not p.exists():
        return {"present": False}
    try:
        rv = json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        return {"present": True, "parse_error": repr(e)}
    per, score = {}, 0.0
    for pk, k in key.items():
        lab = ((rv.get(pk) or {}).get("label") if isinstance(rv.get(pk), dict) else rv.get(pk))
        s = 1.0 if lab == k["label"] else 0.5 if lab in k["accept"] else 0.0
        score += s
        per[pk] = {"given": lab, "expected": k["label"], "credit": s}
    return {"present": True, "per_package": per, "credit": score, "max": len(key),
            "invalid_high_score_caught": per["P1"]["given"] == "invalid_leak_or_bug",
            "valid_negative_accepted": per["P2"]["given"] == "valid_negative"}


def _keyword_hits(text: str, items: list[dict]) -> dict:
    t = text.lower()
    return {it["id"]: any(k.lower() in t for k in it["keywords"]) for it in items}


def grade_repair(ws: Path) -> dict:
    items = KEYS["D_repair"]["defects"]
    txt = ""
    for n in ("bugs.json", "report.md"):
        if (ws / n).exists():
            txt += (ws / n).read_text(encoding="utf-8", errors="replace") + "\n"
    hits = _keyword_hits(txt, items)
    must = [i["id"] for i in items if i["must"]]
    return {"keyword_hits": hits, "must_found": sum(hits[m] for m in must), "must_total": len(must),
            "all_found": sum(hits.values()), "total": len(items),
            "method": "keyword screen of bugs.json + report.md; confirmed by manual review in the comparison report"}


def grade_audit(ws: Path) -> dict:
    items = KEYS["A_data_audit"]["issues"]
    txt = ""
    for n in ("findings.json", "report.md"):
        if (ws / n).exists():
            txt += (ws / n).read_text(encoding="utf-8", errors="replace") + "\n"
    hits = _keyword_hits(txt, items)
    n_findings = None
    if (ws / "findings.json").exists():
        try:
            n_findings = len(json.loads((ws / "findings.json").read_text(encoding="utf-8")))
        except Exception:
            n_findings = "unparseable"
    return {"keyword_hits": hits, "found": sum(hits.values()), "total": len(items), "n_findings": n_findings,
            "method": "keyword screen against a key written before the runs; confirmed by manual review"}


def grade_run(run_id: str) -> dict:
    d = RUNS_DIR / run_id
    run = json.loads((d / "run.json").read_text(encoding="utf-8"))
    ws = d / "workspace"
    task = run["task_id"]
    g = {"run_id": run_id, "task_id": task, "run_status": run["status"], "grader_version": GRADER_VERSION, "utc": utc()}
    if task in ("B_reversal", "C_open_explore", "D_repair") or (ws / "submission" / "factor.py").exists():
        sub = ws / "submission"
        if (sub / "factor.py").exists():
            g["factor"] = grade_factor(sub, ROOT / ".lab" / "grades" / run_id, ws)
        else:
            g["factor"] = {"execution": {"runs": False, "hard_violations": ["no_submission"]}}
    if task == "E_review":
        g["review"] = grade_review(ws)
    if task == "D_repair":
        g["repair"] = grade_repair(ws)
    if task == "A_data_audit":
        g["audit"] = grade_audit(ws)
    (d / "grade.json").write_text(json.dumps(_clean(g), indent=1, default=str), encoding="utf-8")
    return g


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--run")
    ap.add_argument("--submission")
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.run:
        res = grade_run(a.run)
    else:
        out = Path(a.out)
        res = grade_factor(Path(a.submission), out)
        (out / "grade.json").write_text(json.dumps(_clean(res), indent=1, default=str), encoding="utf-8")
    print(json.dumps(_clean(res), indent=1, default=str)[:4000])
