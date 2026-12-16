"""QuantEvo P04-d: Confirmatory RSI & Quantitative Research Expansion."""
from __future__ import annotations

from pathlib import Path

from quantevo.p04 import LAB_ROOT, ROOT

OUT = ROOT / "experiments" / "p04d"
DOCS = ROOT / "docs" / "p04d"
LAB = LAB_ROOT / "p04d"

P04C_ACCEPTED_COMMIT = "ed7984bb71ff70eaa722c159919589b4fbd66e05"
PARENT_H0_HASH = "0cf4bf78540051dffde64c7459afeee317034c838e33036bcab19837c62cf5d6"
BE959E32_ID = "repair-M1-reporting-M1-c01-trials-reconcile-4f349ec1-be959e32"
BE959E32_HASH = "be959e32d30877cd5ec37525053adbb5f3361c5c695c0ab7d1c6200db1301342"
NOVA_PIN = "86983a3b6a4fea2191ffa719022cbeb767397e4f"

QUANT_PROJECTS_ROOT = Path(r"D:\QuantProjects")
TSCS_ROOT = QUANT_PROJECTS_ROOT / "tscs-alpha"
CSI500_ROOT = QUANT_PROJECTS_ROOT / "csi500-alpha"
DFL_ROOT = QUANT_PROJECTS_ROOT / "dfl-csi-alpha"
