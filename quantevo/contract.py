"""Minimal research contract: Task, Run (one attempt), Artifact, Grade.

Files, not a database:
  tasks/<task_id>.json                      task spec (agent-visible part) + hidden grading ref
  experiments/p02/runs.jsonl                append-only, one line per run, failures included
  experiments/p02/runs/<run_id>/run.json    full run record
  experiments/p02/runs/<run_id>/grade.json  written by the grader only
A missing value is null with a reason, never zero.
"""
from __future__ import annotations

import hashlib
import json
import secrets
import subprocess
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from quantevo import ROOT

RUNS_DIR = ROOT / "experiments" / "p02" / "runs"
RUNS_INDEX = ROOT / "experiments" / "p02" / "runs.jsonl"
LAB_RUNS = ROOT / ".lab" / "runs"
LEDGER = ROOT / ".lab" / "ledger" / "ledger.jsonl"


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    return sha256_bytes(Path(p).read_bytes())


def new_run_id(task_id: str, agent: str) -> str:
    return f"{task_id}-{agent}-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}-{secrets.token_hex(2)}"


def git_state() -> dict:
    def g(*a):
        return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    return {"commit": g("rev-parse", "HEAD"), "dirty_files": len([x for x in g("status", "--porcelain").splitlines() if x])}


def docker_image_id(image: str) -> str | None:
    r = subprocess.run(["docker", "image", "inspect", "--format", "{{.Id}}", image], capture_output=True, text=True)
    return r.stdout.strip() or None


@dataclass
class Artifact:
    path: str
    sha256: str
    bytes: int
    kind: str  # code | report | claims | data | log | trace


@dataclass
class Run:
    run_id: str
    task_id: str
    agent: dict
    parent_run_id: str | None = None
    repeat_index: int | None = None
    started_utc: str | None = None
    ended_utc: str | None = None
    wall_seconds: float | None = None
    status: str = "created"  # completed | agent_error | infra_error | budget_exhausted | timeout
    status_detail: str | None = None
    environment: dict = field(default_factory=dict)
    llm_usage: dict = field(default_factory=dict)
    artifacts: list = field(default_factory=list)
    notes: list = field(default_factory=list)

    def save(self) -> Path:
        d = RUNS_DIR / self.run_id
        d.mkdir(parents=True, exist_ok=True)
        (d / "run.json").write_text(json.dumps(asdict(self), indent=1, default=str), encoding="utf-8")
        return d

    def append_index(self) -> None:
        RUNS_INDEX.parent.mkdir(parents=True, exist_ok=True)
        row = {k: v for k, v in asdict(self).items() if k not in ("artifacts", "notes")}
        with open(RUNS_INDEX, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, default=str) + "\n")


def ledger_usage(run_tag: str) -> dict:
    """Sum the gateway ledger rows for one run tag. Refused and failed calls are counted."""
    rows = []
    if LEDGER.exists():
        for line in LEDGER.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r["run"] == run_tag:
                rows.append(r)
    if not rows:
        return {"calls": 0, "note": "no ledger rows"}
    return {
        "calls": len(rows),
        "failed_calls": sum(1 for r in rows if r["status"] != 200),
        "refused_by_budget": sum(1 for r in rows if r["status"] == 429 and r.get("refused")),
        "prompt_tokens": sum(r.get("prompt_tokens", 0) for r in rows),
        "completion_tokens": sum(r.get("completion_tokens", 0) for r in rows),
        "cached_tokens": sum(r.get("cached_tokens", 0) for r in rows),
        "usage_missing_calls": sum(1 for r in rows if r.get("usage_missing")),
        "cost_cny_conservative": round(sum(r.get("cost_cny", 0.0) for r in rows), 6),
        "llm_latency_seconds": round(sum(r.get("latency_s", 0.0) for r in rows), 1),
        "models": sorted({r["model"] for r in rows}),
        "first_ts": min(r["ts"] for r in rows), "last_ts": max(r["ts"] for r in rows),
    }


def collect_artifacts(base: Path, rel_to: Path) -> list[dict]:
    out = []
    for p in sorted(base.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            kind = "code" if p.suffix == ".py" else "report" if p.suffix == ".md" else "claims" if p.name == "claims.json" else "data" if p.suffix in (".parquet", ".csv", ".json") else "other"
            out.append(asdict(Artifact(str(p.relative_to(rel_to)).replace("\\", "/"), sha256_file(p), p.stat().st_size, kind)))
    return out
