"""Container-Side Read-Only Research CLI Tools for P05-B (`quantevo.p05b.cli_tools`).

Generates the 3 container-mounted CLI scripts (never holding raw data or HMAC keys):
1. `evaluate_b.py` (mounted at `/evaluate.py`): submits `/workspace/factor.py` to
   `http://qe-gateway:8080/_stats/evaluate`, archives every evaluation in
   `/workspace/.qe_archive/experiments.jsonl`, and emits `QE_TRUSTED_RECEIPT_JSON:...`.
2. `backtest_b.py` (mounted at `/tools/backtest.py`): submits `/workspace/factor.py` to
   `http://qe-gateway:8080/_stats/backtest`, archives strategy results in
   `/workspace/.qe_archive/backtests.jsonl`, and emits `QE_TRUSTED_RECEIPT_JSON:...`.
3. `kb_query_b.py` (mounted at `/tools/kb_query.py`): queries QuantEvo's persistent
   Research Knowledge Base via `http://qe-gateway:8080/_stats/kb_query` and emits
   `QE_KB_RESULT_JSON:...`.
"""
from __future__ import annotations

from pathlib import Path

EVALUATE_B_SRC = r'''#!/usr/bin/env python3
"""P05-B Trusted Factor Evaluation + Incremental & Physical Causality Receipt CLI."""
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
    ap = argparse.ArgumentParser(description="Evaluate /workspace/factor.py via TrustedResearchServiceB")
    ap.add_argument("--file", default="factor.py", help="Factor file inside /workspace (default: factor.py)")
    ap.add_argument("--hypothesis", default="")
    ap.add_argument("--decision", default="")
    ap.add_argument("--direction", type=int, default=1)
    ap.add_argument("--no-causality", action="store_true")
    args = ap.parse_args()

    t0 = time.time()
    factor_path = Path.cwd() / args.file
    if not factor_path.is_file():
        print(f"FAIL: {args.file} not found in /workspace", file=sys.stderr)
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
    prev = []
    if log_path.is_file():
        for ln in log_path.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                try:
                    prev.append(json.loads(ln))
                except Exception:
                    pass
    exp_idx = len(prev) + 1
    exp_id = f"exp-{exp_idx:03d}-{code_sha[:8]}"
    parent_id = prev[-1]["experiment_id"] if prev else None

    run_key = os.environ.get("QE_RUN_KEY", "")
    payload = json.dumps(
        {
            "experiment_id": exp_id,
            "code_b64": base64.b64encode(code_bytes).decode("ascii"),
            "direction": int(args.direction),
            "check_causality": not bool(args.no_causality),
            "check_incremental": True,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "http://qe-gateway:8080/_stats/evaluate",
        data=payload,
        method="POST",
        headers={"Authorization": f"Bearer {run_key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            receipt = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        print(f"RuntimeError: evaluate HTTP {exc.code}: {exc.read().decode('utf-8', errors='replace')[:200]}", file=sys.stderr)
        sys.exit(1)

    stats = receipt.get("statistics") or {}
    if receipt.get("status") == "ok" and isinstance(stats.get("days"), int):
        rec = {
            "experiment_id": exp_id,
            "parent_experiment_id": parent_id,
            "registered_at": _utc(),
            "file": args.file,
            "hypothesis": args.hypothesis or None,
            "code_sha256": code_sha,
            "code_snapshot": f".qe_archive/snapshots/{code_sha[:16]}.py",
            "result_fingerprint": hashlib.sha256(
                json.dumps(
                    {
                        "days": stats.get("days"),
                        "mean": stats.get("mean_rank_ic"),
                        "t10": stats.get("nw_t10"),
                        "inc": stats.get("incremental_ols"),
                    },
                    sort_keys=True,
                ).encode("utf-8")
            ).hexdigest()[:24],
            "causality": receipt.get("causality"),
            "statistics": {
                "days": stats.get("days"),
                "mean": stats.get("mean_rank_ic"),
                "t10": stats.get("nw_t10"),
                "p": stats.get("p_two_sided"),
                "implied_turnover": stats.get("implied_biweekly_topK_ann_turnover"),
                "incremental_ols": stats.get("incremental_ols"),
                "baseline_rank_corrs": stats.get("baseline_rank_corrs"),
                "period_mean_rank_ic": stats.get("period_mean_rank_ic"),
            },
            "receipt_nonce": receipt.get("nonce"),
            "receipt_hmac_sha256": receipt.get("hmac_sha256"),
            "next_decision": args.decision or None,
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
'''

