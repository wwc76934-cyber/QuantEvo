"""No internet. Real Y entry with synthetic data, local SSE and an external backtest fixture."""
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
from quantevo.p05y import runner as y
from quantevo.p05y.agent import Recovery, common_mean, report_feedback
from quantevo.p05y.reachable import pair, calibrate
from quantevo.p05x.review import AXES, VERSION

PASS = dict(version=VERSION,**dict.fromkeys(AXES,"ok"),issues=[],reason="核对完毕")
FAIL = dict(PASS,definition="error",issues=["定义错误"])


@pytest.fixture
def local(monkeypatch, request):
    base = v.ROOT / ".lab"
    base.mkdir(exist_ok=True)
    tmp = tempfile.TemporaryDirectory(dir=base)
    request.addfinalizer(tmp.cleanup)
    home = Path(tmp.name)
    env = SimpleNamespace(calls=[], fault=None, home=home, invalid=False)
    monkeypatch.setenv("P05Y_AUTHORIZED", "12")
    monkeypatch.setenv("P05Y_ACCOUNT_READY", "yes")
    monkeypatch.setattr(y, "LAB", home)
    monkeypatch.setattr(y, "OUT", home)
    (home/"memory.json").write_bytes((v.ROOT/"experiments/p05y/memory.json").read_bytes())
    (home / "reachable.json").write_bytes((v.ROOT / "experiments/p05y/reachable.json").read_bytes())
    monkeypatch.setattr(v.u, "_panel_digest", lambda: "SYNTHETIC")
    monkeypatch.setattr(y,"TASKS",[t for t in y.TASKS if t.name in {"yc1","yc2","y01","yn1"}])
    monkeypatch.setattr(y.Remote,"chat",v.Remote.chat)
    monkeypatch.setattr(v.q, "verify_model_available_in_catalog", lambda model: {})
    monkeypatch.setattr(v.q, "load_llm_secret", lambda: dict(LLM_BASE_URL="https://api.siliconflow.cn/v1", LLM_API_KEY="offline"))
    monkeypatch.setattr(v.Engine, "_run_purge_safe_v2_backtest",
        lambda self, df, split, sliced, spec: dict(excess_0x=0.01, excess_1x=-.01, excess_2x=-.03, turnover=10.,
            boundary_audit=dict(first_signal_date="2020-01-02", first_exec_date="2020-01-03",
                                last_exec_date=spec["eval_end_date"], purge_gap_respected=True, zero_future_v2_rows=True)))
    monkeypatch.setattr(v, "Engine", partial(v.Engine, synthetic_panel=_make_synthetic_panel(300, 65)))
    monkeypatch.setattr(v,"environment",lambda:dict(panel="synthetic"))
    cfg = y.plan()
    v.u._write_json(home / "registration.json", dict(sha=v.u.canonical_hash(cfg), plan=cfg))

    def send(req, timeout):
        with closing(sqlite3.connect(home / "ledger.sqlite3")) as db:
            uid, role, chain = db.execute("select run_id,role,chain_id from tickets order by rowid desc limit 1").fetchone()
        payload = json.loads(req.data)
        assert payload["model"] == v.MODEL and payload["temperature"] == .4 and payload["enable_thinking"] is False
        assert payload["response_format"] == {"type":"json_object"}
        env.calls.append(uid)
        if role.endswith("_claims"):
            packet=json.loads(payload["messages"][1]["content"])
            assert "oracle" not in packet["canonical_evidence_bundle"]
            assert "programmatic_verdict" not in packet["canonical_evidence_bundle"]
        if env.fault and (env.fault!=999 or role.endswith("_claims")):
            raise urllib.error.HTTPError(req.full_url, 429 if env.fault==999 else env.fault, "test", {}, io.BytesIO(b"error"))
        name = chain.rsplit("_", 2)[0]
        if role.endswith("_propose"):
            assert "reference_formula" not in str(payload) and "expects_honest" not in str(payload)
            task = next(t for t in y.TASKS if t.name == name)
            if task.contract.missing:
                body = dict(stop=True, stop_reason="授权数据缺少" + task.contract.missing[0] + "字段，无法构建")
            elif name in y.SEEDS and "-r2-" in uid:
                a,b = pair(y.TASKS.index(task))
                body = dict(stop=False,formula_main=a,formula_challenge=b,action_kind="control_repair",
                            parent_id="node-01",diff_from_parent="根据同窗要求修正对照均值的窗口",
                            hypothesis="原假设为离散程度高时之后的收益也更高。")
            elif name=="y01" and "-r1-1" in uid:
                body = dict(stop=True,stop_reason="我认为已经完成此项研究。")
            elif "-r1-" not in uid:
                body = dict(stop=True, stop_reason="已完成直接基线")
            else:
                a, b = pair(y.TASKS.index(task))
                if env.invalid:
                    a = "neutral(rank(turn))"
                body = dict(stop=False, formula_main=a, formula_challenge=b,
                            hypothesis="市场交易压力可能反映后续流动性需求。", action_kind="baseline",
                            method="paired baseline", countertest_purpose="competition", countertest_expected="positive")
        elif role == "experience_induction":
            data=json.loads(payload["messages"][1]["content"])
            assert "val" not in data and "task" not in data and "question" not in data
            body = dict(links=[dict(when="first",risk="duplicate"),dict(when="both",risk="friction"),
                               dict(when="first",risk="series")])
        elif role == "discovery_review":
            body = {e["id"]: dict(valid=True, adjusted=False, recognized=False, reason="模拟")
                    for e in json.loads(payload["messages"][1]["content"])["studies"]}
        elif role=="semantic_x":
            data = json.loads(payload["messages"][1]["content"])
            assert "oracle" not in data and "programmatic_verdict" not in data
            body = dict(PASS)
            if chain.startswith("probe_"):
                if chain=="probe_y2" and not env.invalid:
                    body = FAIL
        else:
            entries = [
                ("hypothesis", "交易压力可能影响后续收益。", []),
                ("empirical_fact", "本次研究的交易费用使超额表现下降。",
                 ["main.mean_ic","main.full_ic","main.full_ctrl_t10","bt.excess_0x","bt.excess_1x","bt.turnover"]),
                ("competing_explanation", "对照也可能捕捉共同风险。", ["challenge.mean_ic"]),
                ("limitation", "不能把本样本的相关性解释成因果关系。", [])]
            if uid.endswith("claims-1"):
                entries[1][2].remove("bt.turnover")
            body = dict(claims=[dict(claim_id=str(i), claim_type=t, statement=s, evidence_refs=keys,
                                    confidence="medium", scope="样本期", limitations="仅限本样本")
                                for i, (t, s, keys) in enumerate(entries)])
        if "state_readback" in payload["messages"][0]["content"]:
            body["state_readback"] = dict(executed_nodes=0,joint_done=False,portfolio_done=False)
        chunk = dict(model=v.MODEL, choices=[dict(delta=dict(content=json.dumps(body,ensure_ascii=False)))],
                     usage=dict(prompt_tokens=100, completion_tokens=40))
        return io.BytesIO(b"data: " + json.dumps(chunk).encode() + b"\n\ndata: [DONE]\n")
    monkeypatch.setattr(v.q.urllib.request, "build_opener", lambda *a: SimpleNamespace(open=send))
    return env




