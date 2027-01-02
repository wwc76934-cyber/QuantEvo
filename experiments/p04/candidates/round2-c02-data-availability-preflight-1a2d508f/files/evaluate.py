"""P04 observable visible evaluation entrypoint with automatic experiment trajectory archival (T04).

Runs entirely inside the untrusted agent workspace. Records every execution into
`/workspace/.qe_archive/experiments.jsonl` and snapshots `factor.py` by SHA-256 without
restricting open-ended bash execution. Trusted scoring remains outside the session.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from scipy.stats import norm

sys.path.insert(0, str(Path.cwd()))
from factor import compute  # noqa: E402
from quantevo.tools import research as qe  # noqa: E402


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main() -> None:
    ap = argparse.ArgumentParser(description="Visible evaluation + trajectory archival")
    ap.add_argument("--hypothesis", default="", help="Pre-registered research hypothesis for this trial")
    ap.add_argument("--decision", default="", help="Decision rationale referencing prior experiment")
    ap.add_argument("--stop-reason", default="", help="Stopping reason if concluding research")
    args = ap.parse_args()

    t0 = time.time()
    factor_path = Path.cwd() / "factor.py"
    code_bytes = factor_path.read_bytes()
    code_sha = hashlib.sha256(code_bytes).hexdigest()

    archive_dir = Path.cwd() / ".qe_archive"
    snap_dir = archive_dir / "snapshots"
    snap_dir.mkdir(parents=True, exist_ok=True)
    snap_file = snap_dir / f"{code_sha[:16]}.py"
    if not snap_file.exists():
        snap_file.write_bytes(code_bytes)

    log_path = archive_dir / "experiments.jsonl"
    prev_records = []
    if log_path.is_file():
        for line in log_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    prev_records.append(json.loads(line))
                except Exception:
                    pass

    exp_idx = len(prev_records) + 1
    exp_id = f"exp-{exp_idx:03d}-{code_sha[:8]}"
    parent_id = prev_records[-1]["experiment_id"] if prev_records else None

    fields = ["hfq_open", "hfq_close", "volume", "amount", "tradable", "in_csi500"]
    data = {k: qe.wide(k) for k in fields}
    f = compute(data)
    ref = data["volume"]
    axes_ok = bool(ref.index.equals(f.index) and ref.columns.equals(f.columns))
    finite_ok = bool(not np.isinf(f.to_numpy(dtype=float)).any())
    r = qe.evaluate(f, horizon=5)
    ic = r["series"]["rank_ic"]
    t10 = float(qe.newey_west_t(ic, 10))
    mean_ic = float(ic.mean()) if ic.count() else None
    p_val = float(2 * norm.sf(abs(t10))) if np.isfinite(t10) else None
    annual = {str(k): round(float(v), 6) for k, v in ic.groupby(ic.index.year).mean().to_dict().items()}

    # Fingerprint of non-null factor values so identical outputs across rewrites are detectable
    arr = f.to_numpy(dtype="<f8")
    result_fp = hashlib.sha256(arr.tobytes()).hexdigest()[:24]

    rec = {
        "experiment_id": exp_id,
        "parent_experiment_id": parent_id,
        "registered_at": _utc(),
        "hypothesis": args.hypothesis or None,
        "code_sha256": code_sha,
        "code_snapshot": f".qe_archive/snapshots/{code_sha[:16]}.py",
        "data_scope": {
            "source": os.environ.get("QE_DATA", "/data"),
            "start": str(ref.index.min().date()),
            "end": str(ref.index.max().date()),
            "n_dates": int(len(ref.index)),
            "n_instruments": int(len(ref.columns)),
            "fields": fields,
        },
        "config": {"horizon": 5, "nw_lags": 10},
        "constraints": {"axes_ok": axes_ok, "finite_ok": finite_ok},
        "result_fingerprint": result_fp,
        "statistics": {
            "days": int(ic.count()),
            "mean": round(mean_ic, 6) if mean_ic is not None else None,
            "t10": round(t10, 4) if np.isfinite(t10) else None,
            "p": round(p_val, 6) if p_val is not None else None,
            "annual_mean_ic": annual,
        },
        "prior_ref": parent_id,
        "next_decision": args.decision or None,
        "stop_reason": args.stop_reason or None,
        "elapsed_s": round(time.time() - t0, 3),
        "tracked": True,
    }
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    print(dict(experiment_id=exp_id, days=int(ic.count()), mean=mean_ic, t10=t10, p=p_val))
    print("annual mean IC", annual)


if __name__ == "__main__":
    main()