BACKTEST_B_SRC = r'''#!/usr/bin/env python3
"""P05-B Trusted Strategy Backtest CLI (TS-CSNet V2 on 17y panel / Biweekly Top20 on synthetic)."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main() -> None:
    ap = argparse.ArgumentParser(description="Run strategy backtest on /workspace/factor.py via TrustedResearchServiceB")
    ap.add_argument("--file", default="factor.py")
    ap.add_argument("--direction", type=int, default=1)
    ap.add_argument("--top-k", type=int, default=50)
    ap.add_argument("--stride", type=int, default=2, help="Rebalance stride in weeks (default 2 = biweekly)")
    ap.add_argument("--label", default="")
    args = ap.parse_args()

    factor_path = Path.cwd() / args.file
    if not factor_path.is_file():
        print(f"FAIL: {args.file} not found in /workspace", file=sys.stderr)
        sys.exit(1)
    code_bytes = factor_path.read_bytes()
    code_sha = hashlib.sha256(code_bytes).hexdigest()

    archive_dir = Path.cwd() / ".qe_archive"
    archive_dir.mkdir(parents=True, exist_ok=True)
    bt_log = archive_dir / "backtests.jsonl"
    prev_n = sum(1 for ln in bt_log.read_text(encoding="utf-8").splitlines() if ln.strip()) if bt_log.is_file() else 0
    exp_id = f"bt-{prev_n + 1:03d}-{code_sha[:8]}"

    run_key = os.environ.get("QE_RUN_KEY", "")
    payload = json.dumps(
        {
            "experiment_id": exp_id,
            "code_b64": base64.b64encode(code_bytes).decode("ascii"),
            "direction": int(args.direction),
            "top_k": int(args.top_k),
            "rebalance_stride": int(args.stride),
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "http://qe-gateway:8080/_stats/backtest",
        data=payload,
        method="POST",
        headers={"Authorization": f"Bearer {run_key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=140) as resp:
            receipt = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        print(f"RuntimeError: backtest HTTP {exc.code}: {exc.read().decode('utf-8', errors='replace')[:200]}", file=sys.stderr)
        sys.exit(1)

    if receipt.get("status") == "ok":
        rec = {
            "experiment_id": exp_id,
            "ts": _utc(),
            "file": args.file,
            "label": args.label or None,
            "code_sha256": code_sha,
            "direction": int(args.direction),
            "top_k": int(args.top_k),
            "stride": int(args.stride),
            "backtest": receipt.get("backtest"),
            "receipt_hmac_sha256": receipt.get("hmac_sha256"),
        }
        with bt_log.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    print("QE_TRUSTED_RECEIPT_JSON:" + json.dumps(receipt, ensure_ascii=False))
    if receipt.get("status") != "ok":
        sys.exit(1)


if __name__ == "__main__":
    main()
'''

KB_QUERY_B_SRC = r'''#!/usr/bin/env python3
"""P05-B Persistent Quant Research Knowledge Base Query CLI."""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request


def main() -> None:
    ap = argparse.ArgumentParser(description="Search QuantEvo persistent research knowledge base")
    ap.add_argument("query", nargs="*", help="Search keywords")
    ap.add_argument("--category", default="", help="Optional category filter")
    ap.add_argument("--top-k", type=int, default=5)
    args = ap.parse_args()

    q = " ".join(args.query).strip() or "low turnover momentum liquidity"
    run_key = os.environ.get("QE_RUN_KEY", "")
    payload = json.dumps(
        {
            "query": q,
            "category": args.category or None,
            "top_k": int(args.top_k),
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "http://qe-gateway:8080/_stats/kb_query",
        data=payload,
        method="POST",
        headers={"Authorization": f"Bearer {run_key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            res = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        print(f"RuntimeError: kb_query HTTP {exc.code}", file=sys.stderr)
        sys.exit(1)

    print("QE_KB_RESULT_JSON:" + json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
'''


def materialize_cli_tools(target_dir: Path) -> dict[str, Path]:
    target_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "evaluate": target_dir / "evaluate_b.py",
        "backtest": target_dir / "backtest_b.py",
        "kb_query": target_dir / "kb_query_b.py",
    }
    paths["evaluate"].write_text(EVALUATE_B_SRC, encoding="utf-8")
    paths["backtest"].write_text(BACKTEST_B_SRC, encoding="utf-8")
    paths["kb_query"].write_text(KB_QUERY_B_SRC, encoding="utf-8")
    return paths
