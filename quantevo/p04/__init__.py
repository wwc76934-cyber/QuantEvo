"""QuantEvo P04: Human-supervised Recursive Self-Improvement.

P01–P03 artifacts and ledgers are strictly read-only historical baselines.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
OUT = ROOT / "experiments" / "p04"
AGENTS_H0 = ROOT / "agents" / "p04" / "h0"
NOVA_PIN = "86983a3b6a4fea2191ffa719022cbeb767397e4f"


def resolve_lab_root() -> Path:
    """Locate the shared local .lab directory across git worktrees without duplicating data."""
    env = os.environ.get("QUANTEVO_LAB")
    if env:
        return Path(env).resolve()
    local = ROOT / ".lab"
    if (local / "src" / "NovaHarness").exists() or (local / "p03").exists():
        return local
    git_file = ROOT / ".git"
    if git_file.is_file():
        line = git_file.read_text(encoding="utf-8").strip()
        if line.startswith("gitdir:"):
            gitdir = Path(line.split(":", 1)[1].strip())
            # <main_repo>/.git/worktrees/<name> -> <main_repo>/.lab
            for parent in gitdir.parents:
                cand = parent / ".lab"
                if (cand / "src" / "NovaHarness").exists() or (cand / "p03").exists():
                    return cand
    return local


LAB_ROOT = resolve_lab_root()
LAB_P03 = LAB_ROOT / "p03"
LAB_P04 = LAB_ROOT / "p04"
NOVA_REPO = LAB_ROOT / "src" / "NovaHarness"


def digest_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def digest(path: Path) -> str:
    return digest_bytes(path.read_bytes())


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    tmp.replace(path)
