"""Shared pieces for running an agent in a container and archiving the run."""
from __future__ import annotations

import json
import shutil
import subprocess
import time
import urllib.request
from pathlib import Path

from quantevo import ROOT
from quantevo.contract import LEDGER, RUNS_DIR

VISIBLE = ROOT / ".lab" / "data" / "qe-csi500-v1"
NET = "qe-internal"
GATEWAY = "http://127.0.0.1:18080"
MAX_COPY_BYTES = 5_000_000


def utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def gateway_health() -> dict:
    return json.loads(urllib.request.urlopen(GATEWAY + "/health", timeout=5).read())


def sandbox_mounts() -> list[str]:
    """Read-only mounts every agent container gets: visible data and the trusted toolkit only."""
    q = ROOT / "quantevo"
    return [
        "-v", f"{VISIBLE}:/data:ro",
        "-v", f"{q / '__init__.py'}:/opt/quantevo/quantevo/__init__.py:ro",
        "-v", f"{q / 'tools'}:/opt/quantevo/quantevo/tools:ro",
    ]


def hardening(memory: str = "2g", cpus: str = "2") -> list[str]:
    return ["--memory", memory, "--memory-swap", memory, "--cpus", cpus, "--pids-limit", "512",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--tmpfs", "/tmp:size=512m"]


def run_container(args: list[str], name: str, stdout: Path, stderr: Path, timeout_s: int) -> tuple[int | None, bool, float]:
    t0 = time.time()
    with open(stdout, "wb") as fo, open(stderr, "wb") as fe:
        p = subprocess.Popen(["docker", "run", "--rm", "--name", name, *args], stdout=fo, stderr=fe)
        try:
            code = p.wait(timeout=timeout_s)
            timed_out = False
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "kill", name], capture_output=True)
            try:
                code = p.wait(timeout=60)
            except subprocess.TimeoutExpired:
                p.kill()
                code = None
            timed_out = True
    return code, timed_out, round(time.time() - t0, 1)


def ledger_rows(run_tag: str) -> list[dict]:
    if not LEDGER.exists():
        return []
    return [r for r in (json.loads(x) for x in LEDGER.read_text(encoding="utf-8").splitlines()) if r["run"] == run_tag]


def archive(run_id: str, sources: dict[str, Path], skip_names: set[str] = frozenset()) -> Path:
    """Copy run outputs into the repo (experiments/p02/runs/<run_id>/), skipping big files."""
    dest = RUNS_DIR / run_id
    dest.mkdir(parents=True, exist_ok=True)
    skipped = []
    for label, src in sources.items():
        if not src.exists():
            continue
        for p in src.rglob("*"):
            if not p.is_file() or "__pycache__" in p.parts or p.name in skip_names:
                continue
            rel = p.relative_to(src)
            if p.stat().st_size > MAX_COPY_BYTES:
                skipped.append({"path": f"{label}/{rel.as_posix()}", "bytes": p.stat().st_size})
                continue
            out = dest / label / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, out)
    if skipped:
        (dest / "skipped_large_files.json").write_text(json.dumps(skipped, indent=1), encoding="utf-8")
    return dest
