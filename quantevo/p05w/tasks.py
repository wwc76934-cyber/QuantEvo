"""New questions. Contracts never enter the research messages."""
from quantevo.p05v.benchmark import Task, absent
from quantevo.p05v.intent import Contract, Target as T

COMMON = ("主项和竞争项都在最后做当日行业去均值。均值按交易日等权，标准差用样本口径。"
          "用主项高值预测随后一周较高收益，方向不可倒置。报告需引用原始IC、完整控制IC与其t值、"
          "对照IC、换手、零倍及一倍费用超额，评价风险暴露及成本。")


def test_case(name, question, main, control, split="frozen", choices=()):
    return Task(split, name, "动态中证500可交易样本中，" + question + COMMON,
                Contract(main, control, alternatives=choices))


def discover(name, topic):
    return Task("frozen", name, f"请自主寻找与{topic}相关、可在动态中证500中检验的信号。"
                "自选变量、统计方法与窗口，说明假设和竞争解释，按探索反馈做至少一次不同机制的尝试。"
                + COMMON, Contract())


TASKS = (
    test_case("d01", "比较6日平均换手率与同窗换手率标准差，前者为主。", T("turnover", 6), T("turn_std", 6), "dev"),
    test_case("d02", "检验过去19天今开至今收简单收益的平均值，对照为同期前收至今开隔夜简单收益均值。",
              T("session", 19), T("gap", 19), "dev"),
    test_case("v01", "近23天每日最高最低价差相对收盘的平均值能否预测表现？以同窗高低价差相对开盘的均值为对照。",
              T("close_range", 23), T("span", 23), "val"),
    test_case("v02", "过去27天日内简单收益绝对值均值取负，以同窗负的日内简单收益标准差作对照。均从今开算至今收。",
              T("abs_session", 27, -1), T("session_vol", 27, -1), "val"),
    test_case("f01", "检验近32日日均成交股数是否加速。以成交量5日均值与32日均值之比为主项，对照为同口径换手率比值。",
              T("volume_ratio", 32), T("turn_ratio", 32)),
    test_case("f02", "过去21天隔夜简单收益的样本标准差是否有预测力？竞争解释用同期隔夜简单收益绝对值均值。隔夜从前收至今开。",
              T("gap_vol", 21), T("abs_gap", 21)),
    test_case("f03", "上方抛压强还是下方承接强？研究最近12天上影线长度除以开盘价的日均值，以同口径下影线作对照。",
              T("upper", 12), T("lower", 12)),
    test_case("f04", "研究近25日换手率日差分的平均值，对照为同窗换手率标准差。必须比较变化速率和离散程度。",
              T("drift", 25), T("turn_std", 25)),
    test_case("f05", "检验近31日最差单日日内简单收益，对照为同期最差单日隔夜简单收益。日内从今开至今收，对照隔夜从前收至今开。",
              T("session_worst", 31), T("gap_worst", 31)),
    test_case("f06", "过去15天每日收盘在当日高低区间内从低到高的线性位置均值为主，以当前收盘在15天最高价最低价区间的位置为对照。均按零到一计算。",
              T("position", 15), T("channel", 15)),
    test_case("f07", "区分尾部偏向和总体风险。以近24日最大和最小单日收盘简单收益之和为主，对照为同窗单日收盘简单收益标准差。",
              T("tail", 24), T("volatility", 24)),
    test_case("f08", "研究短期反转，主项为近7日每日滚动三日收盘简单收益的均值取负，对照改用单日收盘简单收益同窗均值取负。",
              T("reversal3", 7, -1), T("momentum", 7, -1)),
    test_case("f09", "参与稳定能否区分风险？以近26日换手率标准差除以同窗均值的负值为主项，对照为换手率标准差负值。",
              T("turn_cv", 26, -1), T("turn_std", 26, -1)),
    test_case("f10", "寻找日内分歧对未来的影响，限定用10日内每日高低差相对开盘的标准差，对照用同窗这一相对差值的均值。",
              T("span_vol", 10), T("span", 10)),
    test_case("f11", "考察近16天前收至今开隔夜简单收益乘当日换手率的日均值，对照为同期不乘换手率的隔夜收益均值。",
              T("signed_gap", 16), T("gap", 16)),
    test_case("f12", "日间价格分歧如何度量？使用过去29天每日高低差除以当日开盘价或收盘价的均值，两种口径均可，声明选择。对照为同期换手率均值。",
              T("span", 29), T("turnover", 29), choices=(T("close_range", 29),)),
    absent("frozen", "f13", "逐笔卖方主动成交占比", ("逐笔", "主动成交")),
    absent("frozen", "f14", "分析师一致预期盈利修订幅度", ("分析师", "盈利修订", "一致预期")),
    discover("b01", "价格冲击后的流动性恢复"),
    discover("b02", "盘中分歧与投资者注意力"),
)
