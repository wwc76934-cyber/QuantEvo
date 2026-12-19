"""Canonical metrics used in projection, typed references, claims and report rendering."""
import re,math,unicodedata
from quantevo.p05d.evidence import fields
from . import fingerprint


def values(r):
    s=r.get('statistics') or {}
    inc=s.get('incremental_ols') or {}
    b=r.get('backtest') or {}
    f=b.get('fee_1x') or {}
    v=fields(r,r)|dict(days=s.get('days'),coverage=s.get('coverage_ratio'),p=s.get('p_two_sided'),
        partial_ic=inc.get('resid_size_ind_beta_ic'),partial_t=inc.get('resid_size_ind_beta_nw_t10'),
        full_ic=inc.get('resid_full_ctrl_lowturn_vol_ret5_size_ind_ic'),ann_return=f.get('Ann_Return'),
        sharpe=f.get('Sharpe'),**{'corr_'+k:x for k,x in (s.get('baseline_rank_corrs') or {}).items()},
        **(s.get('causal_regimes') or {}))
    return {k:x for k,x in v.items() if type(x) in (int,float) and math.isfinite(x)}


ALIASES={'mean':'mean_ic','mean_rank_ic':'mean_ic','rank ic':'mean_ic','rankic':'mean_ic',
    't10':'nw_t10','ann_excess':'excess_1x','fee_0x_ann_excess':'excess_0x',
    'fee_2x_ann_excess':'excess_2x','expost_beta':'beta','ann_oneway_turnover':'turnover',
    'resid_full_ctrl_nw_t10':'full_ctrl_t10','resid_full_ctrl_lowturn_vol_ret5_size_ind_ic':'full_ic'}
REF=re.compile(r'\{\{(exp\d+)\.(\w+)\}\}')
NUM=r'([+\-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?)\s*(%|bps?)?'
ID=re.compile(r'(?<![a-z0-9])exp\d+(?![a-z0-9])')


def canonical(k):
    return ALIASES.get(k.lower().strip(),k.lower().strip())


def rendered(k,v):
    return f'{v*100:.4f}%' if k.startswith('excess_') or k=='ann_return' else str(v)


def validate(text,records):
    """Only bind numeric cells by column or direct assignment. Never choose a nearby number."""
    errors=[]
    text=unicodedata.normalize('NFKC',text).lower().replace('−','-').replace(chr(96),'').replace('**','')
    metrics=set(ALIASES)|{k for r in records.values() for k in values(r)}
    key='|'.join(sorted(map(re.escape,metrics),key=len,reverse=True))
    bind=re.compile(r'(?<![a-z_])('+key+r')\s*(?:=|:|为|是|is\b|was\b|\s)\s*'+NUM)
    def check(i,k,x,unit):
        k=canonical(k)
        actual=values(records.get(i,{})).get(k)
        cited=float(x)/{'%':100,'bp':10000,'bps':10000,None:1}[unit]
        if actual is None or not math.isclose(cited,actual,rel_tol=.00001,abs_tol=.0000051) or cited*actual<0:
            errors.append(f'bad_binding:{i}.{k}={x}{unit or ""}')
    for i in set(ID.findall(text))-set(records):errors.append('unknown:'+i)
    headers=[]
    for line in text.splitlines():
        if '|' in line:
            cells=[c.strip() for c in line.strip().strip('|').split('|')]
            if any(k in metrics for k in cells) and not ID.search(line):
                headers=cells
                continue
            ids=ID.findall(line)
            if len(ids)==1 and len(headers)==len(cells):
                for k,c in zip(headers,cells):
                    m=re.fullmatch(NUM,c)
                    if k in metrics and m:check(ids[0],k,*m.groups())
        else:headers=[]
        parts=re.split('('+ID.pattern+')',line)
        for i,part in zip(parts[1::2],parts[2::2]):
            for m in bind.finditer(part):check(i,*m.groups())
    return errors


def render(text,records,hashes,*,frozen_v1=False):
    citations=[]
    def replace(m):
        i,k=m.groups()
        k=canonical(k)
        r=records[i]
        v=values(r)[k]
        citations.append(dict(experiment_id=i,metric_name=k,signed_value=v,unit='decimal' if k.startswith('excess') else 'ratio',
            data_snapshot=r['data_snapshot_sha256'],source_code_hash=hashes[i],receipt_fingerprint=fingerprint(r)))
        return rendered(k,v)
    output=REF.sub(replace,text)
    if '{{' in output or '}}' in output:raise ValueError('malformed metric')
    # Never infer a new metric/experiment pairing for an already bound value.
    # Permit reproduction of the frozen pilot, including its false positives.
    check_text=output if frozen_v1 else REF.sub('BOUND',text)
    return output,citations,validate(check_text,records)
