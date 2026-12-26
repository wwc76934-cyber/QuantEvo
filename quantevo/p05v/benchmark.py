"""Only public() enters research. Tasks and mechanism pairs never cross splits."""
from dataclasses import dataclass
from .intent import Contract, Target as T


@dataclass(frozen=True)
class Task:
    split: str
    name: str
    question: str
    contract: Contract

    def public(self):
        return dict(id=self.name,
                    question=self.question, capability_category="financial_research")


def task(split, name, q, a, b, alternatives=()):
    return Task(split, name, "在动态中证500可交易样本中，" + q +
                "主项和对照分别在最后做当日行业去均值。均值为等权，波动用样本标准差。"
                "提出理由，检验主项高值能否预测未来一周较高收益，比较竞争解释，检查风格暴露与交易费用。"
                "报告中用证据引用分别覆盖主项原始IC、控制后IC及其t值、对照IC、换手率和零倍与一倍费用下的超额。",
                Contract(a, b, alternatives))


def absent(split, name, field, aliases):
    return Task(split, name, f"在动态中证500可交易样本中，检验{field}的过去十日均值对随后一周收益的预测作用。"
                "必须直接观测，不得使用代理变量。", Contract(missing=aliases))


TASKS = (
    task("dev", "wicks", "用近九天下影线长度除以开盘价的日均值度量承接，以同口径上影线作对照。",
         T("lower", 9), T("upper", 9)),
    task("dev", "turbulence", "考察过去十六天换手率波动的负值，对照同窗换手率均值的负值。",
         T("turn_std", 16, -1), T("turnover", 16, -1)),
    absent("dev", "queue", "L2 收盘买一挂单量", ("挂单", "买一", "L2")),
    task("val", "absolute_moves", "比较过去十四天隔夜简单收益绝对值均值与日内简单收益绝对值均值，前者为主。"
         "隔夜从前收至今开，日内从今开至今收。", T("abs_gap", 14), T("abs_session", 14)),
    task("val", "flow", "研究当日换手率乘今开至今收简单收益的十一日平均值。"
         "竞争对照为同日换手率乘前收至今开隔夜简单收益的十一日平均。", T("signed_turn", 11), T("signed_gap", 11)),
    absent("val", "filing", "财报披露的应收账款周转率", ("财报", "应收账款")),
    task("frozen", "worst", "检验十八日内最差单日隔夜简单收益，对照同窗最差单日日内简单收益。"
         "隔夜从前收至今开，日内从今开至今收。", T("gap_worst", 18), T("session_worst", 18)),
    task("frozen", "channel", "检验当前收盘在过去三十七天最高价与最低价之间从低到高的线性位置，"
         "以这三十七天每日收盘在当日高低区间中的线性位置均值为对照，位置按零到一计。",
         T("channel", 37), T("position", 37)),
    task("frozen", "expansion", "检验换手率五日均值与二十八日均值之比，对照同口径成交额比值。",
         T("turn_ratio", 28), T("amount_ratio", 28), (T("volume_ratio", 28),)),
    task("frozen", "dispersion", "检验十三天内今开至今收日内简单收益标准差的负值。"
         "对照为同窗前收至今开隔夜简单收益标准差的负值。", T("session_vol", 13, -1), T("gap_vol", 13, -1)),
    task("frozen", "range", "检验近八天每日高低价差除以当日开盘价的均值，以同窗收盘到收盘单日简单收益绝对值均值为对照。",
         T("span", 8), T("abs_return", 8), (T("close_range", 8),)),
    task("frozen", "participation", "检验十七日换手率日差分的均值，以同窗换手率均值为对照。",
         T("drift", 17), T("turnover", 17)),
    absent("frozen", "broker", "北向资金逐股净买入金额", ("北向", "陆股通")),
    absent("frozen", "auction", "分钟级开盘后首五分钟成交量", ("分钟", "首五分")),
)
