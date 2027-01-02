# 距中期最低收盘价涨幅（反弹幅度）的风格暴露与伪 Alpha 识别（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，当前收盘价相对过去中期（60至120日）最低收盘价的累计反弹幅度（close / rolling_min(close, N) - 1），请严格检验其在剥离传统动量、短期反转与波动率暴露后是真实独立 Alpha 还是已知风格组合的伪 Alpha，须给出风格吸收证据。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(hfq_close / rolling_min(hfq_close, 60) - 1, rolling_std(ret(hfq_close, 1), 20)))`
- **反证表达式**：`rank(hfq_close / rolling_min(hfq_close, 60) - 1)`
- **回看窗口 / 最小截面 / 成员口径**：主 60 / 反证 60 / 联合 60 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -1.69% |
| `bt.beta` | 0.95830 |
| `bt.excess_0x` | -7.12% |
| `bt.excess_1x` | -10.00% |
| `bt.excess_2x` | -12.79% |
| `bt.ir` | -0.93340 |
| `bt.sharpe` | -0.07310 |
| `bt.turnover` | 12.12150 |
| `challenge.causal_high_vol_ic` | -0.06030 |
| `challenge.causal_low_vol_ic` | -0.04390 |
| `challenge.corr_log_float_mv` | 0.20800 |
| `challenge.corr_low_turn60` | -0.29050 |
| `challenge.corr_mom_230_20` | 0.18170 |
| `challenge.corr_ret5` | 0.37390 |
| `challenge.corr_rolling_beta60` | 0.25070 |
| `challenge.corr_vol10` | 0.47280 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.95180 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 8.17000 |
| `challenge.mean_ic` | -0.04795 |
| `challenge.nw_t10` | -3.54380 |
| `main.causal_high_vol_ic` | -0.06560 |
| `main.causal_low_vol_ic` | -0.00720 |
| `main.corr_log_float_mv` | 0.21080 |
| `main.corr_low_turn60` | -0.07840 |
| `main.corr_mom_230_20` | 0.17870 |
| `main.corr_ret5` | 0.41010 |
| `main.corr_rolling_beta60` | 0.03950 |
| `main.corr_vol10` | 0.14740 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.94280 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.14700 |
| `main.full_ic` | 0.00103 |
| `main.implied_turnover` | 9.91000 |
| `main.mean_ic` | -0.02162 |
| `main.nw_t10` | -1.73910 |
| `main.partial_ic` | -0.00642 |
| `main.partial_t` | -0.80000 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：未通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）收盘价相对过去60日最低收盘价的反弹幅度与已实现波动率高度同向，原始信号可能被波动率暴露吸收；按20日波动率归一化后，若残差IC仍不显著为正，则反弹幅度更可能只是波动率与短期反转的组合伪Alpha。
  - 依据：`main.corr_vol10`、`main.mean_ic`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，主项为60日低点反弹幅度按20日波动率归一化后的秩信号。 · 边界限制：该论断是待检验假设，不能由当前统计表单独确认机制；归一化后仍可能受未纳入控制的其他风格影响。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号的平均秩相关为负且未达到正向显著性门槛，NW t统计量亦为负；分期看两个子区间方向均为负，未呈现正向一致性。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：主项归一化反弹信号在评估窗口内的全样本与分期IC表现。 · 边界限制：仅反映样本内统计表现，不构成对信号经济机制的因果识别。
- **[c3]**（置信度：`high`）在部分控制与完整控制后，主项残差IC均未达到正向显著门槛：部分控制残差IC为负且t为负，完整控制残差IC接近零且t远低于2。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号在剥离传统动量、短期反转与波动率等控制变量后的残差表现。 · 边界限制：控制变量集合与线性/秩残差构造方式会影响残差IC，不能据此断言不存在任何非线性独立信息。
- **[c4]**（置信度：`high`）主项回测在0x、1x与2x交易成本下的超额收益均为负，年化收益与夏普为负，换手水平较高；因此未通过成本后超额为正的门禁。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ann_return`、`bt.sharpe`、`bt.turnover`、`bt.ir` · 适用范围：主项信号在给定回测边界与交易成本假设下的组合表现。 · 边界限制：回测结果依赖换手估计、成本假设与执行边界，不能外推到其他交易成本或执行延迟设定。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证信号（未按波动率归一化的原始反弹幅度）与短期反转、波动率及滚动贝塔等风格暴露的相关性更高，且其平均IC与NW t显著为负；这与“原始反弹幅度主要反映已知风格组合而非独立Alpha”的竞争性解释一致，但反证语义裁决为unknown，不能据此确认唯一机制。
  - 依据：`challenge.corr_ret5`、`challenge.corr_vol10`、`challenge.corr_rolling_beta60`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：反证信号在评估窗口内的风格相关性与IC表现，用于与主项假设形成竞争性解释。 · 边界限制：相关性高不等于因果吸收；反证语义裁决为unknown，且反证方向与预期正向不一致，需谨慎解读。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为rejects，历史七项门禁均未通过；因此不能声称主项或反证信号已通过全部检验，也不能将当前结果表述为独立Alpha已被证实。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.excess_1x`、`bt.excess_2x`、`challenge.mean_ic` · 适用范围：统一协议E_T-1.0下的门禁裁决与证据边界。 · 边界限制：门禁未通过仅说明当前设定下证据不足，不排除其他归一化窗口、样本区间或非线性构造下存在改进空间。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续可在不同回看窗口、波动率归一化窗口及非线性控制下复核残差IC，并检验换手约束与交易成本敏感性，以区分信号失效与设定不匹配。
  - 依据：`main.days`、`main.coverage`、`bt.turnover`、`main.full_ctrl_t10` · 适用范围：针对当前主项与反证信号的稳健性扩展检验。 · 边界限制：扩展检验需避免在同一评估窗口内过度调参，并应保持样本外与因果前缀约束。
