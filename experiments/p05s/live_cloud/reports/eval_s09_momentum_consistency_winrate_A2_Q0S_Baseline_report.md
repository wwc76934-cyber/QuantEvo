# 中期动量的正收益天数一致性（温水煮青蛙效应）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股中期（如 20 至 60 日）累计涨跌幅结合日度正收益天数占比所刻画的“温水煮青蛙”式平滑连续上涨特征，与少数交易日暴涨驱动的跳跃式动量相比，是否具有更优的未来五日风险调整预测力？请设计反证并评估换手成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(ret(hfq_close, 20) * safe_div(rolling_sum(positive(ret(hfq_close, 1)), 20), 20) - rolling_max(ret(hfq_close, 1), 20), rolling_std(ret(hfq_close, 1), 60)))`
- **反证表达式**：`rank(-safe_div(ret(hfq_close, 20) * safe_div(rolling_sum(positive(ret(hfq_close, 1)), 20), 20) - rolling_max(ret(hfq_close, 1), 20), rolling_std(ret(hfq_close, 1), 60)) * safe_div(rolling_mean(volume, 5), rolling_mean(volume, 20)))`
- **回看窗口 / 最小截面 / 成员口径**：主 61 / 反证 61 / 联合 61 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 3.60% |
| `bt.beta` | 0.96550 |
| `bt.excess_0x` | -0.82% |
| `bt.excess_1x` | -5.15% |
| `bt.excess_2x` | -9.29% |
| `bt.ir` | -0.59340 |
| `bt.sharpe` | 0.16120 |
| `bt.turnover` | 17.23260 |
| `challenge.causal_high_vol_ic` | -0.07338 |
| `challenge.causal_low_vol_ic` | -0.01041 |
| `challenge.corr_log_float_mv` | 0.06520 |
| `challenge.corr_low_turn60` | 0.03000 |
| `challenge.corr_mom_230_20` | -0.05030 |
| `challenge.corr_ret5` | 0.26700 |
| `challenge.corr_rolling_beta60` | 0.00220 |
| `challenge.corr_vol10` | 0.37910 |
| `challenge.coverage` | 0.99790 |
| `challenge.daily_rank_autocorr` | 0.92600 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 17.16000 |
| `challenge.mean_ic` | -0.02596 |
| `challenge.nw_t10` | -2.97830 |
| `main.causal_high_vol_ic` | 0.06195 |
| `main.causal_low_vol_ic` | 0.01280 |
| `main.corr_log_float_mv` | -0.07180 |
| `main.corr_low_turn60` | 0.00440 |
| `main.corr_mom_230_20` | 0.03330 |
| `main.corr_ret5` | -0.15430 |
| `main.corr_rolling_beta60` | -0.01500 |
| `main.corr_vol10` | -0.34570 |
| `main.coverage` | 0.99790 |
| `main.daily_rank_autocorr` | 0.93020 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.44800 |
| `main.full_ic` | 0.00206 |
| `main.implied_turnover` | 14.90000 |
| `main.mean_ic` | 0.02493 |
| `main.nw_t10` | 3.15050 |
| `main.partial_ic` | 0.02095 |
| `main.partial_t` | 4.01200 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）在动态中证500成分股中，若“温水煮青蛙”式平滑连续上涨（高正收益天数占比、低单日跳跃贡献）优于跳跃式动量，则平滑度减跳跃度的风险调整分数应对未来5日收益有正向预测力；若探索集显示负向，则说明A股中期动量更多由少数暴涨日驱动，平滑上涨反而预示反转/拥挤，应反向使用并控制换手。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：动态中证500成分股，20至60日中期窗口，未来5日风险调整收益预测 · 边界限制：该假设为方向性先验，需由后续反证与成本评估检验；当前程序化裁决为rejects，不能视为已证实。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平滑度减跳跃度风险调整分数对未来5日收益的平均秩相关为正且统计显著（main.mean_ic为正，main.nw_t10超过2），分期方向一致为正；但在加入完整控制变量后，残差IC虽为正却不再显著（main.full_ic为正，main.full_ctrl_t10低于2），部分控制残差IC则保持显著为正（main.partial_ic为正，main.partial_t超过2）。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项信号在密封留出集上的预测力与增量信息检验 · 边界限制：完整控制残差IC不显著，说明主项预测力可能被波动率、换手、规模等控制变量吸收，不能断言其具有独立增量预测力。
- **[c3]**（置信度：`high`）主项组合在零成本、1倍与2倍交易成本下的超额收益均为负（bt.excess_0x、bt.excess_1x、bt.excess_2x均小于0），信息比率与夏普比率偏低（bt.ir为负，bt.sharpe为正但较低），且换手负担高（bt.turnover与main.implied_turnover均处于高位），表明该信号在扣除换手成本后不具备可交易的经济价值。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ir`、`bt.sharpe`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项组合在密封留出集上的成本后表现与换手负担 · 边界限制：成本后超额为负且换手高，程序化裁决为rejects；不能声称全部门禁通过。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证语义检验（countertest_semantics）预期方向为正，但观测到的反证平均IC为负且NW t统计量显著为负，语义裁决为opposed；这支持竞争性解释：A股中期动量更多由少数暴涨日驱动，平滑连续上涨反而预示反转或拥挤，主项正向IC可能部分来自与低波动、低换手等控制变量的共变而非平滑度本身的独立预测力。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_vol10`、`main.corr_low_turn60`、`main.corr_ret5`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic` · 适用范围：反证方向检验与竞争性机制解释 · 边界限制：反证语义裁决与历史7门禁参考严格分离；反证为负仅说明方向相反，不能单独证明唯一机制。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）主项与反证信号均存在高换手与高日度秩自相关（main.daily_rank_autocorr、challenge.daily_rank_autocorr均处于高位），且主项与波动率、短期收益等控制变量存在明显相关性（main.corr_vol10为负、main.corr_ret5为负），这限制了信号的独立增量解释力与成本后可交易性；此外完整控制残差IC不显著、成本后超额为负，程序化裁决为rejects。
  - 依据：`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr`、`main.corr_vol10`、`main.corr_ret5`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover` · 适用范围：信号稳定性、控制变量共变与成本约束 · 边界限制：高换手与高自相关可能反映信号更新缓慢或拥挤，需进一步做换手约束与行业中性化检验。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续应测试反向使用平滑度减跳跃度分数并叠加换手约束与波动率中性化，检验其能否在1倍与2倍成本下改善超额收益与信息比率，同时检验反证信号在控制换手后的增量预测力。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.implied_turnover`、`bt.excess_1x`、`bt.excess_2x`、`main.full_ic` · 适用范围：反向信号与换手约束的后续验证 · 边界限制：该测试为未来工作建议，尚未在密封留出集上执行，不能作为当前结论。
