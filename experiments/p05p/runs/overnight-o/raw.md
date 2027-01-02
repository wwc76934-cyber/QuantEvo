# 截面预测与组合实施检验

**历史联合命题的判定为拒绝。** 这是对事前筛选条件的核对，不是总体零假设检验。

主项 exp1，同样本反证 exp2，主项回测 exp3。

## 七项事前条件

- 主项平均秩相关　未通过　main.mean_ic ≥ 百分之一

- 主项均值检验　未通过　main.nw_t10 ≥ 2

- 分期方向　未通过　main.early_ic > 0，main.mid_ic > 0，main.late_ic > 0

- 部分控制　未通过　main.partial_ic > 0，main.partial_t ≥ 2

- 完整控制　未通过　main.full_ic > 0，main.full_ctrl_t10 ≥ 2

- 交易成本　未通过　bt.excess_1x > 0，bt.excess_2x > 0

- 同样本反证　通过　challenge.mean_ic > 0，challenge.nw_t10 ≥ 2

## 可核对的方向与量纲

主项与负换手指标的相关为负，高分对应原始换手倾向为较高。

反证与负换手指标的相关为正，高分对应原始换手倾向为较低。

组合指标方向　beta（正），ir（负），sharpe（负），ann_return（负），excess_0x（负），excess_1x（负），excess_2x（负）。

信号评价期为 2010–25，回测为 2017–25 双周 Top50。部分控制包含规模、行业和 beta。完整控制包含规模、行业、负换手、波动与五日收益，不含 beta。两者只对信号取残差。

## 经济逻辑

假设隔夜跳空幅度刻画信息冲击与定价不确定性：跳空越大，短期价格发现越不充分、投资者分歧越大，未来五日相对收益应越高。该假设把跳空视为信息扩散与风险补偿的代理，预期主项与未来五日收益正相关，且这种关系应独立于规模、行业与波动等常见暴露。

依据　exp1 main.mean_ic · exp2 challenge.mean_ic

## 方法与样本

主项取过去二十日平均隔夜跳空幅度（开盘相对前收的绝对收益）的截面秩，窗口与数据仅用复权开收盘价，最小样本四十只。反证用同一幅度相对其四十日均值的偏离度取负秩，检验倒U型。设计简洁、可复现，但跳空幅度与波动率、换手高度共线，且未区分跳空方向与信息含量，存在代理局限。

依据　plan.signal · plan.challenge · plan.target

## 有利证据

同样本反证支持非线性解释：偏离度指标平均秩相关为正，NW t值显著为正，早中晚三期均为正，部分控制与完整控制后仍为正且t值显著，说明中等跳空幅度优于极端跳空，与倒U型预测一致，也间接说明主项线性正相关设定方向有误。

依据　exp1 main.mean_ic · exp1 main.nw_t10 · exp2 challenge.mean_ic · exp2 challenge.nw_t10

## 不利证据与权衡

主项结果与假设相反：平均秩相关为负，NW t值显著为负，早中晚三期均为负，部分控制与完整控制后仍为负且t值显著，方向稳健为负。组合层面零成本超额为负，一倍与两倍成本后进一步为负，均未通过门槛。

依据　exp1 main.mean_ic · exp1 main.full_ctrl_t10 · exp2 challenge.mean_ic · exp3 bt.excess_1x

## 竞争解释与反证

倒U型替代解释更受数据支持：极小跳空缺乏信息、极大跳空伴随过度反应与流动性冲击，二者未来收益均偏低，中等跳空最优。反证项在同样本上显著为正且三期一致，而主项线性设定为负，权衡后应倾向非线性机制而非单调信息扩散。

依据　exp1 main.mean_ic · exp2 challenge.mean_ic · exp2 challenge.nw_t10

## 稳定性与暴露

主项在三期均为负且后期更弱，方向稳定但为负。暴露上主项与十日波动、滚动贝塔正相关，与低换手负相关，提示其信息可能被波动与换手吸收，但残差比较不能确立依赖、驱动因素或归因份额；高波动与低波动子样本中主项均为负，未见条件反转。

依据　exp1 main.early_ic · exp1 main.mid_ic · exp1 main.late_ic · exp1 main.partial_ic · exp1 main.full_ic · exp1 main.corr_low_turn60

## 组合与成本

组合为前五十只多头、双周调仓，相对基准超额在零成本即为负，一倍成本与两倍成本后进一步为负，成本侵蚀本已为负的收益。隐含换手较高，贝塔大于一，说明组合承担了更高市场暴露，超额为负并非成本所致，而是信号方向本身不利。

依据　exp3 bt.beta · exp3 bt.excess_0x · exp3 bt.excess_1x · exp3 bt.excess_2x · exp3 bt.ir · exp3 bt.sharpe · exp3 bt.turnover

## 局限与风险

本研究仅用复权开收盘价构造信号，未区分跳空方向、消息类型与流动性状态，跳空幅度与波动率高度共线使因果归属困难。样本为中证五百动态成分，存在成分调整与幸存者偏差风险；五日持有期与双周调仓的匹配也较粗，结论限于历史统计关联而非因果证明。

依据　exp1 main.days · exp3 bt.beta

## 下一步检验

后续可在同一框架下把倒U型偏离度作为主项预注册检验，并加入跳空方向、成交量确认与波动率中性化，检验中等跳空优势是否独立于波动与换手。同时应做行业与规模分层、延长持有期与成本敏感性分析，并检验成分调整与停牌处理对结论的影响。

依据　exp2 challenge.mean_ic · exp3 bt.excess_2x

## 签名回执摘要

{{main.table}}

{{challenge.table}}

{{bt.table}}

## 封存方法

signed score = rank(mean(abs(ret(hfq_open,1)-ret(hfq_close,1)),20)) (21 rows)

signed score = rank(-abs(mean(abs(ret(hfq_open,1)-ret(hfq_close,1)),20)-mean(mean(abs(ret(hfq_open,1)-ret(hfq_close,1)),20),40))) (60 rows)

close t information only. Adjusted open(t+6)/open(t+1)-1

CSI500 member and tradable (current), joint finite before cross section, floor 40

No imputation. Full rolling windows including endpoint, shifts use lagged input only.

Zero divisors, undefined transforms and constant correlations missing. No epsilon.

Higher predicts higher. ret simple, delta difference, log natural, positive lower clip at zero, std sample, corr Pearson, rank average percentile, neutral group demean.

组合为多头持仓，仅回测登记主项。

数据快照 d7b0290ee57f0481

主项源码 ea7f01b1e31244c29d2c66126c2d3ccc4765610ff454ded0d460065f4b55797a

反证源码 c6ea157d673e71ef9828a4c8df08a8c8fd47afa62815cd53d3a5796ad916550a

零成本超额已为负。
