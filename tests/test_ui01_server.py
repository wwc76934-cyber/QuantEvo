"""Backend API & Archive Adapter tests for QuantEvo Product UI-01."""
from __future__ import annotations

from pathlib import Path
import tempfile

from fastapi.testclient import TestClient

from apps.server.main import create_app

REPO_ROOT = Path(__file__).resolve().parents[1]


def _make_client(td: str) -> TestClient:
    app = create_app(repo_root=REPO_ROOT, data_dir=Path(td))
    return TestClient(app)


def test_health_and_capabilities_never_leak_secrets():
    with tempfile.TemporaryDirectory() as td:
        client = _make_client(td)
        h = client.get("/api/health")
        assert h.status_code == 200
        assert h.json()["loopback_only"] is True

        c = client.get("/api/capabilities")
        assert c.status_code == 200
        data = c.json()
        blob = c.text.lower()
        assert "sk-" not in blob
        assert "llm_api_key=" not in blob
        assert data["p05o_isolation"]["isolated"] is True
        assert data["paid_execution_enabled"] is False
        assert data["models"][0]["id"] == "deepseek-ai/DeepSeek-V4.1-Flash"
        assert all("v3.2" not in m["id"].lower() for m in data["models"])


def test_real_historical_archives_preserve_honest_statuses():
    with tempfile.TemporaryDirectory() as td:
        client = _make_client(td)
        r = client.get("/api/runs")
        assert r.status_code == 200
        payload = r.json()
        assert payload["total"] >= 20
        by_id = {x["id"]: x for x in payload["runs"]}

        # Mandatory featured historical studies from Section 9
        assert "p05k:h1-e1" in by_id
        assert by_id["p05k:h1-e1"]["status_info"]["code"] == "validated_rejected"
        assert by_id["p05k:h1-e1"]["valid_complete"] is True
        assert by_id["p05k:h1-e1"]["verdict"] == "rejects"

        assert "p05m:shares-m" in by_id
        assert by_id["p05m:shares-m"]["status_info"]["code"] == "audit_vetoed"
        assert by_id["p05m:shares-m"]["valid_complete"] is False

        assert "p05n:risk-n" in by_id
        assert by_id["p05n:risk-n"]["status_info"]["code"] == "computed_pending_review"

        assert "p05n:risk-m" in by_id
        assert by_id["p05n:risk-m"]["status_info"]["code"] == "report_failed_exhausted"

        assert "p05n:activity-t" in by_id
        assert by_id["p05n:activity-t"]["status_info"]["code"] == "computed_pending_review"

        assert "p05o:trend-c" in by_id
        assert by_id["p05o:trend-c"]["status_info"]["code"] == "review_failed"


def test_run_detail_charts_code_events_ask_and_export():
    with tempfile.TemporaryDirectory() as td:
        client = _make_client(td)
        det = client.get("/api/runs/p05k:h1-e1")
        assert det.status_code == 200
        d = det.json()
        assert d["charts"]["has_daily_nav"] is False
        assert d["charts"]["period_ic"] is not None
        assert d["charts"]["cost_scenarios"] is not None
        assert len(d["code_files"]) >= 2
        assert len(d["events"]) >= 2
        assert d["report_md"] and len(d["report_md"]) > 500

        # SSE stream emits real events cleanly
        ev = client.get("/api/runs/p05o:trend-c/events")
        assert ev.status_code == 200
        assert "event: step" in ev.text
        assert "event: complete" in ev.text

        # Real signed-evidence ask (not fake LLM chat)
        ask = client.post("/api/runs/p05k:h1-e1/ask", json={"question": "交易成本和回测表现如何？"})
        assert ask.status_code == 200
        ad = ask.json()
        assert "exp3" in ad["evidence"]
        assert "签名证据" in ad["scope"]
        assert "-9.69%" in ad["answer_markdown"]
        assert "22.7" in ad["answer_markdown"]
        assert d["charts"]["period_ic"]["categories"][0] == "全期"

        # Export markdown without mutating archive
        exp = client.post("/api/runs/p05k:h1-e1/export", json={"format": "markdown"})
        assert exp.status_code == 200
        assert len(exp.text) > 500


def test_session_crud_soft_delete_and_fail_closed_paid_launch():
    with tempfile.TemporaryDirectory() as td:
        client = _make_client(td)
        # Create draft via /api/research
        res = client.post("/api/research", json={
            "question": "中证500中成交量突然放大但价格未明显上涨的股票未来一周是否有超额收益？",
            "mode": "semi-open",
            "harness": "O",
            "budget_cny": 1.0,
            "launch_mode": "draft",
        })
        assert res.status_code == 200
        sid = res.json()["session"]["id"]

        # Rename & star
        upd = client.patch(f"/api/sessions/{sid}", json={"title": "放量滞涨检验", "starred": True})
        assert upd.status_code == 200
        assert upd.json()["session"]["starred"] is True

        # Soft-delete UI session does not affect archive
        dl = client.delete(f"/api/sessions/{sid}")
        assert dl.status_code == 200
        assert dl.json()["deleted"] is True
        assert client.get("/api/runs/p05k:h1-e1").status_code == 200

        # Live paid launch blocked fail-closed by default (protects P05-O budget)
        live = client.post("/api/research", json={
            "question": "中证500低波因子检验",
            "mode": "semi-open",
            "harness": "O",
            "budget_cny": 1.0,
            "launch_mode": "live",
            "confirm_budget_awareness": True,
        })
        assert live.status_code == 403
        assert live.json()["launched"] is False
