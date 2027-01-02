"""Check archived Pi packets and blinded model decisions against the local ledger."""
import re,sqlite3
from . import LAB,read,fingerprint
from .pilot import config
from .referee import RUBRICS,parse,review_prompt


def require(condition,reason):
    if not condition:raise ValueError(reason)


def database():
    return sqlite3.connect((LAB/'ledger/shared.sqlite3').resolve().as_uri()+'?mode=ro',uri=True)


def ticket(db,name,role,n,req,ans,*,expected_model=None,thinking=False):
    model=expected_model or config()['billing']['primary_model']
    payload=dict(model=model,messages=req['messages'],temperature=.4,max_tokens=min(req.get('max_tokens') or 4096,4096),
                 stream=True,stream_options={'include_usage':True},enable_thinking=thinking)
    if req.get('tools'):payload['tools']=req['tools']
    fp=fingerprint(payload)
    row=db.execute('select request_fp,role,model,observed_model,state,charged_micro,reserved_micro from tickets '
                   'where run_id=? and attempt_index=?',(name,n)).fetchone()
    a,b=ans['reservation'],ans['settlement']
    # Only an empty research transport failure may consume the entire reservation.
    # It cannot supply research content, review evidence or a positive grade.
    empty_fault=(role=='research' and set(ans)=={'fault','model_wait_s','settlement','reservation'}
                 and ans['fault']==504 and b['state']=='uncertain_interrupted' and b['observed_models']==[]
                 and b['charged_micro']==b['reserved_micro'])
    expected=('', 'uncertain_interrupted') if empty_fault else (model,'settled')
    require(row and row[:5]==(fp,role,model,*expected),'ticket mismatch '+name)
    require(a['request_fp']==fp and b['run_id']==name and b['attempt_index']==n and
            b['charged_micro']==row[5]<=row[6]==a['reserved_micro'] and not b['breaker_tripped'],'settlement')
    return row[5]


def research(db,root,s):
    require(s['run_mode']=='autonomous_cloud_model' and s['panel_kind']=='real_16y' and
            s['egress_scope']=='signed_aggregate_only' and s['run']==root.name,'run context')
    cost=sum(ticket(db,s['run'],'research',n,read(root/'requests'/f'{n}.json'),read(root/'answers'/f'{n}.json'))
             for n in range(1,s['calls']+1))
    require(cost==round(s['cny']*1e6),'incorrect research total')
    return cost


def blind(db,root,data,role):
    require(role in RUBRICS,'unknown role')
    result=read(root/(role+'.json'))
    require(result['role']==role and result['dossier']==fingerprint(data),'review target')
    veto=False
    cost=0
    for n in (1,2):
        uid='blind-'+role+'-'+root.name[2:]+'-'+str(n)
        ans=read(LAB/'referee'/(uid+'.json'))
        request=dict(messages=[dict(role='user',content=review_prompt(data,role,n))])
        cost+=ticket(db,uid,'blind_'+role,1,request,ans)
        raw=ans.get('content','')
        try:
            findings=parse(raw,role,set(data['metrics']))
        except (TypeError,ValueError,AttributeError):
            veto |= bool(re.search(r'"pass"\s*:\s*false',raw,re.I))
            continue
        passed=not veto and all(x['pass'] for x in findings.values())
        require(result['ticket']==uid and result['attempts']==n and result['response']==fingerprint(ans)
                and result['findings']==findings and result['prior_veto'] is veto and result['passed'] is passed,
                'review drift or cherry-picking')
        return passed,cost
    raise ValueError('incomplete review')
