"""P04-b trusted host. No candidate import path."""
import json
import math
from quantevo.p04 import ROOT, LAB_ROOT, save, read, digest, AGENTS_H0

OUT=ROOT/'experiments/p04b'
LAB=LAB_ROOT/'p04b'
CFG=read(ROOT/'configs/p04b.json')
BOOK=LAB/'ledger'
GRANTS=LAB/'tickets'


def config(key,calls=14):
    c=read(ROOT/'configs/p04.json')
    model,ctx,i,o,cache=CFG['models'][key]
    if CFG['cap']!=20 or calls not in (3,6,8,14,24):
        raise ValueError('unapproved cap')
    # Service max_tokens excludes reasoning. Reserve the full documented
    # thinking range even when requesting the lower limit.
    upper=CFG['output']+32768
    reserve=math.ceil(ctx*i+upper*o)/1e6
    s={'context':ctx,'output':upper,'visible_output':CFG['output'],'thinking_budget':512}
    for scope,(n,t,money) in CFG['limits'].items():
        s[scope]=dict(calls=calls if scope=='run' else n,tokens=t+ctx+upper,
                      cny=money if scope=='global' else round(money+reserve,6))
    c.update(stage='P04b',model=model,allowed_models=[model],strict=s,enable_thinking=True,
             prices_cny_per_mtok={model:dict(input=i,output=o)},max_transient_retries=1,
             temperature=CFG['temperature'],stage_cap_cny=20,upstream_timeout_s=95)
    return c


def rows(run=None):
    f=BOOK/'ledger.jsonl'
    return [r for r in map(json.loads,f.read_text('utf8').splitlines()) if not run or r['run']==run] if f.exists() else []
