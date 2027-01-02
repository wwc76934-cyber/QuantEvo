"""QuantEvo P05-B: Advanced AutoResearch & Recursive Harness Evolution."""
from __future__ import annotations

from pathlib import Path

from quantevo.p04 import AGENTS_H0, LAB_ROOT, NOVA_PIN, ROOT, digest, read, save

PARENT_H0_HASH = "0cf4bf78540051dffde64c7459afeee317034c838e33036bcab19837c62cf5d6"
P05A_COMMIT = "beba2b661555db820cc9a857e05878db4018cee5"
LAB = LAB_ROOT / "p05b"
OUT = ROOT / "experiments" / "p05b"
DOCS = ROOT / "docs" / "p05b"
AGENTS_R0 = ROOT / "agents" / "p05b" / "r0"

__all__ = [
    "AGENTS_H0",
    "AGENTS_R0",
    "DOCS",
    "LAB",
    "LAB_ROOT",
    "NOVA_PIN",
    "OUT",
    "P05A_COMMIT",
    "PARENT_H0_HASH",
    "ROOT",
    "digest",
    "read",
    "save",
]