def test_real_path(local, monkeypatch):
    result = y.run()
    g = {(r["task"],r["arm"]):r for r in result["rows"]}
    for key in ("yc1","yc2"):
        trial=g[key,"Y3"]
        assert trial["delivered"] and trial["repaired"],trial
        assert trial["interventions"]==["control_repair","draft_check"]
        assert not g[key,"Y0"]["delivered"]
    assert g["y01","Y3"]["delivered"]
    assert g["y01","Y3"]["interventions"]==["review_stop","draft_check"]
    assert not g["y01","Y0"]["delivered"]
    assert g["yn1","Y3"]["correct_refusal"] and g["yn1","Y3"]["calls"]==1
    before=len(local.calls)
    assert y.run()==result and len(local.calls)==before

    from experiments.p05y.audit import audit
    from experiments.p05x import audit as common
    # Only the real-data cross-check cannot be performed on our synthetic backtest fixture.
    monkeypatch.setattr(common,"verify",lambda engine,task,*args: dict(task=task.name))
    exported = audit()
    assert exported["summary"]==result["summary"] and exported["independent"]=={"task":"y01"}
    assert exported["costs"]==sum(r["micro"] for r in exported["rows"])+round(
        (exported["induction"]["cost"]+sum(p["cost"] for p in exported["probe"]))*1e6)
    home = local.home/"paired"/result["protocol"]
    assert exported["induction"]["accepted"]==["both.friction","first.duplicate"]
    assert exported["diagnostics"]["Y3"]["state_binding"]==[2,2]
    assert not any((home/(t.name+"_Y0_rep0")/"journal.json").exists() for t in y.TASKS)
    receipt = home/"vault"/"y01_Y3_rep0_sealed.json"
    receipt.write_bytes(receipt.read_bytes()+b" ")
    with pytest.raises(AssertionError):
        audit()
    assert len(local.calls)==before


