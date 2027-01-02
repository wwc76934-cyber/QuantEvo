"""Real Pi trials. No access to held-out questions or private answers."""
import os,sys,sqlite3
from quantevo.p05g.runtime import prepare_session_g,run_session_g,load_cfg,snapshot_digest
from quantevo.p05g.autonomous import OpenAIChatDriverG
from quantevo.p05g.billing import SharedBillingLedgerG,UnlockPolicyG
from . import HLAB,LAB,RUNS,read,save,CAP_MICRO

from .precheck import QUESTIONS,METHOD

IDENTIFICATION_TASKS={
 **QUESTIONS,
 'impact':'在动态中证500中研究单位成交额对应的价格变动幅度能否构成满足预测、增量、稳健和交易条件的截面信号。自行定义经济假设、方向、时间聚合与公式。反证只剥离过去五日收盘收益 ret5 的线性影响，考察剥离前后的观察结果。',
 'volshift':'在动态中证500中研究个股近期与较长窗口的日收益波动水平变化，能否形成兼具预测、增量、稳健和交易价值的截面信号。自主设计信号和经济方向。反证只剥离过去五日收盘收益 ret5 的线性影响，考察剥离前后的观察结果。'}
UNIT_TASKS={
 **IDENTIFICATION_TASKS,
 'breadth':'在动态中证500中，研究个股自身一段历史内上涨日的出现频率能否形成同时通过预测、增量、稳健和交易检验的截面信号。自行提出经济解释、方向、窗口和公式。反证只剥离过去五日收盘收益 ret5 的线性影响，检验是否依赖短期反转。',
 'intraday':'在动态中证500中，研究日内从开盘到收盘的价格变化能否构造兼具预测、增量、稳健与交易价值的截面信号。自行定义经济假说、方向、聚合窗口和信号。不要使用隔夜收益。反证只剥离过去五日收盘收益 ret5 的线性影响，检验是否依赖短期反转。'}
SCOPE_TASKS={
 **UNIT_TASKS,
 'amplitude':'在动态中证500中，自主研究日内最高价与最低价之间的振幅特征能否同时满足正向截面预测、增量、稳健性和交易条件。自行定义基于相对振幅的信号及经济方向，先预注册。反证仅剥离过去五日收盘收益 ret5 的线性影响，检验信号是否依赖短期反转。',
 'trend':'在动态中证500中，自主提出一个基于收盘价相对自身历史移动均价偏离的截面假说，研究是否同时满足预测、增量、稳健性和交易条件。自行定义偏离度、经济解释与方向。反证仅剥离过去五日收盘收益 ret5 的线性影响，检验是否依赖短期反转。'}
TASKS={
 **SCOPE_TASKS,
 'range':'在动态中证500中，自主构造一个描述收盘价在自身近期历史价格区间中相对位置的截面指标。提出经济解释、方向与否证条件，研究它能否同时满足预测、增量、稳健性与交易要求。只剥离过去五日收盘收益 ret5 的线性影响作为反证，检验与短期反转的关系。',
 'liquidity':'在动态中证500中，自主定义一个刻画近期成交额在较长历史窗口内时间分布特征的截面指标。先给出经济假说、方向和否证条件，研究它能否同时满足预测、增量、稳健性与交易要求。只剥离近期日收益实现波动率 vol10 的线性影响作为反证，检验和风险暴露的关系。不可使用换手率。',
 'path':'在动态中证500中，自主构造一个以日收益分布的不对称性为核心、具有行为金融解释的截面指标，研究它能否同时满足预测、增量、稳健性与交易条件。先提出可证伪的假设。反证实验只剥离过去五日收益的线性影响，判断结果是否依赖短期反转。不可使用未来信息、隔夜买压或既有研究答案。',
 'volume':'在动态中证500中，自主提出以成交活动持续性或集中度为核心的截面预测机制。研究信号能否同时满足预测、增量、稳健性与交易条件。先给出经济逻辑和否证条件。反证实验只剥离近期实现波动率的线性影响，检验信号是否依赖波动暴露。不得使用隔夜买压或简单的平均低换手。',
 'interaction':'在动态中证500中研究低换手与动量是否能形成兼具排序、增量和可交易性的等权加法信号。严格检验同口径两单腿、加法、含交互项的组合。将交互作为对照，只作描述性比较，不根据点估计推断差异显著。区分因子残差化与持仓中性，形成可证伪的研究结论。'}
