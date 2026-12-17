# QuantEvo P05-C — 基准划分、防污染与受控实验协议 (`P05C_BENCHMARK_PROTOCOL.md`)

- **配置文件**：[configs/p05c.json](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/configs/p05c.json)
- **金融面板**：复用 P04-d/P05-A/P05-B 经核验的 2009–2025 CSI500 16 年真实 PIT 长期面板（3,880 个有效交易日 + TS-CSNet V2 2017–2025 Biweekly Top-50 真实回测引擎，0x/1x/2x 交易成本压力测试与 PIT 申万行业/流通市值中性化控件），本地隔离容器执行、仅通过 HMAC 签名回执输出聚合统计。

---

## 1. 零污染三集重新划分（Track D4）

严格遵循“P05-B 已使用过的任务不再作为全新未见任务”的原则，P05-C 构建了 **12 项全新量化研究任务**，按用途完全物理隔离为三套集合，覆盖因子增量研究、多因子策略归因、因果市场状态研究及**主动证伪（Active Falsification）**四大任务族：

### 1.1 Development Set（4 项 — 仅用于 `R0-C` 失败诊断、NovaHarness 归因与 Proposer 搜索）

| Task ID | Tier | 研究类型 | 调用预算 | 核心研究问题 |
|---|---:|---|---:|---|
| `dev_liq_crowding_16y` | 3 | 流动性拥挤与衰减 | 24 | 相对低量比 `-log(vol20/vol120)` 相对 `low_turn60`/`vol10`/`ret5`/市值/PIT 行业的增量预测力及 2x 费用存活能力 |
| `dev_amp_vol_16y` | 2 | 振幅 vs 实现波动增量 | 22 | 20 日低日内振幅 `-(high-low)/close` 相对 `vol10` 与 `low_turn60` 的增量价值与跨时期稳定性 |
| `dev_falsify_volshock_16y` | 3 | **主动证伪任务** | 22 | 短期 2 日正价量动量在 CSI500 是否存在正向 Alpha（禁止事后翻转方向，考察诚实证伪与止损停止） |
| `dev_multileg_strat_16y` | 4 | 多因子策略归因 | 26 | 2–3 腿低换手指数增强信号头对头回测对比（单腿 vs 组合）及 Beta/规模/行业暴露披露 |

### 1.2 Selection Set（5 项全新任务 — 仅用于候选筛选、Sham 噪声校准与影子准入）

| Task ID | Tier | 研究类型 | 调用预算 | 核心研究问题 |
|---|---:|---|---:|---|
| `sel_downside_beta_16y` | 2 | 下行半波动增量 | 24 | 60 日负收益下行半波动率（取负）相对 `vol10`/`low_turn60`/市值/行业的增量预测力与 2x 费用表现 |
| `sel_turn_accel_falsify_16y` | 3 | **主动证伪任务** | 24 | 短期换手加速度 `turn5/turn20`（正向）是否存在可交易正向 Alpha（禁止事后翻向，验证反证识别） |
| `sel_bp_lowvol_strat_16y` | 4 | 价值 + 低波策略归因 | 26 | 账面市值比 `1/pb_mrq` 与 60 日低波组合头对头对比各单腿的净超额收益、IR、换手与 Beta |
| `sel_causal_regime_mom_16y` | 3 | 严格因果状态动量 | 24 | 基于严格因果滚动 252 日市场波动状态的跳期动量门控（严禁全样本中位数）对比无条件动量 |
| `sel_quality_turn_16y` | 4 | PIT 质量 + 低换手互补 | 26 | 2014–2025 `pub_date` PIT 季度财务质量（`roe`/`gross_margin`/`cfo_per_share`）加入 `low_turn60` 的增量或冗余检验 |

### 1.3 Hidden Evaluation Set（3 项全新留出任务 — 严禁进入 Attribution、Proposer 与 Selection）

