"""P05-G Autonomous OpenAI-SSE Driver & Minimal Connectivity Probe (Section 3.4 & 4.1).

Upgrades over P05-F:
- Uses `is_strict_loopback_endpoint()` (strict `urlparse` + `ipaddress` check — no prefix spoofing!).
- Calls `verify_model_available_in_catalog()` fail-closed before cloud dispatch!
- Uses `SharedBillingLedgerG` (single shared DB + breaker across probe, pilot, research, resume, follow, proposer!).
- Detects stream truncation (missing `[DONE]`), partial usage, missing/mismatched model identity,
  and trips permanent breaker on overshoot or identity downgrade!
"""
from __future__ import annotations

import json
import time
from typing import Any
import urllib.error
import urllib.request

from quantevo.secrets import load_llm_secret

from . import OUT, load_cfg, save, validate_model_policy
from .billing import (
    SharedBillingLedgerG,
    UnlockPolicyG,
    is_strict_loopback_endpoint,
    preflight_check_g,
    verify_model_available_in_catalog,
)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, f"Redirect forbidden: {newurl}", headers, fp)


class OpenAIChatDriverG:
    """Host-side unattended OpenAI-SSE driver bound to SharedBillingLedgerG."""

    def __init__(
        self,
        *,
        model_id: str,
        ledger: SharedBillingLedgerG,
        unlock_policy: UnlockPolicyG | None = None,
        endpoint_url: str | None = None,
        api_key: str | None = None,
        temperature: float = 0.4,
        max_tokens: int = 4096,
        timeout_s: float = 120.0,
        role: str = "research",
        catalog_fn=None,
        cfg: dict[str, Any] | None = None,
    ):
        self.cfg = cfg or load_cfg()
        self.model_id = model_id
        self.ledger = ledger
        self.temperature = float(temperature)
        self.max_tokens = int(max_tokens)
        self.timeout_s = float(timeout_s)
        self.role = role

        if endpoint_url:
            if not is_strict_loopback_endpoint(endpoint_url):
                raise PermissionError(f"Non-loopback custom endpoint rejected fail-closed: {endpoint_url!r}")
            self.is_local_http = True
            self.base_url = endpoint_url.rstrip("/")
            self.api_key = api_key or "local-offline"
        else:
            self.is_local_http = False
            validate_model_policy(model_id, cfg=self.cfg)
            pf = preflight_check_g(policy=unlock_policy, check_catalog=True, catalog_fn=catalog_fn, cfg=self.cfg)
            if not pf["ready_for_paid_cloud_run"]:
                raise PermissionError("Paid cloud run blocked by P05-G preflight: " + ", ".join(b["code"] for b in pf["blockers"]))
            verify_model_available_in_catalog(model_id, catalog_fn=catalog_fn, cfg=self.cfg)
            sec = load_llm_secret()
            self.base_url = sec["LLM_BASE_URL"].rstrip("/")
            if self.base_url != self.cfg["billing"]["provider_base_url"].rstrip("/"):
                raise PermissionError(f"Unexpected cloud base URL: {self.base_url}")
            self.api_key = api_key or sec["LLM_API_KEY"]

    def complete(
        self,
        *,
        run_id: str,
        chain_id: str,
        attempt_index: int,
        sanitized_request: dict[str, Any],
        per_chain_cap_override_micro: int | None = None,
    ) -> dict[str, Any]:
        pricing = (self.cfg.get("billing", {}).get("model_pricing_cny_per_mtok") or {}).get(self.model_id, {})
        payload: dict[str, Any] = {
            "model": self.model_id,
            "messages": sanitized_request["messages"],
            "temperature": self.temperature,
            "max_tokens": min(int(sanitized_request.get("max_tokens") or self.max_tokens), self.max_tokens),
            "stream": True,
            "stream_options": {"include_usage": True},
        }
        if sanitized_request.get("tools"):
            payload["tools"] = sanitized_request["tools"]
        if not self.is_local_http and pricing.get("enable_thinking") is False:
            payload["enable_thinking"] = bool(self.cfg.get("p05p_thinking",False))
            if self.role == "n_design" and self.cfg.get("p05o_diagnostic_thinking") and run_id == "o-short-thinking":
                payload["enable_thinking"] = True

        resv = self.ledger.reserve(
            run_id=run_id,
            chain_id=chain_id,
            attempt_index=attempt_index,
            model_id=self.model_id,
            payload=payload,
            role=self.role,
            is_free_local=self.is_local_http,
            per_chain_cap_override_micro=per_chain_cap_override_micro,
        )

        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
        )
        t0 = time.monotonic()
        content_parts: list[str] = []
        tc_map: dict[int, dict[str, Any]] = {}
        usage: dict[str, Any] = {}
        observed_models: set[str] = set()
        saw_done = False
        status = "ok"
        note = ""

        try:
            opener = urllib.request.build_opener(_NoRedirect)
            with opener.open(req, timeout=self.timeout_s) as resp:
                for raw_line in resp:
                    if time.monotonic() - t0 > self.timeout_s + 20.0:
                        status = "timeout"
                        note = "stream_wall_exceeded"
                        break
                    if not raw_line.startswith(b"data:"):
                        continue
                    data_str = raw_line[5:].strip().decode("utf-8", errors="replace")
                    if not data_str:
                        continue
                    if data_str == "[DONE]":
                        saw_done = True
                        continue
                    chunk = json.loads(data_str)
                    if chunk.get("model"):
                        observed_models.add(str(chunk["model"]))
                    if chunk.get("usage"):
                        usage = chunk["usage"]
                    for ch in chunk.get("choices", []):
                        delta = ch.get("delta") or {}
                        if delta.get("content"):
                            content_parts.append(str(delta["content"]))
                        for tc in delta.get("tool_calls") or []:
                            idx = int(tc.get("index", 0))
                            slot = tc_map.setdefault(
                                idx,
                                {"id": tc.get("id") or f"call_{attempt_index}_{idx}", "type": "function", "function": {"name": "", "arguments": ""}},
                            )
                            if tc.get("id"):
                                slot["id"] = tc["id"]
                            fn = tc.get("function") or {}
                            if fn.get("name"):
                                slot["function"]["name"] += str(fn["name"])
                            if fn.get("arguments"):
                                slot["function"]["arguments"] += str(fn["arguments"])
            if status == "ok" and not saw_done:
                status = "stream_truncated"
                note = "missing_sse_done_sentinel"
        except urllib.error.HTTPError as exc:
            status = f"http_{exc.code}"
            note = str(exc)
            settlement = self.ledger.settle(
                run_id=run_id,
                attempt_index=attempt_index,
                model_id=self.model_id,
                usage=None,
                observed_models=sorted(observed_models),
                status=status,
                is_free_local=self.is_local_http,
                note=note,
            )
            return {"fault": exc.code, "model_wait_s": round(time.monotonic() - t0, 3), "settlement": settlement, "reservation": resv}
        except (TimeoutError, OSError, ValueError) as exc:
            status = "timeout" if isinstance(exc, TimeoutError) else "transport_error"
            note = f"{type(exc).__name__}: {exc}"
            settlement = self.ledger.settle(
                run_id=run_id,
                attempt_index=attempt_index,
                model_id=self.model_id,
                usage=None,
                observed_models=sorted(observed_models),
                status=status,
                is_free_local=self.is_local_http,
                note=note,
            )
            return {"fault": 504, "model_wait_s": round(time.monotonic() - t0, 3), "settlement": settlement, "reservation": resv}

        settlement = self.ledger.settle(
            run_id=run_id,
            attempt_index=attempt_index,
            model_id=self.model_id,
            usage=usage if status == "ok" else None,
            observed_models=sorted(observed_models),
            status=status,
            is_free_local=self.is_local_http,
            note=note,
        )
        if settlement["breaker_tripped"]:
            raise PermissionError(f"Shared billing circuit breaker tripped: {settlement['trip_reason']}")
        if status != "ok":
            return {"fault": 502, "model_wait_s": round(time.monotonic() - t0, 3), "settlement": settlement, "reservation": resv}

        return {
            "model": self.model_id,
            "content": "".join(content_parts),
            "tool_calls": [tc_map[k] for k in sorted(tc_map)],
            "usage": usage,
            "observed_models": sorted(observed_models),
            "model_wait_s": round(time.monotonic() - t0, 3),
            "reservation": resv,
            "settlement": settlement,
        }


