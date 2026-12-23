# 截面预测与组合实施检验

**历史联合命题的判定为拒绝。** 这是对事前筛选条件的核对，不是总体零假设检验。

主项 exp1，同样本反证 exp2，主项回测 exp3。

## 七项事前条件

- 主项平均秩相关　通过　main.mean_ic ≥ 百分之一

- 主项均值检验　通过　main.nw_t10 ≥ 2

- 分期方向　通过　main.early_ic > 0，main.mid_ic > 0，main.late_ic > 0

- 部分控制　通过　main.partial_ic > 0，main.partial_t ≥ 2

- 完整控制　未通过　main.full_ic > 0，main.full_ctrl_t10 ≥ 2

- 交易成本　未通过　bt.excess_1x > 0，bt.excess_2x > 0

- 同样本反证　通过　challenge.mean_ic > 0，challenge.nw_t10 ≥ 2

## 可核对的方向与量纲

主项与负换手指标的相关为正，高分对应原始换手倾向为较低。

反证与负换手指标的相关为正，高分对应原始换手倾向为较低。

组合指标方向　beta（正），ir（负），sharpe（负），ann_return（负），excess_0x（正），excess_1x（负），excess_2x（负）。

信号评价期为 2010–25，回测为 2017–25 双周 Top50。部分控制包含规模、行业和 beta。完整控制包含规模、行业、负换手、波动与五日收益，不含 beta。两者只对信号取残差。

## 经济逻辑

假设日内收益的离散程度刻画信息到达强度与定价分歧。若波动主要来自噪声交易与流动性冲击，高离散对应过度反应与随后反转，故取负号预测日内收益越平稳的个股未来五日相对表现越好；竞争性解释是信息吸收，高离散意味着信息持续进入价格，方向应相反。两种机制对方向的预测相反，数据只检验方向而不判定机制。

依据　exp1 main.mean_ic · exp2 challenge.mean_ic

## 方法与样本

用同一交易日的复权开盘与收盘构造日内收益，取五日样本标准差并取负号作为主项；反证项为个股五日离散相对自身六十日中枢的偏离绝对值并取负号，检验关系是否更接近围绕自身常态的对称偏离。两者共享同一原始量，存在共同成分导致同时显著的风险；该设计只识别横截面排序关系，不识别因果，也不比较两个信号的相关强弱。

依据　plan.signal · plan.challenge · plan.target

## 有利证据

主项平均秩相关为正且均值检验显著，早中晚三期方向一致且后期更强，部分控制后仍为正且显著，说明在规模、行业与贝塔之外仍有排序能力。反证项同样为正且显著，三期方向一致，完整控制后依然为正，表明偏离自身常态的对称成分也带有预测力，与主项的单调解读并存。

依据　exp1 main.mean_ic · exp1 main.nw_t10 · exp2 challenge.mean_ic · exp2 challenge.nw_t10

## 不利证据与权衡

完整控制后主项转为微弱负值且不显著，而反证项仍为正且显著，说明主项在加入十日波动率等控制后缺乏独立增量证据。主项与十日波动率高度负相关、与低换手正相关，提示它可能只是低波动与低换手特征的另一种表达；但相关结构本身不能确定依赖关系或归因份额，只能说明两者共变，也不能据此比较两个信号的强弱。

依据　exp1 main.mean_ic · exp1 main.full_ctrl_t10 · exp2 challenge.mean_ic · exp3 bt.excess_1x

## 竞争解释与反证

竞争性解释是信息吸收假说，预测高离散个股继续跑赢，与主项方向相反，数据不支持该方向。非单调替代项得到支持，说明围绕自身常态的偏离比横截面水平更能解释未来相对表现；但两者是同一原始量的不同变换，同时显著不能证明非单调性成立，也不能判定哪一个更接近真实机制。

依据　exp1 main.mean_ic · exp2 challenge.mean_ic · exp2 challenge.nw_t10

## 稳定性与暴露

主项在三期均为正且后期明显更强，反证项三期较为平稳，两者方向一致但强度结构不同。主项与十日波动率高度负相关、与低换手正相关、与滚动贝塔负相关，暴露结构显示它更接近低波动特征；反证项与各控制变量的相关普遍较弱，这与其在完整控制后仍显著的结果一致，但相关强弱不构成依赖关系的证据。

依据　exp1 main.early_ic · exp1 main.mid_ic · exp1 main.late_ic · exp1 main.partial_ic · exp1 main.full_ic · exp1 main.corr_low_turn60

## 组合与成本

双周调仓的Top50多头组合在零成本下相对基准为正，但一倍成本后转负，两倍成本进一步恶化，换手水平偏高，说明信号排序能力未能覆盖交易成本。组合贝塔约零点七二，并非中性，超额收益中混有市场暴露成分，因此零成本正超额不能直接解读为选股能力。

依据　exp3 bt.beta · exp3 bt.excess_0x · exp3 bt.excess_1x · exp3 bt.excess_2x · exp3 bt.ir · exp3 bt.sharpe · exp3 bt.turnover

## 局限与风险

样本仅覆盖中证500成分股，复权价格与成交额口径不同不可直接比较，日内收益只含开盘到收盘、不含隔夜跳空，离散度度量对微结构噪声与停牌处理敏感。完整控制后主项失效提示识别依赖控制变量集合，且各控制变量与信号高度相关，不能据此推断因果份额、依赖关系或驱动因素，也不能断言效应不存在。

依据　exp1 main.days · exp3 bt.beta

## 下一步检验

后续可检验：在剔除十日波动率后的残差上重新构造离散度信号，看是否仍有增量；把反证项与主项同时放入排序回归以区分水平与偏离成分；延长持有期并降低换手以检验成本敏感性；在更大股票池与不同市场状态下复核。以上均为待做工作，尚未实施。

依据　exp2 challenge.mean_ic · exp3 bt.excess_2x

## 签名回执摘要

{{main.table}}

{{challenge.table}}

{{bt.table}}

## 封存方法

signed score = -std(hfq_close/hfq_open-1,5) (5 rows)

signed score = -abs(std(hfq_close/hfq_open-1,5)-mean(std(hfq_close/hfq_open-1,5),60)) (64 rows)

close t information only. Adjusted open(t+6)/open(t+1)-1

CSI500 member and tradable (current), joint finite before cross section, floor 40

No imputation. Full rolling windows including endpoint, shifts use lagged input only.

Zero divisors, undefined transforms and constant correlations missing. No epsilon.

Higher predicts higher. ret simple, delta difference, log natural, positive lower clip at zero, std sample, corr Pearson, rank average percentile, neutral group demean. Float64 before arithmetic. For sum and mean accumulate each full window separately, oldest to newest in order, no running compensation. Divide once at the end for mean. P1 evaluates signed challenge separately. Intraday open to same close, overnight previous close to open.

组合为多头持仓，仅回测登记主项。

数据快照 d7b0290ee57f0481

主项源码 6fae211733225b2d6b8188983b2d6d2241242fbeb0c88f8b135b45a5f94d089f

反证源码 927e3a691f14ab117b09a7bd029af7b616ba14b6310a0176f938af3e60e76db8

## 独立的 P1 反证判读

robustness / positive / aligned。仅判读封存方向。未检验两项差异或相互增量，不能确认因果机制。七项历史筛选单独计分。
