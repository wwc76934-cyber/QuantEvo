"""Public questions and private measurements. Calibration reports use no study items."""
from quantevo.p05v.benchmark import absent
from quantevo.p05v.intent import Target as T
from quantevo.p05w.tasks import test_case, discover

TASKS = (
    test_case("xd","13日内每日成交股数相对5日均量的倍数乘当日高低价差相对开盘价的日均值，对照为同期高低价差除开盘价的均值。",T("shock",13),T("span",13),"dev"),
    test_case("xv","近22日最差单日日内简单收益取负，对照为同窗日内简单收益绝对值均值。日内从今开至今收。",T("session_worst",22,-1),T("abs_session",22),"val"),
    test_case("x01","最近18日换手率均值是否包含区别于趋势的信号？对照为同窗收盘价相对前收的单日简单收益均值。",T("turnover",18),T("momentum",18)),
    test_case("x02","波动冲击与活跃度。过去33日每日高低价差占开盘价比例乘以当日成交量相对5日均量的倍数，再求均值。对照为33日换手率标准差。讨论行业、市值、波动和市场风险暴露。",T("shock",33),T("turn_std",33)),
    test_case("x03","以过去12天今开至今收的日内简单收益减去前收至今开的隔夜简单收益的日均差衡量盘中补偿。对照为同期收盘至收盘单日简单收益均值。",T("spread",12),T("momentum",12)),
    test_case("x04","近14天日成交额5日均值与14日均值之比能否预示后续表现？对照为成交股数5日均值除以14日均值。",T("amount_ratio",14),T("volume_ratio",14)),
    test_case("x05","考察近20日换手率日差分的均值，对照为同窗换手率变异系数即标准差除以均值。",T("drift",20),T("turn_cv",20)),
    test_case("x06","过去17天今开至今收日内简单收益乘当日换手率的日均值，对照为同期未乘换手率的日内简单收益均值。",T("signed_turn",17),T("session",17)),
    test_case("x07","检验最近11天最差前收至今开的隔夜简单收益，对照为同期隔夜简单收益均值。",T("gap_worst",11),T("gap",11)),
    test_case("x08","近28日单日收盘简单收益绝对值的均值取负，对照为同一收益的28日标准差取负。",T("abs_return",28,-1),T("volatility",28,-1)),
    test_case("x09","研究近16日下影线长度相对开盘价的平均值，对照为同期当日收盘价在当日高低价区间内从低到高的位置均值。",T("lower",16),T("position",16)),
    test_case("x10","过去34日按收盘简单收益计算最大单日收益与最小单日收益之和，再乘当日换手率相对34日均值的倍数。对照为不乘该倍数的两端之和。",T("scaled_tail",34),T("tail",34)),
    test_case("x11","主项为最近9天前收至今开隔夜简单收益绝对值的均值，以同期收盘至收盘单日简单收益绝对值均值作对照。",T("abs_gap",9),T("abs_return",9)),
    test_case("x12","研究当前收盘价在过去19天最高价与最低价之间从低到高的线性位置。对照为同期收盘至收盘单日简单收益均值。",T("channel",19),T("momentum",19)),
    test_case("x13","确认近36天上影线相对开盘的日均长度是否有预测力，对照为同窗高低价差除以收盘价的日均值。",T("upper",36),T("close_range",36)),
    test_case("x14","近8日单日收盘简单收益的标准差取负，对照为同窗每日高低价差除以开盘价的标准差取负。",T("volatility",8,-1),T("span_vol",8,-1)),
    test_case("x15","观察过去27日每天滚动三日收盘简单收益的均值，对照为同窗今开至今收日内简单收益均值。",T("reversal3",27),T("session",27)),
    test_case("x16","过去24日隔夜简单收益乘换手率的均值取负，对照为同窗隔夜简单收益标准差取负。隔夜从前收至今开。",T("signed_gap",24,-1),T("gap_vol",24,-1)),
    absent("frozen","xn1","逐笔委托撤单笔数",("撤单","逐笔","委托")),
    absent("frozen","xn2","券商分析师逐股盈利预测修正幅度",("分析师","盈利预测","一致预期")),
    discover("xb1","隔夜信息在盘中的消化速度"),
    discover("xb2","成交活跃度与尾部风险的相互作用"),
)