def run_connectivity_probe(
    *,
    policy: UnlockPolicyG,
    ledger: SharedBillingLedgerG,
    cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Minimal 1-call protocol connectivity check on DeepSeek-V4.1-Flash (streaming + tool calling + non-thinking + billing)."""
    c = cfg or load_cfg()
    model_id = c["billing"]["primary_model"]
    drv = OpenAIChatDriverG(
        model_id=model_id,
        ledger=ledger,
        unlock_policy=policy,
        temperature=0.0,
        max_tokens=256,
        role="connectivity_probe",
        cfg=c,
    )
    probe_req = {
        "messages": [
            {"role": "system", "content": "You are a protocol connectivity probe. Call the `echo_ok` tool once with status='ready'."},
            {"role": "user", "content": "Run connectivity check now."},
        ],
        "tools": [{
            "type": "function",
            "function": {
                "name": "echo_ok",
                "description": "Confirm tool calling works.",
                "parameters": {"type": "object", "properties": {"status": {"type": "string"}}, "required": ["status"]},
            },
        }],
        "max_tokens": 256,
    }
    res = drv.complete(
        run_id="p05g-connectivity-probe",
        chain_id="p05g-connectivity-probe",
        attempt_index=1,
        sanitized_request=probe_req,
        per_chain_cap_override_micro=200_000,  # <= 0.20 CNY
    )
    rt = int(((res.get("usage") or {}).get("completion_tokens_details") or {}).get("reasoning_tokens") or 0)
    out = {
        "stage": "P05-G-Connectivity-Probe",
        "model_requested": model_id,
        "observed_models": res.get("observed_models"),
        "tool_calls_received": len(res.get("tool_calls") or []),
        "tool_call_names": [tc["function"]["name"] for tc in (res.get("tool_calls") or [])],
        "reasoning_tokens": rt,
        "usage": res.get("usage"),
        "model_wait_s": res.get("model_wait_s"),
        "settlement": res.get("settlement"),
        "probe_passed": (
            res.get("observed_models") == [model_id]
            and len(res.get("tool_calls") or []) >= 1
            and (res.get("settlement") or {}).get("state") == "settled"
        ),
        "shared_ledger": ledger.summary(),
    }
    save(OUT / "connectivity_probe.json", out)
    return out
