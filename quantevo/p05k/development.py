"""Retrospective, one-step diagnosis, separate from fresh model repair."""
from . import OUT,OLD,read,save,digest
from .recovery import diagnose
from quantevo.p05i.audit import require
from quantevo.p05j.facts import issues


def replay():
    G=OLD.parent/'p05g'
    J=OLD.parent/'p05j'
    h=OLD/'h_failure_replay.json'
    g=G/'pilot_results.json'
    hist=read(h)
    rows=[]
    def test(path,case,reason,observed,target):
        kind=diagnose(observed)[0] if observed else None
        rows.append(dict(case=case,source=path.relative_to(OLD.parent).as_posix(),sha256=digest(path),
            reason=reason,input=observed,target=target,detected=bool(observed and kind!='invalid tool arguments'),
            diagnosis=kind,correct=kind==target))
    test(g,'G-mechanism-B0','untested final code',read(g)['per_run'][0]['fatal_violations'][0],'formula implementation mismatch')
    for case,cause,field,target in [
        ('h-1-H1R','actual vs proxy turnover','original_errors','evidence missing'),
        ('h-2-B2_new','absent deliverable','original_errors','evidence missing'),
        ('h-3-H1','nonexistent metric key','binding_only_errors','evidence missing'),
        ('h-3-B2_new','identical implementation in several roles','duplicate_eval_ids','duplicate experiment')]:
        obj=hist[case][field][0]
        test(h,case,cause,str(obj) if isinstance(obj,str) else 'duplicate factor '+str(obj),target)
    for task,target in [('range','duplicate source'),('interaction','budget exhaustion')]:
        path=OLD/f'runs/{task}/audit.json'
        msg=read(path)['denials'][0][1]
        test(path,'I-'+task,msg,msg,target)
    path=OLD/'runs/volume/sample_audit.json'
    test(path,'I-volume','different availability condition','common sample mismatch' if read(path)['labelled'] else '','sample mismatch')
    from quantevo.p05i.control import evidence,roles
    from quantevo.p05i import RUNS
    for task,cause in [('efficiency','period inference'),('liquidity','regime vs security sort'),('breadth','unidentified attribution'),('trend','sign of negative turnover')]:
        root=RUNS/('i-'+task)
        s=read(root/'state.json')
        ev=evidence(root,s,True)
        r=roles(s)
        p=OLD/f'runs/{task}/raw.md'
        msg=issues(p.read_text('utf8'),ev[r['main']],ev[r['challenge']])
        test(p,'I-'+task,cause,' '.join(msg),'invalid attribution')
    f=OUT/'forensics.json'
    test(f,'J-drawdown','where condition broadcasting',read(f)['failure'],'shape or index mismatch')
    test(f,'J-downside','zero fill drift','formula mismatch' if not read(f)['downside']['main']['agrees'] else '','formula implementation mismatch')
    save(OUT/'historical_detection.json',rows)
    print(len(rows),sum(x['detected'] for x in rows),sum(x['correct'] for x in rows))


if __name__=='__main__':replay()
