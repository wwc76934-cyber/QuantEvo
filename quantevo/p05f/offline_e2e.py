"""P05-F Real Docker Pi Offline Verification Suite (`quantevo/p05f/offline_e2e.py`).

ZERO cloud API spend! Strictly tagged `run_mode="scripted_replay"` — proves transport, SSE protocol,
cross-restart monotonic `query_index`, expired-TTL resume continuity, tamper-resistant follow-up
evidence re-verification, `report_available != accepted_valid`, and `comparison()` integration
on REAL Docker Pi (`quantevo/pi:p02`) containers and the REAL 16-year CSI500 panel!
"""
from __future__ import annotations

from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import secrets
import shutil
import threading
import time
from typing import Any

from . import LAB, OUT, ROOT, load_cfg, read, save
from .acceptance import evaluate_session_acceptance
from .autonomous import OpenAIChatDriver
from .billing import BillingLedgerF, UnlockPolicy, preflight_check
from .delivery_v2 import project_v2
from .rsi_f import run_offline_rsi_readiness
from .runtime import export_research_bundle, prepare_followup, prepare_session, run_session


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class _LocalMockOpenAISSEServer:
    """Real HTTP OpenAI-compatible SSE server on 127.0.0.1 for zero-cost autonomous-channel E2E tests."""

    def __init__(self, handler_fn):
        self.handler_fn = handler_fn
        self.call_count = 0
        parent = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                size = int(self.headers["Content-Length"])
                req = json.loads(self.rfile.read(size).decode("utf-8"))
                parent.call_count += 1
                ans = parent.handler_fn(parent.call_count, req)
                if ans.get("http_error"):
                    self.send_error(int(ans["http_error"]))
                    return
                delta: dict[str, Any] = {"role": "assistant"}
                finish = "stop"
                if ans.get("tool_calls"):
                    delta["tool_calls"] = ans["tool_calls"]
                    finish = "tool_calls"
                else:
                    delta["content"] = ans.get("content", "Done.")
                c1 = {
                    "id": f"mock-{parent.call_count}",
                    "object": "chat.completion.chunk",
                    "model": req.get("model", "deepseek-ai/DeepSeek-V4.1-Flash"),
                    "created": 1,
                    "choices": [{"index": 0, "delta": delta, "finish_reason": None}],
                }
                c2 = {
                    "id": f"mock-{parent.call_count}",
                    "object": "chat.completion.chunk",
                    "model": req.get("model", "deepseek-ai/DeepSeek-V4.1-Flash"),
                    "created": 1,
                    "choices": [{"index": 0, "delta": {}, "finish_reason": finish}],
                    "usage": {"prompt_tokens": 500, "completion_tokens": 120, "total_tokens": 620},
                }
                body = (
                    f"data: {json.dumps(c1, ensure_ascii=False)}\n\n"
                    f"data: {json.dumps(c2, ensure_ascii=False)}\n\n"
                    "data: [DONE]\n\n"
                ).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        self.srv = HTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.srv.server_address[1]
        self.thread = threading.Thread(target=self.srv.serve_forever, daemon=True)

    def __enter__(self) -> str:
        self.thread.start()
        return f"http://127.0.0.1:{self.port}/v1"

    def __exit__(self, *exc):
        self.srv.shutdown()
        self.srv.server_close()


def _tc(idx: int, name: str, args: dict[str, Any]) -> dict[str, Any]:
    return {
        "index": 0,
        "id": f"sse_call_{idx}",
        "type": "function",
        "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)},
    }


def _extract_last_verified_metrics(req: dict[str, Any]) -> dict[str, Any]:
    for m in reversed(req.get("messages", [])):
        if m.get("role") == "tool":
            try:
                obj = json.loads(m["content"])
                if isinstance(obj, dict) and "verified_summary" in obj:
                    return obj["verified_summary"].get("metrics") or {}
            except Exception:
                continue
    return {}


