"""Independent tests for the post-hoc diagnostic. It cannot change registered scores."""
import pytest
from experiments.p05y.scope_review import scoped, claims_consistent

BUNDLE = dict(signed_facts={"main.mean_ic":.03,"challenge.mean_ic":-.02},programmatic_verdict="rejects")


@pytest.mark.parametrize("statement,refs,flag",[
    ("对照项原始IC为负",["challenge.mean_ic"],True),
    ("主项原始IC为正；竞争项原始IC为负",["main.mean_ic","challenge.mean_ic"],True),
    ("竞争项（同窗）原始IC为负，方向不同于主项。",["challenge.mean_ic"],True),
    ("竞争项原始IC为正",["challenge.mean_ic"],False),
    ("竞争项原始IC为负",["main.mean_ic"],False),
    ("主项原始IC为负",["challenge.mean_ic"],False),
    ("主项原始IC为负；对照项原始IC为负",["main.mean_ic","challenge.mean_ic"],False),
    ("对照项原始IC为负。已证实有效",["challenge.mean_ic"],False),
    ("对照项原始IC为负",[],False),
    ("原始IC为负",["challenge.mean_ic"],False),
])
def test_scope(statement,refs,flag):
    claim=dict(statement=statement,claim_type="empirical_fact",evidence_refs=refs)
    if flag:
        assert not claims_consistent(claim,BUNDLE)
    assert scoped(claim,BUNDLE,True) is flag
    assert claim["statement"]==statement
