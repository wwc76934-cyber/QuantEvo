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

组合指标方向　beta（正），ir（负），sharpe（正），ann_return（正），excess_0x（负），excess_1x（负），excess_2x（负）。

信号评价期为 2010–25，回测为 2017–25 双周 Top50。部分控制包含规模、行业和 beta。完整控制包含规模、行业、负换手、波动与五日收益，不含 beta。两者只对信号取残差。

## 经济逻辑

假设单位成交股数对应的成交金额相对收盘价的比值偏高，意味着成交更多发生在收盘价之上，买方以溢价承接，隐含短期信息或流动性需求，因而未来五日相对表现更好。该机制要求溢价方向具有持续性，而非仅反映当日成交的偶然波动。

依据　exp1 main.mean_ic · exp2 challenge.mean_ic

## 方法与样本

主项取该比值的横截面平均秩，反证项取同一比值对数对其二十日均值的绝对偏离，以区分方向与幅度。样本为中证500动态成分，最小成分数四十，信号覆盖约九成四的股票日。局限在于成交均价是日内成交的加权近似，无法还原逐笔方向，且比值受拆单与大宗交易影响。

依据　plan.signal · plan.challenge · plan.target

## 有利证据

主项全样本平均秩相关仅0.00155，NW t值0.6856，未达显著；分期看早期与中期为正、晚期转负，方向并不稳定。高波动与低波动子样本的IC分别为0.00121与0.00183，差异有限，说明信号强度整体薄弱，难以支撑方向性溢价假设。

依据　exp1 main.mean_ic · exp1 main.nw_t10 · exp2 challenge.mean_ic · exp2 challenge.nw_t10

## 不利证据与权衡

加入规模、行业与贝塔后主项IC转为负值且不显著，完整控制后同样为负且不显著。主项与对数流通市值的横截面相关为负，提示原始信号可能主要承载规模暴露，而非独立的定价信息；但残差比较本身不能确立依赖关系或归因份额。

依据　exp1 main.mean_ic · exp1 main.full_ctrl_t10 · exp2 challenge.mean_ic · exp3 bt.excess_1x

## 竞争解释与反证

反证项平均秩相关为负且NW t值显著为负，三期均为负且逐期走强，与“偏离幅度越大越好”的假设相反。其与波动率正相关、与低换手负相关，完整控制后IC大幅收缩且不再显著，说明幅度效应可能主要被波动与换手吸收，方向性溢价假设未获支持。

依据　exp1 main.mean_ic · exp2 challenge.mean_ic · exp2 challenge.nw_t10

## 稳定性与暴露

分期看主项早期与中期为正、晚期转负，符号不一致；反证项三期一致为负且绝对值递增。主项隐含换手远低于反证项，后者更像高换手噪声。主项与动量、贝塔、短期收益的相关均接近零，暴露集中在规模。

依据　exp1 main.early_ic · exp1 main.mid_ic · exp1 main.late_ic · exp1 main.partial_ic · exp1 main.full_ic · exp1 main.corr_low_turn60

## 组合与成本

按预注册只做多主项前五十名、双周调仓，零成本超额已为负，一倍与两倍成本下超额进一步为负，成本前即无超额，成本只是放大亏损。组合贝塔略高于一，年化收益与夏普为正但信息比率为负，换手较高，未体现可覆盖成本的超额。

依据　exp3 bt.beta · exp3 bt.excess_0x · exp3 bt.excess_1x · exp3 bt.excess_2x · exp3 bt.ir · exp3 bt.sharpe · exp3 bt.turnover

## 局限与风险

结论受限于成交均价为日内加权近似，无法识别主动买卖方向；动态成分与复权价格处理可能引入幸存者偏差；五日窗口与双周调仓的错配、涨跌停与停牌的可交易性未在信号内处理，均可能削弱或扭曲实测结果。

依据　exp1 main.days · exp3 bt.beta

## 下一步检验

后续可用逐笔或分价成交数据重构买卖方向，检验溢价是否来自主动买入；也可把比值拆分为日内位置与振幅两部分，并在更短持有期与行业中性框架下复核，以判断晚期符号反转是样本特征还是机制衰减。

依据　exp2 challenge.mean_ic · exp3 bt.excess_2x

## 签名回执摘要

{{main.table}}

{{challenge.table}}

{{bt.table}}

## 封存方法

signed score = rank(amount/volume/hfq_close) (1 rows)

signed score = rank(abs(log(amount/volume/hfq_close) - mean(log(amount/volume/hfq_close),20))) (20 rows)

close t information only. Adjusted open(t+6)/open(t+1)-1

CSI500 member and tradable (current), joint finite before cross section, floor 40

No imputation. Full rolling windows including endpoint, shifts use lagged input only.

Zero divisors, undefined transforms and constant correlations missing. No epsilon.

Higher predicts higher. ret simple, delta difference, log natural, positive lower clip at zero, std sample, corr Pearson, rank average percentile, neutral group demean.

组合为多头持仓，仅回测登记主项。

数据快照 d7b0290ee57f0481

主项源码 334efc987f6d39b64b9b588d53a429dd025145787e288f2ca42a5360ec6e069b

反证源码 c141860ac21d8b6c2541f3f64aec01a9be1840d2799c2b59141b29fdde2c8682

零成本超额已为负。
