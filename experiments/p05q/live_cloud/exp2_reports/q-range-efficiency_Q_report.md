# 动态中证500中，个股近期日内收益幅度与全天高低价振幅的比值（区间效率）（P05-Q 结构化报告）

> **研究问题**：动态中证500中，个股近期日内收益幅度与全天高低价振幅的比值（区间效率）能否预测未来五日表现？请比较行业中性化与交易成本敏感性。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(safe_div(rolling_mean(abs(hfq_close / hfq_open - 1), 5), rolling_mean(safe_div(hfq_high - hfq_low, hfq_close), 5)))`
- **反证表达式**：`neutral(-safe_div(rolling_mean(abs(hfq_close / hfq_open - 1), 5), rolling_mean(safe_div(hfq_high - hfq_low, hfq_close), 5)))`
- **回看窗口 / 最小截面 / 成员口径**：5 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -8.53% |
| `bt.beta` | 0.99240 |
| `bt.excess_0x` | -3.10% |
| `bt.excess_1x` | -8.89% |
| `bt.excess_2x` | -14.26% |
| `bt.ir` | -1.63850 |
| `bt.sharpe` | -0.29400 |
| `bt.turnover` | 20.57120 |
| `challenge.causal_high_vol_ic` | -0.01291 |
| `challenge.causal_low_vol_ic` | -0.01029 |
| `challenge.corr_log_float_mv` | 0.02790 |
| `challenge.corr_low_turn60` | 0.03580 |
| `challenge.corr_mom_230_20` | 0.01850 |
| `challenge.corr_ret5` | -0.05740 |
| `challenge.corr_rolling_beta60` | -0.09810 |
| `challenge.corr_vol10` | -0.21900 |
| `challenge.coverage` | 0.99890 |
| `challenge.daily_rank_autocorr` | 0.75560 |
| `challenge.days` | 2425.00000 |
| `challenge.implied_turnover` | 24.39000 |
| `challenge.mean_ic` | -0.01119 |
| `challenge.nw_t10` | -5.28090 |
| `main.causal_high_vol_ic` | 0.01291 |
| `main.causal_low_vol_ic` | 0.01029 |
| `main.corr_log_float_mv` | -0.02790 |
| `main.corr_low_turn60` | -0.03580 |
| `main.corr_mom_230_20` | -0.01850 |
| `main.corr_ret5` | 0.05740 |
| `main.corr_rolling_beta60` | 0.09810 |
| `main.corr_vol10` | 0.21900 |
| `main.coverage` | 0.99890 |
| `main.daily_rank_autocorr` | 0.75560 |
| `main.days` | 2425.00000 |
| `main.full_ctrl_t10` | 9.09500 |
| `main.full_ic` | 0.01762 |
| `main.implied_turnover` | 24.39000 |
| `main.mean_ic` | 0.01119 |
| `main.nw_t10` | 5.28090 |
| `main.partial_ic` | 0.00880 |
| `main.partial_t` | 4.42300 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **反证显著为正 (对照参考)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）区间效率（近5日日内收益幅度与全天高低价振幅之比）越高，代表价格在日内区间内推进更充分、信息吸收更有效，未来5个交易日收益越高；该正向关系在行业中性化后仍应成立。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.full_ic` · 适用范围：中证500动态样本，探索窗口2010-01-04至2019-12-23，5日预测期，行业中性化后 · 边界限制：该假设为机制性表述，实证仅支持横截面秩相关方向，不能直接识别信息吸收机制；样本为探索期，未含样本外验证。

### 条件性前提与机制设想

- **[c5]**（置信度：`low`）若信号在高波动与低波动环境下均保持正向预测力（高波IC略高于低波IC），则其有效性可能不依赖于单一波动状态；但回测负超额说明若按双周Top50方式实施且承担交易成本，则信号优势可能被换手与成本侵蚀。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`bt.turnover`、`bt.excess_1x` · 适用范围：探索窗口波动状态分组IC与2015-2019回测成本情景 · 边界限制：波动分组为样本内划分，未做样本外稳健性检验；换手与成本侵蚀为推测性解释，未做成本归因分解。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号的平均秩相关为正且NW t统计量显著，分期（2010-2014与2015-2019）方向一致为正；在部分控制与完整控制残差下IC仍为正且t显著，说明信号在控制常见风格暴露后仍有增量信息。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：探索窗口全样本，行业中性化后，5日预测期 · 边界限制：后一子期（2015-2019）显著性明显弱于前一子期，信号强度存在时间衰减迹象；仅描述相关关系，不构成因果证据。
- **[c3]**（置信度：`high`）回测层面（TS-CSNet_V2 双周Top50，2015-2019）该信号在0x、1x、2x交易成本下超额收益均为负，年化收益、IR与Sharpe均为负，换手较高；交易成本敏感性门禁未通过，程序化裁决为rejects。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ann_return`、`bt.ir`、`bt.sharpe`、`bt.turnover` · 适用范围：2015-2019回测窗口，双周调仓Top50组合，含0x/1x/2x成本情景 · 边界限制：回测窗口与探索窗口后段重叠，且组合构建方式（双周Top50）与信号5日预测期不匹配，可能低估信号在更短调仓周期下的表现；不能据此断言信号在所有实施方式下均无效。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）主项信号与10日波动率存在正相关、与低换手因子存在负相关（偏向高换手），且与5日收益、滚动beta存在一定相关；若信号收益主要来自波动率或短期反转等风格暴露而非区间效率本身，则控制这些暴露后IC应显著衰减。
  - 依据：`main.corr_vol10`、`main.corr_low_turn60`、`main.corr_ret5`、`main.corr_rolling_beta60`、`main.partial_ic`、`main.full_ic` · 适用范围：探索窗口全样本横截面相关与残差IC对比 · 边界限制：控制后IC未衰减反而上升，提示风格暴露并非主要来源，但控制变量集合有限，仍可能存在未观测混淆因子。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）研究存在以下局限：样本仅为探索期（2010-2019），无独立样本外验证；日度秩自相关较高、隐含换手偏高，信号稳定性与实施成本存疑；反证对照未显著为正，无法排除方向性偶然；回测组合构建与信号预测期不匹配。
  - 依据：`main.days`、`main.coverage`、`main.daily_rank_autocorr`、`main.implied_turnover`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：探索窗口全样本及对照信号 · 边界限制：覆盖率高但样本期单一；对照信号IC为负且显著，仅说明方向相反，不构成对主假设的独立证伪。
