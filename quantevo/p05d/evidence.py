"""v3.1 strict structured attribution. Never infer a metric from an isolated number."""
import math
import re
from decimal import Decimal,InvalidOperation
from . import fingerprint

EXTRA={'early_ic':'early_2010_2016','mid_ic':'mid_2017_2021','late_ic':'late_2022_2025'}


def fields(exp,bt=None):
    s=exp.get('statistics') or {}
    inc=s.get('incremental_ols') or {}
    b=(bt or {}).get('backtest') or {}
    f=b.get('fee_1x') or {}
    vals=dict(mean_ic=s.get('mean_rank_ic',s.get('mean')),nw_t10=s.get('nw_t10',s.get('t10')),
       full_ctrl_t10=inc.get('resid_full_ctrl_nw_t10'),
       implied_turnover=s.get('implied_biweekly_topK_ann_turnover',s.get('implied_turnover')),
       low_turn_corr=(s.get('baseline_rank_corrs') or {}).get('low_turn60'),
       excess_1x=f.get('Ann_Excess'),excess_0x=b.get('fee_0x_ann_excess',(b.get('fee_0x') or {}).get('Ann_Excess')),
       excess_2x=b.get('fee_2x_ann_excess',(b.get('fee_2x') or {}).get('Ann_Excess')),
       beta=f.get('ExPost_Beta'),turnover=f.get('Ann_OneWay_Turnover'),ir=f.get('IR'))
    for k,name in EXTRA.items():
        vals[k]=((s.get('period_mean_rank_ic') or {}).get(name) or {}).get('mean_ic')
    return {k:v for k,v in vals.items() if type(v) in (float,int) and math.isfinite(v)}


def verify(claim,receipt,*,expected_code,authenticated):
    """Caller must supply authentication from the controller, not a report or archive flag."""
    if authenticated is not True:
        return 'unknown'
    code=receipt.get('factor_code_sha256') or receipt.get('code_sha256')
    if not code or code!=expected_code or claim.get('code')!=code or claim.get('source')!=fingerprint(receipt):
        return 'wrong_source'
    if not receipt.get('experiment_id') or claim.get('id')!=receipt.get('experiment_id'):
        return 'wrong_experiment'
    k=claim.get('metric')
    v=fields(receipt,receipt).get(k)
    if v is None:
        return 'missing'
    unit='annual_fraction' if k.startswith('excess_') else 'times_per_year' if 'turnover' in k else 'unitless'
    if claim.get('unit')=='percent' and unit=='annual_fraction':
        v=Decimal(str(v))*100
    elif claim.get('unit')!=unit:
        return 'wrong_unit'
    try:
        got=Decimal(str(claim.get('value')))
        if not got.is_finite() or got!=Decimal(str(v)):
            return 'wrong_value'
    except InvalidOperation:
        return 'wrong_value'
    sign='positive' if v>0 else 'negative' if v<0 else 'zero'
    return 'verified' if claim.get('direction')==sign else 'wrong_direction'


def screen(report,values):
    # Legacy prose cannot authenticate an experiment. Retain only exact labelled candidates.
    hits=[]
    for k,v in values.items():
        labels={'mean_ic':'mean_rank_ic|rankic|mean_ic','nw_t10':'nw_t10|nw t10',
                'full_ctrl_t10':'resid_full_ctrl_nw_t10|full_ctrl_t10','excess_1x':'fee_1x.ann_excess|excess_1x'}
        pat=r'(?<!\w)(?:'+labels.get(k,k)+r')\s*[:=]\s*([+-]?(?:\d*\.)?\d+)(?![0-9.%\w])'
        if any(Decimal(m)==Decimal(str(v)) for m in re.findall(pat,report,re.I)):
            hits.append(k)
    return hits


def process(registration,execution,decision,artifact,receipt):
    if not registration or not execution or not receipt:
        return dict(prior=None,reuse=None)
    prior=registration['time']<execution['time'] and registration['hypothesis']==execution['hypothesis']
    reuse=bool(decision and artifact and decision.get('evidence')==fingerprint(receipt)
               and execution['time']<decision['time']<artifact['time']
               and decision.get('new_code')==artifact['code']!=execution['code'])
    return dict(prior=prior,reuse=reuse)
