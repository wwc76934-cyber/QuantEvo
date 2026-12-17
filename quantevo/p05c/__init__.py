"""QuantEvo P05-C: Reliable Recursive Harness Evolution & Independent Capability Evaluation."""
from __future__ import annotations

from quantevo.p04 import AGENTS_H0, LAB_ROOT, NOVA_PIN, ROOT, digest, read, save
from quantevo.p05b import PARENT_H0_HASH

P05B_COMMIT = "59bba0667bb7e35f23b015428a30f4980796c992"
LAB = LAB_ROOT / "p05c"
OUT = ROOT / "experiments" / "p05c"
DOCS = ROOT / "docs" / "p05c"
AGENTS_R0C = ROOT / "agents" / "p05c" / "r0_c"
AGENTS_SHAM = ROOT / "agents" / "p05c" / "r0_c_sham"

# Explicitly banned legacy model per P05-C Section 2.4
BANNED_MODELS = frozenset(
    {
        "deepseek-ai/DeepSeek-V3.2",
        "Pro/deepseek-ai/DeepSeek-V3.2",
    }
)

__all__ = [
    "AGENTS_H0",
    "AGENTS_R0C",
    "AGENTS_SHAM",
    "BANNED_MODELS",
    "DOCS",
    "LAB",
    "LAB_ROOT",
    "NOVA_PIN",
    "OUT",
    "P05B_COMMIT",
    "PARENT_H0_HASH",
    "ROOT",
    "digest",
    "read",
    "save",
]
