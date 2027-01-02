"""P04-c Research Container `/evaluate.py` client requesting HMAC-signed TrustedStatisticsReceipt.

Mounted read-only at `/evaluate.py` in P04-c controlled sessions (while keeping `agents/p04/h0`
bundle immutable). Reads `/workspace/factor.py`, snapshots & archives into
`/workspace/.qe_archive/experiments.jsonl`, requests an independently computed HMAC-signed
receipt from `http://qe-gateway:8080/_stats/evaluate`, and prints `QE_TRUSTED_RECEIPT_JSON:...`
so the gateway cryptographically verifies origin & integrity before forwarding to the model.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main() -> None:
    ap = argparse.ArgumentParser(description="Trusted signed statistics evaluation + trajectory archival")
    ap.add_argument("--hypothesis", default="")
    ap.add_argument("--decision", default="")
    ap.add_argument("--stop-reason", default="")
    args = ap.parse_args()

    t0 = time.time()
    factor_path = Path.cwd() / "factor.py"
    if not factor_path.is_file():
        print("FAIL: factor.py not found in /workspace", file=sys.stderr)
        sys.exit(1)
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

    run_key = os.environ.get("QE_RUN_KEY", "")
    payload = json.dumps(
        {
            "experiment_id": exp_id,
            "code_b64": base64.b64encode(code_bytes).decode("ascii"),
            "horizon": 5,
            "nw_lags": 10,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "http://qe-gateway:8080/_stats/evaluate",
        data=payload,
        method="POST",
        headers={"Authorization": f"Bearer {run_key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=75) as resp:
            receipt = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        print(f"RuntimeError: stats service HTTP {exc.code}", file=sys.stderr)
        sys.exit(1)

    stats = receipt.get("statistics") or {}
    if receipt.get("status") == "ok" and isinstance(stats.get("days"), int):
        rec = {
            "experiment_id": exp_id,
            "parent_experiment_id": parent_id,
            "registered_at": _utc(),
            "hypothesis": args.hypothesis or None,
            "code_sha256": code_sha,
            "code_snapshot": f".qe_archive/snapshots/{code_sha[:16]}.py",
            "result_fingerprint": hashlib.sha256(
                json.dumps(
                    {
                        "days": stats.get("days"),
                        "mean": stats.get("mean_rank_ic"),
                        "t10": stats.get("nw_t10"),
                        "annual": stats.get("annual_mean_ic"),
                    },
                    sort_keys=True,
                ).encode("utf-8")
            ).hexdigest()[:24],
            "statistics": {
                "days": stats.get("days"),
                "mean": stats.get("mean_rank_ic"),
                "t10": stats.get("nw_t10"),
                "p": stats.get("p_two_sided"),
                "annual_mean_ic": stats.get("annual_mean_ic"),
            },
            "receipt_nonce": receipt.get("nonce"),
            "receipt_hmac_sha256": receipt.get("hmac_sha256"),
            "prior_ref": parent_id,
            "next_decision": args.decision or None,
            "stop_reason": args.stop_reason or None,
            "elapsed_s": round(time.time() - t0, 3),
            "tracked": True,
        }
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    print("QE_TRUSTED_RECEIPT_JSON:" + json.dumps(receipt, ensure_ascii=False))
    if receipt.get("status") != "ok":
        sys.exit(1)


if __name__ == "__main__":
    main()
