"""Desktop service tests. The model upstream is a stub: this checks budget plumbing, not a real model."""
import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from apps.server import quant_engine as engine
from apps.server.desktop import CredentialStore, build_app

TOKEN = "t" * 32
AUTH = {"x-quantevo-token": TOKEN}
MODEL = "deepseek-ai/DeepSeek-V4.1-Flash"
HAS_DATA = engine.wide_cache().is_file()


class Creds:
    def __init__(self, key="sk-test-secret"):
        self.key = key

    def get(self):
        return self.key

    def set(self, k):
        self.key = k

    def delete(self):
        self.key = ""


def make(tmp_path, handler=None, key="sk-test-secret"):
    def default(request):
        sse = ('data: {"choices":[{"delta":{"content":"hi"}}]}\n\n'
               'data: {"choices":[],"usage":{"prompt_tokens":1000,"completion_tokens":500}}\n\ndata: [DONE]\n\n')
        return httpx.Response(200, text=sse, headers={"content-type": "text/event-stream"})
    app = build_app(tmp_path / "中文 目录", TOKEN, upstream_transport=httpx.MockTransport(handler or default), creds=Creds(key))
    return TestClient(app)


def enable(c, cap=1.0):
    assert c.patch("/api/personal-budget", headers=AUTH, json={"enabled": True, "cap_cny": cap}).status_code == 200


def ask(c, text="你好", **extra):
    return c.post("/v1/chat/completions", headers={"Authorization": f"Bearer {TOKEN}"},
                  json={"model": MODEL, "stream": True, "messages": [{"role": "user", "content": text}], **extra})


def test_token_and_host_required(tmp_path):
    c = make(tmp_path)
    assert c.get("/api/health").status_code == 200
    assert c.get("/api/q/settings").status_code == 401
    assert c.get("/api/q/settings", headers={**AUTH, "host": "evil.example"}).status_code == 403


def test_paid_calls_off_by_default(tmp_path):
    r = ask(make(tmp_path))
    assert r.status_code == 402 and "未开启" in r.json()["detail"]


def test_missing_key(tmp_path):
    c = make(tmp_path, key="")
    enable(c)
    assert "API Key" in ask(c).json()["detail"]


def test_charge_settles_from_usage(tmp_path):
    c = make(tmp_path)
    enable(c)
    assert "hi" in ask(c).text
    u = c.get("/api/q/settings", headers=AUTH).json()["usage"]
    assert u["spent_cny"] == pytest.approx((1000 * 2 + 500 * 8) / 1e6, abs=1e-4)
    assert u["calls"] == 1


def test_budget_exhausted_and_daily_cap(tmp_path):
    c = make(tmp_path)
    enable(c, cap=0.25)
    c.patch("/api/q/settings", headers=AUTH, json={"daily_cap_cny": 0.01})
    assert "每日上限" in ask(c).json()["detail"]
    c.patch("/api/q/settings", headers=AUTH, json={"daily_cap_cny": 5, "price_output": 1000})
    assert "预算不足" in ask(c).json()["detail"]


def test_session_cap(tmp_path):
    c = make(tmp_path)
    enable(c, cap=10)
    c.patch("/api/q/settings", headers=AUTH, json={"session_cap_cny": 0.01})
    assert "会话上限" in ask(c).json()["detail"]


def test_auth_error_not_charged_and_network_error(tmp_path):
    c = make(tmp_path, handler=lambda r: httpx.Response(401))
    enable(c)
    r = ask(c)
    assert r.status_code == 401 and "Key" in r.json()["error"]["message"]
    assert c.get("/api/q/settings", headers=AUTH).json()["usage"]["spent_cny"] == 0

    def down(request):
        raise httpx.ConnectError("down", request=request)
    c2 = make(tmp_path / "b", handler=down)
    enable(c2)
    assert ask(c2).status_code == 503
    assert c2.get("/api/q/settings", headers=AUTH).json()["usage"]["spent_cny"] == 0


def test_server_error_charges_reservation_and_crash_keeps_it(tmp_path):
    c = make(tmp_path, handler=lambda r: httpx.Response(500))
    enable(c)
    assert ask(c).status_code == 500
    assert c.get("/api/q/settings", headers=AUTH).json()["usage"]["spent_cny"] > 0


def test_key_never_returned_and_cleared_on_host_change(tmp_path):
    c = make(tmp_path)
    assert "sk-test-secret" not in c.get("/api/q/settings", headers=AUTH).text
    r = c.patch("/api/q/settings", headers=AUTH, json={"base_url": "https://other.example/v1"})
    assert r.json()["has_key"] is False
    assert c.patch("/api/q/settings", headers=AUTH, json={"base_url": "http://x.example"}).status_code == 400


def test_real_credential_manager_roundtrip():
    store = CredentialStore("QuantEvo/test-only")
    store.set("abc-测试")
    try:
        assert store.get() == "abc-测试"
    finally:
        store.delete()
    assert store.get() == ""


@pytest.mark.parametrize("formula", ["__import__('os')", "lag(hfq_close, -1)", "open('x')", "hfq_close.shift(-1)"])
def test_formula_rejects_code_and_lookahead(tmp_path, formula):
    c = make(tmp_path)
    r = c.post("/api/q/evaluate", headers=AUTH, json={"formula": formula})
    assert r.status_code in (400, 503), r.text


@pytest.mark.skipif(not HAS_DATA, reason="local panel absent")
def test_real_factor_end_to_end(tmp_path):
    c = make(tmp_path)
    body = {"formula": "rank(safe_div(amount, rolling_mean(amount, 20)))", "session_id": "s1", "hypothesis": "放量"}
    first = c.post("/api/q/evaluate", headers=AUTH, json=body).json()
    assert first["result"]["metrics"]["days"] > 2000 and first["result"]["data_end"] == "2022-12-30"
    assert first["result"]["series"]["months"][-1] <= "2019-12"
    again = c.post("/api/q/evaluate", headers=AUTH, json={**body, "parent_id": first["id"]}).json()
    assert again["reused_computation"] is True and again["parent_id"] == first["id"]
    leak = c.post("/api/q/leakage-check", headers=AUTH, json=body).json()
    assert leak["prefix_invariant"] is True
    bt = c.post("/api/q/backtest", headers=AUTH, json={**body, "period": "validate"}).json()
    assert bt["result"]["curve"]["end"] <= "2022-12-30"
    for fmt in ("md", "html", "json", "csv", "py"):
        assert c.get(f"/api/q/experiments/{first['id']}/export?format={fmt}", headers=AUTH).status_code == 200
    rep = c.post("/api/q/reports", headers=AUTH, json={"title": "报告", "markdown": "# x", "experiment_ids": [first["id"]]}).json()
    assert c.get(f"/api/q/reports/{rep['id']}", headers=AUTH).json()["markdown"] == "# x"
    assert len(c.get("/api/q/experiments?session_id=s1", headers=AUTH).json()["experiments"]) == 3


def test_archives_still_served(tmp_path):
    c = make(tmp_path)
    runs = c.get("/api/runs", headers=AUTH).json()["runs"]
    assert len(runs) > 5
    assert c.get(f"/api/runs/{runs[0]['id']}", headers=AUTH).status_code == 200