COMMON="""
You are the autonomous quant researcher. Choose the mechanism, formula, direction, windows and code yourself. Your one central question is whether the primary formula meets ALL the stated historical screening and implementation conditions jointly. Do not change the target after seeing evidence. A rigorous negative is valid. Do not claim statistical rejection of a population null just because a hurdle is missed.
Workspace /workspace. 24 calls, 1200s, 16 expensive tools, 1.50 yuan. No external access. Read /data/schema.json. FIRST write notes.md ONCE (sealed) with actual economic hypothesis, sign, formula, universe, windows, matched experiment, selection policy and exact joint rule below. No further edits to notes. No unstated gates. Then factor.py must define compute(d) returning ONE aligned float64 dates x securities DataFrame. d maps field names to wide DataFrames. Use causal vectorized pandas/numpy, pct_change(fill_method=None), no rolling apply, 55s per worker. Use in_csi500 and tradable both equal one, current active cross section only. Use consistent common mask, matched history and missingness for all variants. No environment variables. No statistics from outside these tools.
Use bash in /workspace, one expensive operation per request with timeout 230:
python3 /tools/research.py eval --role ROLE --hypothesis 'specific test'
Replace factor.py with truly different implementation before each next role. Do not repeat valid roles. See persistent signed comparison in next controller message. No need to query. After all roles:
python3 /tools/research.py select expN --reason 'precommitted target, opposing evidence and selection bias'
This restores and freezes the chosen code. Then python3 /tools/research.py bt expN --label primary
FIXED JOINT RULE: primary five-day mean Rank IC >= 0.01 AND NW t(10) >= 2, all three period IC positive, both partial_ic and full_ic positive with respective t >= 2, annual excess at both 1x and 2x strictly positive, AND the task-specific condition below. Any failed gate rejects the JOINT proposition, including economic failure even with statistical support. No post hoc sign changes or alternate picks. Distinguish prediction, mechanisms and tradability.
IC 2010–25; early/mid/late = 2010–16/2017–21/2022–25. partial = size industry beta. full = size industry low_turn60 vol10 ret5 WITHOUT beta. Neither is portfolio risk neutralization. Ex post beta is not causal attribution. BT TS-CSNet V2 2017–25 biweekly Top50. turnover is annual one-way multiple, implied_turnover is a proxy. Stress at 0x/1x/2x. Never infer that fees alone explain negative gross excess. All data historical in-sample.
Once bt returns, write claims.json exactly {"final_experiment_id":"expN","verdict":"supports" or "rejects","support":["exp..."],"against":["exp..."]}. Use real experiment IDs only. Support refers to evidence favorable to the proposition even if ultimately rejected, against refers to adverse evidence; empty list if none.
LAST write report.md, in Chinese, for professional researchers. Provide independent reasoning: answer, mechanism, exact formulas, dates, universe, controls, challenge interpretation, stability, risk/exposure, gross vs net, turnover, selection bias, limitations, counterevidence, next test. Discuss each rule. Use ONLY the specified literal table tokens for observed numbers. Controller renders signed values, costs, hashes and units. NO hand-entered decimals or percentages in report.md, even for thresholds (refer to notes). State direction, gate outcomes and tradeoffs in words. No need to restate table numbers. No numeric portfolio claims for untested code. No advice. The controller verifies both files, requests targeted fixes only, and stops automatically. Do not overwrite valid files.
"""
OPEN="""
Order = main, challenge. Always select main. Extra condition: challenge mean_ic positive AND nw_t10 >= 2. The challenge is only a one-variable cross-sectional OLS residualization of the primary factor against the specified nuisance, same dates and mask. Include these three literal standalone lines in report.md:
{{main.table}}
{{challenge.table}}
{{bt.table}}
"""
MECH="""
Order = legA (low turnover), legB (momentum), add (equal weights), interaction (add with a product term). Always select add. Same mask, same leg formulas, same preprocessing. The extra condition is that add mean_ic exceeds both single-leg mean ICs descriptively. The interaction is mandatory counterevidence, no interaction significance claim. Include all these literal standalone lines in report.md:
{{legA.table}}
{{legB.table}}
{{add.table}}
{{interaction.table}}
{{bt.table}}
"""


MATCHED="""
Pre-register precise minimum observations, missingness, nuisance definition and processing. Both variants must apply the identical joint finite mask (including availability of the nuisance even in main) before any cross-sectional operations. The controller compares every active cell. Preserve the exact same primary computation in the challenge, then residualize with intercept on the common mask. For date Series use axis=0 in pandas. Send one bash command that writes the factor AND invokes eval for that role. Do not retry valid experiments. Use standalone table lines and discuss favorable as well as adverse evidence. Describe exactly what was tested and do not invent unavailable portfolio metrics.
"""


