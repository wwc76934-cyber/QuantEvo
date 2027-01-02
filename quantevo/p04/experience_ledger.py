"""Experience Ledger backed by upstream NovaHarness `experience.py` & `minibatch.store.Store` (Track E / T15).

Preserves the full history of failures, diagnoses, executable verifications, candidates,
positive and counter-evidence, rejection reasons, side effects, costs, uncertainty, lineage,
and rollback records. Explicitly forbids writing private-test secrets/answers into the ledger.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from . import OUT, ROOT, read, save
from .nova_bridge import load_nova_modules

PROVENANCE_TIERS = (
    "verified_experience",
    "preliminary_observation",
    "unverified_hypothesis",
    "disproven_proposal",
)

FORBIDDEN_PRIVATE_MARKERS = ("qe-p03-private-synthetic", "/vault/test", "private_answer", "hidden_seed")


def _assert_no_private_leak(payload) -> None:
    txt = json.dumps(payload, ensure_ascii=False)
    for m in FORBIDDEN_PRIVATE_MARKERS:
        if m in txt:
            raise ValueError(f"Refused to write private-test marker '{m}' into Experience Ledger")


class QuantExperienceLedger:
    """Persistent P04 Experience Ledger interoperable with NovaHarness `experience.py`."""

    def __init__(self, ledger_dir: Path | None = None):
        self.dir = Path(ledger_dir or (OUT / "experience"))
        self.dir.mkdir(parents=True, exist_ok=True)
        self.entries_path = self.dir / "ledger.json"
        self.nova_store_path = self.dir / "nova_rules.json"

    def load_entries(self) -> list[dict]:
        if not self.entries_path.is_file():
            return []
        return read(self.entries_path)

    def seed_from_p03(self) -> int:
        """Import P03's real historical candidate outcomes (H2, H3, H23) as read-only prior experience."""
        existing = self.load_entries()
        existing_ids = {e.get("entry_id") for e in existing}
        p03_path = ROOT / "experiments" / "p03" / "experience.json"
        if not p03_path.is_file():
            return 0
        added = 0
        for row in read(p03_path):
            cid = f"p03-{row['change_id']}"
            if cid in existing_ids:
                continue
            entry = {
                "entry_id": cid,
                "round_id": "P03-R2",
                "candidate_id": row["change_id"],
                "provenance_tier": "disproven_proposal",
                "failure_case": row.get("failure"),
                "sources": row.get("sources", []),
                "diagnosis_summary": row.get("mechanism"),
                "executable_verification": "P03 controlled screen (VOL10) & validation (Amount); all 4 amount runs failed with min_periods=1 despite H3 notes.",
                "edit": row.get("edit"),
                "parent_harness_hash": row.get("freeze_sha256"),
                "candidate_harness_hash": f"p03-{row['change_id']}",
                "experiment_conditions": row.get("scope"),
                "positive_evidence": row.get("evidence", {}),
                "counter_evidence": row.get("risk"),
                "rejection_reason": row.get("reason"),
                "harmful_side_effects": row.get("risk"),
                "cost_summary": {
                    "screen_cost_ratio": (row.get("evidence") or {}).get("screen", {}).get("cost_ratio"),
                },
                "uncertainty": row.get("uncertainty"),
                "decision": row.get("decision", "retain_H0"),
                "rollback_record": row.get("rollback"),
                "recorded_at": time.time(),
            }
            existing.append(entry)
            added += 1
        if added:
            _assert_no_private_leak(existing)
            save(self.entries_path, existing)
            self._sync_nova_rules(existing)
        return added

    def append(self, entry: dict) -> dict:
        tier = entry.get("provenance_tier")
        if tier not in PROVENANCE_TIERS:
            raise ValueError(f"invalid provenance_tier: {tier}; must be in {PROVENANCE_TIERS}")
        _assert_no_private_leak(entry)
        entries = self.load_entries()
        rec = {"recorded_at": time.time(), **entry}
        entries.append(rec)
        save(self.entries_path, entries)
        self._sync_nova_rules(entries)
        return rec

    def _sync_nova_rules(self, entries: list[dict]) -> None:
        """Persist rules through upstream NovaHarness `experience.save` so `experience.render_pool` reads them directly."""
        mods = load_nova_modules(verify=False)
        exp_mod = mods["experience"]
        rules = []
        for idx, e in enumerate(entries, 1):
            verdict = "avoid" if e.get("provenance_tier") == "disproven_proposal" else "caution" if e.get("decision") == "retain_H0" else "prefer"
            conf = "established" if e.get("provenance_tier") in ("verified_experience", "disproven_proposal") else "tentative"
            rules.append(
                {
                    "id": f"QE-{idx:03d}",
                    "verdict": verdict,
                    "confidence": conf,
                    "claim": f"[{e.get('candidate_id')}] ({e.get('provenance_tier')}): {e.get('diagnosis_summary') or e.get('failure_case')} -> decision={e.get('decision')}; note={e.get('rejection_reason') or e.get('counter_evidence')}",
                    "evidence": [str(e.get("entry_id") or e.get("candidate_id"))],
                }
            )
        exp_mod.save(self.nova_store_path, {"rules": rules, "updated_at": time.time(), "changes": len(entries)})

    def render_for_proposer(self) -> str:
        """Render Experience Ledger for Round N+1 Proposer via upstream `experience.load` + `experience.render_pool`."""
        mods = load_nova_modules(verify=False)
        exp_mod = mods["experience"]
        entries = self.load_entries()
        if entries and not self.nova_store_path.is_file():
            self._sync_nova_rules(entries)
        loaded = exp_mod.load(self.nova_store_path)
        nova_rendered = exp_mod.render_pool(loaded.get("rules") or [])
        rendered_str = "\n".join(nova_rendered) if isinstance(nova_rendered, list) else str(nova_rendered)
        lines = [rendered_str.strip(), "", "## Detailed QuantEvo Candidate Ledger (Newest First)"]
        for e in reversed(entries[-12:]):
            lines.append(
                f"- {e.get('entry_id')} (round={e.get('round_id')}, tier={e.get('provenance_tier')}, "
                f"decision={e.get('decision')}): target='{e.get('failure_case')}', "
                f"edit='{e.get('edit')}', rejection/risk='{e.get('rejection_reason') or e.get('counter_evidence')}'"
            )
        return "\n".join(lines).strip()
