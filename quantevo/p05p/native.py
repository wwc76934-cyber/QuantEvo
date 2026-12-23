"""P-only definitions and repair locations on top of the O Pi transport."""
import json
from pathlib import Path
from quantevo.p05o import native as old
from .semantics import feasibility
from .reason import PURPOSES,locate,digest_board


def prompt(q,budget):
    return old.prompt(q,budget)+"""
P1. Declare purpose and expected sign of the signed challenge (not the underlying quantity).
robustness positive; competition or direction positive/negative; negative_control or placebo null;
incremental positive/negative, always unknown without a conditional test. The original seven gates
stay independent. Describe what result challenges your prediction. No field proxies. Raw amount/volume
cannot be compared with adjusted prices. Intraday spans open to close; overnight previous close to open.
If unidentifiable call unavailable with missing data and why. All facts and tests are generated.
Write nine substantial paragraphs of bounded economic reasoning. No literal metrics. No causal shares
from separate regressions, no comparison of significance as a test of differences. Address substantive
conflicts. Distinguish hypothetical and demonstrated outcomes. Mark proposed work explicitly.
Use signed_summary and locations. Repair only the affected paragraphs, keeping the rest intact."""


def install(root):
    old.install(root)
    schema(root)
    enable()


def enable():
    old.enable()
    from quantevo.p05b import egress_b
    from quantevo.p05c import gateway_c5
    egress_b.ALLOWED_PI_TOOLS=gateway_c5.ALLOWED_PI_TOOLS=old.TOOLS|{'unavailable'}


def schema(root):
    file=root/'config/ext.ts'
    src=file.read_text('utf8').replace('main:text, challenge:text,',
        'purpose:{type:"string",enum:'+json.dumps(list(PURPOSES))+'},expected:{type:"string",enum:["positive","negative","null"]},main:text, challenge:text,')
    src=src.replace('["main","challenge","hypothesis","rival"]','["main","challenge","hypothesis","rival","purpose","expected"]')
    file.write_bytes((src.rstrip()[:-1]+
        '  tool("unavailable","Stop before measurement. Explain missing input and identification limit.",{reason:text},["reason"])\n}\n').encode())
    (root/'config/p1').touch()


def define(args,question):
    a=dict(args)
    purpose=a.pop('purpose')
    expected=a.pop('expected')
    if purpose not in PURPOSES or expected not in PURPOSES[purpose]:
        raise ValueError('incompatible challenge purpose and expected direction')
    units=feasibility(question,a['main'],a['challenge'])
    src,raw,meta=old.define(a,question,ordered=True)
    plan=json.loads(raw)
    plan['decision']+=' P1='+json.dumps(dict(purpose=purpose,expected=expected))
    plan['order']+=' Float64 before arithmetic. For sum and mean accumulate each full window separately, oldest to newest in order, no running compensation. Divide once at the end for mean. P1 evaluates signed challenge separately. Intraday open to same close, overnight previous close to open.'
    return src,json.dumps(plan,ensure_ascii=False,indent=2),dict(meta,units=units)


def focus(s,board):
    if 'bt' not in board['roles'] or s['panel_kind']=='synthetic':return
    board['signed_summary']=digest_board(board['roles'],board['verified_metrics'],s['definition'])
    board['locations']=s.get('locations',[])[:8]
    board['preserve']=[k for k in s.get('parts',{}) if not any(x['section']==k for x in board['locations'])]
    if not board['locations']:board.pop('preserve')


def inspect(s,roles):
    found=locate(s.get('parts',{}),roles)
    return [item['section']+' @'+str(item['offset'])+' '+item['reason'] for item in found]
