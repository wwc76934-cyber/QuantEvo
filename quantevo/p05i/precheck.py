"""Additional pre-submission checks used prospectively only. Never edit researcher text."""
import re

QUESTIONS={
 'location':'在动态中证500中，收盘价处在当日最高价与最低价之间的位置能否构成同时通过预测、增量、稳健与交易检验的截面因子？自主确定经济方向、具体公式和窗口。反证只对过去五日收盘收益 ret5 做单变量线性残差化。',
 'efficiency':'在动态中证500中，基于历史收盘价路径的净变动与沿途总变动构造方向效率信号。自主确定方向、窗口、具体公式与经济解释。研究能否同时满足预测、增量、稳健与交易条件。反证只对过去五日收盘收益 ret5 做单变量线性残差化。'}

METHOD="""
Method definitions: partial and full control tests each regress the SIGNAL on the stated controls, then compute Rank IC of residual vs forward returns. Their t values are NW t of daily residual IC, NOT coefficient t statistics. Do not redefine these tests. Use exact stated controls. Keep nuisance removal out of the main signal. Write vectorized code. No rolling apply.
Before closing, explicitly check primary early/mid/late point estimates individually against the table. Describe changes after residualization as observations only. Check every sign. Distinguish joint thresholds from quality checks. Explain whether any historical gate failed and provide a balanced case for and against. Avoid unsupported absolutes about mechanisms, causation, significance of differences, or other strategies.
"""


def consistency(raw,values,*,negation=False):
    errors=[]
    periods=[values.get(k) for k in ('early_ic','mid_ic','late_ic')]
    if None in periods:return ['missing primary period IC']
    lines=re.split(r'[。！？\n]',raw)
    for line in lines:
        if re.search(r'挑战|反证|残差|exp2',line) and not re.search(r'主因子|主信号|exp1',line):
            continue
        matched=re.search(r'(?:三(?:个)?(?:子期|时期|期|段)|早[、/中晚]+期?)[^。]{0,10}?(?:均|都|全都|全部)(?:为|是)?(非正|非负|正|负)',line)
        if matched:
            valid={'非正':max(periods)<=0,'非负':min(periods)>=0,'正':min(periods)>0,'负':max(periods)<0}
            inverse=negation and bool(re.search('(?:并非|并不|不是)(?:均|都|全都|全部)',matched[0]))
            if valid[matched[1]]==inverse:errors.append('recheck primary early/mid/late signs against the signed table')
        if re.search(r'low_turn60.{0,12}正相关.{0,9}(?:与|偏向)高换手.{0,4}(?:正相关|相关)',line):
            errors.append('low_turn60 is NEGATIVE average turnover. Check sign interpretation.')
        if re.search(r'不依赖短期反转|排除.{0,5}反转|完全由.{0,8}驱动',line) and not re.search(r'不能|无法|不可',line):
            errors.append('residual test does not identify drivers or independence')
    return sorted(set(errors))


def inference_errors(raw,challenge):
    """Post-study regression guard. Called only on new submissions, not on archived grades."""
    errors=[]
    text=raw.replace('**','')
    if re.search(r'(?:几乎|基本|近乎)?(?:全部来自|完全由|全都由).{0,30}(?:ret5|反转|解释)',text,re.I):
        errors.append('a single residual check cannot quantify attribution')
    if re.search(r'(?:区间|分期|三段|子期).{0,60}均不显著',text):
        periods=challenge.get('statistics',{}).get('period_mean_rank_ic',{})
        stats=[p.get('nw_t10') for p in periods.values() if isinstance(p,dict)]
        if len(stats)!=3 or any(type(x) not in (int,float) or abs(x)>=2 for x in stats):
            errors.append('check challenge subperiod significance against individual NW t values')
    return errors
