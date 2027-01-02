"""Track B (T06.1): Control-Plane HMAC-SHA256 Signed Candidate Certificates.

Upgrades P04-c's plain SHA-256 certificate digest so an untrusted Proposer or workspace file
cannot forge a passing certificate. Binds:
- parent_harness_hash
- candidate_harness_hash
- test_suite_version
- verifier_version
- runtime_env_digest
- data_task_contract_hash
- eligible_for_controlled_experiment
"""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from pathlib import Path
from typing import Any

from quantevo.p04 import read, save
from quantevo.p04.proposer import pack_harness_dir

from . import LAB

CERT_VERIFIER_VERSION = "quantevo-p05a-cert-3.0"


def load_or_create_control_cert_key(key_path: Path | None = None) -> bytes:
    """Persist host-only control-plane HMAC signing key strictly under `.lab/p04d/control/` (never in workspace or git)."""
    kp = key_path or (LAB / "control" / "cert_hmac.key")
    kp.parent.mkdir(parents=True, exist_ok=True)
    if kp.is_file():
        return bytes.fromhex(kp.read_text(encoding="utf-8").strip())
    raw = secrets.token_bytes(32)
    kp.write_text(raw.hex(), encoding="utf-8")
    return raw


def _canonical_cert_bytes(payload: dict[str, Any]) -> bytes:
    clean = {k: v for k, v in payload.items() if k != "control_hmac_sha256"}
    return json.dumps(clean, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def sign_candidate_certificate(
    cert: dict[str, Any],
    *,
    secret_key: bytes,
    runtime_env_digest: str,
    data_task_contract_hash: str,
    verifier_version: str = CERT_VERIFIER_VERSION,
) -> dict[str, Any]:
    """Attach control-plane HMAC signature binding certificate state, runtime env, and task contract."""
    signed = {
        **cert,
        "verifier_version": verifier_version,
        "runtime_env_digest": runtime_env_digest,
        "data_task_contract_hash": data_task_contract_hash,
    }
    sig = hmac.new(secret_key, _canonical_cert_bytes(signed), hashlib.sha256).hexdigest()
    signed["control_hmac_sha256"] = sig
    return signed


def verify_signed_certificate(
    candidate_dir: Path,
    cert: dict[str, Any],
    *,
    secret_key: bytes,
    expected_parent_hash: str,
    expected_runtime_env_digest: str,
    expected_data_task_contract_hash: str,
    expected_verifier_version: str = CERT_VERIFIER_VERSION,
    allow_synthetic_fixture: bool = False,
    live_config: dict | None = None,
) -> tuple[bool, str]:
    """Fail-closed control-plane verification of HMAC-signed candidate certificate."""
    sig = cert.get("control_hmac_sha256")
    if not isinstance(sig, str) or len(sig) != 64:
        return False, "missing_control_hmac_signature"
    expected_sig = hmac.new(secret_key, _canonical_cert_bytes(cert), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected_sig):
        return False, "invalid_control_hmac_signature"

    if cert.get("verifier_version") != expected_verifier_version:
        return False, "verifier_version_mismatch"
    if live_config is not None:
        from quantevo.p05a.bindings import environment, contract
        if environment(live_config) != expected_runtime_env_digest or contract(live_config) != expected_data_task_contract_hash:
            return False, "runtime_assets_changed"
    if cert.get("runtime_env_digest") != expected_runtime_env_digest:
        return False, "runtime_env_digest_mismatch"
    if cert.get("data_task_contract_hash") != expected_data_task_contract_hash:
        return False, "data_task_contract_mismatch"
    if cert.get("parent_harness_hash") != expected_parent_hash:
        return False, "parent_harness_hash_mismatch"
    if cert.get("is_synthetic_test_fixture") and not allow_synthetic_fixture:
        return False, "synthetic_test_fixture_not_allowed_for_autonomous_rsi"
    if not cert.get("eligible_for_controlled_experiment"):
        return False, "certificate_not_eligible"

    # Re-hash live candidate files on disk to block any post-certification tampering
    files_dir = Path(candidate_dir) / "files"
    if not files_dir.is_dir():
        return False, "candidate_files_dir_missing"
    _, live_hash = pack_harness_dir(files_dir)
    if live_hash != cert.get("candidate_harness_hash"):
        return False, f"live_bundle_hash_mismatch:{live_hash[:12]}!={str(cert.get('candidate_harness_hash'))[:12]}"
    return True, "ok"
