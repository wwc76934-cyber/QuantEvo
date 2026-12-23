"""Pi tools share one validated graph, sealed via the existing paired evaluator."""
import json
import time
from pathlib import Path
import pandas as pd
from quantevo.p05i import control, fingerprint
from quantevo.p05m.contract import CLOCK, RULES, FIELDS, validate
from quantevo.p05n.facts import GATES, SECTIONS
from quantevo.p05n.workbench import write
from .graph import compile_graph

TOOLS=frozenset(('define_pair','measure_pair','portfolio','interpret'))
REFS=dict(mechanism='main.mean_ic challenge.mean_ic',method='plan.signal plan.challenge plan.target',
    support='main.mean_ic main.nw_t10 challenge.mean_ic challenge.nw_t10',
    against='main.mean_ic main.full_ctrl_t10 challenge.mean_ic bt.excess_1x',
    alternative='main.mean_ic challenge.mean_ic challenge.nw_t10',
    stability='main.early_ic main.mid_ic main.late_ic main.partial_ic main.full_ic main.corr_low_turn60',
    implementation='bt.beta bt.excess_0x bt.excess_1x bt.excess_2x bt.ir bt.sharpe bt.turnover',
    limits='main.days bt.beta',next='challenge.mean_ic bt.excess_2x')


def enable():
    # A dedicated CLI process per O run. Keep schema scans and signed receipt checks.
    from quantevo.p05b import egress_b
    from quantevo.p05c import gateway_c5
    egress_b.ALLOWED_PI_TOOLS=gateway_c5.ALLOWED_PI_TOOLS=TOOLS


def install(root):
    enable()
    (root/'config/ext.ts').write_bytes(Path(__file__).with_suffix('.ts').read_bytes())
    (root/'config/native-pair').touch()


def prompt(question,budget):
    return f"""Independent quantitative study. Budget {budget} CNY. Complete via native tools only. Task: {question}
1 define_pair: choose signed main (higher predicts higher return) and non-monotone alternative, hypothesis and rival explain both economic predictions and what separates them. history current (default) or continuous, min_names 30..60 default 40. Use only {','.join(FIELDS[:-1])}. hfq prices adjusted, amount trading value, volume shares, turn turnover rate. Check units and proxy limitations. Formulas support + - * / parentheses, abs/log/sign/sqrt/positive(x), lag/delta/ret(x,n) shift/difference/simple return n periods, mean/sum/min/max/std(x,n) trailing full window sample SD, corr(x,y,n) Pearson. Only outermost rank(x) average percentile or neutral(x) industry demeaning on joint active sample. Invalid log, zero divisors and missing observations propagate. Fields and windows inferred automatically.
2 measure_pair previews synthetic and seals on success before both evaluations. No post-seal changes.
3 portfolio(reason) runs preregistered main only. Top50 long-only biweekly, benchmark excess, beta not neutrality. No reverse tests. Joint requirements {GATES}. Cost attribution must start with zero cost excess.
4 interpret once with nine Chinese paragraphs, 70-130 characters each. mechanism (hypothesis), method (motivation and limitations of your precise design), support, against, alternative (weigh rival), stability (subperiods and exposures), implementation (costs and market exposure), limits, next. References, parameters, verified figures, directions and verdict are generated. No copied numbers, invented facts, certain causality or claims of proof. Explain conflicting signals carefully. If corrected use interpret with just affected paragraphs. Follow controller state until reviewed.
{RULES.split('The sealed notes')[0]}"""


def equivalent(a,b):
    x,y=(pd.DataFrame(z).rank(axis=1) for z in (a,b))
    return x.equals(y) or x.equals(pd.DataFrame(-b).rank(axis=1))


def define(args,question,*,ordered=False):
    a=dict(args)
    main,other=a.pop('main'),a.pop('challenge')
    h,r=a.pop('hypothesis'),a.pop('rival')
    history,floor=a.pop('history','current'),a.pop('min_names',40)
    if a or any(type(t)!=str or not 8<=len(t.strip())<=600 for t in [h,r]):
        raise ValueError('expected hypothesis and rival each 8..600 chars and no extra parameters')
    source,meta=compile_graph(main,other,ordered=ordered)
    def formula(expr,n):
        return f"signed score = {expr} ({n} rows)" + (' demean within industry_id' if 'neutral' in expr else '')
    p=dict(hypothesis=h+' Rival: '+r,signal=formula(main,meta['windows'][0]),
        challenge=formula(other,meta['windows'][1]),history=history,min_names=floor,
        lookback=meta['lookback'],fields=meta['fields'],target=CLOCK,
        timing='close t information only. Adjusted '+CLOCK,
        sample=f'CSI500 member and tradable ({history}), joint finite before cross section, floor {floor}',
        missing='No imputation. Full rolling windows including endpoint, shifts use lagged input only.',
        order='Higher predicts higher. ret simple, delta difference, log natural, positive lower clip at zero, std sample, corr Pearson, rank average percentile, neutral group demean.',
        controls=RULES.split('The sealed notes')[0].strip(),
        degenerate='Zero divisors, undefined transforms and constant correlations missing. No epsilon.',
        decision='Only primary portfolio. All seven required. '+json.dumps(GATES,ensure_ascii=False))
    raw=json.dumps(p,ensure_ascii=False,indent=2)
    error=validate(raw,question,strict=True)
    if error:raise ValueError(error)
    return source,raw,meta


