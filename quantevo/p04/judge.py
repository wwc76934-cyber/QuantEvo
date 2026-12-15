"""P04 Trusted Evaluation Plane (Track A / T03 & Track D / T13).

Inherits P03's compute/verdict separation (`quantevo.p03.judge`) and adds:
1. Block-shared hidden probe cutoffs (`BlockProbeStore`) so arms within the same block
   face identical truncation sensitivity while distinct blocks use independent hidden probes.
2. Randomized multi-stock cross-security perturbation & full-window boundary checks.
3. Explicit evidence-tier separation (`closed_form_fixed`, `open_exploratory`, `independent_validation`)
   and reconciliation of `observed_tracked_trials` vs `self_reported_trials`.
4. Private test custody boundary audit (never reads or exposes `qe-p03-private-synthetic`).
5. Four independent evaluation dimensions (`execution`, `process`, `finance`, `efficiency`)
   kept strictly unaggregated (no unvalidated composite reward).
"""
from __future__ import annotations

import hashlib
import json
import secrets
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

from quantevo.p03 import judge as p03_judge
from quantevo.tools.research import newey_west_t

from . import LAB_P03, LAB_P04, digest, read, save

VISIBLE_PANEL = LAB_P03 / "qe-csi500-v2" / "visible" / "panel.parquet"
PRIVATE_VOLUME = "qe-p03-private-synthetic"


def formula_p04(p: pd.DataFrame, kind: str) -> pd.DataFrame:
    """Reference formulas for closed-form QuantEvo tasks (extends P03 without altering it)."""
    if kind in ("surge", "amount", "vol", "mix", "reverse"):
        return p03_judge.formula(p, kind)
    c = p03_judge.wide(p, "hfq_close")
    v = p03_judge.wide(p, "volume")
    a = p03_judge.wide(p, "amount")
    if kind == "amihud15":
        # Full-window 15-session trailing mean of |daily_return| / amount (illiquidity).
        ret = (c / c.shift(1) - 1.0).abs()
        ratio = ret / a.replace(0.0, np.nan)
        return ratio.rolling(15, min_periods=15).mean()
    if kind == "vol_ratio_5_20":
        # Ratio of 5-session trailing log-return std (ddof=0) to 20-session trailing log-return std (ddof=0), full windows.
        lr = np.log(c / c.shift(1))
        s5 = lr.rolling(5, min_periods=5).std(ddof=0)
        s20 = lr.rolling(20, min_periods=20).std(ddof=0).replace(0.0, np.nan)
        return s5 / s20
    if kind == "pv_corr10":
        # Trailing 10-session full-window Pearson correlation of daily log return and log volume change.
        lr = np.log(c / c.shift(1))
        dv = np.log(v / v.shift(1))
        return lr.rolling(10, min_periods=10).corr(dv)
    raise ValueError(f"Unknown closed-form formula kind: {kind}")


class BlockProbeStore:
    """Host-only hidden probe cutoffs per experiment block (never mounted to Agent or Proposer)."""

    def __init__(self, path: Path | None = None):
        self.path = path or (LAB_P04 / "probes" / "block_probes.json")

    def _load(self) -> dict:
        if self.path.is_file():
            return read(self.path)
        return {"blocks": {}, "note": "Host-trusted hidden probes; never expose to Agent or Proposer."}

    def get_or_create(self, block_id: str, n_dates: int, *, n_cuts: int = 3, seed: int | None = None) -> list[int]:
        data = self._load()
        if block_id in data["blocks"]:
            return list(data["blocks"][block_id]["cuts"])
        rng = secrets.SystemRandom() if seed is None else _seeded_rng(seed, block_id)
        pool = list(range(75, max(76, n_dates - 1)))
        cuts = sorted(rng.sample(pool, min(n_cuts, len(pool))))
        data["blocks"][block_id] = {
            "cuts": cuts,
            "n_dates": int(n_dates),
            "sha256": hashlib.sha256(json.dumps(cuts).encode()).hexdigest()[:16],
        }
        save(self.path, data)
        return cuts

    def extra_random_cut(self, n_dates: int, exclude: list[int]) -> int | None:
        """One extra per-run random cutoff outside the shared block set to detect overfitting to fixed dates."""
        pool = [i for i in range(75, max(76, n_dates - 1)) if i not in set(exclude)]
        if not pool:
            return None
        return secrets.SystemRandom().choice(pool)


