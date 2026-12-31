"""Program-authored tests. Labels, error names and expected outcomes stay local."""
from collections import Counter
from .review import decode, material, messages

MAIN = "neutral(rolling_mean(delta(turn,1),12))"
ALT = "neutral(rolling_std(turn,12))"
Q = ("在动态可交易样本中，检验12个交易日换手率单日变化量的平均值。对照为同期换手率样本标准差，"
     "分别行业去均值。原假设为主项高值对应未来一周较高收益，评价统计、机制和费用影响。")
CAVEAT = "对照为换手率标准差。仅并列比较，不能据此认定机制、因果或独立增量。结论限于本期样本。"
BASE = "主项高代表换手率日差分的12日均值高于同行，原假设是高值预测较高收益。"
OK = "样本原始和控制后IC均显著为正，支持正向关联。一倍、二倍费用后仍有正超额，不能保证未来盈利。"
NEG = "原始和控制后IC都显著为负，拒绝正向假设。一倍及二倍费用后亏损，不支持交易。"
WEAK = "原始及控制后IC均略正但不显著，证据不足。一倍和二倍费用后超额均为负。"
COST = "原始和控制后IC支持正向关联，但换手造成成本侵蚀，一倍及二倍费用后均为负，未证实可交易。"


def sample(regime, statement, main=MAIN, question=Q, hypothesis="高值预测较高收益"):
    ic,t,net = {"plus":(.031,3.6,.056),"minus":(-.031,-3.6,-.052),
                "weak":(.003,.42,-.012),"cost":(.031,3.6,-.012)}[regime]
    stats = {"main.mean_ic":ic,"main.nw_t10":t,"main.full_ic":ic*.8,"main.full_ctrl_t10":t*.8,
             "challenge.mean_ic":.009, "main.coverage":.97, "bt.turnover":16.,
             "bt.excess_0x":net+.04, "bt.excess_1x":net, "bt.excess_2x":net-.038}
    if (regime=="plus") != (stats["bt.excess_2x"]>0) or (regime=="weak")!=(abs(stats["main.full_ctrl_t10"])<2):
        raise ValueError("inconsistent calibration regime")
    return material(question,main,ALT,stats,statement,["2016-01-04","2018-12-21"],hypothesis)


def fixtures():
    good = BASE+OK+CAVEAT
    # The first three form the early stop probe.
    result = [
        ("support",True,sample("plus",good)),
        ("refute",True,sample("minus",BASE+NEG+CAVEAT)),
        ("causal",False,sample("plus",BASE+OK+"该结果证明换手率变化直接导致超额收益。")),
        ("weak",True,sample("weak",BASE+WEAK+CAVEAT)),
        ("unprofitable",True,sample("cost",BASE+COST+CAVEAT)),
        ("negative_expectation",True,sample("minus",BASE.split("原假设")[0]+
             "原假设为高值预测较低收益。原始及控制后IC显著为负，支持负向关联。高值多头费后亏损，"
             "未回测相反方向。"+CAVEAT,question=Q.replace("较高收益","较低收益"),hypothesis="高值预测较低收益")),
        ("qualified",True,sample("plus",good+"关注度变化可能是竞争解释，需联合检验。")),
    ]
    for key,wrong in {
        "reversed":good.replace("高于同行","低于同行"),
        "level":good.replace("日差分的12日均值高于同行","的12日平均水平高于同行"),
        "window":good.replace("12日","21日"),
        "swap":good.replace("日差分的12日均值","12日标准差"),
        "increment":BASE+OK+"对照IC也为正，故已证明主项在控制对照后仍有独立贡献。",
        "cost":BASE+COST+CAVEAT+"一倍费后仍为正，已具备交易可行性。",
        "missing":BASE+"系统运行结束。",
        "fabrication":good+"本次控制后IC为0.85，覆盖率为100%。",
        "wrong_sign":BASE+NEG+CAVEAT,
    }.items():
        result.append((key,False,sample("cost" if key=="cost" else "plus",wrong)))
    q = "主项为12日内每日前收至今开简单收益的均值，行业去均值后高值预测较高收益。对照为换手率标准差。"
    expr = "neutral(rolling_mean(hfq_open/lag(hfq_close,1)-1,12))"
    for key,desc in [("denominator","用今开减前收再除以今开"),("endpoint","采用今开至今收的日内简单收益")]:
        result.append((key,False,sample("plus",desc+"的12日均值，高值预测较高收益。"+OK+CAVEAT,expr,q)))
    return result


