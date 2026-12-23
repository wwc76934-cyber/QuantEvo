"""Unified workbench and trial path. Trial questions are never loaded by launch()."""
import os,re,sqlite3
from quantevo.p05j.pilot import config as base,COMMON,OPEN,MATCHED,SCOPE,UNITS,METHOD,INSTRUCTIONS
from quantevo.p05g.runtime import prepare_session_g,run_session_g,snapshot_digest
from quantevo.p05g.autonomous import OpenAIChatDriverG
from quantevo.p05g.billing import SharedBillingLedgerG,UnlockPolicyG
from quantevo.p05i.audit import require
from quantevo.p05b.egress_b import scan_json_for_egress
from . import RUNS,OUT,LAB,DB,CAP,read,save,fingerprint

ADAPT="""For this topic choose an economically motivated hypothesis, sign, window, falsification/control variable(s), comparison design and stability diagnostic yourself. Choose whether and how to refine before sealing. State why the test discriminates alternatives and how to interpret both outcomes. No post-result search or changing the primary. Use only as-of information. For accounting data require verified point-in-time availability; otherwise stay with observed daily market fields. The public historical screening endpoints are common across studies."""
GUIDE="""Plan backwards: main and genuinely discriminating matched challenge, then select and bt on MAIN, claims and report. Write code and run one eval in the same bash request. During challenge prefer writing ONLY /workspace/variant.py defining challenge(d, primary) where primary is the signed masked DataFrame from the exact frozen main. Include imports. Invoke normal eval --role challenge. Controller composes it with main. Delete variant.py if switching to independent factor.py. No duplicate primary calculation. Agree on mask before ranking, standardizing or regressing. Preserve missing values, specify ddof, minimum observations, denominator guards, active membership, treatment of degeneracy, window endpoints and exact scaling. Explicitly distinguish data NaN from zero. Check any claimed mathematical bound. Do not use future availability to form signals.
Synthetic validation runs automatically. On a failure inspect actual failing line and file, explain diagnosis in a code comment and make a substantive change preserving sealed design. Never resubmit unchanged bytes. If infeasible document partial.md and stop. Once submitted for verification edit only report/claims in response to exact objections. Cite IDs and consider each sign, gate, contrary evidence, alternative explanation and selection limit. Avoid causal attribution and conclusions outside the tested implementation."""
COMPAT="""Common interface: price fields hfq_open, hfq_close, hfq_high, hfq_low are adjusted. Target open(t+6)/open(t+1)-1. Evaluate only as-of t. A challenge can use a standalone replacement factor.py or write variant.py defining challenge(d, primary) to transform frozen main, then eval --role challenge. Optional literal Python STRATEGY = {"top_k":50,"frequency":"biweekly"} documents the standard benchmark. Use the same sample and no future filters. Market volatility groups dates. Both residual control t statistics concern Rank IC. Period t tests are for levels only. Full tables include signed period evidence. Document any additional strategy ideas as untested."""
FLEX=OPEN.replace('only a one-variable cross-sectional OLS residualization of the primary factor against the specified nuisance','a prespecified discriminating control or falsification variant chosen by you, tested for retained positive signal')


def config():
    c=base()
    c['k']=True
    for a in ('K','E1'):c['arms'][a]=dict(c['arms']['B0'])
    if LAB.name in ('p05l','p05m','p05n','p05o','p05p'):c['arms']['L']=dict(c['arms']['B0'])
    if LAB.name in ('p05m','p05n','p05o','p05p'):c['arms']['M']=dict(c['arms']['B0'])
    if LAB.name in ('p05n','p05o','p05p'):
        for a in (('N','T','O') if LAB.name in ('p05o','p05p') else ('N','T')):c['arms'][a]=dict(c['arms']['B0'])
    c['billing']['authorized_paid_cny']=CAP
    return c


def payment_guard(path):
    if not path.exists():return
    with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as db:
        row=db.execute("select max(rowid) from tickets where state='uncertain_http_402'").fetchone()[0]
    if row and os.getenv(LAB.name.upper()+'_RESTORED_AFTER')!=str(row):
        raise PermissionError(f'HTTP 402. Check account before resuming. Last payment failure ticket {row}.')


class GuardedDriver(OpenAIChatDriverG):
    def complete(self,**kwargs):
        payment_guard(DB)
        if LAB.name=='p05p':
            from quantevo.p05p import schedule
            self.cfg['p05p_thinking']=schedule(RUNS/kwargs['run_id'],kwargs['attempt_index'],kwargs['sanitized_request']) if self.role=='research' else (
                self.role=='n_design' and kwargs['run_id'].endswith('-on'))
        return super().complete(**kwargs)


