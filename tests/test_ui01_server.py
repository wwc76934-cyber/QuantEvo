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


def test_ui02_compare_and_unified_code_diff():
    with tempfile.TemporaryDirectory() as td:
        client = _make_client(td)
        res = client.post("/api/compare", json={"run_ids": ["p05k:h1-e1", "p05o:trend-c"]})
        assert res.status_code == 200
        data = res.json()
        assert len(data["runs"]) == 2
        assert len(data["metric_rows"]) >= 6
        assert len(data["period_overlay"]["series"]) == 2
        assert data["code_diff"] is not None
        assert data["code_diff"]["identical"] is False
        assert data["code_diff"]["added_lines"] > 0
        assert any(ln.startswith("@@") for ln in data["code_diff"]["unified_lines"])


def test_ui02_attachments_csv_schema_and_python_parser():
    import base64

    with tempfile.TemporaryDirectory() as td:
        client = _make_client(td)
        csv_raw = b"trade_date,code,close,volume\n2024-01-02,000001.SZ,10.5,12000\n2024-01-03,000001.SZ,10.8,15000\n"
        up = client.post(
            "/api/attachments",
            json={"filename": "sample_panel.csv", "content_b64": base64.b64encode(csv_raw).decode("ascii")},
        )
        assert up.status_code == 200
        att = up.json()["attachment"]
        assert att["analysis"]["kind"] == "csv_dataset"
        assert att["analysis"]["rows"] == 2
        assert att["analysis"]["cols"] == 4
        assert att["analysis"]["date_range"] == ["2024-01-02", "2024-01-03"]
        # Ensure raw security row text is NOT echoed in analysis summary
        assert "000001.SZ" not in str(att["analysis"])

        py_raw = b"def compute(d):\n    return d['hfq_close'].pct_change(5)\n"
        up2 = client.post(
            "/api/attachments",
            json={"filename": "proto_factor.py", "content_b64": base64.b64encode(py_raw).decode("ascii")},
        )
        assert up2.status_code == 200
        assert up2.json()["attachment"]["analysis"]["syntax_ok"] is True
        assert "compute" in up2.json()["attachment"]["analysis"]["functions"]

        # Reject disallowed extension
        bad = client.post(
            "/api/attachments",
            json={"filename": "evil.exe", "content_b64": base64.b64encode(b"MZ").decode("ascii")},
        )
        assert bad.status_code == 400

        dl = client.delete(f"/api/attachments/{att['id']}")
        assert dl.status_code == 200


def test_ui02_isolated_personal_budget_and_live_pause_resume_lifecycle():
    import sys
    import time

    worker_script = (
        "import json, pathlib, sys, time\n"
        "rd = pathlib.Path(sys.argv[1])\n"
        "resume = '--resume' in sys.argv\n"
        "ev = rd / 'events.jsonl'\n"
        "def log(title):\n"
        "    with ev.open('a', encoding='utf-8') as f:\n"
        "        f.write(json.dumps({'id': f'ev-{time.time_ns()}', 'step': 2, 'title': title, 'tool': 'test_worker', 'status': 'ok', 'seconds': 0.1, 'tokens': None, 'cost_cny': 0.0, 'summary': title, 'experiments': [], 'detail': {}}, ensure_ascii=False) + '\\n')\n"
        "if not resume:\n"
        "    log('阶段一：等待暂停测试')\n"
        "    for _ in range(40):\n"
        "        if (rd / 'pause').exists():\n"
        "            st = json.loads((rd / 'state.json').read_text(encoding='utf-8'))\n"
        "            st['status'] = 'paused'; st['calls'] = 1\n"
        "            (rd / 'state.json').write_text(json.dumps(st), encoding='utf-8')\n"
        "            sys.exit(0)\n"
        "        time.sleep(0.05)\n"
        "else:\n"
        "    log('阶段二：已从检查点恢复并完成')\n"
        "    st = json.loads((rd / 'state.json').read_text(encoding='utf-8'))\n"
        "    st['status'] = 'completed'; st['calls'] = 2\n"
        "    (rd / 'state.json').write_text(json.dumps(st), encoding='utf-8')\n"
        "    (rd / 'report.md').write_text('# 测试完成报告\\n\\n零费用本地流程验证通过。\\n', encoding='utf-8')\n"
    )

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        script_path = td_path / "mock_personal_worker.py"
        script_path.write_text(worker_script, encoding="utf-8")

        def _cmd(run_dir: Path, resume: bool) -> list[str]:
            cmd = [sys.executable, str(script_path), str(run_dir)]
            if resume:
                cmd.append("--resume")
            return cmd

        app = create_app(
            repo_root=REPO_ROOT,
            data_dir=td_path,
            worker_cmd_builder=_cmd,
            bypass_live_env_checks_for_test=True,
        )
        client = TestClient(app)

        # Enable isolated personal budget (never touches .lab/p05o)
        pb = client.patch("/api/personal-budget", json={"enabled": True, "cap_cny": 5.0, "per_run_default_cny": 1.0})
        assert pb.status_code == 200
        assert pb.json()["personal_budget"]["enabled"] is True
        assert pb.json()["personal_budget"]["isolated_from_p05o"] is True

        # Launch isolated personal run
        launch = client.post(
            "/api/research",
            json={
                "question": "本地零费用验证个人隔离运行、暂停与恢复链路",
                "mode": "semi-open",
                "harness": "O",
                "budget_cny": 1.0,
                "launch_mode": "live",
                "confirm_budget_awareness": True,
            },
        )
        assert launch.status_code == 200
        payload = launch.json()
        assert payload["launched"] is True
        rid = payload["run"]["id"]
        assert rid.startswith("personal:")

        # Pause gracefully via sentinel
        time.sleep(0.15)
        p_res = client.post(f"/api/runs/{rid}/pause")
        assert p_res.status_code == 200
        assert p_res.json()["paused"] is True

        # Wait until worker writes paused checkpoint
        for _ in range(30):
            det = client.get(f"/api/runs/{rid}").json()
            if det["status_raw"] == "paused":
                break
            time.sleep(0.05)
        assert det["status_raw"] == "paused"

        # Resume from checkpoint and verify completion + live SSE output
        r_res = client.post(f"/api/runs/{rid}/resume")
        assert r_res.status_code == 200
        assert r_res.json()["resumed"] is True

        for _ in range(30):
            det2 = client.get(f"/api/runs/{rid}").json()
            if det2["status_raw"] == "completed":
                break
            time.sleep(0.05)
        assert det2["status_raw"] == "completed"
        assert det2["has_report"] is True
        assert det2["calls"] == 2

        sse = client.get(f"/api/runs/{rid}/events")
        assert sse.status_code == 200
        assert "event: step" in sse.text
        assert "event: complete" in sse.text

        # Daily NAV cache endpoint responds cleanly
        nav_chk = client.get("/api/runs/p05k:h1-e1/nav")
        assert nav_chk.status_code == 200
        assert nav_chk.json()["run_id"] == "p05k:h1-e1"
