"""Archived development checks only, no changes to prior votes."""
from . import activate, OUT, read


def run():
    activate()
    from quantevo.p05i.finalize import publish
    from quantevo.p05l.isolation import probes
    from .contract import inspect_fields
    from .method import dense,diagnostics
    from .review import record_review,feedback,facts
    prev=OUT.parent/'p05l/runs'
    case=prev/'amount-l'
    audit=read(case/'audit.json')
    data={x['experiment']:x['metrics'] for x in audit['experiments']}
    v=read(case/'drafts/15/review.json')
    review=record_review(v)
    advice=[feedback(k,x) for k,x in review['findings'].items() if not x['pass']]
    assert review['direction_conflicts'] and not review['passed']
    assert all('换手更高' not in msg for msg in advice)
    log=dict(exposures=facts(audit['roles'],data),blocked=review['direction_conflicts'],feedback=advice)
    for arm in ('k','l'):
        source=(prev/f'amount-{arm}/exp1.py').read_text('utf8')
        plan=dict(fields=['amount'],lookback=20,history='current',min_names=30)
        log[arm]=dict(binding=inspect_fields(plan,audit['question'],source,False),
                      checks=diagnostics(source,plan,{'amount'}))
    path=prev/'range-l'
    event=read(path/'recovery.json')['roots']
    digest=next(x['last'] for x in event.values() if x['operation']=='eval challenge')
    code=(path/'versions'/(digest+'.txt')).read_text('utf8')
    log['long_window']=probes(code,(path/'exp1.py').read_text('utf8'),fixture=dense())
    assert log['k']['binding'] and not log['k']['checks']['sensitive_amount']
    assert log['l']['checks']['sensitive_amount'] and not log['l']['checks']['history_current']
    assert not log['long_window']['checks']['joint_sample']
    publish(OUT/'history.json',log)
    print(log['k'],log['l'],log['long_window'])


if __name__=='__main__':run()
