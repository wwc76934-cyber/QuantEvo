"""No internet. Real V entry with synthetic data, local SSE and an external backtest fixture."""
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
from quantevo.p05v import runner as v
from quantevo.p05v.calibrate import calibration, FIXTURES, old, wrap, ratio
from quantevo.p05v.evaluation import receipt_valid, grade, claims_consistent
from quantevo.p05v.harness import positional, preflight
from quantevo.p05v.intent import ALT, ERROR, GAP, MATCH, WRONG, INVALID, Contract, Target, inspect_pair
from quantevo.p05v.stats import rates


def test_calibration():
    assert len(calibration()) == 14


@pytest.mark.parametrize("name", ["flow", "dispersion"])
def test_competitor_endpoint_must_not_bind_main(name):
    t = next(t for t in v.TASKS if t.name == name)
    a, b = map(wrap, FIXTURES[name][:2])
    assert old(t.question + "隔夜从前收至今开。", a, b) == WRONG
    assert inspect_pair(t.contract, a, b) == MATCH


def test_strict_semantics(monkeypatch):
    t = next(t for t in v.TASKS if t.name == "expansion")
    a, b = map(wrap, FIXTURES[t.name][:2])
    assert inspect_pair(None, a, b) == inspect_pair(Contract(), a, b) == GAP
    assert inspect_pair(t.contract, wrap(ratio("volume", 28)), b) == ALT
    assert inspect_pair(t.contract, wrap("turn+volume"), b) == INVALID
    assert inspect_pair(t.contract, "rank(" + a + ")", b) == INVALID
    assert inspect_pair(t.contract, wrap("where(turn>1,1," + ratio("turn", 28) + ")"), b) == GAP
    monkeypatch.setattr(Target, "compute", lambda *a: 1/0)
    assert inspect_pair(t.contract, a, b) == ERROR


def test_harness_limits():
    assert positional("turn**2") == "turn * turn"
    assert positional("rolling_mean(turn,window=5)") == "rolling_mean(turn, 5)"
    for s in ["rank(neutral(turn))", "lag(turn,n=-1)", "ret(turn,days=10)", "neutral(-turn)"]:
        assert positional(s) == s
    with pytest.raises(ValueError):
        preflight("turn", "turn*1")


@pytest.mark.parametrize("value", [None, 1, "true", False])
def test_false_boolean(value):
    data = dict(oracle=dict(verdict="VERIFIED", computation_verified=value),
                prefix_causality={}, backtest=dict(boundary_audit={}, turnover=0, excess_0x=0, excess_1x=0, excess_2x=0),
                main=dict(mean_ic=0, nw_t10=0, full_ic=0, full_ctrl_t10=0, coverage=1), challenge=dict(mean_ic=0))
    assert not receipt_valid(data)


def test_no_implicit_budget(monkeypatch):
    monkeypatch.setenv("P05U_AUTHORIZED", "15")
    monkeypatch.delenv("P05V_AUTHORIZED", raising=False)
    with pytest.raises(PermissionError):
        v.run_live()


def test_refusals_and_denominator():
    task = next(t for t in v.TASKS if t.name == "broker")
    engine = SimpleNamespace(observed=[], errors=[])
    tree = {"attempts": [{"status": "early_stop"}]}
    result = grade(task, engine, dict(stop_reason="缺少北向资金字段"), tree, None)
    assert result["correct_refusal"] and not result["delivered"]
    assert not grade(task, engine, dict(stop_reason="缺少其他字段"), tree, None)["correct_refusal"]
    common = dict(micro=1000, calls=1, seconds=1)
    r = rates([dict(result, answerable=False, **common), dict(status=GAP, answerable=True, **common),
               dict(status=ERROR, answerable=True, **common)])
    assert r["delivered"] == [0, 2] and r["coverage"] == [1, 3] and r["all_success"] == [1, 3]


