"""QuantEvo P05-F — Autonomous Quant Research & Harness Value Validation."""
from __future__ import annotations

from pathlib import Path

from quantevo.p05a import LAB_ROOT, PANEL, ROOT, digest, read, save
from quantevo.p05a.bindings import fingerprint

LAB = LAB_ROOT / "p05f"
OUT = ROOT / "experiments" / "p05f"
DOCS = ROOT / "docs" / "p05f"
D0 = ROOT / "agents" / "p05d" / "reference"
CFG_PATH = ROOT / "configs" / "p05f.json"

H0_HASH = "0cf4bf78540051dffde64c7459afeee317034c838e33036bcab19837c62cf5d6"
R1_SHADOW_HASH = "276789332ec1dcb6d7dfb49133617de9abbb8c17990fa98486e7977e1e2c9136"
D0_HASH = "0d5aa44fefe82a0b15767013ce68892e5518cf39ae39811803acb61c012bb99f"
NOVA_PIN = "86983a3b6a4fea2191ffa719022cbeb767397e4f"

RUN_MODES = (
    "autonomous_model_run",
    "operator_assisted_run",
    "scripted_replay",
    "deterministic_research_pipeline",
)

BANNED_MODELS = frozenset({
    "deepseek-ai/DeepSeek-V3.2",
    "Pro/deepseek-ai/DeepSeek-V3.2",
})


def load_cfg() -> dict:
    return read(CFG_PATH)


def validate_model_policy(model_id: str, *, cfg: dict | None = None) -> None:
    """Reject banned models (DeepSeek-V3.2, legacy tiny Qwen2) fail-closed."""
    c = cfg or load_cfg()
    banned = set(BANNED_MODELS) | set(c.get("billing", {}).get("banned_models", []))
    prefixes = tuple(c.get("billing", {}).get("banned_model_prefixes", []))
    if model_id in banned or "DeepSeek-V3.2" in model_id:
        raise PermissionError(f"Model forbidden by P05-F Section 3.1: {model_id}")
    if any(model_id.startswith(p) or f"/{p}" in model_id for p in prefixes):
        raise PermissionError(f"Legacy small model forbidden by P05-F Section 3.1: {model_id}")
