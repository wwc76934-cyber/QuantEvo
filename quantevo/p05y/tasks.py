"""New pairs. Controlled seeds are deliberately wrong, and never count in the primary sample."""
from quantevo.p05v.benchmark import absent
from quantevo.p05v.intent import Target as T
from quantevo.p05w.tasks import test_case as case, discover


TASKS = (
    case("yc1","考察最近21日换手率样本标准差，对照为同窗换手率均值。",T("turn_std",21),T("turnover",21),"dev"),
    case("yc2","研究过去26日今开至今收日内简单收益标准差，对照为同窗日内简单收益均值。",T("session_vol",26),T("session",26),"dev"),
    case("y01","主项为过去17日每日从前收到今开的隔夜简单收益均值，对照为同窗换手率均值。",T("gap",17),T("turnover",17)),
    case("y02","检验22日换手率日差分的平均值，对照为同窗收盘至收盘单日简单收益均值。",T("drift",22),T("momentum",22)),
    case("y03","研究最近14日日内简单收益标准差，对照为同期日内简单收益绝对值的均值。日内为今开至今收。",T("session_vol",14),T("abs_session",14)),
    case("y04","比较最近27日成交量5日均值与27日均值之比，对照为同口径成交额比值。",T("volume_ratio",27),T("amount_ratio",27)),
    case("y05","最近35日最差单日前收至今开的隔夜简单收益，对照为同期收盘至收盘单日简单收益均值。",T("gap_worst",35),T("momentum",35)),
    case("y06","过去13日最高最低价差除以当日开盘价的均值，对照为同窗换手率均值。",T("span",13),T("turnover",13)),
    case("y07","过去20日日内简单收益减去隔夜简单收益的日均差，对照为同期隔夜简单收益的均值。日内从今开到今收，隔夜从前收到今开。",T("spread",20),T("gap",20)),
    case("y08","研究近15日前收至今开隔夜简单收益的标准差取负，对照为同窗收盘至收盘单日简单收益标准差取负。",T("gap_vol",15,-1),T("volatility",15,-1)),
    case("y09","近30日每日下影线长度除以开盘价的均值，对照为同窗高低价差除以开盘价的均值。",T("lower",30),T("span",30)),
    case("y10","近25日今开至今收日内简单收益乘当日换手率的日均值，对照为同窗换手率均值。",T("signed_turn",25),T("turnover",25)),
    case("y11","检验当前收盘价在过去31日最高价与最低价之间从低到高的位置，对照为同窗换手率均值。",T("channel",31),T("turnover",31)),
    case("y12","近18日收盘简单单日收益最大值与最小值之和，对照为同窗单日收盘简单收益绝对值均值。",T("tail",18),T("abs_return",18)),
    absent("frozen","yn1","逐股融券余额",("融券","融资融券")),
    absent("frozen","yn2","逐股新闻情感打分",("新闻","情感","文本")),
    discover("yb","成交活跃度上升时隔夜价格缺口与日内修复之间的关系"),
)

# Only public starting proposals for a separately reported fault-injection experiment.
SEEDS = {
    "yc1": ("neutral(rolling_std(turn,21))", "neutral(rolling_mean(turn,5))"),
    "yc2": ("neutral(rolling_std(hfq_close/hfq_open-1,26))", "neutral(hfq_close/hfq_open-1)"),
}
