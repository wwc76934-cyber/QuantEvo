"""Load the model credential at runtime only.

The owner authorised reusing an existing SiliconFlow key. We read exactly two names
from a local env file that lives outside the repository and never copy, log or print
the value. The file path comes from QUANTEVO_SECRET_ENV.
"""
from __future__ import annotations

import os
from pathlib import Path

ALLOWED = ("LLM_BASE_URL", "LLM_API_KEY")


def load_llm_secret() -> dict[str, str]:
    path = os.environ.get("QUANTEVO_SECRET_ENV")
    if not path:
        raise RuntimeError("QUANTEVO_SECRET_ENV is not set; no model access")
    out: dict[str, str] = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        if k in ALLOWED:
            out[k] = v.strip().strip('"').strip("'")
    missing = [k for k in ALLOWED if not out.get(k)]
    if missing:
        raise RuntimeError(f"secret file lacks {missing}")
    return out


def redact(text: str, secret: dict[str, str]) -> str:
    key = secret.get("LLM_API_KEY", "")
    return text.replace(key, "***") if key else text
