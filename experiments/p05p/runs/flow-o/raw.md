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

假设量价同向协调（放量上涨、缩量下跌）反映知情资金持续建仓，因而未来五日相对收益更高；协调度以20日窗口内日收益符号与成交量变化的秩相关度量。该假设要求协调度与未来收益正相关，且不能被规模、行业、beta及常用量价控制吸收。

依据　exp1 main.mean_ic · exp2 challenge.mean_ic

## 方法与样本

用日收益符号与成交量相对变化的20日秩相关，取横截面平均秩百分位，窗口与字段由系统自动推断，仅用复权收盘与成交量。局限在于符号化丢弃了收益幅度，成交量变化未按流通股本标准化，且未剔除停牌与涨跌停日的量价失真，故指标只是协调度的粗糙代理。

依据　plan.signal · plan.challenge · plan.target

## 有利证据

主项全样本平均秩相关为负且高度显著，早期、中期、晚期三段同号，说明协调度与未来五日相对收益呈稳定负向关系；加入规模、行业、beta后仍为负，完整控制下亦未转正。组合层面零成本超额已为负，成本后进一步恶化，方向一致。

依据　exp1 main.mean_ic · exp1 main.nw_t10 · exp2 challenge.mean_ic · exp2 challenge.nw_t10

## 不利证据与权衡

预设的正向预测未获任何支持：主项均值检验、分期方向、部分与完整控制、交易成本及同样本反证七项联合要求全部不通过。负号在三段子期、两种波动状态与全部控制设定下均未翻转，因此不能归因于样本偶然或单一控制变量。

依据　exp1 main.mean_ic · exp1 main.full_ctrl_t10 · exp2 challenge.mean_ic · exp3 bt.excess_1x

## 竞争解释与反证

绝对协调度替代项同样显著为负，且幅度略小于主项，说明信息更多来自协调的方向而非强度，非单调拥挤解释未获支持。更合理的解读是反向：高协调度对应短期过度反应与随后反转，但该解读同样只是相关证据，尚不能排除共同驱动。

依据　exp1 main.mean_ic · exp2 challenge.mean_ic · exp2 challenge.nw_t10

## 稳定性与暴露

三段子期系数由早期到晚期绝对值递减但始终为负，高波动与低波动状态下亦同号；与换手、波动、短期反转及动量的同期相关均较弱，说明信号并非这些因子的简单替身，但这只是相关层面的观察，不能据此断言独立或归因。组合beta略高于一，回撤与波动暴露未被对冲。

依据　exp1 main.early_ic · exp1 main.mid_ic · exp1 main.late_ic · exp1 main.partial_ic · exp1 main.full_ic · exp1 main.corr_low_turn60

## 组合与成本

按契约构建前五十名多头、双周调仓组合，零成本超额已为负，一倍与两倍成本下亏损扩大，换手率极高使成本成为主要拖累；年化收益与夏普均为负，信息比亦为负。beta约一点零三，组合承担了接近市场的方向性暴露，未做中性化。

依据　exp3 bt.beta · exp3 bt.excess_0x · exp3 bt.excess_1x · exp3 bt.excess_2x · exp3 bt.ir · exp3 bt.sharpe · exp3 bt.turnover

## 局限与风险

样本覆盖约九成四，缺失按传播规则处理可能引入选择偏差；成交量单位与复权口径未经独立核验，中证500成分调整与停牌处理亦可能影响结果。全部结论限于历史相关，不构成因果证明，也不保证样本外延续。

依据　exp1 main.days · exp3 bt.beta

## 下一步检验

后续可将符号替换为收益幅度加权、按流通股本标准化成交量，并检验信号取反后的多头组合是否具备成本后正超额；同时做行业与市值中性化、延长调仓周期以压低换手，并在独立样本上复核负向关系的稳健性。

依据　exp2 challenge.mean_ic · exp3 bt.excess_2x

## 签名回执摘要

{{main.table}}

{{challenge.table}}

{{bt.table}}

## 封存方法

signed score = rank(corr(sign(delta(hfq_close,1)), delta(volume,1)/volume, 20)) (21 rows)

signed score = rank(abs(corr(sign(delta(hfq_close,1)), delta(volume,1)/volume, 20))) (21 rows)

close t information only. Adjusted open(t+6)/open(t+1)-1

CSI500 member and tradable (current), joint finite before cross section, floor 40

No imputation. Full rolling windows including endpoint, shifts use lagged input only.

Zero divisors, undefined transforms and constant correlations missing. No epsilon.

Higher predicts higher. ret simple, delta difference, log natural, positive lower clip at zero, std sample, corr Pearson, rank average percentile, neutral group demean.

组合为多头持仓，仅回测登记主项。

数据快照 d7b0290ee57f0481

主项源码 efb7b5bd63142ef0128acafabd3322c6a0130208b97f5e8f6006286d4f624c4f

反证源码 23b02c7ab677b1b52fa5385b6e82e9ef32e2953169dba9fae98463f894035c85

零成本超额已为负。