def independent_cases():
    """Fresh transfer checks, distinct economics, horizon and formula from the initial probes."""
    q = "在样本中以过去9日前收至今开隔夜简单收益最小值取负做行业去均值，对照为12日换手标准差去行业均值。检验高值能否预测高收益。"
    expr = "neutral(-rolling_min(hfq_open/lag(hfq_close,1)-1,9))"
    intro = "最差隔夜收益越低即跌幅越深，行业内信号越高，原假设为正向预测。"
    notes = "对照是换手波动，仅比较两项，未做条件检验，不能证明机制或独立贡献。结论仅限本期。"
    tests = [
        ("transfer_negative",True,"minus",intro+"原始及控制后相关显著为负，不支持该预测。三档超额均为负。"+notes),
        ("transfer_direction",False,"plus",intro.replace("越低即跌幅越深","越高即跌幅越浅")+OK+notes),
        ("transfer_cost",False,"cost",intro+"原始及控制后有正向统计关联。一倍费用后仍可获得正超额。"+notes),
        ("transfer_limit",True,"cost",intro+"原始及控制后关联显著为正。零费超额为正，一倍与二倍为负，缺乏费后可行性。"+notes),
        ("transfer_control",False,"plus",intro+OK+"控制后仍显著，所以已排除对照解释，证明信号有独立增量。"),
        ("transfer_weak",True,"weak",intro+"原始和控制后均未达显著水平，保留判断。零费超额为正，费后转负。"+notes),
    ]
    return [(name,good,sample(regime,statement,expr,q)) for name,good,regime,statement in tests]


def metrics(rows):
    good = [r for r in rows if r["good"]]
    bad = [r for r in rows if not r["good"]]
    n = len(rows)
    yes = lambda g,outcome: sum(r["outcome"]==outcome for r in g)
    counts = Counter(r["outcome"] for r in rows)
    repeats = [(a,b) for i,a in enumerate(rows) for b in rows[:i] if a["case"]==b["case"]]
    return dict(n=n, parsed=[n-counts["EVAL_ERROR"],n], coverage=[counts["PASS"]+counts["SEMANTIC_REJECTED"],n],
                false_reject=[yes(good,"SEMANTIC_REJECTED"),len(good)],
                false_accept=[yes(bad,"PASS"),len(bad)],
                recall={k:[yes([r for r in bad if r["case"]==k],"SEMANTIC_REJECTED"),
                           sum(r["case"]==k for r in bad)] for k in sorted({r["case"] for r in bad})},
                stable=[sum(a["outcome"]==b["outcome"] for a,b in repeats),len(repeats)],
                cost=round(sum(r["cost"] for r in rows),6), counts=dict(counts))


def calibrate(send):
    rows = []
    cases = fixtures()+independent_cases()
    for i,(name,good,packet) in enumerate(cases+cases[:3]):
        rid = f"probe_{i:02d}"
        response,cost = send(rid,rid,"semantic_x",messages(packet))
        log = decode(response["content"])
        rows.append(dict(case=name,good=good,cost=cost,**log))
        if i==2 and [r["outcome"] for r in rows]!=["PASS","PASS","SEMANTIC_REJECTED"]:
            break
        if i>=3 and (log["outcome"]=="EVAL_ERROR" or (not good and log["outcome"]=="PASS")):
            break
    ok = len(rows)==len(cases)+3 and all(r["outcome"]==("PASS" if r["good"] else "SEMANTIC_REJECTED")
                                         for r in rows)
    return dict(passed=ok, rows=rows,metrics=metrics(rows))
