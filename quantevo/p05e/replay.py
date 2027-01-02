"""Matched execution parity only, never a model or financial ability score."""
import json
import secrets
import sys
from .desk import prepare,operate
from .export import audit_case
from . import OUT,save,read


def run(arm):
    if arm not in ('B0','B1','B3'):
        raise ValueError('no autonomous candidate available')
    reference=read(OUT/'case/session.json')
    root=prepare('parity-'+arm+'-'+secrets.token_hex(3),reference['question'],arm)
    print(root.name,flush=True)

    def respond(n,req):
        if n<=7:
            return reference['actions'][n-1]
        if n==8:
            result=json.loads(req['messages'][-1]['content'])
            receipt=result.get('receipt',result)
            if receipt.get('receipt_kind')!='strategy_backtest':
                raise ValueError('no backtest')
            return dict(name='write',args=dict(path='report.md',content='Replay only. No independent inference.'))
        if n==9:
            return dict(text='Replay ended.')
        raise ValueError('unexpected tool loop')

    operate(root,respond)
    assert read(root/'state.json')['calls']==5
    operate(root,respond)
    data=audit_case(root)
    expected=reference['receipts']
    matched={k:v['metrics']==expected[k]['metrics'] for k,v in data['receipts'].items()}
    assert len(matched)==4 and all(matched.values())
    assert [t['code'] for t in data['tools']]==[t['code'] for t in reference['tools']]
    save(OUT/('parity-'+arm+'.json'),dict(arm=arm,scope='fixed actions only',matched=matched,
        elapsed=data['elapsed'],tools=data['tools'],delivery=data['delivery'],cny=data['cny']))


if __name__=='__main__':
    run(sys.argv[1])
