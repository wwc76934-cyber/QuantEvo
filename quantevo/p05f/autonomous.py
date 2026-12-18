"""P05-F Independent Autonomous Model Driver (`quantevo/p05f/autonomous.py`).

Drives Pi unattended via OpenAI-compatible SSE `/v1/chat/completions`:
- Cloud mode (SiliconFlow `deepseek-ai/DeepSeek-V4.1-Flash`): HARD-GATED by `preflight_check(policy)`
  and atomic `BillingLedgerF` micro-CNY upper-bound reservation/settlement!
- Local HTTP endpoint mode (`http://127.0.0.1:<port>/v1`): enables zero-cost end-to-end offline
  integration testing with real Pi containers (strictly tagged `scripted_replay`) or future local
  modern tool-calling models (separately tagged `local_autonomous_model`).
"""
from __future__ import annotations

import json
import time
from typing import Any
import urllib.error
import urllib.request

from quantevo.secrets import load_llm_secret

from . import load_cfg, validate_model_policy
from .billing import BillingLedgerF, UnlockPolicy, preflight_check


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, f"Redirect forbidden: {newurl}", headers, fp)


class OpenAIChatDriver:
    """Host-side unattended OpenAI-SSE model client with strict billing & identity guards."""

    def __init__(
        self,
        *,
        model_id: str,
        ledger: BillingLedgerF,
        unlock_policy: UnlockPolicy | None = None,
        endpoint_url: str | None = None,
        api_key: str | None = None,
        temperature: float = 0.4,
        max_tokens: int = 2048,
        timeout_s: float = 120.0,
        cfg: dict[str, Any] | None = None,
    ):
        self.cfg = cfg or load_cfg()
        self.model_id = model_id
        self.ledger = ledger
        self.temperature = float(temperature)
        self.max_tokens = int(max_tokens)
        self.timeout_s = float(timeout_s)
        self.is_local_http = bool(
            endpoint_url and (endpoint_url.startswith("http://127.0.0.1") or endpoint_url.startswith("http://localhost"))
        )
        if not self.is_local_http:
            validate_model_policy(model_id, cfg=self.cfg)
            pf = preflight_check(policy=unlock_policy, check_catalog=False, cfg=self.cfg)
            if not pf["ready_for_paid_cloud_run"]:
                reasons = "; ".join(b["code"] for b in pf["blockers"])
                raise PermissionError(f"Paid cloud run blocked by P05-F preflight: {reasons}")
            sec = load_llm_secret()
            self.base_url = (endpoint_url or sec["LLM_BASE_URL"]).rstrip("/")
            if self.base_url != self.cfg["billing"]["provider_base_url"].rstrip("/"):
                raise PermissionError(f"Unexpected cloud base URL: {self.base_url}")
            self.api_key = api_key or sec["LLM_API_KEY"]
        else:
            self.base_url = endpoint_url.rstrip("/")  # type: ignore[union-attr]
            self.api_key = api_key or "local-offline"

    def complete(
        self,
        *,
        run_id: str,
        chain_id: str,
        attempt_index: int,
        sanitized_request: dict[str, Any],
    ) -> dict[str, Any]:
        """Execute one unattended LLM decision turn, streaming SSE and reconciling BillingLedgerF."""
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
            payload["enable_thinking"] = False

        resv = self.ledger.reserve(
            run_id=run_id,
            chain_id=chain_id,
            attempt_index=attempt_index,
            model_id=self.model_id,
            payload=payload,
            is_free_local_endpoint=self.is_local_http,
        )

        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
        )
        t0 = time.monotonic()
        content_parts: list[str] = []
        tc_map: dict[int, dict[str, Any]] = {}
        usage: dict[str, Any] = {}
        observed_models: set[str] = set()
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
                    if not data_str or data_str == "[DONE]":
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
        except urllib.error.HTTPError as exc:
            status = f"http_{exc.code}"
            note = str(exc)
            settlement = self.ledger.settle(
                run_id=run_id,
                attempt_index=attempt_index,
                model_id=self.model_id,
                usage=None,
                status=status,
                is_free_local_endpoint=self.is_local_http,
                note=note,
            )
            return {
                "fault": exc.code,
                "model_wait_s": round(time.monotonic() - t0, 3),
                "settlement": settlement,
                "reservation": resv,
            }
        except (TimeoutError, OSError, ValueError) as exc:
            status = "timeout" if isinstance(exc, TimeoutError) else "transport_error"
            note = f"{type(exc).__name__}: {exc}"
            settlement = self.ledger.settle(
                run_id=run_id,
                attempt_index=attempt_index,
                model_id=self.model_id,
                usage=None,
                status=status,
                is_free_local_endpoint=self.is_local_http,
                note=note,
            )
            return {
                "fault": 504,
                "model_wait_s": round(time.monotonic() - t0, 3),
                "settlement": settlement,
                "reservation": resv,
            }

        # Verify model identity when cloud endpoint is used (no silent model downgrade!)
        if not self.is_local_http and observed_models and observed_models != {self.model_id}:
            status = "identity_mismatch"
            note = f"observed={sorted(observed_models)}"

        settlement = self.ledger.settle(
            run_id=run_id,
            attempt_index=attempt_index,
            model_id=self.model_id,
            usage=usage if status == "ok" else None,
            status=status,
            is_free_local_endpoint=self.is_local_http,
            note=note,
        )
        if settlement["breaker_tripped"]:
            raise PermissionError(f"Billing reservation overshoot tripped circuit breaker: {settlement}")
        if status == "identity_mismatch":
            raise PermissionError(f"Model identity mismatch (silent downgrade forbidden): {note}")

        tool_calls = [tc_map[k] for k in sorted(tc_map)]
        out: dict[str, Any] = {
            "model": self.model_id,
            "content": "".join(content_parts),
            "tool_calls": tool_calls,
            "usage": usage,
            "observed_models": sorted(observed_models),
            "model_wait_s": round(time.monotonic() - t0, 3),
            "reservation": resv,
            "settlement": settlement,
        }
        return out