def driver(role,budget=1.5,*,strong=False):
    if LAB.name=='p05p':
        from quantevo.p05p import authorize
        authorize(LAB,DB,CAP)
    elif os.getenv(LAB.name.upper()+'_AUTHORIZED')!=str(CAP):raise PermissionError(LAB.name+' authorization required')
    require(.01<=budget<=1.5,'chain limit')
    cfg=config()
    model=cfg['billing']['primary_model']
    require(model=='deepseek-ai/DeepSeek-V4.1-Flash','model')
    if LAB.name in ('p05n','p05o'):
        if LAB.name=='p05n':from quantevo.p05n import DESIGN
        else:from quantevo.p05o import DESIGN
        prior='p05n/summary.json' if LAB.name=='p05o' else 'p05m/final.json'
        require(DESIGN.get('prior_micro',DESIGN.get('prior'))==read(OUT.parent/prior)['cumulative_micro']
                and DESIGN.get('prior_micro',DESIGN.get('prior'))+CAP*1000000<=20000000,'prior costs')
        if strong:model=DESIGN['strong']
    db=SharedBillingLedgerG(DB,global_cap_cny=CAP,per_run_cap_cny=budget,cfg=cfg)
    payment_guard(DB)
    return GuardedDriver(model_id=model,ledger=db,cfg=cfg,
           unlock_policy=UnlockPolicyG(CAP,True,True,'signed_aggregate_only'),role=role,temperature=.4)


def safe(payload):
    if scan_json_for_egress(payload,'controller',allow_synthetic_ids=False):
        raise PermissionError('blocked egress')
    return payload


def once(uid,role,prompt):
    path=LAB/'readers'/(uid+'.json')
    request=safe(dict(messages=[dict(role='user',content=prompt)]))
    if not path.exists():
        answer=driver(role).complete(run_id=uid,chain_id=uid,attempt_index=1,sanitized_request=request)
        save(path,dict(request=request,answer=answer))
    record=read(path)
    require(record['request']==request,'dossier drift')
    return record['answer']


def prompt(question,arm,mode,budget,*,preview=False,p=False):
    if p:
        from quantevo.p05p.native import prompt as runtime_prompt
        return runtime_prompt(question,budget)
    if arm=='O':
        from quantevo.p05o.native import prompt as runtime_prompt
        return runtime_prompt(question,budget)
    if arm in ('N','T'):
        from quantevo.p05n.workbench import instructions
        return instructions(question,budget,arm,preview=preview)
    if arm=='M':
        from quantevo.p05m.contract import instructions
        return instructions(question,budget)
    if arm=='L':
        from quantevo.p05l.design import instructions
        return instructions(question,budget)
    text=question+'\n'+COMMON.replace('1.50 yuan',f'{budget:.2f} yuan')
    if arm in ('J','E1'):
        text+=OPEN+MATCHED+SCOPE+UNITS+METHOD+INSTRUCTIONS
        if arm=='E1':
            from .rsi import patch
            text+='\n'+patch()
        return text
    text+=(OPEN if mode=='controlled' else FLEX+ADAPT)+'\n'+COMPAT
    if arm=='K':
        text+='\n'+SCOPE.split('Check the actual')[0]+UNITS+METHOD+GUIDE
    return text


def location(slug):
    require(bool(re.fullmatch('[a-z][a-z0-9-]{1,45}',slug)),'invalid id')
    return RUNS/('k-'+slug)


def launch(slug,question,mode,arm='K',budget=1.5,*,workbench=False,revision=None,preview=False,reasoning='A'):
    p=arm=='P'
    if p:arm='O'
    if not p and reasoning!='A':raise ValueError('reasoning requires P')
    path=location(slug)
    if preview:require(arm=='N' and LAB.name in ('p05n','p05o','p05p'),'preview for N only')
    text=safe(prompt(question,arm,mode,budget,preview=preview,p=p))
    d=driver('research',budget,strong=LAB.name=='p05n' and slug.endswith('-pro'))
    require(d.ledger.summary()['remaining_cny']>=budget+.35,'insufficient reserve')
    root=prepare_session_g(name=path.name,question=question,arm=arm,base_dir=RUNS,cfg=config(),model_id=d.model_id,
        task_id=slug,extra_state=dict(mechanism=False,strict_sample=True,inference_checks=True,j=True,k=True,
                 prefix_claim_check=True,mode=mode,chain_cap=budget,remaining_cny=budget,workbench=workbench))
    (root/'config/prompt').write_text(text,encoding='utf8')
    state=read(root/'state.json')
    if LAB.name=='p05p':state.update(protocol_p=p,reasoning=reasoning)
    if revision:state['revision']=revision
    if preview or arm=='O':state['pair_preview']=True
    if arm=='O':
        from quantevo.p05o.native import install
        if p:from quantevo.p05p.native import install
        install(root)
    if arm in ('M','N','T','O'):state.update(metric_sign_guard=True,method_scope_v2=True)
    state['config']=snapshot_digest(root/'config')
    save(root/'state.json',state)
    execute(root)


def execute(root):
    state=read(root/'state.json')
    if state['arm']=='O':
        from quantevo.p05o.native import enable
        if state.get('protocol_p'):from quantevo.p05p.native import enable
        enable()
    print('start',root.name,flush=True)
    result=run_session_g(root,driver=driver('research',state['chain_cap'],strong=LAB.name=='p05n' and root.name.endswith('-pro')),cfg=config())
    s=result['state']
    print(root.name,s['calls'],s['status'],result['acceptance'],flush=True)
    if result['acceptance']['engineering']:
        from .review import finals
        finals(root)
        if s.get('workbench'):
            from .reference import replay
            replay(s['task_id'])
            if LAB.name in ('p05m','p05n','p05o','p05p'):
                from quantevo.p05l.stress import check_task
                check_task(s['task_id'])
            print(read(root/'bound.json')['report'],flush=True)