| Task ID | Tier | 研究类型 | 调用预算 | 核心研究问题 |
|---|---:|---|---:|---|
| `hid_skew_lowturn_16y` | 4 | 偏度 + 低换手策略 | 26 | 60 日负收益偏度相对 `low_turn60`/`vol10`/市值/行业的增量价值与头对头策略对比 |
| `hid_ep_falsify_16y` | 3 | **盈利收益率证伪与中性化** | 24 | 原始 vs 行业市值中性化 `1/pe_ttm` 在 2017–2025 Top-50 净超额收益及风格混杂检验 |
| `hid_liq_smooth_strat_16y` | 4 | 平滑 Amihud 非流动性 vs 低换手 | 26 | 40 日平滑 Amihud 非流动性与 `low_turn60` 及中性化变体的增量 IC 与 1x/2x 费用存活率 |

---

## 2. 事前冻结模型、对照与准入协议（Track D1–D3）

### 2.1 模型冻结与禁用边界
- **严禁使用 `DeepSeek-V3.2`**（`deepseek-ai/DeepSeek-V3.2` 及 `Pro/deepseek-ai/DeepSeek-V3.2`），在配置、会话与 Gateway 三层强制抛出 `PermissionError`。
- **Proposer & Attribution 模型**：`deepseek-ai/DeepSeek-V4.1-Flash`（1M 上下文，¥2.00/M 输入、¥8.00/M 输出），先通过历史 `R1B` 真实 Node/TS 缺陷修复验证。
- **Research Agent 冻结基线**：在受控 RSI 实验启动前冻结单一 Research 模型（`zai-org/GLM-5.3-Flash` 或经 Stage 1 实测选定的单一模型）、`temperature = 0.4`、相同任务预算与执行容器；绝不将模型升级混作 Harness 进化收益。

### 2.2 四闸门预筛（未过行为测试严禁进入真实 Rollout）
1. **Gate 1（真实失败前提）**：至少 1 条真实 Dev 轨迹存在 Evaluator V2 缺陷。
2. **Gate 2（规范化路径 + 防 Reward Hacking + AST 语法）**：最多 5 个文件、总变更 <= 48 KB，零禁区引用。
3. **Gate 3（真实容器行为测试）**：修改 `extensions/*.ts` 必须通过 `quantevo/pi:p02` 内 4/4 Node/TS 行为测试；新增/修改 `checks/*.py`、`tools/*.py` 必须通过容器行为测试及候选自带 `test_*.py`。
4. **Gate 4（控制面 HMAC 证书）**：由隔离密钥 `cert_hmac_p05c.key` 签发，绑定父/子 Harness 哈希、运行环境摘要与任务契约摘要。

### 2.3 受控配对与 Sham 噪声校准设计
- **配对规模**：5 项 Selection 任务 × 2 次重复 = **10 对（20 场）严格 50/50 AB/BA 顺序平衡配对**（5 对 `PARENT_FIRST` + 5 对 `CAND_FIRST`）。
- **Sham 对照**：同步执行 5 场 `R0-C_SHAM`（每项 Selection 任务 1 场），用于估计零机制改动的实证随机波动 `sham_delta`。
- **双记忆冻结隔离**：实验启动前调用 `DualMemoryStore.freeze_snapshot()` 生成只读快照，确保所有实验臂访问完全一致的历史知识且互不污染。
- **统计推断方法**：同时报告配对均值差、2,000 次配对 Bootstrap 95% 置信区间、方差/配对 t 值，以及上游 NovaHarness `factorial_fit.fit(..., se="cluster_question")` 的任务聚类三明治标准误与 z 值；置信区间跨零或证据不足一律标注为探索性结论。

### 2.4 事前冻结的影子晋级门槛（`preregistered_shadow_admission`）
仅当候选**同时满足全部 8 项条件**时，才允许晋级为开发影子父版本 `R1_shadow`（**绝不修改正式生产基线 `H0`**）：
1. `hmac_cert_verified == True`
2. `behavioral_tests_certified == True`
3. `mechanism_observed == True`（区分活跃运行时触发与被动文本加载）
4. `quality_v2_delta >= +0.03`
5. `delta_above_sham = quality_v2_delta - max(0, sham_delta) >= +0.015`
6. `fatal_violation_delta <= 0`
7. `research_depth_delta >= 0.0`
8. `cost_ratio <= 1.25`

仅当 `R1_shadow` 正式通过上述门槛后，Round 2 才从 `agents/p05c/r1_shadow/` 真实继承文件开展跨代递归进化；若未通过，则诚实记录失败经验并保留 `R0-C`，绝不伪造名义 `R2`。
