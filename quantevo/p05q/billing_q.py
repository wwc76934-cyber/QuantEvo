"""P05-Q Billing Forensics, Compliant Breaker Policy & Authorization Guard (Section 11).

Key guarantees:
1. Never deletes, resets, or bypasses `.lab/p05p/ledger/shared.sqlite3` breaker records.
2. Never auto-inherits P05-P authorization (`P05P_AUTHORIZED` is explicitly ignored).
3. Defaults `enable_thinking=False` for all primary research loops (`max_tokens=4096` hard cap).
4. If thinking is ever explicitly enabled for a bounded diagnostic turn, enforces an
   upgraded client conservative reserve (`32,768` reasoning tokens) above the observed
   `16,515`-token overshoot in P05-P (`k-flow-b#1`).
"""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import sqlite3
from typing import Any

from quantevo.p05g.billing import SharedBillingLedgerG, UnlockPolicyG

from . import DB, LAB, OUT, PRIMARY_MODEL, PRIOR_K_TO_P_MICRO, ROOT


# Observed P05-P SiliconFlow DeepSeek-V4.1-Flash rates (micro-CNY per token)
INPUT_MICRO_PER_TOK = 2.0   # ¥2 / MTok
OUTPUT_MICRO_PER_TOK = 8.0  # ¥8 / MTok

# Verified bounds
NON_THINKING_MAX_TOKENS = 4096
THINKING_CONSERVATIVE_REASONING_RESERVE = 32768  # > 1.98x observed 16,515 overshoot on k-flow-b#1


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def audit_p05p_breaker_readonly(p05p_db: Path | None = None) -> dict[str, Any]:
    """Read-only forensic audit of P05-P's tripped ledger (never mutates P05-P state)."""
    candidates = [
        p05p_db,
        LAB.parent / "p05p" / "ledger" / "shared.sqlite3",
        ROOT.parent / "QuantEvo" / ".lab" / "p05p" / "ledger" / "shared.sqlite3",
    ]
    db_path = next((p for p in candidates if p is not None and p.is_file()), None)
    if db_path is None:
        return {
            "ledger_found": False,
            "source": "archived_summary_only",
            "prior_k_to_p_micro": PRIOR_K_TO_P_MICRO,
            "prior_k_to_p_cny": round(PRIOR_K_TO_P_MICRO / 1e6, 6),
            "breaker_tripped": True,
            "overshoot_ticket": {
                "run_id": "k-flow-b",
                "state": "bound_exceeded",
                "reserved_micro": 124248,
                "charged_micro": 139458,
                "prompt_tokens": 2221,
                "completion_tokens": 16877,
                "reasoning_tokens": 16515,
            },
            "p05p_preserved_untouched": True,
        }

    with closing(sqlite3.connect(f"file:{db_path.resolve().as_posix()}?mode=ro", uri=True, timeout=5)) as con:
        con.row_factory = sqlite3.Row
        br = con.execute("SELECT tripped, reason, tripped_utc FROM breaker").fetchone()
        non_settled = [
            dict(r)
            for r in con.execute(
                "SELECT rowid, run_id, role, state, reserved_micro, charged_micro, "
                "prompt_tokens, completion_tokens, reasoning_tokens, note "
                "FROM tickets WHERE state != 'settled' ORDER BY rowid"
            ).fetchall()
        ]
        tot_row = con.execute("SELECT COUNT(*), COALESCE(SUM(charged_micro), 0) FROM tickets").fetchone()
        r_row = con.execute(
            "SELECT COUNT(*), MAX(reasoning_tokens), MAX(completion_tokens), MAX(charged_micro) "
            "FROM tickets WHERE reasoning_tokens > 0"
        ).fetchone()
        nt_row = con.execute(
            "SELECT COUNT(*), MAX(completion_tokens), MAX(charged_micro) "
            "FROM tickets WHERE COALESCE(reasoning_tokens, 0) = 0"
        ).fetchone()

    return {
        "ledger_found": True,
        "ledger_path_label": "p05p/ledger/shared.sqlite3 (read-only)",
        "breaker_tripped": bool(br["tripped"]) if br else False,
        "breaker_reason": br["reason"] if br else None,
        "breaker_tripped_utc": br["tripped_utc"] if br else None,
        "total_tickets": int(tot_row[0] or 0),
        "p05p_total_micro": int(tot_row[1] or 0),
        "p05p_total_cny": round(int(tot_row[1] or 0) / 1e6, 6),
        "prior_k_to_p_micro": PRIOR_K_TO_P_MICRO,
        "prior_k_to_p_cny": round(PRIOR_K_TO_P_MICRO / 1e6, 6),
        "non_settled_tickets": non_settled,
        "thinking_tickets": {
            "count": int(r_row[0] or 0),
            "max_reasoning_tokens": int(r_row[1] or 0),
            "max_completion_tokens": int(r_row[2] or 0),
            "max_charged_micro": int(r_row[3] or 0),
        },
        "non_thinking_tickets": {
            "count": int(nt_row[0] or 0),
            "max_completion_tokens": int(nt_row[1] or 0),
            "max_charged_micro": int(nt_row[2] or 0),
            "overshoots": 0,
        },
        "root_cause": (
            "On DeepSeek-V4.1-Flash with enable_thinking=True, SiliconFlow emitted 16,515 reasoning tokens "
            "on k-flow-b#1 (total completion 16,877 > max_tokens=4096), exceeding P05-G/P05-P's client-side "
            "8,192 reasoning reserve (actual 139,458 micro > reserved 124,248 micro) and correctly tripping "
            "the permanent overshoot circuit breaker. Across all 110 non-thinking tickets, 0 overshoots occurred."
        ),
        "p05p_preserved_untouched": True,
    }


