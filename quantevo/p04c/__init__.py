"""QuantEvo P04-c: Role-specialized RSI & Research Capability.

Preserves P01–P04-b histories and formal H0 (`0cf4bf785400...`) strictly immutable.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from quantevo.p04 import AGENTS_H0, LAB_ROOT, NOVA_PIN, ROOT, digest, digest_bytes, read, save

OUT = ROOT / "experiments" / "p04c"
LAB = LAB_ROOT / "p04c"
PARENT_H0_HASH = "0cf4bf78540051dffde64c7459afeee317034c838e33036bcab19837c62cf5d6"
P04B_ACCEPTED_COMMIT = "60c1c8169bdd642b698c0494010c3e54b58acc37"

__all__ = [
    "AGENTS_H0",
    "LAB",
    "LAB_ROOT",
    "NOVA_PIN",
    "OUT",
    "P04B_ACCEPTED_COMMIT",
    "PARENT_H0_HASH",
    "ROOT",
    "digest",
    "digest_bytes",
    "read",
    "save",
]
