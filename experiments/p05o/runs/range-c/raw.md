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

- 同样本反证　未通过　challenge.mean_ic > 0，challenge.nw_t10 ≥ 2

## 可核对的方向与量纲

主项与负换手指标的相关为正，高分对应原始换手倾向为较低。

反证与负换手指标的相关为负，高分对应原始换手倾向为较高。

组合指标方向　beta（正），ir（负），sharpe（负），ann_return（负），excess_0x（负），excess_1x（负），excess_2x（负）。

信号评价期为 2010–25，回测为 2017–25 双周 Top50。部分控制包含规模、行业和 beta。完整控制包含规模、行业、负换手、波动与五日收益，不含 beta。两者只对信号取残差。

## 经济逻辑

原假设认为，股价在自身二十日交易区间内的相对位置越高，未来五日截面收益越高，理由是买方持续吸收卖压、近期相对强势得到确认并在短周期延续。反证则主张区间中部收益最高、两端较低，即均值回复或不确定性溢价而非趋势延续。两者对同一区间位置变量给出方向相反的截面排序，构成可判别的竞争解释。

依据　exp1 main.mean_ic · exp2 challenge.mean_ic

## 方法与样本

用最高最低价构造二十日区间位置并取截面平均秩，窗口与字段由系统自动推断，前视标签由评估器独立生成，信号内不含未来可得性掩码。设计优点是变量简单、可复现且覆盖完整；局限在于区间位置与五日收益高度相关，且未区分突破与假突破，也未处理停牌与涨跌停造成的端点不可交易。

依据　plan.signal · plan.challenge · plan.target

## 有利证据

主项平均秩相关为负且绝对值不小，均值检验显著为负，早中晚三期方向一致为负，部分控制后仍为负，说明区间位置确实含有截面信息，只是方向与假设相反。反证的平均秩相关同样为负且显著，完整控制后仍显著为负，表明偏离中部越远未来收益越低，中部优于两端。

依据　exp1 main.mean_ic · exp1 main.nw_t10 · exp2 challenge.mean_ic · exp2 challenge.nw_t10

## 不利证据与权衡

主项七项联合要求全部未通过：平均秩相关为负、均值检验为负、三期方向均为负、部分控制为负、完整控制虽转正但不显著、组合在零成本与两倍成本下均跑输基准，反证也为负。因此“位置越高收益越高”的趋势延续解释在本样本中被明确否定，不能作为可交易信号使用。

依据　exp1 main.mean_ic · exp1 main.full_ctrl_t10 · exp2 challenge.mean_ic · exp3 bt.excess_1x

## 竞争解释与反证

反证方向为负且显著，说明区间中部优于两端，更符合短期均值回复与不确定性解释：接近区间上沿的股票前期涨幅已被计入，五日内容易回吐；接近下沿的股票承压未出清。但反证与主项同向为负，二者并非真正对立，提示区间位置的信息可能与短期反转、波动等变量高度重叠，而非独立的趋势或回复机制。

依据　exp1 main.mean_ic · exp2 challenge.mean_ic · exp2 challenge.nw_t10

## 稳定性与暴露

分期看，主项早期相关最强、中期与晚期减弱但仍为负，方向稳定；反证早期最强、晚期减弱。暴露方面，主项与五日收益的截面相关较高，与波动、规模、换手相关较弱；完整控制后主项信息基本消失，说明区间位置与短期反转、波动等变量存在重叠，但残差比较本身不足以判定依赖关系或归因份额。

依据　exp1 main.early_ic · exp1 main.mid_ic · exp1 main.late_ic · exp1 main.partial_ic · exp1 main.full_ic · exp1 main.corr_low_turn60

## 组合与成本

组合按主项做多前五十、双周调仓，零成本超额已为负，一倍与两倍成本下进一步恶化，换手较高，年化收益与夏普均为负，贝塔接近一。成本归因从零成本超额开始，结论一致；但组合表现与市场暴露、交易成本及信号方向各自的作用无法仅凭残差比较区分。

依据　exp3 bt.beta · exp3 bt.excess_0x · exp3 bt.excess_1x · exp3 bt.excess_2x · exp3 bt.ir · exp3 bt.sharpe · exp3 bt.turnover

## 局限与风险

样本仅覆盖中证500动态成分，区间窗口固定为二十日，未检验其他窗口与市场；区间位置与五日收益高度相关，可能混入反转与波动效应；未处理涨跌停、停牌与流动性约束，实际可交易性可能更差；结论限于历史样本，不构成因果证明。

依据　exp1 main.days · exp3 bt.beta

## 下一步检验

后续可在同一框架下检验区间位置的相反方向（低位买入）是否具备可交易性，并加入涨跌停与流动性掩码；同时用更长窗口与不同持有期检验稳健性，并区分突破与假突破，以判断中部效应是否独立于短期反转。

依据　exp2 challenge.mean_ic · exp3 bt.excess_2x

## 签名回执摘要

{{main.table}}

{{challenge.table}}

{{bt.table}}

## 封存方法

signed score = rank((hfq_close - min(hfq_low, 20)) / (max(hfq_high, 20) - min(hfq_low, 20))) (20 rows)

signed score = rank(abs((hfq_close - min(hfq_low, 20)) / (max(hfq_high, 20) - min(hfq_low, 20)) - (1/2))) (20 rows)

close t information only. Adjusted open(t+6)/open(t+1)-1

CSI500 member and tradable (current), joint finite before cross section, floor 40

No imputation. Full rolling windows including endpoint, shifts use lagged input only.

Zero divisors, undefined transforms and constant correlations missing. No epsilon.

Higher predicts higher. ret simple, delta difference, log natural, positive lower clip at zero, std sample, corr Pearson, rank average percentile, neutral group demean.

组合为多头持仓，仅回测登记主项。

数据快照 d7b0290ee57f0481

主项源码 7064b0ab3f4982134a945f8324e842c456103c52958ae1baa7a19324e0456e3b

反证源码 db8cbb670baad08a74458213b4d76a9d849f6a243efe87510ec1b46b841dd0b4

零成本超额已为负。
