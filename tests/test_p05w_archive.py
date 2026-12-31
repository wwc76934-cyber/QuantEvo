"""Regression checks on the published archive, with no access to private data."""
import json
import pytest

from experiments.p05w import diagnose
from experiments.p05w.audit_live import CHECKS, review_diagnostic


def test_archive(capsys):
    diagnose.main()
    result = json.loads(capsys.readouterr().out)
    assert result["all"]["trees"] == 35
    assert result["all"]["nested_after_prior"] == 3
    assert result["all"]["missing"] == result["all"]["review_count"] == 27
    assert result["paired"]["f03"]["A2"] == "X"
    data = json.loads((diagnose.FOLDER / "live_results.json").read_bytes())
    for r in data["rows"]:
        assert sum(t["micro"] for t in r["tickets"]) == r["micro"]
        assert len(r["tickets"]) == r["calls"]
        assert "artifacts" not in r
        assert not r["delivered"]


@pytest.mark.parametrize("change", ["none", "ambiguous", "direction", "issues", "false", "alias", "missing"])
def test_schema_loss_never_promotes(change):
    fields = dict(high="higher", kind="mean", actual="negative", net="negative", verdict="rejects")
    anchor = dict(fields, primary=fields)
    payload = dict.fromkeys(CHECKS, True)
    payload.update(reason="未支持正向预测", issues=[], main=fields.copy())
    if change == "ambiguous":
        payload["other"] = fields
    if change == "direction":
        payload["main"]["actual"] = "positive"
    if change == "issues":
        payload["issues"].append("对照有误")
    if change == "false":
        payload["comparison_valid"] = False
    if change == "alias":
        payload["main"]["main_high"] = payload["main"].pop("high")
    if change == "missing":
        payload["main"].pop("net")
    audit = dict(anchor=anchor, judgment=payload, passed=False)
    original = json.dumps(audit)
    assert review_diagnostic(audit)["nested_only"] == (change == "none")
    assert json.dumps(audit) == original
