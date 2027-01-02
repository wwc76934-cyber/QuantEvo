# 动态中证500中，个股近期上涨日与下跌日成交股数变化的不对称比例能否预测（P05-Q 结构化报告）

> **研究问题**：动态中证500中，个股近期上涨日与下跌日成交股数变化的不对称比例能否预测未来五日收益？请设计有区分度的反证并检验换手与成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(rolling_sum(where(hfq_close > lag(hfq_close, 1), delta(volume, 1), 0), 20), rolling_sum(where(hfq_close < lag(hfq_close, 1), abs(delta(volume, 1)), 0), 20)))`
- **反证表达式**：`rank(safe_div(rolling_sum(where(hfq_close < lag(hfq_close, 1), delta(volume, 1), 0), 20), rolling_sum(where(hfq_close > lag(hfq_close, 1), abs(delta(volume, 1)), 0), 20)))`
- **回看窗口 / 最小截面 / 成员口径**：21 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -20.79% |
| `bt.beta` | 0.98650 |
| `bt.excess_0x` | -17.12% |
| `bt.excess_1x` | -21.10% |
| `bt.excess_2x` | -24.86% |
| `bt.ir` | -2.93640 |
| `bt.sharpe` | -0.70730 |
| `bt.turnover` | 16.58400 |
| `challenge.causal_high_vol_ic` | 0.02205 |
| `challenge.causal_low_vol_ic` | 0.02991 |
| `challenge.corr_log_float_mv` | 0.03380 |
| `challenge.corr_low_turn60` | 0.08680 |
| `challenge.corr_mom_230_20` | 0.05680 |
| `challenge.corr_ret5` | 0.04270 |
| `challenge.corr_rolling_beta60` | -0.05330 |
| `challenge.corr_vol10` | -0.04180 |
| `challenge.coverage` | 0.99810 |
| `challenge.daily_rank_autocorr` | 0.89340 |
| `challenge.days` | 2425.00000 |
| `challenge.implied_turnover` | 13.83000 |
| `challenge.mean_ic` | 0.02723 |
| `challenge.nw_t10` | 9.03610 |
| `main.causal_high_vol_ic` | -0.06504 |
| `main.causal_low_vol_ic` | -0.03875 |
| `main.corr_log_float_mv` | -0.01580 |
| `main.corr_low_turn60` | -0.03430 |
| `main.corr_mom_230_20` | -0.13630 |
| `main.corr_ret5` | 0.24960 |
| `main.corr_rolling_beta60` | 0.01310 |
| `main.corr_vol10` | 0.17510 |
| `main.coverage` | 0.99810 |
| `main.daily_rank_autocorr` | 0.89170 |
| `main.days` | 2425.00000 |
| `main.full_ctrl_t10` | -11.75100 |
| `main.full_ic` | -0.03157 |
| `main.implied_turnover` | 14.81000 |
| `main.mean_ic` | -0.04773 |
| `main.nw_t10` | -11.74510 |
| `main.partial_ic` | -0.04464 |
| `main.partial_t` | -15.49500 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：未通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **反证显著为正 (对照参考)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`high`）核心假设为：近期上涨日相对下跌日的成交股数放大程度越高，未来五日收益越高；但签名回执显示主项平均秩相关为负且显著，方向与假设相反，程序化裁决为 rejects。
  - 依据：`main.mean_ic`、`main.nw_t10` · 适用范围：动态中证500样本内探索窗口（2010-01-04至2019-12-23） · 边界限制：该假设未获样本内支持，不能作为有效预测因子使用。

### 条件性前提与机制设想

- **[c5]**（置信度：`medium`）若将主项反向使用（即采用反证方向），则可能获得正向预测信号；但该方向在换手与成本约束下是否可交易仍需独立检验，当前回测显示主项方向在 1x 与 2x 成本下超额均为负、IR 与 Sharpe 为负。
  - 依据：`bt.excess_1x`、`bt.excess_2x`、`bt.ir`、`bt.sharpe`、`bt.turnover` · 适用范围：TS-CSNet_V2_biweekly_Top50_2015_2019 回测设定 · 边界限制：回测针对主项方向，反证方向未单独回测；成本门禁未通过。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为负且 NW t(10) 显著为负，两个子期方向一致为负，部分控制与完整控制残差 IC 亦为负且显著，主项相关门禁全部未通过。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：探索窗口全样本及 2010-2014、2015-2019 子期 · 边界限制：仅描述样本内统计关系，不构成因果机制证据。
- **[c3]**（置信度：`high`）反证表达式（下跌日成交变化相对上涨日的反向构造）平均秩相关为正且 NW t(10) 显著为正，两个子期方向一致为正，反证显著为正门禁通过。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：探索窗口全样本及两个子期 · 边界限制：反证通过仅作对照参考，不能替代主项门禁。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）主项与反证符号相反且反证显著为正，提示该构造可能主要捕捉短期反转或波动/换手暴露而非增量资金承接；主项与短期收益、波动率存在正相关，与低换手因子相关为负，若这些暴露被控制则可能进一步削弱主项解释力。
  - 依据：`main.corr_ret5`、`main.corr_vol10`、`main.corr_low_turn60`、`challenge.corr_low_turn60`、`challenge.corr_vol10` · 适用范围：探索窗口因子相关结构 · 边界限制：相关结构仅提供条件性线索，未做独立因果识别。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项隐含换手较高、日度秩自相关较高，且覆盖率高但样本仅限探索窗口；高换手与成本敏感性可能放大实现难度，样本外与不同市场状态下结论待验证。
  - 依据：`main.implied_turnover`、`main.daily_rank_autocorr`、`main.coverage`、`main.days`、`bt.turnover` · 适用范围：探索窗口样本特征与回测换手 · 边界限制：未包含样本外检验与交易成本细化分析。
