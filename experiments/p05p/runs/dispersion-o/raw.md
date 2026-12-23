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

假设五日日内收益离散度刻画噪声交易与信息不确定性：离散度高的个股吸引短期套利与情绪资金，随后向基本面回归，故离散度越高未来五日相对表现越差。主项取离散度的横截面秩，方向为负；同样本反证用绝对均值收益衡量漂移强度，用以区分离散度与漂移两种解释。

依据　exp1 main.mean_ic · exp2 challenge.mean_ic

## 方法与样本

度量用五日简单日收益的样本标准差，仅取复权收盘价，窗口六期，横截面秩化后按预注册方向取负。设计动机是让离散度与漂移强度在同一横截面、同一标签下可比；局限在于仅用收盘价、未用高低价与成交信息，且秩化掩盖了极端值与非单调形态。

依据　plan.signal · plan.challenge · plan.target

## 有利证据

主项平均秩相关为负且绝对值可观，NW 检验显著，早中晚三期方向一致为负，部分控制后仍为负且显著，说明离散度与未来五日相对表现呈稳定负向关系。反证项绝对均值收益同样为负且显著，方向与主项一致，但强度略弱。

依据　exp1 main.mean_ic · exp1 main.nw_t10 · exp2 challenge.mean_ic · exp2 challenge.nw_t10

## 不利证据与权衡

冲突信号明显：主项在部分控制后仍显著为负，但完整控制后系数转正且不显著，说明其预测力主要被低换手与波动类控制吸收；多头组合零成本超额已为负，一倍与两倍成本下更差，beta 高于一，组合层面不支持该信号。

依据　exp1 main.mean_ic · exp1 main.full_ctrl_t10 · exp2 challenge.mean_ic · exp3 bt.excess_1x

## 竞争解释与反证

反证项绝对均值收益的负向预测同样显著且完整控制后仍显著，说明漂移强度而非离散度可能是更稳健的来源；但两者相关不高，且主项在部分控制下仍显著，故不能简单判定替代项胜出，更可能是两类度量共同捕捉了高波动反转。

依据　exp1 main.mean_ic · exp2 challenge.mean_ic · exp2 challenge.nw_t10

## 稳定性与暴露

分期看主项早中晚三期均为负，后期更强；反证项三期也均为负。暴露上主项与十日波动相关较高、与低换手负相关，说明其部分承载了波动与换手信息；组合换手很高，信号稳定性更多体现在截面相关而非可交易收益。

依据　exp1 main.early_ic · exp1 main.mid_ic · exp1 main.late_ic · exp1 main.partial_ic · exp1 main.full_ic · exp1 main.corr_low_turn60

## 组合与成本

按契约做 Top50 多头双周调仓、相对基准超额、不做 beta 中性。零成本超额已为负，一倍与两倍成本下进一步恶化，换手约十八倍，成本归因从零成本起即为负，说明该信号在成本与市场暴露下不具备可交易性。

依据　exp3 bt.beta · exp3 bt.excess_0x · exp3 bt.excess_1x · exp3 bt.excess_2x · exp3 bt.ir · exp3 bt.sharpe · exp3 bt.turnover

## 局限与风险

样本为中证500动态成分，存在成分调整与幸存者偏差风险；仅用复权收盘价构造，未纳入高低价、成交额与换手；秩化与固定窗口对参数敏感；完整控制后信号消失，提示结论对控制集设定敏感，不能据此断言因果。

依据　exp1 main.days · exp3 bt.beta

## 下一步检验

后续可在同一标签下比较离散度与漂移强度的增量信息，加入高低价与成交信息构造更细的日内离散度量，并检验不同窗口与中性化方式；同时考察做空端与行业中性组合，判断负向信号是否在空头或中性框架下更可用。

依据　exp2 challenge.mean_ic · exp3 bt.excess_2x

## 签名回执摘要

{{main.table}}

{{challenge.table}}

{{bt.table}}

## 封存方法

signed score = rank(std(ret(hfq_close,1),5)) (6 rows)

signed score = rank(abs(mean(ret(hfq_close,1),5))) (6 rows)

close t information only. Adjusted open(t+6)/open(t+1)-1

CSI500 member and tradable (current), joint finite before cross section, floor 40

No imputation. Full rolling windows including endpoint, shifts use lagged input only.

Zero divisors, undefined transforms and constant correlations missing. No epsilon.

Higher predicts higher. ret simple, delta difference, log natural, positive lower clip at zero, std sample, corr Pearson, rank average percentile, neutral group demean.

组合为多头持仓，仅回测登记主项。

数据快照 d7b0290ee57f0481

主项源码 e084911c23e4ea5f2c01b51e9c04566a586817446ae88575ec470ee934ed00c9

反证源码 72fbf314f26cc072ab90b366849c451bc37db78e793b36c0180c6a34d6dd31c4

零成本超额已为负。