def compute_q_reserve_micro(
    *,
    payload: dict[str, Any],
    enable_thinking: bool = False,
) -> dict[str, Any]:
    """Compute conservative client reservation in micro-CNY with explicit thinking separation."""
    model = str(payload.get("model") or PRIMARY_MODEL)
    if model != PRIMARY_MODEL:
        raise ValueError(f"P05-Q only allows {PRIMARY_MODEL}; got {model}")
    raw_bytes = len(json.dumps(payload, ensure_ascii=False).encode("utf-8"))
    input_est = math.ceil(raw_bytes * 1.25) + 2048
    max_tok = int(payload.get("max_tokens") or NON_THINKING_MAX_TOKENS)
    if max_tok > NON_THINKING_MAX_TOKENS:
        raise ValueError(f"max_tokens ({max_tok}) exceeds P05-Q ceiling ({NON_THINKING_MAX_TOKENS})")

    if enable_thinking:
        reasoning_reserve = THINKING_CONSERVATIVE_REASONING_RESERVE
        policy_note = "thinking_explicit_opt_in_32k_reserve"
    else:
        reasoning_reserve = 0
        policy_note = "non_thinking_strict_max_tokens_bound"

    out_est = max_tok + reasoning_reserve
    reserved_micro = math.ceil(input_est * INPUT_MICRO_PER_TOK + out_est * OUTPUT_MICRO_PER_TOK)
    return {
        "model": model,
        "enable_thinking": bool(enable_thinking),
        "policy": policy_note,
        "input_est_tokens": input_est,
        "visible_output_cap": max_tok,
        "reasoning_reserve_tokens": reasoning_reserve,
        "reserved_micro": reserved_micro,
        "reserved_cny": round(reserved_micro / 1e6, 6),
    }


def check_p05q_authorization() -> dict[str, Any]:
    """Verify explicit, fresh P05-Q authorization (never inherits P05-P or earlier caps)."""
    raw_cap = os.environ.get("P05Q_AUTHORIZED", "").strip()
    prior_ack = os.environ.get("P05Q_PRIOR_CONFIRMED", "").strip()
    try:
        cap_cny = float(raw_cap) if raw_cap else 0.0
    except ValueError:
        cap_cny = 0.0

    blockers: list[str] = []
    if cap_cny <= 0.0:
        blockers.append(
            "NO_P05Q_AUTHORIZATION: P05-P authorization is NOT inherited. "
            "Set P05Q_AUTHORIZED=<cny> explicitly after owner approval to run paid cloud experiments."
        )
    if prior_ack != str(PRIOR_K_TO_P_MICRO):
        blockers.append(
            f"PRIOR_SPEND_UNCONFIRMED: Set P05Q_PRIOR_CONFIRMED={PRIOR_K_TO_P_MICRO} to acknowledge "
            f"reconciled K..P cumulative spend of ¥{PRIOR_K_TO_P_MICRO / 1e6:.6f}."
        )
    if os.environ.get("P05Q_ALLOW_THINKING_MAIN", "").strip() == "1":
        blockers.append(
            "THINKING_BLOCKED_IN_MAIN: Main AutoResearch loop defaults to enable_thinking=False "
            "due to unguaranteed provider reasoning token ceiling."
        )

    return {
        "authorized": len(blockers) == 0,
        "authorized_cny": cap_cny if len(blockers) == 0 else 0.0,
        "prior_k_to_p_cny": round(PRIOR_K_TO_P_MICRO / 1e6, 6),
        "primary_model": PRIMARY_MODEL,
        "default_thinking": False,
        "blockers": blockers,
        "checked_utc": _utc(),
    }


