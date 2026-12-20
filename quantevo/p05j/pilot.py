"""Pi research, independent readers and final reviews share a single bounded ledger."""
import os
import sys
from quantevo.p05g.runtime import prepare_session_g,run_session_g,snapshot_digest
from quantevo.p05g.autonomous import OpenAIChatDriverG
from quantevo.p05g.billing import SharedBillingLedgerG,UnlockPolicyG
from quantevo.p05i.pilot import config as original,previous,COMMON,OPEN,MATCHED,SCOPE,UNITS
from quantevo.p05i.audit import database,require
from . import TASKS,LAB,RUNS,CAP,read,save

METHOD="""
A period t statistic is the Newey-West t(10) on THAT period's daily rank IC. No t for a difference is supplied. Do not assert significance of period differences or use failure to reject as proof of zero. Describe period signs individually. Partial/full: first regress the SIGNAL cross-sectionally on specified controls with intercept, then compute daily Rank IC of residual against forward returns; t is NW t of that IC series, never a coefficient t. Quality checks (prefix, coverage) are separate. Historical requirements are seven: primary IC, primary NW t, three signs, partial, full, portfolio, challenge. No extra gates. No portfolio neutrality or attribution from beta, linear residuals or sign changes. Even if residual IC disappears it cannot measure the fraction explained by ret5. No absolute claim of independence, no cause, no implied profits from another sign. Discuss alternative explanations as hypotheses.
"""
INSTRUCTIONS="""
Choose one causal formula yourself. The challenge removes ret5 only. No forward target or future availability in either signal or mask: evaluator alone handles future labels. Use float64 inputs, current active AND finite primary AND finite ret5 for both signals before cross-sectional operations, minimum 30 names. No control availability filters besides ret5; evaluator handles the other controls. Use a simple vectorized implementation. Keep data universe, timing and sample explicit. Write a concise report with original analysis in Chinese. Use experiment IDs for comparisons. Your report should evaluate seven prespecified tests, including evidence both for and against; discuss each period's SIGN, both control sets, alternative explanations, selection limitations and costs, actual vs proxy turnover. Do not invent literature citations. Tables are filled by the controller including period t statistics. Explain trade-offs in words, no manual result numbers. Independent draft verification will flag problems before submission. Resolve the exact objections autonomously by editing report.md or claims.json only. Never revise notes, methods, experiments or results to obtain approval. Do not merely add a disclaimer to contradictory prose.
"""


def config():
    cfg=original()
    cfg.update(j=True)
    cfg['arms']['J']=dict(cfg['arms']['I'])
    cfg['billing']['authorized_paid_cny']=CAP/1e6
    return cfg


def prior():
    with database() as db:
        i=db.execute('select sum(charged_micro) from tickets').fetchone()[0]
    h=previous()
    require((h,i)==(8880804,4987088) and h+i+CAP<=20000000,'old ledger changed')
    return h+i


def driver(role):
    if os.getenv('P05J_AUTHORIZED')!='6.12':raise PermissionError('J authorization required')
    prior()
    cfg=config()
    db=SharedBillingLedgerG(LAB/'ledger/shared.sqlite3',global_cap_cny=CAP/1e6,per_run_cap_cny=1.5,cfg=cfg)
    return OpenAIChatDriverG(model_id=cfg['billing']['primary_model'],ledger=db,cfg=cfg,
        unlock_policy=UnlockPolicyG(CAP/1e6,True,True,'signed_aggregate_only'),role=role,temperature=.4)


def run(task):
    cfg=config()
    d=driver('research')
    require(not (RUNS/('j-'+task)).exists(),'one attempt per task')
    require(d.ledger.summary()['remaining_cny']>=2,'review reserve')
    question=TASKS[task]+' 反证只剥离过去五日收盘收益 ret5 的线性影响。'
    root=prepare_session_g(name='j-'+task,question=question,arm='J',base_dir=RUNS,cfg=cfg,
        task_id=task,extra_state=dict(mechanism=False,strict_sample=True,inference_checks=True,j=True,
                                      prefix_claim_check=True))
    prompt=question+'\n'+COMMON+OPEN+MATCHED+SCOPE+UNITS+METHOD+INSTRUCTIONS
    (root/'config/prompt').write_text(prompt,encoding='utf8')
    s=read(root/'state.json')
    s['config']=snapshot_digest(root/'config')
    save(root/'state.json',s)
    print('start',task,flush=True)
    out=run_session_g(root,driver=d,cfg=cfg)
    print(task,out['state']['status'],out['state']['calls'],out['acceptance'],flush=True)


if __name__=='__main__':
    for task in sys.argv[1:]:run(task)
