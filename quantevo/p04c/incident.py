"""P04-b R2 Data Egress Incident Disposition & Experiment Recovery Conditions (Track A / T01).

Audits historical egress metadata (`e8330229`, `a4453750`) strictly locally without
re-transmitting raw rows, never auto-contacts external providers, and explicitly encodes
the 5 mandatory conditions before resuming real financial data + external API experiments.
"""
from __future__ import annotations

from pathlib import Path

from . import LAB_ROOT, OUT, ROOT, read, save

AFFECTED_RUNS = (
    "p04-r2base14-amount_dev-amount_dev-M0-e8330229",
    "p04-r2base14-open_pv_dev-open_pv_dev-M0-a4453750",
)


def build_incident_disposition() -> dict:
    p04b_egress = read(ROOT / "experiments" / "p04b" / "egress.json")
    p04b_cost = read(ROOT / "experiments" / "p04b" / "cost.json")

    run_details = {}
    for run_id in AFFECTED_RUNS:
        eg = p04b_egress["runs"].get(run_id, {})
        tickets = [c for c in p04b_cost.get("calls", []) if c.get("run") == run_id]
        run_details[run_id] = {
            "policy_at_runtime": eg.get("policy", "legacy"),
            "tool_outputs_total": eg.get("tool_outputs"),
            "local_tool_outputs_with_security_identifier": eg.get("local_outputs_with_identifier"),
            "r3_replay_with_identifier": eg.get("r3_replay_with_identifier"),
            "metered_requests_to_provider": len(tickets),
            "ticket_ids": [c["id"] for c in tickets],
            "cost_cny": round(sum(c["cost"] for c in tickets) / 1e6, 6),
            "model": "deepseek-ai/DeepSeek-V3.2",
            "provider": "SiliconFlow",
        }

    local_lab_p04b = LAB_ROOT / "p04b"
    record = {
        "incident_id": "QE-INC-P04B-R2-EGRESS-001",
        "severity": "medium_data_governance_breach",
        "status": "contained_locally_pending_owner_data_rights_review",
        "affected_runs": run_details,
        "disclosed_data_classification": {
            "known_exposed_category": "Visible CSI500 development-panel sample snippets containing security identifiers (SH/SZ codes) and numeric market fields printed by Pi bash/tool outputs during legacy pass-through gateway mode.",
            "confirmed_not_exposed_in_records": [
                "Provider API keys (LLM_API_KEY never mounted inside Pi container)",
                "Private synthetic test volume (qe-p03-private-synthetic never mounted)",
                "Sealed 2024–2025 holdout / exposed market split (never mounted into visible slice)",
                "Trusted judge code or hidden probe cutoffs",
            ],
            "unconfirmable_boundaries": [
                "Provider-side raw HTTP request retention logs are not independently inspectable.",
                "Because full request bodies were not audited server-side during legacy R2, treat all 14+14 forwarded conversation turns of e8330229 and a4453750 as potentially disclosed to SiliconFlow.",
                "Cannot prove absence of other unrecorded disclosures in legacy pass-through runs.",
            ],
        },
        "data_provenance_and_licensing": {
            "source_summary": "Local CSI500 historical panel assembled from BaoStock public interface and historical local cache (see docs/Data_Feasibility.md).",
            "external_api_egress_authorization_confirmed": False,
            "licensing_gap": "No batch-level commercial redistribution or third-party cloud LLM API transmission license is verified on file for the CSI500 historical panel.",
        },
        "provider_retention_reference": {
            "provider": "SiliconFlow",
            "tos_url": "https://docs.siliconflow.cn/docs/legals/terms-of-service",
            "owner_action_required": True,
            "owner_decision_options": [
                "Review SiliconFlow API data-retention / zero-data-retention terms and decide whether to submit a formal deletion/non-retention request.",
                "Decide whether aggregate non-row statistical summaries (HMAC-signed TrustedStatisticsReceipt) derived from the local CSI500 panel are authorized for cloud API research, or restrict cloud API research to synthetic/explicitly licensed panels.",
            ],
            "automated_provider_contact_taken": False,
        },
        "local_secure_retention": {
            "local_private_dir": str(local_lab_p04b),
            "published_to_github": False,
            "retransmission_for_verification_prohibited": True,
        },
        "recovery_conditions_for_real_market_data_api_research": {
            "1_data_and_egress_rights_authorized": False,
            "2_trusted_receipt_and_all_message_egress_tests_passed": False,
            "3_raw_rows_blocked_across_all_messages_and_tool_args": False,
            "4_untrusted_worker_isolated_from_gateway_credentials": False,
            "5_explicit_egress_contract_enforced": False,
        },
        "allowed_research_while_real_data_egress_unconfirmed": [
            "Offline deterministic verification & local container tests (zero egress)",
            "Synthetic authorized financial panel experiments (SYN0001..SYN0080, zero real market data)",
            "Sanitized development-evidence Diagnosis & Proposer experiments (no market rows)",
        ],
    }
    return record


def save_incident_disposition(security_regression_passed: bool = False, real_data_authorized: bool = False) -> dict:
    rec = build_incident_disposition()
    rc = rec["recovery_conditions_for_real_market_data_api_research"]
    rc["1_data_and_egress_rights_authorized"] = bool(real_data_authorized)
    rc["2_trusted_receipt_and_all_message_egress_tests_passed"] = bool(security_regression_passed)
    rc["3_raw_rows_blocked_across_all_messages_and_tool_args"] = bool(security_regression_passed)
    rc["4_untrusted_worker_isolated_from_gateway_credentials"] = bool(security_regression_passed)
    rc["5_explicit_egress_contract_enforced"] = bool(security_regression_passed)
    rec["real_market_data_api_resumption_allowed"] = all(rc.values())
    save(OUT / "incident_disposition.json", rec)
    return rec
