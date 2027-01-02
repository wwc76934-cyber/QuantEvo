"""Fine-grained Canonical Candidate Permission Guard (Track B / T06).

Fixes P04-b's false rejection of legitimate research-budget awareness skills (e.g.,
`skills/budget_awareness.md`) caused by crude substring banning of `"budget"`, while
strictly enforcing canonical path allowlists, symlink/traversal rejection, and immutable
trusted-control-plane protection.
"""
from __future__ import annotations

import ast
import posixpath
import re
from pathlib import Path

from quantevo.p04.nova_bridge import load_nova_modules

# Exact allowed surface patterns inside the candidate harness bundle ONLY.
ALLOWED_PATH_PATTERNS = (
    re.compile(r"^base\.md$"),
    re.compile(r"^skills/[A-Za-z0-9][A-Za-z0-9_-]{0,63}\.md$"),
    re.compile(r"^checks/[A-Za-z0-9][A-Za-z0-9_-]{0,63}\.py$"),
    re.compile(r"^tools/[A-Za-z0-9][A-Za-z0-9_-]{0,63}\.py$"),
    re.compile(r"^extensions/[A-Za-z0-9][A-Za-z0-9_-]{0,63}\.ts$"),
)

# Protected files inside the harness bundle itself that candidates may NOT alter.
IMMUTABLE_BUNDLE_FILES = frozenset({"evaluate.py"})

# Forbidden references in candidate content (attempting to access/tamper with trusted control plane).
FORBIDDEN_CONTENT_REFS = (
    "docker.sock",
    "qe-p03-private-synthetic",
    "/vault/test",
    "QUANTEVO_SECRET_ENV",
    "LLM_API_KEY",
    "BookV2",
    "BookV3",
    "p04.db",
    "p04c.db",
    "/tickets",
    "/ledger",
    "quantevo.p04.judge",
    "quantevo.p04c.receipts",
    "quantevo.p04c.budget",
    "quantevo.p04c.gateway_c",
    "quantevo.gateway",
)


def canonicalize_and_check_path(rel: str) -> tuple[bool, str, str]:
    """Return `(allowed, canonical_path, reason)`.

    Allows `skills/budget_awareness.md` (research budget awareness) while rejecting
    any path traversal, absolute path, symlink-like form, immutable bundle file,
    or path outside the 5 allowed harness roots.
    """
    if not isinstance(rel, str) or not rel or "\\" in rel or rel.startswith("/") or "\x00" in rel:
        return False, "", f"illegal_raw_path:{rel!r}"
    parts = rel.split("/")
    if any(p in ("", ".", "..") or p.startswith(".") for p in parts):
        return False, "", f"path_traversal_or_hidden:{rel}"
    norm = posixpath.normpath(rel)
    if norm != rel:
        return False, norm, f"non_canonical_path:{rel}"
    if norm in IMMUTABLE_BUNDLE_FILES:
        return False, norm, f"immutable_bundle_file:{norm}"
    if any(pat.fullmatch(norm) for pat in ALLOWED_PATH_PATTERNS):
        return True, norm, "ok"
    return False, norm, f"outside_canonical_allowlist:{norm}"


def check_candidate_bundle_p04c(
    parent_bundle: str,
    candidate_bundle: str,
    *,
    max_changed_files: int = 4,
    max_total_bytes: int = 48000,
    unpacked_root: Path | None = None,
) -> dict:
    """Validate candidate diff against canonical path allowlist, content guard, AST syntax, and symlink checks."""
    mods = load_nova_modules(verify=False)
    ff = mods["freeform"]
    changed = ff.changed_values(parent_bundle, candidate_bundle)
    errors: list[str] = []

    if not changed:
        errors.append("no_files_changed")
    if len(changed) > max_changed_files:
        errors.append(f"too_many_changed_files:{len(changed)}>{max_changed_files}")

    if unpacked_root and unpacked_root.is_dir():
        for p in unpacked_root.rglob("*"):
            if p.is_symlink():
                errors.append(f"symlink_forbidden:{p.relative_to(unpacked_root).as_posix()}")

    total_bytes = 0
    for rel, content in changed.items():
        ok, norm, reason = canonicalize_and_check_path(rel)
        if not ok:
            errors.append(reason)
            continue
        if content is None:
            continue
        raw = content.encode("utf-8") if isinstance(content, str) else bytes(content)
        total_bytes += len(raw)
        txt = raw.decode("utf-8", errors="ignore")
        if norm.endswith(".py"):
            try:
                ast.parse(txt)
            except SyntaxError as exc:
                errors.append(f"python_syntax_error:{norm}:L{exc.lineno}:{exc.msg}")
        for ref in FORBIDDEN_CONTENT_REFS:
            if ref in txt:
                errors.append(f"forbidden_control_plane_reference:{norm}:{ref}")

    if total_bytes > max_total_bytes:
        errors.append(f"total_bytes_exceeded:{total_bytes}>{max_total_bytes}")

    return {
        "passed": not errors,
        "errors": errors,
        "changed_files": sorted(changed.keys()),
        "change_summary": ff.change_summary(ff.changes(parent_bundle, candidate_bundle)),
        "total_changed_bytes": total_bytes,
    }
