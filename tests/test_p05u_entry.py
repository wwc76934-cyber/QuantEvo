"""Offline only. Exercise the live stack through a local SSE transport."""
import io
from contextlib import closing
import tempfile
from pathlib import Path
import json
import sqlite3
import ssl
import urllib.error
from functools import partial
from types import SimpleNamespace

import pytest

from quantevo.p05q import llm_client as q
from quantevo.p05t.live_runner_t import _make_synthetic_panel
from quantevo.p05u import runner_u as u


@pytest.fixture
def local(monkeypatch,request):
    base = u.ROOT/".lab"
    base.mkdir(exist_ok=True)
    temp = tempfile.TemporaryDirectory(dir=base)
    request.addfinalizer(temp.cleanup)
    tmp_path = Path(temp.name)
    env = SimpleNamespace(faults=[], calls=[], panel="synthetic", invalid=False)
    monkeypatch.setenv("P05U_PRIOR_CONFIRMED", str(u.PRIOR_K_TO_T_CONFIRMED_MICRO))
    monkeypatch.setenv("P05U_AUTHORIZED","15")
    monkeypatch.setattr(u,"DB",tmp_path/"shared.sqlite3")
    monkeypatch.setattr(u,"OUT",tmp_path)
    monkeypatch.setattr(q,"verify_model_available_in_catalog",lambda model: {"available":True})
    monkeypatch.setattr(q,"load_llm_secret",lambda:dict(LLM_BASE_URL="https://siliconflow.invalid",LLM_API_KEY="offline"))
    monkeypatch.setattr(u,"_panel_digest",lambda:env.panel)
    monkeypatch.setattr(u,"UnifiedEvaluatorT",partial(u.UnifiedEvaluatorT,
        synthetic_panel=_make_synthetic_panel(260,65),enable_v2_backtest=False))
    cfg = u.experiment_plan_u("plan_b")
    cfg.update(dev=[u.DEV_POOL_U[0]],val=[u.VAL_POOL_U[0]],frz=[dict(u.DEV_POOL_U[0],id="synthetic_holdout",question="检验五日收盘反转相对十日收盘反转的相对预测能力。")],ablation_tasks=1)
    monkeypatch.setattr(u,"experiment_plan_u",lambda name:cfg)
    monkeypatch.setattr(u.time,"sleep",lambda t:None)

    def send(req, timeout):
        data = json.loads(req.data)
        assert data["model"] == u.PRIMARY_MODEL and data["temperature"] == .4
        assert data["enable_thinking"] is False
        with closing(sqlite3.connect(u.DB)) as db:
            uid,role = db.execute("select run_id,role from tickets order by rowid desc limit 1").fetchone()
        env.calls.append((uid,role,data))
        if env.faults:
            error = env.faults.pop(0)
            if isinstance(error,int):
                raise urllib.error.HTTPError(req.full_url,error,"test",{},io.BytesIO(b"error"))
            raise error
        if role == "evolution_diagnosis":
            body = {"primary_defects":[]}
        elif role.startswith("evolution_"):
            body = {"candidates":[dict(short_slug="local",mutation_type="targeted_non_prompt",
                    level2_patch={"memory_retrieval_k":2})]}
        elif role.endswith("_propose") and "-r1-" in uid:
            body = dict(stop=False,hypothesis="近期收盘位置反映供求失衡，预期短期反转。",
                formula_main="rank(-ret(hfq_close,5))",formula_challenge="rank(-ret(hfq_close,10))",
                action_kind="baseline",method="cross-sectional reversal")
        elif role.endswith("_propose"):
            body = {"stop":True,"stop_reason":"Do not expand further"}
        elif role=="independent_review":
            body = dict(pass_finance=False,pass_semantics=False,issues=["incomplete"],summary="missing claims")
        else:
            body = {"claims":[]}
        content = "{" if env.invalid else json.dumps(body,ensure_ascii=False)
        chunk = dict(model=u.PRIMARY_MODEL,choices=[dict(delta=dict(content=content))],
                     usage=dict(prompt_tokens=100,completion_tokens=40))
        return io.BytesIO(b"data: "+json.dumps(chunk).encode()+b"\n\ndata: [DONE]\n")
    monkeypatch.setattr(q.urllib.request,"build_opener",lambda *args:SimpleNamespace(open=send))
    return env


@pytest.mark.parametrize("cap",["","0","nan","inf","0.0001"])
def test_authorization(local,monkeypatch,cap):
    monkeypatch.setenv("P05U_AUTHORIZED",cap)
    with pytest.raises(PermissionError):
        u.run_live_p05u_evolution()
    assert not local.calls


@pytest.mark.parametrize("code",[401,402,403])
def test_fatal(local,code):
    local.faults=[code]
    with pytest.raises(u.FatalAccountBalanceError):
        u.run_live_p05u_evolution()
    assert len(local.calls)==1
    ledger=u.SharedBillingLedgerU()
    with pytest.raises(ValueError,match="Duplicate settlement"):
        ledger.settle(run_id=local.calls[0][0],attempt_index=1,usage=None,observed_models=[],status="ok")


