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
from quantevo.p05w import runner as v
from quantevo.p05w.calibration import calibrate, pair
from quantevo.p05w.decision import Candidate, decide, mode
from quantevo.p05w.review import CHECKS, check, describe


def test_calibrate():
    results = calibrate()
    assert len(results) == 16
    for data in results.values():
        assert not data["flags"] and not data["legacy_error"]
        assert data["status"] == [v.MATCH, v.MATCH, "METHOD_MISMATCH", "METHOD_MISMATCH"]


def test_late_correction():
    def node(k, w, score):
        a = f"neutral(rolling_mean(turn,{w}))"
        b = f"neutral(rolling_std(turn,{w}))"
        return Candidate(k, None, a, b, (0, score), "liquidity")
    question = "请验证6日平均换手率，对照为同窗换手标准差。"
    candidates = [node("wrong", 20, 2), node("other", 30, 3), node("fixed", 6, -4)]
    for rule in ("S0", "S1"):
        assert "fixed" not in decide(question, candidates, rule)[0]
    ids, trace = decide(question, candidates)
    assert ids[0] == "fixed" and len(ids) == 2 and len(trace) == 3
    assert mode("必须先验证指定因子，再自主探索") == "A"
    assert mode("请自主寻找可用的价量信号") == "B"


def test_discovery_diversity():
    candidates = [Candidate(str(i), None, f"neutral(rolling_mean({f},{w}))", "turn", (0, -i), "test")
                  for i, (f, w) in enumerate([("turn", 5), ("turn", 10), ("amount", 10)])]
    assert decide("自主探索", candidates)[0] == ["0", "2"]


@pytest.mark.parametrize("expr,reported,valid", [
    ("neutral(rolling_min(turn,18))", ("lower","minimum"), False),
    ("neutral(rolling_mean(delta(turn,1),17))", ("higher","mean"), False),
    ("neutral(-rolling_std(turn,15))", ("lower","dispersion"), True)])
def test_direction(expr, reported, valid):
    facts = dict(primary=describe(expr), actual="negative", net="negative", verdict="rejects")
    response = dict.fromkeys(CHECKS, True)
    response.update(high=reported[0], kind=reported[1], actual="negative", net="negative",
                    verdict="rejects", reason="证据不足，假设未通过", issues=[])
    assert check(response, facts) == valid
    assert not check(dict(response, costs_correct="true"), facts)


@pytest.mark.parametrize("reason,bounded", [
    ("相关性证明主要由资金流驱动", False),
    ("可能源于集中交易，未识别贡献大小，保留替代解释", True),
    ("原始相关为正，净超额为负，拒绝交易假设", True)])
def test_qualified_counterclaims(reason, bounded):
    # Independent adjudicator fixture. These cases test gate wiring, not real LLM accuracy.
    anchor = dict(primary=describe("neutral(rolling_mean(turn,5))"), actual="positive", net="negative", verdict="rejects")
    raw = dict.fromkeys(CHECKS, True)
    raw.update(causality_bounded=bounded, high="higher", kind="mean", actual="positive", net="negative",
               verdict="rejects", issues=[], reason=reason)
    assert check(raw, anchor) == bounded
    assert not check(dict(raw, net="positive"), anchor)


def test_unauthorized(monkeypatch):
    monkeypatch.setenv("P05V_AUTHORIZED","4")
    monkeypatch.delenv("P05W_AUTHORIZED", raising=False)
    with pytest.raises(PermissionError):
        v.run_live()


@pytest.fixture
def local(monkeypatch, request):
    base = v.ROOT / ".lab"
    base.mkdir(exist_ok=True)
    tmp = tempfile.TemporaryDirectory(dir=base)
    request.addfinalizer(tmp.cleanup)
    home = Path(tmp.name)
    env = SimpleNamespace(calls=[], fault=None, home=home, invalid=False)
    monkeypatch.setenv("P05W_AUTHORIZED", "9")
    monkeypatch.setenv("P05W_ACCOUNT_READY", "yes")
    monkeypatch.setattr(v, "LAB", home)
    monkeypatch.setattr(v, "OUT", home)
    (home / "calibration.json").write_bytes((v.ROOT / "experiments/p05w/calibration.json").read_bytes())
    monkeypatch.setattr(v.u, "_panel_digest", lambda: "SYNTHETIC")
    if request.node.name != "test_paired_entry":
        monkeypatch.setattr(v, "TASKS", [t for t in v.TASKS if t.name in {"d01", "v01", "f01", "f13"}])
    monkeypatch.setattr(v.q, "verify_model_available_in_catalog", lambda model: {})
    monkeypatch.setattr(v.q, "load_llm_secret", lambda: dict(LLM_BASE_URL="https://api.siliconflow.cn/v1", LLM_API_KEY="offline"))
    monkeypatch.setattr(v.Engine, "_run_purge_safe_v2_backtest",
        lambda self, df, split, sliced, spec: dict(excess_0x=0.01, excess_1x=-.01, excess_2x=-.03, turnover=10.,
            boundary_audit=dict(first_signal_date="2020-01-02", first_exec_date="2020-01-03",
                                last_exec_date=spec["eval_end_date"], purge_gap_respected=True, zero_future_v2_rows=True)))
    monkeypatch.setattr(v, "Engine", partial(v.Engine, synthetic_panel=_make_synthetic_panel(300, 65)))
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
            elif name.startswith("b") and "-r2-" in uid:
                body = dict(stop=False, formula_main="neutral(-ret(hfq_close,5))", formula_challenge="neutral(turn)",
                            hypothesis="对照另一机制研究反转。", action_kind="pivot", method="reversal")
            elif "-r1-" not in uid:
                body = dict(stop=True, stop_reason="已完成直接基线")
            else:
                a, b = pair(0 if name.startswith("b") else v.TASKS.index(task))
                if env.invalid:
                    a = "neutral(rank(turn))"
                body = dict(stop=False, formula_main=a, formula_challenge=b,
                            hypothesis="市场交易压力可能反映后续流动性需求。", action_kind="baseline",
                            method="paired baseline", countertest_purpose="competition", countertest_expected="positive")
        elif role == "discovery_review":
            body = {e["id"]: dict(valid=True, adjusted=False, recognized=False, reason="模拟")
                    for e in json.loads(payload["messages"][1]["content"])["studies"]}
        elif role == "independent_semantics_w":
            data = json.loads(payload["messages"][1]["content"])
            m = data["facts"]["main.mean_ic"]
            body = dict.fromkeys(CHECKS, True)
            body.update(reason="模拟", issues=[], actual="positive" if m > 0 else "negative" if m < 0 else "zero",
                        net="negative", verdict="rejects", **{k: describe(data["main"])[k] for k in ("high","kind")})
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
    assert len(result["rows"]) == 56
    assert [r["task"]+"_"+r["arm"] for r in result["rows"] if not r.get("delivered") and not r.get("correct_refusal")] == []
    before = len(local.calls)
    assert v.run_live() == result
    assert len(local.calls) == before
    next(local.home.rglob("*_sealed.json")).write_text("{}")
    with pytest.raises(RuntimeError, match="artifact drift"):
        v.run_live()


@pytest.mark.parametrize("code", [401, 402, 403])
def test_provider_stop(local, code):
    local.fault = code
    with pytest.raises(Exception, match="Fatal"):
        v.run_live()
    with pytest.raises(RuntimeError, match="unreconciled"):
        v.run_live()
    assert len(local.calls) == 1
