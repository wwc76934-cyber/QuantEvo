# QuantEvo P05-Q — 独立公式评估器可信度验证报告（实验一）

## 一、P05-P `overnight-b/reference.py` 双缺陷独立复现

针对外部评审披露的 [experiments/p05p/runs/overnight-b/reference.py](../../experiments/p05p/runs/overnight-b/reference.py)，本阶段在 [oracle.py](../../quantevo/p05q/oracle.py) 中通过 `reproduce_overnight_b_reference_bugs()` 完成了完全独立的程序化复现（原始证据见 [exp1_oracle_validation.json](../../experiments/p05q/exp1_oracle_validation.json)）：

1. **缺陷一（数据结构映射误解）**：原 `reference.py` 将输入字典 `d` 误读为 `{证券代码: DataFrame(列为字段)}`，而非 QuantEvo 契约 `{字段名: DataFrame(日期×证券)}`。在 P05-Q 的 14 项预检中，直接触发 `4_security_axis` 与 `5_shape` 失败，被准确判定为 **`INVALID_REFERENCE`**（而非研究员公式错误）。
2. **缺陷二（掩码前执行横截面排名）**：构造严格 **15 个交易日 × 41 只证券（其中 40 只活跃、第 41 只 `S0040` 为非活跃股票池外证券）** 的合成面板，在适配其错误输入格式后，仅扰动非活跃股 `S0040` 的开盘/收盘价格：
   - **P05-Q 独立确定性 Oracle**（严格在活跃+连续历史+共同有效样本过滤后排名）：40 只有效证券最终排名变化数量 = **`0 / 40`**。
   - **适配输入后的 `overnight-b/reference.py`**（先排名、后掩码）：40 只有效证券最终排名变化数量 = **`40 / 40`**（全部改变）。

**结论**：LLM 临时生成的 `reference.py` 绝不能被无条件视为正确 Oracle；无法通过预检的参考实现必须归类为 `INVALID_REFERENCE`，严禁污染研究员公式判定，同时也绝不将无法验证的研究自动视为通过。

---

## 二、P05-Q 双轨独立数值验证架构

### 2.1 受支持表达式的确定性独立 Oracle（Engine 1 vs Engine 2）

- **Engine 1（编译执行引擎，[grammar.py](../../quantevo/p05q/grammar.py)）**：将受限量化表达式 AST 编译为向量化 `pandas / numpy` float64 因子模块，由 `wrap_compiled_pair_as_compute` 强制执行活跃池、连续/当前历史、共同有限样本与 `min_names` 过滤后再调用外层截面变换。
- **Engine 2（独立纯 NumPy 显式循环解释器，`IndependentOracleEngine`）**：**不调用** Engine 1 的任何代码生成函数，**不使用** `pandas.rolling / rank / groupby / shift`，直接对裸 2D `np.float64` 数组按显式日期/证券/窗口循环实现顺序累加求和、两遍式 `ddof=1` 样本标准差、显式归并排序平均并列秩、显式时间序列 Spearman/Pearson 相关、显式 `emin/emax/where/safe_div`，并严格在掩码后独立执行 `rank / neutral / cs_zscore`。

### 2.2 四轴分离验证与七态裁决

每次独立核验明确记录 4 个正交轴，避免将数值一致误认为研究意图或金融结论正确：

| 轴向 | 检验对象 | 失败时对应裁决 |
|---|---|---|
| **A. 表达式契约轴** | 语法、节点数、窗口上限、量纲兼容性 | `INSUFFICIENT_SPECIFICATION` |
| **B. 双引擎数值轴** | Engine 1 与 Engine 2 逐单元 `na_mismatch==0` 且 `max_abs_diff <= 1e-10` | `FORMULA_MISMATCH`（或参考引擎异常时 `INVALID_REFERENCE`） |
| **C. 研究意图语义轴** | 主动时间端点（隔夜/日内/收盘）、上下影线、成交量变化 vs 水平、Pearson vs Spearman | `METHOD_MISMATCH` |
| **D. 实证金融证据轴** | 探索/验证/留出期统计显著性、残差控制与交易成本（独立于 A/B/C） | 单独记录 `supports / rejects / unknown` |

全部 7 态枚举：`VERIFIED`、`FORMULA_MISMATCH`、`INVALID_REFERENCE`、`METHOD_MISMATCH`、`INSUFFICIENT_SPECIFICATION`、`INFRASTRUCTURE_ERROR`、`UNKNOWN`。

### 2.3 自由 Python 参考实现的 14 项强制合成预检与有限自修复

对于超出确定性语法范围的自由 Python 因子，P05-Q 保留独立 LLM 参考实现路径，但在触碰正式面板前强制通过 `preflight_reference_callable()` 的全部 14 项合成测试：

1. 输入字段映射；2. 返回双 DataFrame 类型；3. 日期轴一致；4. 证券轴一致；5. 矩阵形状；6. `float64` 无 `±inf`；7. `min_names` 截面下限；8. 缺失值传播；9. `lookback` 预热期；10. 前缀时间因果一致；11. **15×41×40 非活跃股扰动不变性**；12. 证券列顺序置换不变性；13. 并列值排名对称性；14. 零方差与零分母安全退化。