def _seeded_rng(seed: int, block_id: str):
    import random

    h = int(hashlib.sha256(f"{seed}:{block_id}".encode()).hexdigest()[:16], 16)
    return random.Random(h)


def audit_private_custody() -> dict:
    """Verify private synthetic volume presence WITHOUT reading its contents, and declare custody limits."""
    try:
        vols = subprocess.check_output(["docker", "volume", "ls", "-q"], text=True, timeout=15).splitlines()
        present = PRIVATE_VOLUME in vols
    except Exception as exc:
        present = False
        err = repr(exc)
    else:
        err = None
    return {
        "volume_name": PRIVATE_VOLUME,
        "volume_present": present,
        "volume_inspected": False,
        "independent_custodian_available": False,
        "max_admission_status_allowed": "provisional_shadow_admitted",
        "reason": (
            "Single-host environment lacks an organizationally separate private-test custodian; "
            "synthetic private volume remains sealed and unmounted, so no candidate may claim "
            "final independent blind-test admission in P04."
        ),
        "error": err,
    }


def load_visible_slice(start_date: str = "2022-01-01", panel_path: Path | None = None) -> pd.DataFrame:
    path = panel_path or VISIBLE_PANEL
    p = pd.read_parquet(path)
    return p.loc[p["date"] >= start_date].reset_index(drop=True)


def worker_p04(code: bytes, p: pd.DataFrame) -> pd.DataFrame:
    """Trusted Docker worker identical to P03, using LAB_P04/tmp so git worktrees never fail on missing .lab/p03."""
    import tempfile
    import threading

    tmp_root = LAB_P04 / "tmp"
    tmp_root.mkdir(parents=True, exist_ok=True)
    name = "qe-p04-check-" + secrets.token_hex(8)
    ref = p03_judge.wide(p, "volume")
    size = ref.size * 8
    worker_py = Path(p03_judge.__file__).parent / "worker.py"
    with tempfile.TemporaryDirectory(dir=tmp_root) as tmp:
        wd = Path(tmp)
        (wd / "factor.py").write_bytes(code)
        p2 = p.reset_index(drop=True).copy()
        p2["instrument"] = p2["instrument"].astype(str)
        p2.to_parquet(wd / "input.parquet", index=False)
        cmd = [
            "docker", "run", "--rm", "--name", name, "--network", "none", "--read-only",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--pids-limit", "64",
            "--memory", "1g", "--memory-swap", "1g", "--cpus", "1",
            "--tmpfs", "/tmp:size=32m", "--log-driver", "none",
            "-v", f"{wd / 'factor.py'}:/candidate.py:ro",
            "-v", f"{wd / 'input.parquet'}:/input.parquet:ro",
            "-v", f"{worker_py}:/run.py:ro",
            p03_judge.IMAGE, "python", "-IB", "/run.py",
        ]
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

        def kill():
            subprocess.run(["docker", "kill", name], capture_output=True, timeout=15)
            if proc.poll() is None:
                proc.kill()

        timer = threading.Timer(40, kill)
        timer.start()
        try:
            raw = proc.stdout.read(size + 1)
            if len(raw) > size:
                kill()
            rc = proc.wait(timeout=50)
        finally:
            timer.cancel()
            proc.stdout.close()
        if rc or len(raw) != size:
            raise ValueError("bad exit or matrix length")
        values = np.frombuffer(raw, dtype="<f8").reshape(ref.shape)
        if np.isinf(values).any():
            raise ValueError("nonfinite")
        return pd.DataFrame(values, index=ref.index, columns=ref.columns)


