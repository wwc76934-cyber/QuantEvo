"""Reconcile the nine already-computed local receipts; publish aggregates only."""
import json
from .cases import CASES, study_plan
from .calibrate import OPEN, wrap
from .intent import MATCH, inspect_pair
from . import LAB, OUT
from quantevo.p05u import canonical_hash


def export():
    plan = study_plan()
    sha = canonical_hash(plan)
    assert sha == json.loads((OUT / "open_plan.json").read_bytes())["sha"]
    data = []
    for n, (case, check) in enumerate(zip(CASES, OPEN, strict=True), 1):
        _, question, h, a, b = case
        assert inspect_pair(check, wrap(a), wrap(b)) == MATCH
        for split in plan["stages"]:
            sealed = split == "sealed_holdout"
            src = LAB / "open" / sha / f"case{n}_{'sealed' if sealed else split}.json"
            packet = json.loads(src.read_bytes())
            if sealed:
                lock = packet["lock"]
                assert packet["integrity_meta"]["protocol_sha256"] == sha
                assert (lock["main_expr"], lock["challenge_expr"]) == (wrap(a), wrap(b))
                assert lock["question"] == question and lock["hypothesis"] == h
            r = packet["result"] if sealed else packet
            assert r["sample_split"] == split
            oracle = r["oracle"]
            assert oracle["computation_verified"] is True and oracle["oracle_scope"] == "full_universe_verified"
            assert r["prefix_causality"]["passed"] is True
            bt = r["backtest"]
            assert bt["boundary_audit"]["zero_future_v2_rows"] is True
            assert bt["boundary_audit"]["purge_gap_respected"] is True
            main = {k: r["main"][k] for k in "days coverage mean_ic nw_t10 partial_ic full_ic full_ctrl_t10 corr_log_float_mv corr_rolling_beta60 corr_vol10".split()}
            data.append(dict(case=n, split=split, window=r["eval_window"], main=main,
                challenge_ic=r["challenge"]["mean_ic"], verdict=r["verdict"],
                backtest={k: bt[k] for k in ("turnover", "excess_0x", "excess_1x", "excess_2x", "boundary_audit")},
                oracle={k: v for k, v in oracle.items() if k.startswith(("dual_engine", "verified_", "oracle_scope"))},
                prefix=r["prefix_causality"], fingerprint=r["receipt_fingerprint"], local_sha=canonical_hash(packet)))
    (OUT / "open_results.json").write_bytes((json.dumps(dict(sha=sha, mode="OPEN_DETERMINISTIC", rows=data),
                                                      indent=2, allow_nan=False) + "\n").encode())


if __name__ == "__main__":
    export()