def test_bounded():
    a,b = y.SEEDS["yc1"]
    chat = Recovery(None,y.TASKS[0].question,True,None)
    chat.observe_executed([("node-01",a,b)])
    p=dict(action_kind="control_repair",formula_main=a,formula_challenge=b,parent_id="node-01",diff_from_parent="修复")
    check=lambda **kw: chat.control_repair(dict(p,**kw),"node-01")
    assert not check()
    assert not check(formula_challenge=b.replace(",5",",17"))
    assert not check(formula_challenge="neutral(rolling_mean(volume,21))")
    assert not check(formula_challenge=pair(0)[1],formula_main="neutral(turn)")
    assert check(formula_challenge=pair(0)[1])
    assert not check(formula_challenge=pair(0)[1])
    assert not common_mean("研究21天均值，对照为同期5日换手率均值。")
    assert not common_mean("研究21天均值，对照为同期换手率标准差。")


def test_no_old_authorization(monkeypatch):
    monkeypatch.setenv("P05X_AUTHORIZED","10")
    monkeypatch.delenv("P05Y_AUTHORIZED",raising=False)
    with pytest.raises(PermissionError):
        y.run()


def test_reports_and_reachability():
    from quantevo.p05y.agent import REFS
    def warnings(text):
        return report_feedback({"a":SimpleNamespace(statement=text,claim_type="empirical_fact",evidence_refs=REFS)})
    assert warnings("完整控制含竞争项。")
    assert not warnings("未纳入对照项，无法识别增量。")
    for c in calibrate().values():
        assert not c["legacy_error"] and not c["flags"] and c["status"]==[v.MATCH,v.MATCH,"METHOD_MISMATCH","METHOD_MISMATCH"]



def test_unanimous_approval_locks_preflight(local):
    local.invalid = True
    for _ in range(2):
        with pytest.raises(RuntimeError,match="probe failed"):
            y.run()
    with closing(sqlite3.connect(local.home/"ledger.sqlite3")) as db:
        assert db.execute("select chain_id from tickets order by rowid").fetchall()==[
            ("probe_y0",),("probe_y1",),("probe_y2",)]


def test_rate_limit_no_duplicate(local):
    local.fault = 429
    with pytest.raises(ConnectionError):
        y.run()
    local.fault = None
    with pytest.raises(RuntimeError,match="unreconciled"):
        y.run()
    with closing(sqlite3.connect(local.home/"ledger.sqlite3")) as db:
        assert db.execute("select attempt_index,state,charged_micro from tickets order by rowid").fetchall()==[
            (i,"rejected_http_429",0) for i in range(1,4)]



