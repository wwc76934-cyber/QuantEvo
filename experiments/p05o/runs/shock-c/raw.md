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

主项与负换手指标的相关为正，高分对应原始换手倾向为较低。

反证与负换手指标的相关为正，高分对应原始换手倾向为较低。

组合指标方向　beta（正），ir（负），sharpe（负），ann_return（负），excess_0x（负），excess_1x（负），excess_2x（负）。

信号评价期为 2010–25，回测为 2017–25 双周 Top50。部分控制包含规模、行业和 beta。完整控制包含规模、行业、负换手、波动与五日收益，不含 beta。两者只对信号取残差。

## 经济逻辑

假设近期换手率相对六十日基准突然放大，代表信息到达与关注度冲击，在动态中证500成分股中具有短期持续性，未来五日相对收益更高；竞争解释则认为突变只是流动性噪声，真正起作用的是低换手溢价与短期反转，突变幅度越大反而伴随过度反应后的回撤。

依据　exp1 main.mean_ic · exp2 challenge.mean_ic

## 方法与样本

主项取五日均换手与六十日均换手之比并做截面秩，反证取该比值偏离一的绝对值的负秩，两者共用同一活跃样本与同一未来五日开盘到开盘标签。样本覆盖约八成四、共三千八百三十五个交易日，设计以换手率单一字段为主，未纳入成交额与流通市值，因此无法区分换手率变化与交易金额变化，也无法排除成分调整带来的换手率跳变。

依据　plan.signal · plan.challenge · plan.target

## 有利证据

主项平均秩相关为负零点零三、均值检验显著为负，早中晚三期分别为负零点零三三、负零点零二七、负零点零二八，说明换手率突变越大未来五日收益越低，与假设方向相反。反证项平均秩相关为正零点零二六、均值检验显著为正，三期均为正，说明突变幅度越小收益越高，非单调解释得到同样本支持。

依据　exp1 main.mean_ic · exp1 main.nw_t10 · exp2 challenge.mean_ic · exp2 challenge.nw_t10

## 不利证据与权衡

主项在部分控制后为负零点零二七且显著，完整控制后为负零点零一三仍显著，零成本超额已为负零点零八二，一倍与两倍成本下为负零点一二八与负零点一七零，年化负百分之十、夏普负零点四三。七项联合门槛中主项方向、分期、控制、成本与组合全部未通过，仅反证项通过，故主项假设被数据否定。

依据　exp1 main.mean_ic · exp1 main.full_ctrl_t10 · exp2 challenge.mean_ic · exp3 bt.excess_1x

## 竞争解释与反证

竞争解释预测突变幅度与未来收益呈负向单调关系，而主项预测正向单调，二者在符号上直接对立。实测主项为负、反证为正，且反证在完整控制后仍显著为正零点零一二，说明数据更支持过度反应与低换手溢价，而非信息持续扩散；但反证本身也只是同一比值的变换，不能独立证明因果。

依据　exp1 main.mean_ic · exp2 challenge.mean_ic · exp2 challenge.nw_t10

## 稳定性与暴露

主项在早期、中期、晚期三段均为负且绝对值相近，反证三段均为正但晚期降至零点零一六，方向稳定而强度衰减。主项与五日反转相关约零点二七、与十日波动相关约零点三三，与低换手相关仅约零点一，说明其负向预测很大程度与短期反转和波动暴露重叠，控制后系数明显缩小。

依据　exp1 main.early_ic · exp1 main.mid_ic · exp1 main.late_ic · exp1 main.partial_ic · exp1 main.full_ic · exp1 main.corr_low_turn60

## 组合与成本

按预注册仅做多主项前五十、双周调仓，零成本超额已为负零点零八二，一倍与两倍成本进一步恶化至负零点一二八与负零点一七零，隐含换手约十九倍、组合换手约十八倍，成本归因从零成本起算。组合贝塔约零点九八，接近市场暴露，超额为负并非来自低贝塔，而是选股方向本身错误。

依据　exp3 bt.beta · exp3 bt.excess_0x · exp3 bt.excess_1x · exp3 bt.excess_2x · exp3 bt.ir · exp3 bt.sharpe · exp3 bt.turnover

## 局限与风险

样本覆盖约八成四，缺失按传播规则处理，未做前瞻可用性掩码。换手率口径受自由流通股本与成分调整影响，动态中证500的纳入剔除会机械抬高换手率，可能放大突变信号；此外未区分主动与被动交易，也未检验更短或更长窗口的稳健性。

依据　exp1 main.days · exp3 bt.beta

## 下一步检验

后续可将突变拆分为方向性放量与缩量，并加入成交额与流通市值做正交化，检验反证项在剔除反转与波动后是否仍独立；同时按成分调整事件分层，确认换手率跳变是否由指数调整驱动，并在更长窗口与不同持有期上复核衰减。

依据　exp2 challenge.mean_ic · exp3 bt.excess_2x

## 签名回执摘要

{{main.table}}

{{challenge.table}}

{{bt.table}}

## 封存方法

signed score = rank(mean(turn,5)/mean(turn,60)) (60 rows)

signed score = rank(-abs(mean(turn,5)/mean(turn,60)-1)) (60 rows)

close t information only. Adjusted open(t+6)/open(t+1)-1

CSI500 member and tradable (current), joint finite before cross section, floor 40

No imputation. Full rolling windows including endpoint, shifts use lagged input only.

Zero divisors, undefined transforms and constant correlations missing. No epsilon.

Higher predicts higher. ret simple, delta difference, log natural, positive lower clip at zero, std sample, corr Pearson, rank average percentile, neutral group demean.

组合为多头持仓，仅回测登记主项。

数据快照 d7b0290ee57f0481

主项源码 59674b496ca622f088f11047a29a92a71a2506f42b11eaeaf5bc4a8f7119795e

反证源码 02e56bc7673aab735456c791b4e9585f59cd18d1c5bd9368999572f03236a58d

零成本超额已为负。