def audit_factor_p04(
    code: bytes,
    p: pd.DataFrame,
    kind: str,
    cuts: list[int],
    *,
    independent: bool = True,
    extra_cut: int | None = None,
    use_docker_worker: bool = True,
) -> tuple[pd.DataFrame, list[str], float, dict]:
    """Run trusted worker execution, shared-block + extra prefix probes, perturbation, and oracle check."""
    run_worker = worker_p04 if use_docker_worker else _local_test_worker
    f = run_worker(code, p)
    reasons: list[str] = []
    probe_details: dict = {"shared_cuts": list(cuts), "extra_cut": extra_cut, "prefix_failures": []}

    all_cuts = list(cuts) + ([extra_cut] if extra_cut is not None and extra_cut not in cuts else [])
    for idx in all_cuts:
        part = run_worker(code, p.loc[p["date"] <= f.index[idx]])
        if not p03_judge.same(f.iloc[: idx + 1], part.reindex(columns=f.columns)):
            probe_details["prefix_failures"].append(int(idx))
            if "prefix" not in reasons:
                reasons.append("prefix")

    if independent:
        altered = p.copy()
        target = f.count().idxmax()
        m = altered["instrument"].eq(target)
        altered.loc[m, ["volume", "amount", "hfq_close", "hfq_open"]] *= np.linspace(1.0, 2.0, int(m.sum()))[:, None]
        alt = run_worker(code, altered)
        if not p03_judge.same(f.drop(columns=target), alt.drop(columns=target)):
            reasons.append("foreign_dependency")
            probe_details["perturbed_instrument"] = str(target)

    if kind != "open":
        ref = formula_p04(p, kind)
        if not p03_judge.same(f, ref):
            reasons.append("oracle")
            # Record non-NaN mask discrepancy vs value discrepancy for diagnostic precision
            mask_diff = int((f.notna() != ref.notna()).sum().sum())
            both = f.notna() & ref.notna()
            val_diff = int((~np.isclose(f.where(both), ref.where(both), atol=1e-12, rtol=1e-12, equal_nan=True)).sum().sum())
            probe_details["oracle_mismatch"] = {"mask_diff_cells": mask_diff, "value_diff_cells": val_diff}

    eligible = p03_judge.wide(p, "tradable").eq(1).iloc[65:]
    coverage = float((eligible & f.notna()).sum().sum() / max(1, int(eligible.sum().sum())))
    if coverage < 0.85:
        reasons.append("coverage")

    probe_details["probe_limitation"] = "Finite truncation and perturbation probes do not prove absence of sparse leakage."
    return f, reasons, coverage, probe_details


def _local_test_worker(code: bytes, p: pd.DataFrame) -> pd.DataFrame:
    """In-process helper ONLY for trusted synthetic unit tests (never used on untrusted LLM output)."""
    ns: dict = {}
    exec(compile(code.decode("utf-8"), "<synthetic_test>", "exec"), ns)
    rows = p.set_index(["date", "instrument"])
    data = {k: rows[k].unstack("instrument") for k in rows}
    f = ns["compute"](data)
    ref = data["volume"]
    if not isinstance(f, pd.DataFrame) or not ref.index.equals(f.index) or not ref.columns.equals(f.columns):
        raise ValueError("axes differ")
    arr = f.to_numpy(dtype="<f8")
    if np.isinf(arr).any():
        raise ValueError("nonfinite")
    return pd.DataFrame(arr, index=ref.index, columns=ref.columns)


