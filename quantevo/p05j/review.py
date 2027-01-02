"""Independent draft critique and two fresh, mutually blind final decisions."""
import json
import re
import sys
from quantevo.p05b.egress_b import scan_json_for_egress
from quantevo.p05c.workspace_v2 import snapshot_digest
from quantevo.p05i.audit import require
from quantevo.p05i.control import inspect,getfile
from quantevo.p05i.referee import parse,review_prompt
from quantevo.p05i.replicate import check
from . import LAB,RUNS,read,save,fingerprint
from .pilot import METHOD,driver

AUDIT="""Check every material claim including abstract and limitations against evidence. Do your own disconfirmation before assigning pass. Check the three IC signs separately in each experiment and any claims of statistical significance against period-specific signed NW t. No significance for differences or equality is supplied. A negative correlation with low_turn60 indicates higher turnover. Volatility regimes group market dates. Check contradiction even if later qualified. Residual tests cannot tell what proportion is explained, causal drivers, independence or absence of an effect. Account for supportive AND contrary evidence (including positive partial/full metrics or gross excess). Judge conditional claims in context. Consider pre-registered filters, signs, lookbacks and actual code. Do not demand unregistered tests. Cite specific observed values and quote the offending phrase for any failed item. Never propose replacement prose or a strategy.
"""


def dossier(root,s,b):
    ids=b['roles']
    return dict(question=s['question'],sealed_notes=getfile(root/'preregistered.md'),
        selection=s['selected']['selection_reason'],roles=ids,
        code={i:getfile(root/'receipts'/(i+'.py')) for k,i in ids.items() if k!='bt'},
        hashes={i:b['hashes'][i][:16] for i in ids.values()},
        metrics=b['metrics'],periods=b['periods'],report=b['report'],claims=b['claims'])


def request(data,kind):
    role='finance' if kind=='finance' else 'semantic'
    extra='This is a pre-submission diagnostic. Identify defects for the author.\n' if kind=='draft' else ''
    prompt=extra+METHOD+AUDIT+review_prompt(data,role,1)
    if scan_json_for_egress(prompt,'blind',allow_synthetic_ids=False):
        raise PermissionError('egress blocked')
    return dict(messages=[dict(role='user',content=prompt)])


def decode(data,kind,uid,ans):
    require(kind in ('finance','semantic','draft'),'unknown referee')
    result=dict(ticket=uid,kind=kind,dossier=fingerprint(data),response=fingerprint(ans),passed=False)
    if ans.get('fault') or ans.get('tool_calls'):
        return dict(result,fault='unavailable review')
    try:
        findings=parse(ans['content'],'finance' if kind=='finance' else 'semantic',set(data['metrics']))
    except (ValueError,KeyError,TypeError,AttributeError):
        return dict(result,fault='malformed review')
    result.update(findings=findings,passed=all(x['pass'] for x in findings.values()))
    return result


def evaluate(data,kind,uid):
    p=LAB/'readers'/(uid+'.json')
    req=request(data,kind)
    if not p.exists():
        d=driver('j_'+kind)
        ans=d.complete(run_id=uid,chain_id=uid,attempt_index=1,sanitized_request=req)
        save(p,dict(request=fingerprint(req),answer=ans))
    record=read(p)
    require(record['request']==fingerprint(req),'reader dossier drift')
    return decode(data,kind,uid,record['answer'])


def checkpoint(root,s,elapsed):
    if s.get('submitted') or s.get('draft_stop'):return
    ws=root/'workspace'
    raw=getfile(ws/'report.md')
    claims=getfile(ws/'claims.json')
    if not raw or not claims:return
    errors,b=inspect(root,s)
    draft=dict(raw=raw,claims=claims)
    key=fingerprint(dict(text=re.sub(r'\s+','',raw),claims=re.sub(r'\s+','',claims)))
    history=s.setdefault('drafts',{})
    if key in history:
        s['corrections']=history[key]['errors'] or ['Do not resubmit unchanged text.']
        return
    path=root/'drafts'/key
    save(path/'original.json',draft)
    row=dict(after=s['calls'],errors=errors)
    history[key]=row
    if not errors:
        data=dossier(root,s,b)
        fixed=fingerprint({k:v for k,v in data.items() if k not in ('report','claims')})
        require(s.setdefault('frozen_study',fixed)==fixed,'study changed during correction')
        n=1+sum('review' in item for item in history.values())
        if n>4 or elapsed>=1200:
            errors.append('independent verification budget exhausted')
            s['draft_stop']=True
        else:
            uid=f"{s['run']}-draft-{n}"
            result=evaluate(data,'draft',uid)
            save(path/'dossier.json',data)
            save(path/'review.json',result)
            row['review']=fingerprint(result)
            if result.get('fault'):
                errors.append(result['fault'])
                s['draft_stop']=True
            for label,finding in result.get('findings',{}).items():
                if not finding['pass']:
                    errors.append('Independent check '+label+' '+','.join(finding['ids'])+' '+finding['evidence'][:400])
            if result['passed'] and not errors:
                s['submitted']=dict(package=fingerprint(b),workspace=snapshot_digest(ws),
                                    seconds=round(elapsed,2),after=s['calls'],draft=key,review=row['review'])
    s['corrections']=errors
    s.setdefault('submission_checks',[]).append(dict(after=s['calls'],draft=key,errors=errors))


def finals(task):
    root=RUNS/('j-'+task)
    s,b,errors=check(root)
    require(not errors and s['submitted']['draft'] in s['drafts'],'not submitted')
    data=dossier(root,s,b)
    for kind in ('finance','semantic'):
        result=evaluate(data,kind,s['run']+'-final-'+kind)
        save(root/(kind+'.json'),result)
        print(task,kind,result['passed'],flush=True)


if __name__=='__main__':
    for task in sys.argv[1:]:finals(task)
