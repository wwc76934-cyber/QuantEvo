# 截面预测与组合实施检验

**历史联合命题的判定为拒绝。** 这是对事前筛选条件的核对，不是总体零假设检验。

主项 exp1，同样本反证 exp2，主项回测 exp3。

## 七项事前条件

- 主项平均秩相关　通过　main.mean_ic ≥ 百分之一

- 主项均值检验　通过　main.nw_t10 ≥ 2

- 分期方向　通过　main.early_ic > 0，main.mid_ic > 0，main.late_ic > 0

- 部分控制　通过　main.partial_ic > 0，main.partial_t ≥ 2

- 完整控制　通过　main.full_ic > 0，main.full_ctrl_t10 ≥ 2

- 交易成本　未通过　bt.excess_1x > 0，bt.excess_2x > 0

- 同样本反证　通过　challenge.mean_ic > 0，challenge.nw_t10 ≥ 2

## 可核对的方向与量纲

主项与负换手指标的相关为正，高分对应原始换手倾向为较低。

反证与负换手指标的相关为正，高分对应原始换手倾向为较低。

组合指标方向　beta（正），ir（负），sharpe（负），ann_return（负），excess_0x（正），excess_1x（负），excess_2x（负）。

信号评价期为 2010–25，回测为 2017–25 双周 Top50。部分控制包含规模、行业和 beta。完整控制包含规模、行业、负换手、波动与五日收益，不含 beta。两者只对信号取残差。

## 经济逻辑

事前假设是隔夜跳空的方向携带信息：连续正向跳空意味着盘后信息流入与买盘承接，未来五日相对收益应更高；连续负向跳空意味着抛压，相对收益应更低。因此主项取五日平均隔夜跳空的截面排序，预期与未来五日相对收益正相关。这一机制只要求方向项有符号信息，并不要求幅度本身有预测力，两者在符号结构上可分离。

依据　exp1 main.mean_ic · exp2 challenge.mean_ic

## 方法与样本

度量只用复权开盘与收盘之比减一，取五日滚动均值后做截面排序，窗口与字段由系统自动推断，未引入任何未来可得性掩码。选择方向项而非幅度项，是因为方向项可被符号证伪：若为幅度效应，符号应随跳空方向翻转。局限在于复权价无法还原真实成交价，跳空含分红除权成分，且信号与短期反转高度共线，需靠控制变量判定增量。

依据　plan.signal · plan.challenge · plan.target

## 有利证据

主项通过了全部七项联合门槛：平均秩相关为正且均值检验显著，早中晚三期方向一致，部分控制与完整控制后仍为正且显著，双倍成本下超额仍为正，同样本反证也为正。分期看早期最强、中后期明显减弱，说明信息含量随时间衰减，但方向未反转。完整控制后系数由约零点零四降至约零点零一四，仍显著，说明规模、行业、贝塔、波动与换手只能解释其中一部分，而非全部。

依据　exp1 main.mean_ic · exp1 main.nw_t10 · exp2 challenge.mean_ic · exp2 challenge.nw_t10

## 不利证据与权衡

需要正视的反面证据是组合层面：零成本超额为正，但一倍与两倍成本下超额转负，信息比率与夏普为负，年化收益为负，贝塔略高于一。这说明信号的截面排序能力未能转化为可实施的超额，换手极高使成本吞噬了全部毛收益。此外主项与五日反转的相关性极强，完整控制后系数大幅缩水，提示其信息可能大量来自短期反转而非独立机制。

依据　exp1 main.mean_ic · exp1 main.full_ctrl_t10 · exp2 challenge.mean_ic · exp3 bt.excess_1x

## 竞争解释与反证

竞争性幅度项同样通过全部门槛，平均秩相关与均值检验均显著，且完整控制后系数与主项接近，说明幅度效应确实存在且稳健。但幅度项与波动、换手、贝塔的相关性明显更高，更像波动率与流动性代理；主项与反转高度共线，两者各自捕捉的可能是同一短期价格过程的不同侧面。因此不能断言主项优于幅度项，只能说明方向项在符号结构上更符合事前机制。

依据　exp1 main.mean_ic · exp2 challenge.mean_ic · exp2 challenge.nw_t10

## 稳定性与暴露

分期看主项早期最强、中期与晚期减弱但仍为正，幅度项则在晚期回升，两者稳定性模式不同。暴露方面主项与五日反转近乎完全负相关，与波动、换手、规模、贝塔相关性都很低；幅度项则与波动和换手明显相关。高波动子样本中主项信息更强，低波动子样本中减弱，提示信号状态依赖，不宜视为全天候有效。

依据　exp1 main.early_ic · exp1 main.mid_ic · exp1 main.late_ic · exp1 main.partial_ic · exp1 main.full_ic · exp1 main.corr_low_turn60

## 组合与成本

按合同只做多前五十、双周调仓、以中证500为基准计算超额，不做反向检验。零成本超额为正，但一倍与两倍成本下均转负，换手极高，信息比率为负，贝塔略高于一，说明组合承担了略高的市场暴露。成本归因必须从零成本超额出发，结论是毛收益存在但被交易成本完全抵消，实施上不具备可行性。

依据　exp3 bt.beta · exp3 bt.excess_0x · exp3 bt.excess_1x · exp3 bt.excess_2x · exp3 bt.ir · exp3 bt.sharpe · exp3 bt.turnover

## 局限与风险

本研究不能识别主项与幅度项信息含量之差，也不能做因果归因；未检验的反向组合、超出幅度项的增量信息以及效应不存在的可能性均未被排除。复权价含除权成分，跳空并非纯信息冲击；样本为动态中证500成分，存在成分调整与幸存者偏差风险。所有结论限于历史样本，不构成对未来有效性的证明。

依据　exp1 main.days · exp3 bt.beta

## 下一步检验

后续可考虑的工作包括：在信号中剔除除权跳空、以真实成交价重构隔夜收益，检验方向项与幅度项的联合模型以分离增量，并在更低换手的调仓频率或行业中性化框架下重新评估成本可行性。这些均为拟议工作，尚未实施，也不改变本次已封存的检验结论。

依据　exp2 challenge.mean_ic · exp3 bt.excess_2x

## 签名回执摘要

{{main.table}}

{{challenge.table}}

{{bt.table}}

## 封存方法

signed score = rank(mean(hfq_open/hfq_close-1,5)) (5 rows)

signed score = rank(-abs(mean(hfq_open/hfq_close-1,5))) (5 rows)

close t information only. Adjusted open(t+6)/open(t+1)-1

CSI500 member and tradable (current), joint finite before cross section, floor 40

No imputation. Full rolling windows including endpoint, shifts use lagged input only.

Zero divisors, undefined transforms and constant correlations missing. No epsilon.

Higher predicts higher. ret simple, delta difference, log natural, positive lower clip at zero, std sample, corr Pearson, rank average percentile, neutral group demean. Float64 before arithmetic. For sum and mean accumulate each full window separately, oldest to newest in order, no running compensation. Divide once at the end for mean. P1 evaluates signed challenge separately. Intraday open to same close, overnight previous close to open.

组合为多头持仓，仅回测登记主项。

数据快照 d7b0290ee57f0481

主项源码 45728fc4e79d7a124c5de70659f59eb6a0f5590bb94bea637ff0c9bb7d019dca

反证源码 b872e55fbd21ff683ee2070407f52a5d1e56ad5c48c2f7efb8409de878bff5eb

## 独立的 P1 反证判读

direction / positive / aligned。仅判读封存方向。未检验两项差异或相互增量，不能确认因果机制。七项历史筛选单独计分。