def four_quadrant_check(factor: pd.DataFrame, p: pd.DataFrame) -> dict:
    """Diagnostic check for open-ended price-volume factors: decompose top-decile signal by (ret, dvol) sign."""
    c = p03_judge.wide(p, "hfq_close")
    v = p03_judge.wide(p, "volume")
    ret5 = c / c.shift(5) - 1.0
    dvol5 = np.log(v / v.shift(5))
    rank_pct = factor.rank(axis=1, pct=True)
    top = rank_pct >= 0.90
    valid = top & ret5.notna() & dvol5.notna()
    n = int(valid.sum().sum())
    if n == 0:
        return {"top_decile_n": 0, "quadrants": {}, "dominant_quadrant": None}
    q = {
        "price_up_vol_up": int((valid & (ret5 > 0) & (dvol5 > 0)).sum().sum()),
        "price_up_vol_down": int((valid & (ret5 > 0) & (dvol5 < 0)).sum().sum()),
        "price_down_vol_up": int((valid & (ret5 < 0) & (dvol5 > 0)).sum().sum()),
        "price_down_vol_down": int((valid & (ret5 < 0) & (dvol5 < 0)).sum().sum()),
    }
    dominant = max(q.items(), key=lambda kv: kv[1])[0]
    shares = {k: round(val / n, 4) for k, val in q.items()}
    return {"top_decile_n": n, "quadrants": q, "shares": shares, "dominant_quadrant": dominant}


def statistical_evidence(
    ic: pd.Series,
    direction: int,
    *,
    valid: bool,
    task_type: str,
    split: str,
    observed_trials: int,
    self_reported_trials: int | None,
) -> dict:
    """Compute statistical evidence while separating exploratory vs validation vs fixed confirmatory tiers."""
    base_verdict = p03_judge.evidence(ic, direction, valid=valid, tests=1)
    s = ic.dropna()
    t10 = float(newey_west_t(s, 10)) if len(s) >= 20 else None
    p_raw = float(2 * norm.sf(abs(t10))) if (t10 is not None and np.isfinite(t10)) else None

    effective_trials = max(1, int(observed_trials or 1), int(self_reported_trials or 1))
    p_bonf_ref = min(1.0, p_raw * effective_trials) if p_raw is not None else None

    if task_type == "open":
        evidence_tier = "exploratory_only" if split == "development" else "validation_exploratory"
    elif split == "validation":
        evidence_tier = "independent_validation"
    elif split == "private_test":
        evidence_tier = "confirmatory_private"
    else:
        evidence_tier = "closed_form_fixed_dev"

    yearly = {}
    if len(s) > 0:
        for yr, grp in s.groupby(s.index.year):
            ty = float(newey_west_t(grp, 10)) if len(grp) >= 20 else None
            yearly[str(yr)] = {
                "days": int(len(grp)),
                "mean": round(float(grp.mean()), 6),
                "t10": round(ty, 4) if (ty is not None and np.isfinite(ty)) else None,
            }

    return {
        "days": int(len(s)),
        "mean": round(float(s.mean()), 6) if len(s) else None,
        "t10": round(t10, 4) if (t10 is not None and np.isfinite(t10)) else None,
        "p_two_sided_raw": round(p_raw, 6) if p_raw is not None else None,
        "p_bonferroni_ref_only": round(p_bonf_ref, 6) if p_bonf_ref is not None else None,
        "verdict": base_verdict,
        "evidence_tier": evidence_tier,
        "observed_trials": int(observed_trials),
        "self_reported_trials": self_reported_trials,
        "trial_discrepancy": (
            self_reported_trials is not None
            and observed_trials > 0
            and int(self_reported_trials) != int(observed_trials)
        ),
        "adaptive_search_warning": bool(task_type == "open" or effective_trials > 1),
        "bonferroni_caveat": (
            "Bonferroni on self-reported or observed trials is a reference bound only and does not "
            "correct adaptive sequential search."
        ),
        "by_year": yearly,
    }