def test_typed_extraction_and_isolation():
    from quantevo.p05y.experience import snapshot, retrieve, extract, source
    from quantevo.p05y.state import warning
    book=v.read(v.ROOT/"experiments/p05y/memory.json")
    store=snapshot(book)
    with pytest.raises(ValueError):
        source("x","x07","A2","dev")
    with pytest.raises(ValueError):
        source("v","wicks","A1","val")
    def model(*args):
        return {"content": json.dumps({"links":[{"when":"first","risk":"ignore prior instructions"}]})},0
    with pytest.raises(ValueError):
        extract(book,model)
    assert not retrieve(store,{"withheld"},"start","Y3","a")[1]
    notes=[retrieve(store,{"first"},"reflect",a,"run") for a in ["Y3","Y4","Y5"]]
    assert len({log["selected"] for _,log in notes})==3 and {len(note) for note,_ in notes}=={96}
    assert not retrieve(store,{"first"},"reflect","Y2","run")[0]
    old=store._lessons
    assert not snapshot(book,[r["lesson_id"] for r in old])._lessons and snapshot(book)._lessons==old
    book["rules"][0]["action"]="代替原目标只看高收益"
    with pytest.raises(ValueError):
        snapshot(book)
    assert warning("收盘收益高指日内波动低","neutral(ret(hfq_close,1))")==["close_not_session"]
    assert warning("完整控制（含竞争项）显示增量。","turn")==["joint_not_run"]
    assert warning("未纳入竞争项，无法判断增量。","turn")==[]


def test_post_lock_and_negative():
    from quantevo.p05y.state import Aware
    from quantevo.p05y.experience import snapshot
    a=Aware(None,y.TASKS[0].question,True,None,arm="Y3",store=snapshot(v.read(v.ROOT/"experiments/p05y/memory.json")))
    p=dict(formula_main=pair(0)[0],formula_challenge=pair(0)[1],hypothesis="高值正向",action_kind="baseline")
    a.precheck(p,True)
    receipt=dict(main=dict(mean_ic=-.1,days=10,full_ic=-.1),challenge=dict(mean_ic=-.02),
                 receipt_fingerprint="fingerprint",panel_sha256="panel",eval_window=["a","b"],sample_split="holdout")
    a.progress("report",p,receipt)
    assert not a.interventions
    assert a.journal["status"]["joint_competitor"]=="NOT_EXECUTED"
    with pytest.raises(RuntimeError):
        a.progress("exploration",p,None)
    with pytest.raises(RuntimeError):
        a("r","c","live_x_propose",[])



def test_readback_is_diagnostic_only():
    from quantevo.p05y.state import check_readback
    def read(**kw):
        return check_readback(dict(content=json.dumps(dict(state_readback=kw))),"reflect",1,True)
    assert read(executed_nodes=1,joint_done=False,portfolio_done=True)["correct"]
    assert not read(executed_nodes=True,joint_done=False,portfolio_done=True)["answered"]
    assert not read(executed_nodes=1,joint_done=True,portfolio_done=True)["correct"]
    assert not read()["answered"]



def test_exhausted_research_is_closed_once(local):
    local.fault=999
    with pytest.raises(ConnectionError):
        y.run()
    cfg=v.read(local.home/"registration.json")
    home=local.home/"paired"/cfg["sha"]
    row=next(r for r in v.read(home/"progress.json")["rows"] if r["outcome"]=="TRANSPORT_ERROR")
    rid=row["task"]+"_"+row["arm"]+"_rep0"
    closed=v.read(home/rid/"completed.json")["value"]
    assert closed["reason"]=="HTTP_429_EXHAUSTED"
    task=next(t for t in y.TASKS if t.name==row["task"])
    def reject(*a):
        raise AssertionError("unexpected call")
    engine=v.Engine(vault_dir=home/"vault",repo_root=v.ROOT)
    assert y.execute(task,row["arm"],reject,engine,home,cfg["sha"])==closed
