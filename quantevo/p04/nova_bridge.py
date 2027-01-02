"""Thin bridge to pinned upstream NovaHarness (commit 86983a3b6a4fea2191ffa719022cbeb767397e4f).

Never mutates upstream files. Verifies the exact pinned commit and clean diff before importing.
On Windows, installs an in-process compatibility shim for POSIX `fcntl` (used only for file
locking in `experience.py` and `problem_registry.py`) so upstream modules run unmodified.
"""
from __future__ import annotations

import importlib
import os
import subprocess
import sys
import types
from pathlib import Path

from . import NOVA_PIN, NOVA_REPO

_LOADED = False


def verify_upstream(repo: Path | None = None) -> dict:
    repo = repo or NOVA_REPO
    if not repo.is_dir():
        raise RuntimeError(f"NovaHarness repo not found at {repo}")
    head = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    if head != NOVA_PIN:
        raise RuntimeError(f"NovaHarness HEAD mismatch: got {head}, expected {NOVA_PIN}")
    diff_rsi = subprocess.run(
        ["git", "-C", str(repo), "diff", "--exit-code", "HEAD", "--", "src/rsi", "src/evaluator/runtime/official/freeform/bundle.py"],
        capture_output=True,
        text=True,
    )
    if diff_rsi.returncode != 0:
        raise RuntimeError(f"NovaHarness upstream has local modifications:\n{diff_rsi.stdout}")
    return {
        "repo": str(repo),
        "pin": head,
        "clean": True,
        "verified_paths": ["src/rsi", "src/evaluator/runtime/official/freeform/bundle.py"],
    }


def _install_windows_fcntl_shim() -> None:
    """Minimal in-memory fcntl shim for Windows so upstream experience.py/problem_registry.py import unmodified."""
    if os.name != "nt" or "fcntl" in sys.modules:
        return
    import msvcrt

    mod = types.ModuleType("fcntl")
    mod.LOCK_SH = 1
    mod.LOCK_EX = 2
    mod.LOCK_NB = 4
    mod.LOCK_UN = 8

    def flock(fd, operation):
        fileno = fd.fileno() if hasattr(fd, "fileno") else int(fd)
        if operation & mod.LOCK_UN:
            try:
                msvcrt.locking(fileno, msvcrt.LK_UNLCK, 1)
            except OSError:
                pass
            return
        mode = msvcrt.LK_NBLCK if (operation & mod.LOCK_NB) else msvcrt.LK_LOCK
        try:
            msvcrt.locking(fileno, mode, 1)
        except OSError:
            # Windows locking on empty/shared files can raise EACCES/EINVAL when reopening;
            # single-host advisory locking degrades safely without mutating upstream code.
            pass

    mod.flock = flock
    sys.modules["fcntl"] = mod


def ensure_nova_on_path(verify: bool = True, repo: Path | None = None) -> dict:
    global _LOADED
    repo = repo or NOVA_REPO
    info = verify_upstream(repo) if verify else {"repo": str(repo), "pin": NOVA_PIN, "clean": None}
    if not _LOADED:
        _install_windows_fcntl_shim()
        rsi_dir = str(repo / "src" / "rsi")
        bundle_dir = str(repo / "src" / "evaluator" / "runtime" / "official" / "freeform")
        for p in (rsi_dir, bundle_dir):
            if p not in sys.path:
                sys.path.insert(0, p)
        _LOADED = True
    return info


def load_nova_modules(verify: bool = True) -> dict:
    """Import and return the exact upstream NovaHarness modules used by QuantEvo P04."""
    info = ensure_nova_on_path(verify=verify)
    mods = {
        "bundle": importlib.import_module("bundle"),
        "grade_rule": importlib.import_module("grade_rule"),
        "factorial_fit": importlib.import_module("factorial_fit"),
        "experience": importlib.import_module("experience"),
        "adapters": importlib.import_module("minibatch.adapters"),
        "pool": importlib.import_module("minibatch.pool"),
        "item_contrast": importlib.import_module("minibatch.item_contrast"),
        "decision": importlib.import_module("minibatch.decision"),
        "freeform": importlib.import_module("minibatch.freeform"),
        "freeform_proposer": importlib.import_module("minibatch.freeform_proposer"),
        "store": importlib.import_module("minibatch.store"),
        "attr_agent": importlib.import_module("attr_agent.agent"),
        "attr_tools": importlib.import_module("attr_agent.tools"),
    }
    mods["_meta"] = info
    return mods