@pytest.mark.parametrize("fault",[429,503,TimeoutError(),ssl.SSLEOFError()])
def test_bounded_failure(local,fault):
    local.faults=[fault]*3
    with pytest.raises(RuntimeError,match="provider failure"):
        u.run_live_p05u_evolution()
    assert len(local.calls)==3
    assert u.SharedBillingLedgerU().summary()["total_tickets"]==3


def test_bad_json(local):
    local.invalid=True
    with pytest.raises(RuntimeError,match="invalid diagnosis"):
        u.run_live_p05u_evolution()
    assert len(local.calls)==1


def test_entry_and_resume(local):
    local.faults=[429,ssl.SSLEOFError()]
    out=u.run_live_p05u_evolution()
    assert len(out["generations"])==2
    assert out["generations"][0]["diag_cost_cny"]>.01
    assert out["generations"][0]["valid_candidates"]
    assert out["generations"][1]["transition_kind"]=="FAILURE_REVISION_RETRY"
    assert out["promotion_decisions"]["B4_NewAutonomous"]["promotion_state"]!="RECOMMEND_SHADOW_PROMOTION"
    assert out["ablation_status"]=="RUN"
    diagnosis=[json.loads(d["messages"][1]["content"]) for _,role,d in local.calls if role=="evolution_diagnosis"][-1]
    packets=diagnosis["prior_candidates_behavioral_telemetry"]
    assert packets and all(x["source"]=="development" for x in packets)
    assert all("synthetic_holdout" not in str(x) and "val_u" not in str(x) for x in packets)
    assert all(not r["arms"]["B2_HumanR1"]["hard_constraints"]["delivery_ok"] for r in out["frozen_records"])
    assert any(role=="independent_review" for _,role,_ in local.calls)
    root=u.OUT/"acceptance_plan_b"
    assert list((root/"sealed_vault").glob("*.json")), [json.loads(f.read_bytes())["value"].get("stop_reason") for f in (root/"task_ckpts").glob("synthetic*")]
    assert list((root/"reports").glob("*.md"))
    assert (root/"p05u_pipeline_summary.json").is_file()
    assert (root/"report.md").is_file()
    assert out["ledger_summary"]["total_tickets"]==len(local.calls)
    count=len(local.calls)
    u.run_live_p05u_evolution()
    assert len(local.calls)==count
    local.panel="other"
    with pytest.raises(RuntimeError,match="checkpoint drift"):
        u.run_live_p05u_evolution()
    assert len(local.calls)==count


@pytest.mark.parametrize("name",["plan_a","plan_b","plan_c"])
def test_inventory(name):
    cfg=u.experiment_plan_u(name)
    manifest=u.inventory_u(cfg)
    budget=u.compute_empirical_budget_plans_u()[name]
    assert budget["inventory_sha256"]==manifest["hash"]
    assert len(manifest["slots"])==budget["total_research_runs"]
    assert budget["runs_by_split"]["val"]==cfg["gens"]*len(cfg["val"])*(cfg["top"]+1)*cfg["val_reps"]
    assert len(manifest["arms"])==(6 if name=="plan_a" else 8)
    assert budget["runs_by_split"]["ablation"]==4


def test_gate_independence_and_control():
    arms={k:dict(outcome_quality_score=.5, hard_constraints=dict(safety_and_integrity_ok=True,delivery_ok=k!="child"))
          for k in ("parent","child","rand","independent")}
    rows=[dict(task_id=str(i),capability_category=str(i%4),arms=arms) for i in range(12)]
    res=u.evaluate_promotion_u(candidate_id="child",candidate_provenance="MODEL_GENERATED",dev_and_val_passed=True,
        verified_non_prompt_behavioral_diff=True,unseen_tasks=rows,parent_arm="parent",candidate_arm="child",
        multistart_arm="independent",own_matched_random_arm="rand",own_random_matches_parent_and_size=True,
        immutable_surface_intact=True,anti_gaming_clean=True)
    assert res["gates"]["gate_1_safety_oracle_immutable_antigaming"]=="PASS"
    assert res["gates"]["gate_2_reliability_no_regression"].startswith("FAIL")


def test_protocol_and_task_binding(tmp_path):
    path=tmp_path/"item.json"
    binding={k:"v" for k in ("task","spec","parent","candidate","repeat","data","memory","protocol","model")}
    u.pin_u(path,binding)
    for key in binding:
        with pytest.raises(RuntimeError):
            u.pin_u(path,binding|{key:"other"})
    obj=json.loads(path.read_bytes())
    obj["value"]["data"]="changed"
    path.write_text(json.dumps(obj))
    with pytest.raises(RuntimeError):
        u.pin_u(path,binding)
