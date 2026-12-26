"""P05-U incident 756. Verify offline by default. One identical resubmission only after account recovery."""
import argparse
import sqlite3
from collections import Counter
from contextlib import closing

from quantevo.p05q import llm_client as q
from quantevo.p05u import runner_u as u
from .reconcile import checked, LIVE, read

ARM = "B4_NewAutonomous"
TASK = "eval_u11_pivot_high_freq_shadow_ratio"
RID = TASK + "_" + ARM + "_rep0"
SHA = "e0a5efda41ad924c5f92f7c30050a5cbd7acea9c51f1682edb533d3da11a4f86"
PREFIX = "u11-" + SHA[:12] + "-"
UID = PREFIX + RID + "-claims-1"


class Verified(Exception):
    pass


def replay(confirmed=False):
    if not __debug__:
        raise RuntimeError("Run without -O")
    cfg = u.experiment_plan_u("plan_b")
    assert u.canonical_hash(u.protocol_u("plan_b", cfg, u._panel_digest())) == SHA
    assert read(u.OUT / "registration/plan_b.json")["sha256"] == SHA
    assert u.canonical_hash(checked(LIVE / "protocol.json")[1]) == SHA
    assert (LIVE / "sealed_vault" / (RID + "_sealed.json")).is_file()
    assert not (LIVE / "task_ckpts" / (RID + ".json")).exists()
    task = next(t for t in cfg["frz"] if t["id"] == TASK)
    assert checked(LIVE / "pair_8.json")[1]["task"] == u.canonical_hash(task)
    record = checked(LIVE / "outer_ckpts/gen1_proposals.json")[1][0][0]
    spec = u.EvolvableHarnessSpecU.from_dict(record["proposed_change"])
    parent = u.build_generation0_baselines_u()["B2_HumanR1"]
    arms = checked(LIVE / "frozen_lock.json")[1]["arms"]
    assert arms[ARM] == [spec.spec_sha256(), True] and arms["B2_HumanR1"][0] == parent.spec_sha256()
    with closing(sqlite3.connect(u.DB.as_uri() + "?mode=ro", uri=True)) as db:
        assert db.execute("SELECT COUNT(*),SUM(charged_micro) FROM tickets").fetchone() == (756, 7082612)
        assert db.execute("SELECT COUNT(*) FROM tickets WHERE state='reserved'").fetchone()[0] == 0
        rows = db.execute("SELECT request_fp,charged_micro,role,state,chain_id FROM tickets WHERE run_id=?", (UID,)).fetchall()
        assert len(rows) == 1
        fp, charge, expected_role, state, chain = rows[0]
        assert state == "uncertain_http_402" and charge == 55034 and chain == "u11-" + RID

    seq = Counter()

    def chat(run_id, chain_id, role, messages):
        assert chain_id == RID
        seq[run_id] += 1
        uid = f"{PREFIX}{run_id}-{seq[run_id]}"
        binding = dict(uid=uid, protocol=SHA, role=role, chain=chain_id, messages=u.canonical_hash(messages))
        path = LIVE / "transport" / (u.canonical_hash(uid) + ".json")
        if uid != UID:
            b, result = checked(path)
            assert b == binding
            return result
        assert role == expected_role and not path.exists()
        payload = dict(model=q.PRIMARY_MODEL, messages=messages, temperature=0.4, max_tokens=q.NON_THINKING_MAX_TOKENS,
                       enable_thinking=False, stream=True, stream_options={"include_usage": True})
        assert q.canonical_hash(payload)[:24] == fp
        print("Identical sealed selection and claims request. Cached calls:", sum(seq.values()) - 1, flush=True)
        if confirmed:
            auth = u.check_p05u_authorization()
            assert auth["authorized"] and auth["authorized_cny"] == 15
            ledger = u.SharedBillingLedgerU(db_path=u.DB, global_cap_cny=15., per_chain_cap_cny=4.)
            client = u.DeepSeekQClient(ledger=ledger, temperature=0.4)
            assert ledger.next_attempt_index(UID) == 2
            response = client.chat(run_id=UID, chain_id=chain, role=role, messages=messages,
                                   attempt_index=2, enable_thinking=False)
            u.check_fatal_provider_status(response)
            settlement = response["settlement"]
            assert response["status"] == "ok" and settlement["state"] == "settled"
            total = round(charge / 1e6 + settlement["charged_cny"], 6)
            u.checkpoint_u(path, binding, lambda: [response, total])
            print("Reconciled the account interruption, retaining both tickets.", flush=True)
        raise Verified

    researcher = u.ResearchAgentU(chat_fn=chat,
        evaluator=u.UnifiedEvaluatorT(vault_dir=LIVE / "sealed_vault", repo_root=u.ROOT),
        lesson_store=u.FrozenResearchLessonStoreU(), protocol_sha256=SHA)
    try:
        researcher.run_task(task=task, harness=spec, parent_for_telemetry=parent, arm_name=ARM,
                            output_dir=LIVE, max_rounds=4, sees_prior_feedback=True, open_holdout=True,
                            repeat_index=0, role_prefix="live_plan_b")
    except Verified:
        return
    raise RuntimeError("Did not reach the interrupted request")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--account-recovered", action="store_true")
    args = parser.parse_args()
    with closing(sqlite3.connect(LIVE / "run.lock", timeout=0)) as lock:
        lock.execute("BEGIN EXCLUSIVE")
        replay(args.account_recovered)
