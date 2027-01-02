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

主项与负换手指标的相关为负，高分对应原始换手倾向为较高。

反证与负换手指标的相关为负，高分对应原始换手倾向为较高。

组合指标方向　beta（正），ir（负），sharpe（负），ann_return（负），excess_0x（负），excess_1x（负），excess_2x（负）。

信号评价期为 2010–25，回测为 2017–25 双周 Top50。部分控制包含规模、行业和 beta。完整控制包含规模、行业、负换手、波动与五日收益，不含 beta。两者只对信号取残差。

## 经济逻辑

假设是知情资金在上涨日放量、下跌日缩量，使成交股数与收益方向同步，这种方向性协调应预示未来五日相对收益更高。若成立，主项秩相关应为正，而同样本绝对值反证只捕捉强度，不应同向通过。

依据　exp1 main.mean_ic · exp2 challenge.mean_ic

## 方法与样本

用二十日窗口内日收益符号与成交股数的皮尔逊相关，经横截面平均秩化后检验。该设计只刻画方向协调，不含隔夜与日内分解，也不区分主动买卖，故只能检验预测力而非识别知情交易。

依据　plan.signal · plan.challenge · plan.target

## 有利证据

主项平均秩相关为负且均值检验显著，三个分期方向一致为负，加入规模、行业、贝塔及完整控制后仍为负，说明方向协调并未带来预期正向信息，反而与后续相对收益反向。

依据　exp1 main.mean_ic · exp1 main.nw_t10 · exp2 challenge.mean_ic · exp2 challenge.nw_t10

## 不利证据与权衡

预先设定的正向预测被数据否定：主项在分期、部分控制与完整控制下均为负，组合在零成本、一倍与两倍成本下超额收益也为负，七项联合门槛未通过，方向性吸筹假说未获支持。

依据　exp1 main.mean_ic · exp1 main.full_ctrl_t10 · exp2 challenge.mean_ic · exp3 bt.excess_1x

## 竞争解释与反证

同样本绝对值反证同样为负且显著，说明强度而非符号也携带信息，但其秩相关幅度小于主项，且控制后衰减更多，因此不能断言两者信息量等同；反证通过并不等于证明非单调机制，只表明符号区分未获支持。

依据　exp1 main.mean_ic · exp2 challenge.mean_ic · exp2 challenge.nw_t10

## 稳定性与暴露

三个分期主项均为负，早期与晚期更明显，中期较弱且均值检验不显著；与低换手负相关、与波动正相关，提示信号可能部分反映高波动与换手结构，而非单纯的资金方向。

依据　exp1 main.early_ic · exp1 main.mid_ic · exp1 main.late_ic · exp1 main.partial_ic · exp1 main.full_ic · exp1 main.corr_low_turn60

## 组合与成本

组合按预注册做多前五十、双周调仓，零成本超额已略为负，一倍与两倍成本下进一步恶化，换手很高，贝塔接近一，说明成本与市场暴露是主要拖累，且未做反向检验。

依据　exp3 bt.beta · exp3 bt.excess_0x · exp3 bt.excess_1x · exp3 bt.excess_2x · exp3 bt.ir · exp3 bt.sharpe · exp3 bt.turnover

## 局限与风险

复权价格与原始成交股数不可直接比较，窗口内相关只捕捉同期关系，无法区分主动买卖与被动成交；控制变量只做残差化，不能给出因果份额，也不能比较两个信号显著性差异。

依据　exp1 main.days · exp3 bt.beta

## 下一步检验

后续可预先注册方向反转的多空组合、隔夜与日内分解以及成交股数相对流通股的标准化版本，并检验绝对值信号在控制波动后的增量信息，但均属拟议工作，尚未实施。

依据　exp2 challenge.mean_ic · exp3 bt.excess_2x

## 签名回执摘要

{{main.table}}

{{challenge.table}}

{{bt.table}}

## 封存方法

signed score = rank(corr(sign(ret(hfq_close,1)), volume, 20)) (21 rows)

signed score = rank(abs(corr(sign(ret(hfq_close,1)), volume, 20))) (21 rows)

close t information only. Adjusted open(t+6)/open(t+1)-1

CSI500 member and tradable (current), joint finite before cross section, floor 40

No imputation. Full rolling windows including endpoint, shifts use lagged input only.

Zero divisors, undefined transforms and constant correlations missing. No epsilon.

Higher predicts higher. ret simple, delta difference, log natural, positive lower clip at zero, std sample, corr Pearson, rank average percentile, neutral group demean. Float64 before arithmetic. For sum and mean accumulate each full window separately, oldest to newest in order, no running compensation. Divide once at the end for mean. P1 evaluates signed challenge separately. Intraday open to same close, overnight previous close to open.

组合为多头持仓，仅回测登记主项。

数据快照 d7b0290ee57f0481

主项源码 64dd96484d3a0b292a5fcacf1eb7ef0055d1caca198ac652803302c4a941ff4d

反证源码 6ac0f94466936063fa20f7a453d77577455caeb05473cc147af5e6652e9c546c

零成本超额已为负。

## 独立的 P1 反证判读

direction / positive / opposed。仅判读封存方向。未检验两项差异或相互增量，不能确认因果机制。七项历史筛选单独计分。
