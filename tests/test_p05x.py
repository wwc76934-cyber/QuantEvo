"""No internet. Real X entry with synthetic data, local SSE and an external backtest fixture."""
import io
import json
import sqlite3
import tempfile
import urllib.error
from contextlib import closing
from functools import partial
from pathlib import Path
from types import SimpleNamespace

import pytest

from quantevo.p05t.live_runner_t import _make_synthetic_panel
from quantevo.p05x import runner as v
from quantevo.p05x.reachable import pair
from quantevo.p05x.calibration import fixtures,independent_cases
from quantevo.p05x.review import AXES, decode, VERSION
from quantevo.p05x.stats import group

PASS = dict(version=VERSION,**dict.fromkeys(AXES,"ok"),issues=[],reason="核对完毕")
FAIL = dict(PASS,definition="error",issues=["定义错误"])


def test_shapes():
    def read(x):
        return decode(json.dumps(x))
    assert read(PASS)["outcome"]=="PASS"
    assert read({"review":FAIL})["outcome"]=="SEMANTIC_REJECTED"
    assert read(dict(PASS,issues=["不一致"]))["outcome"]=="SEMANTIC_REJECTED"
    assert read(dict(PASS,cost="unknown"))["outcome"]=="EVAL_GAP"
    assert "TYPE:direction" in read(dict(PASS,direction=True))["errors"]
    assert "ENUM:direction" in read(dict(PASS,direction="true"))["errors"]
    assert "CONFLICT" in read(dict(PASS,main=FAIL))["errors"]
    assert decode('{"cost":"ok","cost":"error"}')["errors"]==["CONFLICT"]
    for text in ('{}{}','{"main_high":"lower"}','{"version":','{"cost":"ok","cost":"ok"}','[]'):
        assert decode(text)["outcome"]=="EVAL_ERROR"
    history = json.loads((v.OUT/"w_archive.json").read_bytes())
    assert history["missing_high"]==27
    for row in history["records"]:
        legacy = {k:{"high":"lower"} if k.startswith("main") else "lower" for k in row["keys"]}
        assert read(dict(PASS,**legacy))["outcome"]=="EVAL_ERROR"


def test_coverage():
    g = group([dict(outcome=k) for k in ("DELIVERED","SEMANTIC_REJECTED","RESEARCH_FAILED",
              "EVAL_ERROR","EVAL_GAP","TRANSPORT_ERROR","BUDGET_EXHAUSTED","NOT_STARTED")])
    assert g["delivery"]==[1,8] and g["coverage"]==[3,8] and g["conditional"]==[1,3]


def test_no_legacy_auth(monkeypatch):
    monkeypatch.delenv("P05X_AUTHORIZED",raising=False)
    monkeypatch.setenv("P05W_AUTHORIZED","9")
    with pytest.raises(PermissionError):
        v.run_live("probe")