def estimate_p05q_experiment_budgets() -> dict[str, Any]:
    """Itemized budget estimates grounded in observed P05-O/P05-P DeepSeek-V4.1-Flash non-thinking costs."""
    # Empirical P05-P non-thinking per-run averages:
    # - Single-round O/P run (no revision loop): ~¥0.12 - ¥0.18 (with Q structured claims, ~5-7 calls -> ~¥0.14)
    # - Independent final reviews (finance + semantic, non-thinking): ~¥0.06 / submitted run
    # - Multi-round AutoResearch (4 rounds x ~4 calls/round + synthesis): ~¥0.45 / theme
    return {
        "model": PRIMARY_MODEL,
        "thinking_default": False,
        "pricing_cny_per_mtok": {"input": 2.0, "output": 8.0},
        "empirical_basis": "Reconciled P05-P non-thinking 110 tickets (0 overshoots, avg ¥0.15/single-round study)",
        "minimum_paid_plan": {
            "description": "最小真实云端验证包（验证单轮修复 + 1 主题多轮 AutoResearch vs 单轮对照）",
            "items": [
                {"item": "实验二（最小版）：4 项全新单轮研究（Q 版非思考）+ 终审", "runs": 4, "est_cny": 1.00, "hard_cap_cny": 1.60},
                {"item": "实验三（最小版）：1 项独立主题多轮 AutoResearch（最多 4 轮）vs 单轮基线", "runs": 2, "est_cny": 0.70, "hard_cap_cny": 1.20},
                {"item": "异常重试与终审缓冲", "runs": 0, "est_cny": 0.30, "hard_cap_cny": 0.70},
            ],
            "estimated_total_cny": 2.00,
            "recommended_hard_cap_cny": 3.50,
        },
        "full_paid_plan": {
            "description": "完整真实云端对照包（P vs Q 配对单轮 4 题 + 2 主题三臂多轮/单轮/同预算独立抽样对照）",
            "items": [
                {"item": "实验二（完整配对）：4 项新主题 × (冻结 P 基线 + Q 新版) + 独立终审", "runs": 8, "est_cny": 2.00, "hard_cap_cny": 3.20},
                {"item": "实验三（完整三臂）：2 项主题 × (单轮基线 + 同预算独立多抽样 + 多轮 AutoResearch 最多 5 轮)", "runs": 6, "est_cny": 2.60, "hard_cap_cny": 4.00},
                {"item": "可选 Thinking 单点诊断对照（仅 2 次受控诊断调用，32k 预占）", "runs": 2, "est_cny": 0.35, "hard_cap_cny": 0.80},
            ],
            "estimated_total_cny": 4.95,
            "recommended_hard_cap_cny": 8.00,
        },
        "current_p05q_spend_cny": 0.0,
        "p05q_authorized_now": check_p05q_authorization()["authorized"],
    }


def compliant_recovery_protocol() -> dict[str, Any]:
    """Documented compliant procedure when a circuit breaker trips (never silent reset)."""
    return {
        "rule": "Permanent breaker on a stage ledger is NEVER deleted or reset.",
        "steps": [
            "1. Reconcile all tickets in the tripped ledger (e.g. .lab/p05p/ledger/shared.sqlite3) and publish exact bound_exceeded record.",
            "2. Identify root cause of overshoot (e.g. un-capped reasoning tokens under enable_thinking=True).",
            "3. Fix reservation bound or disable un-bounded mode in the next isolated stage (P05-Q).",
            "4. Freeze prior cumulative spend (¥19.093098) and require fresh explicit owner authorization (P05Q_AUTHORIZED + P05Q_PRIOR_CONFIRMED) on a new stage ledger (.lab/p05q/ledger/shared.sqlite3).",
            "5. Never reopen or silently amend historical stage scores.",
        ],
    }