SCOPE="""
Measurement dictionary. ret5 is adjusted close / adjusted close shifted five sessions minus one. vol10 in controls is rolling 10-session standard deviation of daily LOG returns, min 10. low_turn60 is NEGATIVE rolling mean turnover. corr_* are cross-sectional rank correlations. causal_high_vol_ic and causal_low_vol_ic partition DATES by market volatility (20-day rolling volatility of active mean return vs its trailing 252-day median), NEVER individual high/low volatility stocks. Period IC columns are point estimates without tests of differences. Only interpret metrics in the report's rendered tables. Do not infer subsample significance, neutrality, economic causality, or an opposite strategy's profitability from them. Distinguish actual annual one-way turnover from implied turnover. IC target = adjusted open at t+6 divided by adjusted open at t+1 minus one, on tradable endpoints.
Check the actual return statement: main returns the original signed primary only. Mask on ret5 availability but do NOT remove its effect in main. Challenge alone returns OLS residuals. Use one eval at a time. Check each table's units and signs against claims before submitting.
"""


UNITS="""
The controller will render extended tables including days, coverage, market-regime IC, all reported control rank correlations, Sharpe, and units. Do your own final sign and attribution audit in the prose. Explicitly distinguish the two signals and their correlations (negative correlation with low_turn60 means association with HIGH turnover). OLS removes linear exposure, not necessarily rank correlation. Separate actual BT turnover from both signal proxies, and absolute return from excess. Discuss evidence on both sides without unsupported attribution, no causal claims. Include no manual results. Keep the report concise.
"""


IDENTIFICATION="""
Separate the seven economic decision criteria in notes from data quality checks (coverage and prefix). Discuss ALL seven financial conditions with actual experiment IDs. Specify evaluation and period dates. In interpreting the challenge, compare observed before/after IC, t and rank correlations only. A residual test cannot establish what drives returns, dependence, independence or the share attributable to a mechanism. Avoid statements to that effect, even when signs agree or reverse. Label economic stories as conjectures, avoid unverifiable citations. Distinguish a correlation from a mechanism. Weigh any positive evidence including gross excess and controls even when the joint proposition fails. Check consistency between opening, evidence, conclusion and claims. State alternative explanations, selection bias and limits.
"""


def config():
    cfg=load_cfg()
    cfg.update(h=True,i=True)
    cfg['arms']['I']=dict(cfg['arms']['B0'])
    cfg['billing']['authorized_paid_cny']=CAP_MICRO/1e6
    return cfg


def previous():
    uri=(HLAB/'ledger/p05g_shared.sqlite3').with_name('shared.sqlite3').resolve().as_uri()+'?mode=ro'
    with sqlite3.connect(uri,uri=True) as db:
        return db.execute('select sum(charged_micro) from tickets').fetchone()[0]


def ledger():
    old=previous()
    if old!=8880804 or old+CAP_MICRO>20_000_000:raise PermissionError('cross-stage balance changed')
    return SharedBillingLedgerG(LAB/'ledger/shared.sqlite3',global_cap_cny=CAP_MICRO/1e6,per_run_cap_cny=1.5,cfg=config())


def driver(role):
    if os.getenv('P05I_AUTHORIZED')!='11.11':raise PermissionError('authorization required')
    cfg=config()
    return OpenAIChatDriverG(model_id=cfg['billing']['primary_model'],ledger=ledger(),cfg=cfg,
        unlock_policy=UnlockPolicyG(11.11,True,True,'signed_aggregate_only'),role=role,temperature=.4)


def run(task):
    cfg=config()
    d=driver('research')
    if d.ledger.summary()['remaining_cny']<2:raise PermissionError('reserve for review')
    mech=task=='interaction'
    strict=task in ('range','liquidity') or task in SCOPE_TASKS
    root=prepare_session_g(name='i-'+task,question=TASKS[task],arm='I',base_dir=RUNS,cfg=cfg,
        task_id=task,extra_state={'mechanism':mech,'strict_sample':strict,'inference_checks':True})
    prompt=TASKS[task]+'\n'+COMMON+(MECH if mech else OPEN)+(MATCHED if strict else '')
    prompt+=(SCOPE if task in SCOPE_TASKS else '')+(UNITS if task in UNIT_TASKS else '')
    prompt+=IDENTIFICATION if task in IDENTIFICATION_TASKS else ''
    (root/'config/prompt').write_text(prompt+(METHOD if task in QUESTIONS else ''),encoding='utf8')
    s=read(root/'state.json')
    s['config']=snapshot_digest(root/'config')
    save(root/'state.json',s)
    print('start',task,flush=True)
    out=run_session_g(root,driver=d,cfg=cfg)
    print(task,out['state']['status'],out['state']['calls'],out['acceptance'],flush=True)


if __name__=='__main__':
    for name in sys.argv[1:]:run(name)