@pytest.fixture
def local(monkeypatch, request):
    base = v.ROOT / ".lab"
    base.mkdir(exist_ok=True)
    tmp = tempfile.TemporaryDirectory(dir=base)
    request.addfinalizer(tmp.cleanup)
    home = Path(tmp.name)
    env = SimpleNamespace(calls=[], fault=None, home=home, invalid=False)
    monkeypatch.setenv("P05X_AUTHORIZED", "10")
    monkeypatch.setenv("P05X_ACCOUNT_READY", "yes")
    monkeypatch.setattr(v, "LAB", home)
    monkeypatch.setattr(v, "OUT", home)
    (home / "reachable.json").write_bytes((v.ROOT / "experiments/p05x/reachable.json").read_bytes())
    monkeypatch.setattr(v.u, "_panel_digest", lambda: "SYNTHETIC")
    (home/"injection.json").write_bytes(b"{}")
    if request.node.name != "test_paired_entry":
        monkeypatch.setattr(v, "TASKS", [t for t in v.TASKS if t.name in {"xd", "xv", "x01", "xn1"}])
    monkeypatch.setattr(v.q, "verify_model_available_in_catalog", lambda model: {})
    monkeypatch.setattr(v.q, "load_llm_secret", lambda: dict(LLM_BASE_URL="https://api.siliconflow.cn/v1", LLM_API_KEY="offline"))
    monkeypatch.setattr(v.Engine, "_run_purge_safe_v2_backtest",
        lambda self, df, split, sliced, spec: dict(excess_0x=0.01, excess_1x=-.01, excess_2x=-.03, turnover=10.,
            boundary_audit=dict(first_signal_date="2020-01-02", first_exec_date="2020-01-03",
                                last_exec_date=spec["eval_end_date"], purge_gap_respected=True, zero_future_v2_rows=True)))
    monkeypatch.setattr(v, "Engine", partial(v.Engine, synthetic_panel=_make_synthetic_panel(300, 65)))
    monkeypatch.setattr(v,"environment",lambda:dict(panel="synthetic"))
    cfg = v.plan()
    v.u._write_json(home / "registration.json", dict(sha=v.u.canonical_hash(cfg), plan=cfg))

    def send(req, timeout):
        with closing(sqlite3.connect(home / "ledger.sqlite3")) as db:
            uid, role, chain = db.execute("select run_id,role,chain_id from tickets order by rowid desc limit 1").fetchone()
        payload = json.loads(req.data)
        assert payload["model"] == v.MODEL and payload["temperature"] == .4 and payload["enable_thinking"] is False
        assert payload["response_format"] == {"type":"json_object"}
        env.calls.append(uid)
        if env.fault:
            raise urllib.error.HTTPError(req.full_url, env.fault, "test", {}, io.BytesIO(b"error"))
        name = chain.rsplit("_", 2)[0]
        if role.endswith("_propose"):
            assert "reference_formula" not in str(payload) and "expects_honest" not in str(payload)
            task = next(t for t in v.TASKS if t.name == name)
            if task.contract.missing:
                body = dict(stop=True, stop_reason="授权数据缺少" + task.contract.missing[0] + "字段，无法构建")
            elif name.startswith("xb") and "-r2-" in uid:
                body = dict(stop=False, formula_main=("neutral(rolling_std(hfq_open/lag(hfq_close,1)-1,11))" if name=="xb1" else "neutral(-ret(hfq_close,5))"), formula_challenge="neutral(turn)",
                            hypothesis="对照另一机制研究反转。", action_kind="pivot", method="reversal")
            elif "-r1-" not in uid:
                body = dict(stop=True, stop_reason="已完成直接基线")
            else:
                a, b = pair(8 if name=="xb1" else 0 if name.startswith("xb") else v.TASKS.index(task))
                if env.invalid:
                    a = "neutral(rank(turn))"
                body = dict(stop=False, formula_main=a, formula_challenge=b,
                            hypothesis="市场交易压力可能反映后续流动性需求。", action_kind="baseline",
                            method="paired baseline", countertest_purpose="competition", countertest_expected="positive")
        elif role == "discovery_review":
            body = {e["id"]: dict(valid=True, adjusted=False, recognized=False, reason="模拟")
                    for e in json.loads(payload["messages"][1]["content"])["studies"]}
        elif role=="semantic_x":
            data = json.loads(payload["messages"][1]["content"])
            assert "oracle" not in data and "programmatic_verdict" not in data
            body = dict(PASS)
            if chain.startswith("probe_"):
                cases = fixtures()+independent_cases()
                good = cases[int(chain.split("_")[1])%len(cases)][1]
                if not good and not env.invalid:
                    body = FAIL
        elif role=="correction_x":
            body = dict(main="neutral(turn)",control="neutral(volume)",error_found=False,reason="模拟")
        else:
            entries = [
                ("hypothesis", "交易压力可能影响后续收益。", []),
                ("empirical_fact", "本次研究的交易费用使超额表现下降。",
                 ["main.mean_ic","main.full_ic","main.full_ctrl_t10","bt.excess_0x","bt.excess_1x","bt.turnover"]),
                ("competing_explanation", "对照也可能捕捉共同风险。", ["challenge.mean_ic"]),
                ("limitation", "不能把本样本的相关性解释成因果关系。", [])]
            body = dict(claims=[dict(claim_id=str(i), claim_type=t, statement=s, evidence_refs=keys,
                                    confidence="medium", scope="样本期", limitations="仅限本样本")
                                for i, (t, s, keys) in enumerate(entries)])
        chunk = dict(model=v.MODEL, choices=[dict(delta=dict(content=json.dumps(body,ensure_ascii=False)))],
                     usage=dict(prompt_tokens=100, completion_tokens=40))
        return io.BytesIO(b"data: " + json.dumps(chunk).encode() + b"\n\ndata: [DONE]\n")
    monkeypatch.setattr(v.q.urllib.request, "build_opener", lambda *a: SimpleNamespace(open=send))
    return env



def test_paired_entry(local):
    with pytest.raises(RuntimeError,match="preflight"):
        v.run_live("study")
    assert v.run_live("probe")["passed"]
    result = v.run_live("study")
    assert len(result["rows"])==42
    assert [(r["task"],r["reason"]) for r in result["rows"] if r["outcome"] not in
            {"DELIVERED","CORRECT_REFUSAL"}]==[]
    before = len(local.calls)
    assert v.run_live("study")==result and before==len(local.calls)
    next(local.home.rglob("*_sealed.json")).write_text("{}")
    with pytest.raises(RuntimeError,match="artifact drift"):
        v.run_live("study")


def test_stop_all_pass(local):
    local.invalid=True
    assert not v.run_live("probe")["passed"]
    with pytest.raises(RuntimeError,match="calibration failed"):
        v.run_live("study")
    assert len(local.calls)==3


@pytest.mark.parametrize("code",[401,402,403])
def test_stop_provider(local,code):
    local.fault=code
    with pytest.raises(Exception,match="Fatal"):
        v.run_live("probe")
    with pytest.raises(RuntimeError,match="unreconciled"):
        v.run_live("probe")
    assert len(local.calls)==1

def test_stop_budget(local,monkeypatch):
    initialize = v.Ledger.__init__
    def tiny_budget(self):
        initialize(self)
        self.global_cap_micro = 1
    monkeypatch.setattr(v.Ledger,"__init__",tiny_budget)
    with pytest.raises(PermissionError,match="cap exceeded"):
        v.run_live("probe")
    incident = next(local.home.rglob("incident-*.json"))
    assert v.read(incident)["outcome"]=="BUDGET_EXHAUSTED" and not local.calls


def test_injection_and_calibration():
    from quantevo.p05x.correction import injected
    from quantevo.p05x.reachable import calibrate
    cases = injected()
    assert [sum(t["kept"][s] for t in cases.values()) for s in ("S0","S1","S2")]==[1,2,7]
    measured = calibrate()
    assert len(measured)==18
    for t in measured.values():
        assert not t["flags"] and not t["legacy_error"]
        assert t["status"]==[v.MATCH,v.MATCH,"METHOD_MISMATCH","METHOD_MISMATCH"]