def interpret(ws,s,a):
    if not a or set(a)-set(SECTIONS):raise ValueError('expected paragraphs '+','.join(SECTIONS))
    parts=s.setdefault('parts',{})
    bad=[]
    for k,v in a.items():
        if type(v)!=str or not 30<=len(v.strip())<=1500 or '{{' in v or '}}' in v:bad.append(k)
        else:parts[k]=v
    if bad:raise ValueError('send 30..1500 plain characters for '+','.join(bad))
    if set(parts)==set(SECTIONS):
        doc={k:[REFS[k].split(),parts[k]] for k in SECTIONS}
        write(ws,'discussion.json',json.dumps(doc,ensure_ascii=False))
    return dict(missing=sorted(set(SECTIONS)-set(parts)))


def dispatch(root,s,cfg,b,svc,elapsed):
    from quantevo.p05l.recovery import dispatch as run
    start=time.monotonic()
    ws=root/'workspace'
    op=b.get('action') if type(b)==dict else ''
    a=b.get('args') if type(b)==dict else None
    events=s.setdefault('native_calls',[])
    event=dict(action=op,call=s['calls'],request=fingerprint(a))
    events.append(event)
    def perform(**params):
        nonlocal svc
        ans,svc=run(root,s,cfg,dict(direction='1',**params),svc,elapsed+time.monotonic()-start)
        if ans.get('error') or ans.get('eligible') is False:
            raise ValueError(str(ans.get('error') or 'rejected, see controller diagnosis')[:300])
    try:
        if s.get('submitted') or s.get('draft_stop') or type(a)!=dict:raise ValueError('closed or invalid object')
        roles=control.roles(s)
        if op=='define_pair':
            if s.get('candidate_ready') or s['tools']:raise ValueError('sealed, new version required')
            compiler=define
            if s.get('protocol_p'):
                from quantevo.p05p.native import define as compiler
            source,raw,meta=compiler(a,s['question'])
            write(ws,'signals.py',source)
            write(ws,'notes.md',raw)
            s['definition']=dict(**a,**meta)
            event['version']=fingerprint([source,raw])
            event['dependencies']=meta
        elif op=='unavailable' and s.get('protocol_p') and not s.get('candidate_ready') and not s['tools']:
            if not isinstance(a.get('reason'),str) or not 15<=len(a['reason'])<=700:
                raise ValueError('describe missing data and reason in 15..700 characters')
            from quantevo.p05l.recovery import stop
            s['unidentifiable']=a['reason']
            stop(root,s,'unidentifiable')
        elif op=='measure_pair' and not a:
            if 'definition' not in s or 'challenge' in roles:raise ValueError('need unmeasured validated pair')
            for role,key in [('main','hypothesis'),('challenge','rival')]:
                if role not in roles:
                    perform(action='eval',role=role,hypothesis=s['definition'][key],ids=[])
                    if role not in control.roles(s):raise ValueError('missing verified '+role)
        elif op=='portfolio' and set(a)=={'reason'}:
            if 'challenge' not in roles or 'bt' in roles:raise ValueError('need measured pair without portfolio')
            ids=[roles['main']]
            if not s.get('selected'):perform(action='select',ids=ids,reason=a['reason'])
            perform(action='bt',ids=ids,label='primary')
        elif op=='interpret' and 'bt' in roles:event.update(interpret(ws,s,a))
        else:raise ValueError('unexpected arguments or stage, follow next action')
    except (SyntaxError,ValueError,KeyError,TypeError) as e:
        event['error']=str(e)[:300]
        if len(events)>=3 and all((z['request'],z.get('error'))==(event['request'],event['error']) for z in events[-3:]):
            from quantevo.p05l.recovery import stop
            stop(root,s,'repeated identical native error')
    return event,svc


def focus(s,board):
    r=board['roles']
    last=s.get('native_calls',[{}])[-1]
    board.pop('references',None)
    board['definition']=s.get('definition')
    if last.get('error'):board['problem']=last['error']
    if 'bt' in r:
        from quantevo.p05m.metric_signs import portfolio
        v=board['verified_metrics']
        if s.get('panel_kind')=='synthetic':
            board['tests']='Synthetic Top20, no real period inference'
        else:board['tests']=control.tests(dict(mechanism=False),r,v)
        board['portfolio_signs']=portfolio(v[r['bt']],beta=True)
        board['missing']=sorted(set(SECTIONS)-set(s.get('parts',{})))
        if s.get('discussion_error'):board['problem']=s['discussion_error']
        step='interpret: '+(','.join(board['missing']) or 'revise affected paragraphs only')
    elif 'challenge' in r:step='portfolio'
    elif not board['definition'] or (last.get('error') and not board['sealed']):step='define_pair'
    else:step='measure_pair'
    board['remaining']['next']=step
    if s.get('protocol_p'):
        from quantevo.p05p.native import focus as details
        details(s,board)


def enrich(plan,result):
    raw,claims,book=result
    f=book['facts']
    # Keep signed metric literals out of prose. Show decimal formula constants as exact fractions.
    from fractions import Fraction
    import re
    def formula(key):
        return re.sub(r'(?<![\w.])(?:\d+\.\d*|\.\d+)(?:[eE][+-]?\d+)?',
                      lambda m:'('+str(Fraction(m[0]))+')',plan[key])
    info=['## 封存方法',formula('signal'),formula('challenge'),plan['timing'],plan['sample'],
        plan['missing'],plan['degenerate'],plan['order'],'组合为多头持仓，仅回测登记主项。',
        '数据快照 '+f['main.mean_ic']['panel'],'主项源码 '+f['main.mean_ic']['source'],
        '反证源码 '+f['challenge.mean_ic']['source']]
    if f['bt.excess_0x']['value']<0:info.append('零成本超额已为负。')
    return raw+'\n'+'\n\n'.join(info)+'\n',claims,book