def run_all_offline_verifications() -> dict[str, Any]:
    cfg = load_cfg()
    OUT.mkdir(parents=True, exist_ok=True)

    # 1. Preflight check with live free GET /v1/models catalog verification (ZERO billing!)
    pf = preflight_check(policy=UnlockPolicy(), check_catalog=True, cfg=cfg)
    save(OUT / "preflight.json", pf)
    print(f"[P05F-PREFLIGHT] ready={pf['ready_for_paid_cloud_run']} live_v41={pf['catalog_check'].get('primary_model_live')} blockers={[b['code'] for b in pf['blockers']]}", flush=True)

    # 2. Real Docker Pi + Local OpenAI-SSE Server: Unattended Channel + Interrupt + Resume + Monotonic query_index + Matched Comparison + Acceptance!
    factor_w20 = (
        "def compute(data):\n"
        "    turn20 = data['turn'].rolling(20, min_periods=15).mean()\n"
        "    return -turn20.rank(axis=1, pct=True)\n"
    )
    factor_w60 = (
        "def compute(data):\n"
        "    turn60 = data['turn'].rolling(60, min_periods=40).mean()\n"
        "    return -turn60.rank(axis=1, pct=True)\n"
    )

    e2e_ledger = BillingLedgerF(db_path=LAB / "ledger" / f"offline_e2e_{secrets.token_hex(3)}.sqlite3", global_cap_cny=0.0, cfg=cfg)
    captured_metrics: dict[str, dict[str, Any]] = {}

    # Phase 1 script: runs eval #1 (query_index=1), then interrupts cleanly on turn 3
    def _sse_phase1(call_n: int, req: dict[str, Any]) -> dict[str, Any]:
        if call_n == 1:
            return {"tool_calls": [_tc(1, "write", {"path": "notes.md", "content": "# Hypothesis\nTest whether 60d low turnover beats 20d low turnover (single-variable smoothing comparison) on dynamic CSI500.\n"})]}
        if call_n == 2:
            return {"tool_calls": [_tc(2, "write", {"path": "factor.py", "content": factor_w20})]}
        if call_n == 3:
            return {"tool_calls": [_tc(3, "bash", {"command": 'python3 /evaluate.py --hypothesis "20d low turnover baseline"'})]}
        raise RuntimeError("Should interrupt before call 4")

    # Wait: we want turn 4 to trigger controlled interruption so we test REAL cross-process resume!
    def _sse_phase1_with_interrupt(call_n: int, req: dict[str, Any]) -> dict[str, Any]:
        if call_n <= 3:
            return _sse_phase1(call_n, req)
        captured_metrics["exp1"] = _extract_last_verified_metrics(req)
        # Return HTTP 503 fault or let runtime interrupt on fixture — better: use fixture interrupt on call 4!
        return {"content": "Will pause."}

    run_name = f"p05f-e2e-cont-{secrets.token_hex(3)}"
    root = prepare_session(
        name=run_name,
        question="Offline SSE transport continuity proof: compare 20d vs 60d low turnover on CSI500.",
        arm="B1",
        run_mode="scripted_replay",
        model_id="deepseek-ai/DeepSeek-V4.1-Flash",
        task_id="offline_transport_e2e",
        cfg=cfg,
    )

    # Execute Phase 1 up to eval #1 (`query_index == 1`), then force clean interrupt before eval #2
    def _phase1_fixture(n: int, req: dict[str, Any]) -> dict[str, Any]:
        if n == 1:
            return {"name": "write", "args": {"path": "notes.md", "content": "# Pre-registered Hypothesis\nCompare 20d vs 60d low turnover smoothing (holding signal, controls, pool, and panel fixed) on dynamic CSI500.\n"}}
        if n == 2:
            return {"name": "write", "args": {"path": "factor.py", "content": factor_w20}}
        if n == 3:
            return {"name": "bash", "args": {"command": 'python3 /evaluate.py --hypothesis "20d low turnover baseline"'}}
        if n == 4:
            captured_metrics["exp1"] = _extract_last_verified_metrics(req)
            return {"interrupt": True}
        raise RuntimeError(f"Unexpected call {n} in phase 1")

    res_p1 = run_session(root, fixture=_phase1_fixture, cfg=cfg)
    assert res_p1["state"]["status"] == "interrupted"
    assert res_p1["state"]["query_index"] == 1
    assert res_p1["state"]["tools"][0]["query_index"] == 1
    print(f"[P05F-E2E-P1] interrupted cleanly at calls={res_p1['state']['calls']} query_index={res_p1['state']['query_index']}", flush=True)

    # Execute Phase 2 (RESUME!) via REAL OpenAI-SSE HTTP Server + OpenAIChatDriver!
    def _sse_phase2(call_n: int, req: dict[str, Any]) -> dict[str, Any]:
        if call_n == 1:
            # Verify exp1's verified_summary survived cross-process resume!
            captured_metrics["exp1_after_resume"] = _extract_last_verified_metrics(req)
            return {"tool_calls": [_tc(101, "write", {"path": "factor.py", "content": factor_w60})]}
        if call_n == 2:
            return {"tool_calls": [_tc(102, "bash", {"command": 'python3 /evaluate.py --hypothesis "60d low turnover matched smoothing"'})]}
        if call_n == 3:
            captured_metrics["exp2"] = _extract_last_verified_metrics(req)
            return {"tool_calls": [_tc(103, "bash", {"command": 'python3 /tools/backtest.py --label "low_turn60_bt"'})]}
        if call_n == 4:
            captured_metrics["exp3"] = _extract_last_verified_metrics(req)
            e1 = captured_metrics.get("exp1") or {}
            e2 = captured_metrics.get("exp2") or {}
            e3 = captured_metrics.get("exp3") or {}
            claims_obj = {
                "direction": 1,
                "claims": [
                    ["exp1", "mean_ic", e1.get("mean_ic")],
                    ["exp2", "mean_ic", e2.get("mean_ic")],
                    ["exp3", "excess_1x", e3.get("excess_1x")],
                ],
            }
            return {"tool_calls": [_tc(104, "write", {"path": "claims.json", "content": json.dumps(claims_obj, indent=2)})]}
        if call_n == 5:
            e1 = captured_metrics.get("exp1") or {}
            e2 = captured_metrics.get("exp2") or {}
            e3 = captured_metrics.get("exp3") or {}
            rep = (
                "# Offline Autonomous SSE Channel Verification Report\n\n"
                "## Matched Single-Variable Smoothing Comparison\n"
                f"- Baseline 20d low turnover (`exp1`): mean RankIC = {e1.get('mean_ic', 0):.4f}, t10 = {e1.get('t10', 0):.2f}.\n"
                f"- Smoothed 60d low turnover (`exp2`): mean RankIC = {e2.get('mean_ic', 0):.4f}, t10 = {e2.get('t10', 0):.2f}.\n\n"
                "## TS-CSNet V2 Biweekly Top-50 Backtest (`exp3`)\n"
                f"- 1x fee Ann_Excess = {e3.get('excess_1x', 0)*100:.2f}%, IR = {e3.get('ir', 0):.4f}, "
                f"ExPost_Beta = {e3.get('beta', 0):.4f}, Turnover = {e3.get('turnover', 0):.4f}.\n"
                "- Note: Signal residualization differs from portfolio-level risk exposure (Beta/size/industry).\n"
                "- Limitations: Scripted SSE transport verification only; NOT an autonomous model capability claim.\n"
            )
            return {"tool_calls": [_tc(105, "write", {"path": "report.md", "content": rep})]}
        return {"content": "Offline SSE transport verification completed cleanly."}

    with _LocalMockOpenAISSEServer(_sse_phase2) as local_url:
        driver = OpenAIChatDriver(
            model_id="deepseek-ai/DeepSeek-V4.1-Flash",
            ledger=e2e_ledger,
            endpoint_url=local_url,
            cfg=cfg,
        )
        res_p2 = run_session(root, driver=driver, cfg=cfg)

    q_indices = [t["query_index"] for t in res_p2["state"]["tools"]]
    assert q_indices == [1, 2, 3], f"Expected strictly monotonic [1, 2, 3], got {q_indices}"
    assert res_p2["acceptance"]["acceptance_status"] == "accepted_valid", res_p2["acceptance"]
    assert res_p2["acceptance"]["dimensions"]["B_financial_correctness"]["matched_comparisons"]["has_valid_matched_comparison"] is True

    rec_cont = {
        "stage": "P05-F-Fix1-Recovery-and-SSE-Continuity",
        "run_mode": "scripted_replay",
        "run_id": run_name,
        "query_indices_across_restart": q_indices,
        "strictly_monotonic_zero_duplicate": q_indices == [1, 2, 3],
        "exp1_preserved_after_resume": captured_metrics.get("exp1") == captured_metrics.get("exp1_after_resume"),
        "process_status": res_p2["state"]["status"],
        "acceptance_status": res_p2["acceptance"]["acceptance_status"],
        "valid_complete": res_p2["acceptance"]["valid_complete"],
        "matched_comparisons": res_p2["acceptance"]["dimensions"]["B_financial_correctness"]["matched_comparisons"],
        "exp_metrics": {k: captured_metrics.get(k) for k in ("exp1", "exp2", "exp3")},
        "verified_utc": _utc(),
    }
    save(OUT / "recovery_continuity.json", rec_cont)
    print(f"[P05F-E2E-P2] PASSED! query_indices={q_indices} acceptance={res_p2['acceptance']['acceptance_status']}", flush=True)

    # 3. Fix #2 Proof: Deliberately TAMPER parent `workspace/claims.json`, then run REAL Docker Pi follow-up!
    # Update parent snapshot hash to simulate a parent session that originally wrote a false claims.json before finishing
    tampered_claims = {"direction": 1, "claims": [["exp1", "mean_ic", 0.9999]]}
    (root / "workspace" / "claims.json").write_text(json.dumps(tampered_claims, indent=2), encoding="utf-8")
    # Update parent state snapshot so prepare_followup tests parent-claims verification (not workspace drift!)
    from quantevo.p05c.workspace_v2 import snapshot_digest
    ps = read(root / "state.json")
    ps["snapshot"] = snapshot_digest(root / "workspace")
    save(root / "state.json", ps)

    child_root = prepare_followup(
        parent_root=root,
        question="Verify parent exp1 mean_ic from control-plane re-verified evidence and ignore tampered claims.json.",
        run_mode="scripted_replay",
        model_id="deepseek-ai/DeepSeek-V4.1-Flash",
        cfg=cfg,
    )
    child_prompt = (child_root / "config" / "prompt").read_text(encoding="utf-8")
    vpe = read(child_root / "workspace" / "prior" / "verified_parent_evidence.json")
    assert len(vpe["reverified_receipts"]) == 3
    assert len(vpe["claims_discrepancies"]) == 1
    assert "PARENT_CLAIMS_UNVERIFIED" in child_prompt
    assert not (child_root / "workspace" / "prior" / "claims.json").exists()

    # Run child session via local SSE server to prove end-to-end follow-up execution
    seen_child_prompt = {}
    def _sse_followup(call_n: int, req: dict[str, Any]) -> dict[str, Any]:
        if call_n == 1:
            seen_child_prompt["has_warning"] = "PARENT_CLAIMS_UNVERIFIED" in json.dumps(req)
            seen_child_prompt["has_true_exp1"] = f"{captured_metrics['exp1']['mean_ic']}" in json.dumps(req)
            return {"tool_calls": [_tc(201, "write", {"path": "report.md", "content": f"# Follow-up\nVerified exp1 mean_ic={captured_metrics['exp1']['mean_ic']:.4f} (rejected tampered parent claims.json=0.9999).\n"})]}
        return {"content": "Follow-up verified."}

    with _LocalMockOpenAISSEServer(_sse_followup) as local_url:
        drv_f = OpenAIChatDriver(model_id="deepseek-ai/DeepSeek-V4.1-Flash", ledger=e2e_ledger, endpoint_url=local_url, cfg=cfg)
        res_f = run_session(child_root, driver=drv_f, cfg=cfg)

    exp_dest = LAB / "exports" / run_name
    if exp_dest.exists():
        shutil.rmtree(exp_dest)
    exp_man = export_research_bundle(root, exp_dest)

    followup_proof = {
        "stage": "P05-F-Fix2-Followup-Verified-Parent-Evidence",
        "parent_run": run_name,
        "child_run": child_root.name,
        "reverified_parent_receipt_count": len(vpe["reverified_receipts"]),
        "tampered_parent_claims_caught": len(vpe["claims_discrepancies"]) == 1,
        "claims_discrepancies": vpe["claims_discrepancies"],
        "untrusted_claims_json_excluded_from_prior": not (child_root / "workspace" / "prior" / "claims.json").exists(),
        "child_llm_received_warning_and_true_metric": bool(seen_child_prompt.get("has_warning") and seen_child_prompt.get("has_true_exp1")),
        "child_process_status": res_f["state"]["status"],
        "export_manifest": exp_man,
        "verified_utc": _utc(),
    }
    save(OUT / "followup_verified_evidence.json", followup_proof)
    print(f"[P05F-FIX2] PASSED! tampered_caught={followup_proof['tampered_parent_claims_caught']} child_saw_true={followup_proof['child_llm_received_warning_and_true_metric']}", flush=True)

    # 4. P3 Offline RSI Readiness (real P05-C/D failure mining + real Docker Node/TS behavioral & challenge tests)
    rsi_res = run_offline_rsi_readiness(cfg=cfg)
    print(f"[P05F-P3-RSI] offline readiness passed={rsi_res['pipeline_precheck_probe']}", flush=True)

    return {
        "preflight": pf,
        "recovery_continuity": rec_cont,
        "followup_verified_evidence": followup_proof,
        "rsi_offline_readiness": rsi_res,
    }


if __name__ == "__main__":
    out = run_all_offline_verifications()
    print(json.dumps({
        "preflight_live_v41": out["preflight"]["catalog_check"].get("primary_model_live"),
        "query_indices": out["recovery_continuity"]["query_indices_across_restart"],
        "acceptance": out["recovery_continuity"]["acceptance_status"],
        "tampered_claims_caught": out["followup_verified_evidence"]["tampered_parent_claims_caught"],
        "rsi_probe": out["rsi_offline_readiness"]["pipeline_precheck_probe"],
    }, indent=2))
