"""Offline transport tests. Scripted responses, never scored as agent ability."""
import secrets
from .desk import prepare, operate
from . import OUT, read, save


def script(n,body):
    if n==1:
        return dict(name='bash',args=dict(command='echo prior > notes.md; echo pending > factor.py; false'))
    if n==2:
        return dict(name='bash',args=dict(command='python3 /tools/backtest.py --label inject_failure'))
    if n==3:
        assert 'backtest unavailable' in str(body['messages'][-1])
        return dict(fault=504)
    if n==4:
        return dict(interrupt=True)
    if n==5:
        return dict(name='bash',args=dict(command='cat notes.md factor.py; echo restored > report.md'))
    if n==6:
        assert 'prior' in str(body['messages'][-1]) and 'pending' in str(body['messages'][-1])
        return dict(text='transport fixture complete')
    raise ValueError('unexpected retry')


def simulate(arm):
    root=prepare('fault-'+secrets.token_hex(4),'Offline transport recovery probe',arm)
    sessions=[]
    for i in range(3):
        operate(root,script)
        s=read(root/'state.json')
        sessions.append(dict(calls=s['calls'],remaining=s['limit']-s['calls'],cny=s['cny'],
                             status=s['status'],snapshot=s['snapshot']))
        if s['status']=='report_available':
            break
    assert s['calls']==6 and s['cny']==0 and s['status']=='report_available'
    return dict(arm=arm,sessions=sessions,trace=s['delivery'],
                toolset=sorted(t['function']['name'] for t in read(root/'requests/1.json')['tools']))


if __name__=='__main__':
    rows=[simulate(arm) for arm in ('B0','B1')]
    assert rows[0]['toolset']==rows[1]['toolset']
    save(OUT/'faults.json',rows)
