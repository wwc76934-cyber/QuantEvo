"""Offline reporting regressions. Do not modify research or grading."""
import json
from quantevo.p05o.audit import tool_counts


def test_error_categories():
    def result(name,msg,is_error=False):
        return dict(type='tool_execution_end',toolName=name,isError=is_error,
                    result=dict(content=[dict(text=msg)]))
    bad=json.dumps(dict(error='warmup'))
    events=[dict(type='tool_execution_start'),result('bash',bad+'\n'+bad),
            result('bash','anything'),result('bash',bad),result('measure_pair',bad),
            result('portfolio',json.dumps(dict(eligible=False))),result('read','invalid path',True)]
    assert tool_counts(events)==dict(tools=dict(bash=3,measure_pair=1,portfolio=1,read=1),
                                     finished=6,invalid=5,repeated_invalid=1)


def test_semantic_gate_distinguishes_neither_intent_nor_assertion():
    # Document the observed frozen gate limitation without rewriting it.
    from unittest.mock import patch
    from quantevo.p05j.facts import issues
    from pathlib import Path
    source=Path('experiments/p05o/runs/range-c/audit.json')
    if not source.exists():
        import pytest
        pytest.skip('needs published experiment')
    data=json.loads(source.read_text('utf8'))
    vals={r['experiment']:r['metrics'] for r in data['experiments']}
    with patch('quantevo.p05j.facts.metrics',lambda m:m):
        for text in ['后续检验是否独立于短期反转。','信号独立于短期反转。']:
            reasons=issues(text,vals[data['roles']['main']],vals[data['roles']['challenge']],negation=True)
            assert any('Residual comparisons' in e for e in reasons)


def test_cached_inputs_promoted_before_returns_and_ranks():
    import numpy as np
    import pandas as pd
    from quantevo.p05n.workbench import compile_pair
    from quantevo.p05o.graph import compile_graph
    rng=np.random.default_rng(134)
    x=rng.uniform(10,40,64).astype('float32')
    y=(x.astype('float64')*(1.01+rng.uniform(-4e-8,4e-8,64))).astype('float32')
    d={'hfq_close':pd.DataFrame([x,y])}
    for k in ('tradable','in_csi500','volume'):
        d[k]=pd.DataFrame(np.ones((2,64),dtype='float32'))
    raw,meta=compile_graph('rank(ret(hfq_close,1))','volume')
    code=compile_pair(raw,dict(meta,history='current',min_names=40),native=True)[0]
    ns={}
    exec(code,ns)
    actual=ns['compute'](d).iloc[1].values
    ratios=[float(b)/float(a)-1 for a,b in zip(x,y)]
    expected=[(sum(v<r for v in ratios)+(1+ratios.count(r))/2)/64 for r in ratios]
    assert len(set(y/x))<len(set(ratios))
    np.testing.assert_array_equal(actual,expected)


def test_candidate_precision_patch_preserves_every_other_step():
    from pathlib import Path
    from quantevo.p05o.graph import compile_graph
    from quantevo.p05o.precision import promote
    from quantevo.p05n.workbench import compile_pair
    folder=Path('experiments/p05o/runs/trend-c')
    plan=json.loads((folder/'sealed.md').read_text('utf8'))
    def formula(field):
        return plan[field].removeprefix('signed score = ').rsplit(' (',1)[0]
    src,meta=compile_graph(formula('signal'),formula('challenge'))
    assert meta['fields']==plan['fields']
    for i,code in enumerate(compile_pair(src,plan,native=True),1):
        original=(folder/f'exp{i}.py').read_text('utf8')
        assert code==promote(original,plan['fields'])