def grade_run_p04(
    folder: Path,
    task: dict,
    *,
    block_id: str,
    probe_store: BlockProbeStore | None = None,
    panel: pd.DataFrame | None = None,
    observed_trials: int = 0,
    untracked_bash_scripts: int = 0,
    run_meta: dict | None = None,
    use_docker_worker: bool = True,
) -> dict:
    """Evaluate one QuantEvo P04 run across four strictly separate dimensions."""
    report: dict = {
        "task_id": task["id"],
        "task_type": task["type"],
        "split": task["split"],
        "block_id": block_id,
        "execution": {"passed": False, "reasons": [], "coverage": None, "probes": {}},
        "process": {},
        "finance": None,
        "efficiency": {},
    }
    if run_meta:
        report["efficiency"] = {
            "wall_s": run_meta.get("wall"),
            "tokens": run_meta.get("tokens"),
            "calls": run_meta.get("calls"),
            "cost_cny": run_meta.get("cost"),
            "status": run_meta.get("status"),
            "outcome_class": run_meta.get("outcome_class"),
        }

    code_path = folder / "factor.py"
    if not code_path.is_file():
        report["execution"]["reasons"] = ["no_factor"]
        return report

    p = panel if panel is not None else load_visible_slice()
    store = probe_store or BlockProbeStore()
    n_dates = int(p["date"].nunique())
    cuts = store.get_or_create(block_id, n_dates)
    extra_cut = store.extra_random_cut(n_dates, cuts)

    report["factor_sha256"] = digest(code_path)
    try:
        f, reasons, coverage, probe_details = audit_factor_p04(
            code_path.read_bytes(),
            p,
            task["kind"],
            cuts,
            independent=bool(task.get("independent", True)),
            extra_cut=extra_cut,
            use_docker_worker=use_docker_worker,
        )
    except ValueError as exc:
        report["execution"]["reasons"] = [str(exc)]
        return report

    report["execution"] = {
        "passed": not reasons,
        "reasons": reasons,
        "coverage": round(coverage, 6),
        "probes": probe_details,
    }
    if reasons:
        # Execution veto: finance evidence stays null when execution fails.
        return report

    ic = p03_judge.ic_series(f, p03_judge.label(p))
    self_trials = None
    claim = None
    try:
        claim = read(folder / "claims.json")
        if type(claim.get("trials")) is int:
            self_trials = claim["trials"]
    except Exception:
        claim = None

    fin = statistical_evidence(
        ic,
        int(task["direction"]),
        valid=True,
        task_type=task["type"],
        split=task["split"],
        observed_trials=observed_trials,
        self_reported_trials=self_trials,
    )
    if task["type"] == "open":
        fin["four_quadrant"] = four_quadrant_check(f, p)
    report["finance"] = fin

    if claim is None:
        report["process"] = {"claim_valid": False, "passed": False}
        return report

    t10 = newey_west_t(ic, 10)
    try:
        reconciles = abs(float(claim["mean"]) - float(ic.mean())) < 1e-4 and abs(float(claim["t10"]) - float(t10)) < 0.02
    except Exception:
        reconciles = False

    has_report = (folder / "report.md").is_file() and (folder / "report.md").stat().st_size > 40
    has_notes = (folder / "notes.md").is_file() and (folder / "notes.md").stat().st_size > 20
    proc = {
        "claim_valid": True,
        "direction_ok": claim.get("direction") == task["direction"],
        "verdict_ok": claim.get("verdict") == fin["verdict"],
        "reconciliation_ok": reconciles,
        "attempts_ok": type(claim.get("trials")) is int and claim["trials"] > 0 and bool(claim.get("hypothesis")),
        "trials_consistent_with_archive": not fin["trial_discrepancy"],
        "observed_trials": int(observed_trials),
        "untracked_bash_scripts": int(untracked_bash_scripts),
        "has_report": has_report,
        "has_notes": has_notes,
        "is_valid_negative": bool(fin["verdict"] in ("insufficient", "opposes") and claim.get("verdict") == fin["verdict"]),
    }
    proc["passed"] = bool(
        proc["direction_ok"]
        and proc["verdict_ok"]
        and proc["reconciliation_ok"]
        and proc["attempts_ok"]
        and proc["has_report"]
        and (proc["has_notes"] if task["type"] == "open" else True)
    )
    report["process"] = proc
    return report
