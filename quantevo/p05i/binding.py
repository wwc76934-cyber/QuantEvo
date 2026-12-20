"""Typed expressions are resolved against authenticated records exactly once."""
import re, unicodedata
from quantevo.p05h.metrics import values, canonical, rendered, validate, ID
from . import fingerprint

ALIASES={'full_ctrl_ic':'full_ic','full_ic_nw_t10':'full_ctrl_t10','full_ctrl_t':'full_ctrl_t10',
         'partial_ic_t':'partial_t','partial_ic_nw_t10':'partial_t','ic_2010_2016':'early_ic',
         'ic_2017_2021':'mid_ic','ic_2022_2025':'late_ic','corr_beta':'corr_rolling_beta60',
         'high_vol_ic':'causal_high_vol_ic','low_vol_ic':'causal_low_vol_ic'}
TOKEN=re.compile(r'\{\{([a-zA-Z0-9_]+)\.([a-zA-Z_0-9]+)\}\}')
EVAL=('mean_ic','nw_t10','partial_ic','partial_t','full_ic','full_ctrl_t10','early_ic','mid_ic','late_ic',
      'corr_ret5','corr_low_turn60','corr_vol10','corr_rolling_beta60','implied_turnover')
BT=('excess_0x','excess_1x','excess_2x','turnover','beta','ir','ann_return')
FRACTION={'excess_0x','excess_1x','excess_2x','ann_return'}
REQUIRED={'mean_ic','nw_t10','partial_ic','partial_t','full_ic','full_ctrl_t10','early_ic','mid_ic','late_ic'}
RAW=re.compile(r'(?<![.\w])(?:[+-]?\d*\.\d+|\d+(?:\.\d+)?\s*(?:%|bps?\b))|(?<!\d)\d+\.\d+')


def metrics(r):
    p=r.get('causality') or {}
    return values(r)|{'prefix_'+k:p[k] for k in ('max_abs_diff','na_mismatch_cells')
                      if type(p.get(k)) in (float,int)}


EXTRA=('days','coverage','causal_high_vol_ic','causal_low_vol_ic','corr_log_float_mv','corr_mom_230_20',
       'prefix_max_abs_diff','prefix_na_mismatch_cells')


def bind(raw,records,hashes,roles,strict=True,extended=False):
    """Keep the source and origin of each cell, independent of nearby row/column labels."""
    errors=[]
    cells=[]
    def cell(e,k):
        key=ALIASES.get(k,canonical(k))
        r=records.get(e)
        if not r or key not in metrics(r):
            errors.append('unavailable '+e+'.'+k)
            return 'UNBOUND'
        x=metrics(r)[key]
        cells.append(dict(experiment_id=e,metric_name=key,signed_value=x,
            unit='decimal' if key in FRACTION else 'ratio',display=rendered(key,x),
            data_snapshot=r['data_snapshot_sha256'],source_code_hash=hashes[e],
            receipt_fingerprint=fingerprint(r)))
        return cells[-1]['display']
    def replace(m):
        label,key=m.groups()
        i=roles.get(label,label)
        if key!='table':return cell(i,key)
        if i not in records:
            errors.append('unknown table '+label)
            return 'UNBOUND'
        keys=BT if records[i]['receipt_kind']=='strategy_backtest' else EVAL
        lines=[f'| {label} · {i} | 数值 |','|---|---:|']
        if extended:
            if keys==BT:
                legend='回测单独计量。turnover 为实际年化单边换手倍数。ann_return 是标准费率绝对年化收益，excess 是各档年化超额收益。beta 为事后估计。'
                keys+=('sharpe',)
            else:
                legend='该行组的 corr 均为此实验输出的截面秩相关，low_turn60 取换手均值的负数。高低波动按市场日期划分。coverage 为比例，implied_turnover 仅为年化换手代理倍数。'
                keys+=EXTRA
            lines=[legend,'']+lines
        lines.extend('| '+k+' | '+cell(i,k)+' |' for k in keys)
        return '\n'+'\n'.join(lines)+'\n'
    report=TOKEN.sub(replace,raw)
    prose=TOKEN.sub('BOUND',raw)
    if '{{' in report or '}}' in report:errors.append('malformed expression')
    errors.extend(validate(prose,records))
    if strict:
        plain=unicodedata.normalize('NFKC',prose).replace('−','-')
        if RAW.search(plain):errors.append('remove hand-written decimals/percentages; cite verified fields')
        if re.search(r'BOUND\s*(?:%|bp[s]?\b)|[−+-]\s*BOUND',plain):errors.append('do not add signs/units to tokens')
        assignment=re.sub(r'(?i)\bbeta\s*为\s*\d+\s*(?:个交易日|日)\s*滚动','rolling beta',plain)
        if re.search(r'(?i)(?:mean_ic|nw_t10|excess_[012]x|beta|turnover|full_ic|rank\s*ic)\s*(?:=|为|:)\s*[+-]?\d',assignment):
            errors.append('literal metric assignment')
        if len(plain.strip())<350:errors.append('incomplete research explanation')
        used={(c['experiment_id'],c['metric_name']) for c in cells}
        for role,i in roles.items():
            expected=set(BT)-{'ann_return'} if role=='bt' else REQUIRED
            if not all((i,k) in used for k in expected):errors.append('include {{'+role+'.table}}')
    return report,cells,sorted(set(errors))