`run_reference_with_bounded_repair()` 最多允许 `max_repairs=2` 次受控修复，仅向参考程序返回通用契约报错（严禁暴露研究员源码、真实结果或正确矩阵），并诚实记录 `first_attempt_failed`。单元测试已验证初次存在掩码前排名缺陷的参考程序被第 11 项精准拦截，在 1 次修复后通过全部 14 项检查。

---

## 三、实验一结果：24 项隐藏计算测试与 5 项变异注入检测

全部证据已持久化于 [exp1_oracle_validation.json](../../experiments/p05q/exp1_oracle_validation.json) 并纳入自动化回归 [test_p05q_oracle_and_core.py](../../tests/test_p05q_oracle_and_core.py)（`29 passed in 4.88s`）：

### 3.1 24 项隐藏计算基准结果（**24 / 24 VERIFIED**）

| 编号与测试主题 | 覆盖特性 | 裁决 | `na_mismatch` | `max_abs_diff` |
|---|---|---|---:|---:|
| `01_emin_lower_shadow` | 逐元素 `emin/emax` 下影线 + `safe_div` + `rank` | `VERIFIED` | 0 | `0.0` |
| `02_emax_upper_shadow` | 上影线压制 + 绝对值反证 | `VERIFIED` | 0 | `0.0` |
| `03_where_signed_volume` | 条件 `where(close > open, volume, 0)` 成交量占比 | `VERIFIED` | 0 | `0.0` |
| `04_overnight_continuous` | 隔夜跳空 + `history='continuous'` 连续成员 | `VERIFIED` | 0 | `0.0` |
| `05_intraday_dispersion` | 日内收益样本标准差 `ddof=1` | `VERIFIED` | 0 | `1.73e-17` |
| `06_rolling_min_max_range` | `rolling_min` / `rolling_max` 通道位置 | `VERIFIED` | 0 | `2.08e-13` |
| `07_delta_and_lag` | `delta` 换手率加速度 + `rank` | `VERIFIED` | 0 | `0.0` |
| `08_ret_and_positive_negative` | `ret` + `positive/negative` 收益不对称 | `VERIFIED` | 0 | `0.0` |
| `09_pearson_corr` | 滚动 Pearson 相关 + 退化保护 | `VERIFIED` | 0 | `6.66e-15` |
| `10_spearman_corr` | 滚动时间序列 Spearman 秩相关 | `VERIFIED` | 0 | `0.0` |
| `11_ts_rank_turnover` | 滚动时序百分位 `ts_rank` | `VERIFIED` | 0 | `0.0` |
| `12_neutral_industry_demean` | 掩码后行业内去均值 `neutral` | `VERIFIED` | 0 | `1.39e-17` |
| `13_cs_zscore_outer` | 掩码后横截面标准化 `cs_zscore` | `VERIFIED` | 0 | `1.15e-14` |
| `14_log_amount_ratio` | 对数成交额冲击与均值偏离 | `VERIFIED` | 0 | `0.0` |
| `15_sqrt_abs_dispersion` | `sqrt(abs(ret))` 非线性波动 | `VERIFIED` | 0 | `1.47e-17` |
| `16_sign_consistency` | `sign` 方向一致性 | `VERIFIED` | 0 | `0.0` |
| `17_where_vol_regime` | `where` 放量阳线条件筛选 | `VERIFIED` | 0 | `0.0` |
| `18_nested_lag_ret` | 嵌套 `ret(lag(close, 5), 10)` 窗口推导 | `VERIFIED` | 0 | `0.0` |
| `19_continuous_neutral` | 连续成员 + 行业中性化联合 | `VERIFIED` | 0 | `2.95e-17` |
| `20_safe_div_body_ratio` | `safe_div` 零振幅保护 | `VERIFIED` | 0 | `2.91e-16` |
| `21–24` 边界性质专项 | Float64 精度、共同 NaN 传播、`min_names` 截断、零分母常值股退化 | `VERIFIED` | 0 | `0.0` |

### 3.2 故意注入错误的变异检测结果（**5 / 5 DETECTED**）

| 注入的研究实现错误 | 预期 | 独立评估器裁决 | 是否拦截 |
|---|---|---|---|
| 滞后错位（`lag 2` 替代 `lag 1`） | 发现数值不一致 | `FORMULA_MISMATCH` | 是 |
| 信号符号翻转（`-main`） | 发现数值不一致 | `FORMULA_MISMATCH` | 是 |
| 掩码前执行横截面排名（非活跃股污染） | 发现数值不一致 | `FORMULA_MISMATCH` | 是 |
| 非活跃股票列泄漏非 NaN 数值 | 发现掩码与 NaN 不一致 | `FORMULA_MISMATCH` | 是 |
| 常量数值偏移（`+1e-4` 类似加 epsilon 误差） | 发现数值不一致 | `FORMULA_MISMATCH` | 是 |

此外，单元测试还额外验证了将 `ddof=0` 冒充 `ddof=1` 的样本标准差错误同样被精准判定为 `FORMULA_MISMATCH`。

---

## 四、剩余边界声明

1. 双引擎数值一致（Axis B）仅证明同一数学表达式被两套独立实现无误差计算，**不能自动证明**该表达式符合用户研究意图（需 Axis C 语义预检与独立金融审查共同把关）或具有样本外盈利能力（需 Axis D 独立留出检验）。
2. P05-P 及以前的历史实验结果一律保持冻结，**严禁使用 P05-Q 修复后的评估器对旧实验重新打分**。