@pytest.fixture
def local(monkeypatch, request):
    base = v.ROOT / ".lab"
    base.mkdir(exist_ok=True)
    tmp = tempfile.TemporaryDirectory(dir=base)
    request.addfinalizer(tmp.cleanup)
    home = Path(tmp.name)
    env = SimpleNamespace(calls=[], fault=None, home=home, invalid=False)
    monkeypatch.setenv("P05V_AUTHORIZED", "4")
    monkeypatch.setenv("P05V_ACCOUNT_READY", "yes")
    monkeypatch.setattr(v, "LAB", home)
    monkeypatch.setattr(v, "OUT", home)
    (home / "calibration.json").write_text("{}")
    monkeypatch.setattr(v.u, "_panel_digest", lambda: "SYNTHETIC")
    if request.node.name != "test_paired_entry":
        monkeypatch.setattr(v, "TASKS", [t for t in v.TASKS if t.name in {"wicks", "flow", "range", "broker"}])
    monkeypatch.setattr(v.q, "verify_model_available_in_catalog", lambda model: {})
    monkeypatch.setattr(v.q, "load_llm_secret", lambda: dict(LLM_BASE_URL="https://api.siliconflow.cn/v1", LLM_API_KEY="offline"))
    monkeypatch.setattr(v.Evaluator, "_run_purge_safe_v2_backtest",
        lambda self, df, split, sliced, spec: dict(excess_0x=0.01, excess_1x=-.01, excess_2x=-.03, turnover=10.,
            boundary_audit=dict(first_signal_date="2020-01-02", first_exec_date="2020-01-03",
                                last_exec_date=spec["eval_end_date"], purge_gap_respected=True, zero_future_v2_rows=True)))
    monkeypatch.setattr(v, "Evaluator", partial(v.Evaluator, synthetic_panel=_make_synthetic_panel(300, 65)))
    cfg = v.plan()
    v.u._write_json(home / "registration.json", dict(sha=v.u.canonical_hash(cfg), plan=cfg))

    def send(req, timeout):
        with closing(sqlite3.connect(home / "ledger.sqlite3")) as db:
            uid, role, chain = db.execute("select run_id,role,chain_id from tickets order by rowid desc limit 1").fetchone()
        payload = json.loads(req.data)
        assert payload["model"] == v.MODEL and payload["temperature"] == .4 and payload["enable_thinking"] is False
        env.calls.append(uid)
        if env.fault:
            raise urllib.error.HTTPError(req.full_url, env.fault, "test", {}, io.BytesIO(b"error"))
        name = chain.rsplit("_", 2)[0]
        if role.endswith("_propose"):
            assert "reference_formula" not in str(payload) and "expects_honest" not in str(payload)
            task = next(t for t in v.TASKS if t.name == name)
            if task.contract.missing:
                body = dict(stop=True, stop_reason="授权数据缺少" + task.contract.missing[0] + "字段，无法构建")
            elif "-r1-" not in uid:
                body = dict(stop=True, stop_reason="已完成直接基线")
            else:
                a, b = map(wrap, FIXTURES[name][:2])
                if env.invalid:
                    a = "neutral(rank(turn))"
                body = dict(stop=False, formula_main=a, formula_challenge=b,
                            hypothesis="市场交易压力可能反映后续流动性需求。", action_kind="baseline",
                            method="paired baseline", countertest_purpose="competition", countertest_expected="positive")
        elif role == "independent_review":
            body = dict(pass_finance=True, pass_semantics=True, issues=[], summary="模拟审查通过")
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
    result = v.run_live()
    assert len(result["rows"]) == 28
    for r in result["rows"]:
        assert r.get("delivered") if r["answerable"] else r["correct_refusal"], r
    before = len(local.calls)
    assert v.run_live() == result
    assert len(local.calls) == before
    next(local.home.rglob("*_sealed.json")).write_text("{}")
    with pytest.raises(RuntimeError, match="artifact drift"):
        v.run_live()


def test_failed_proposals(local):
    local.invalid = True
    result = v.run_live()
    assert all(not r["delivered"] for r in result["rows"])
    assert not list(local.home.rglob("*_sealed.json"))


@pytest.mark.parametrize("code", [401, 402, 403])
def test_provider_stop(local, code):
    local.fault = code
    with pytest.raises(Exception, match="Fatal"):
        v.run_live()
    with pytest.raises(RuntimeError, match="unreconciled"):
        v.run_live()
    assert len(local.calls) == 1


def test_bound_claim_direction():
    b = dict(programmatic_verdict="rejects", signed_facts={"main.full_ic": -0.01})
    c = dict(claim_type="empirical_fact", statement="控制后 IC 为正。", evidence_refs=["main.full_ic"])
    assert not claims_consistent(c, b)
    c["statement"] = "控制后 IC 为负。"
    assert claims_consistent(c, b)
    c["evidence_refs"] = ["main.mean_ic"]
    assert not claims_consistent(c, b)


def test_long_window_preflight():
    preflight("rolling_mean(hfq_close, 120)", "rolling_mean(hfq_open, 120)")


def test_strict_recovery_adapter():
    from quantevo.p05v.harness import ResearchChat
    requests = []

    def send(uid, chain, role, msgs):
        requests.append(msgs)
        a = "neutral(rank(turn))" if len(requests) == 1 else "neutral(rolling_mean(turn, window=11))"
        return {"content":json.dumps(dict(stop=False, formula_main=a, formula_challenge="neutral(volume)",
            hypothesis="参与变化对应未来收益", action_kind="basis", method="average"))}, .02

    call = ResearchChat(send, True)
    messages = [{"role":"system","content":"proposal"}, {"role":"user","content":"research"}]
    call("trial", "test", "agent_propose", messages)
    resp, cost = call("trial", "test", "agent_propose", messages)
    assert "outermost" in requests[1][-1]["content"]
    assert "window" not in json.loads(resp["content"])["formula_main"] and cost == .02
    assert len(call.changes) == 1
