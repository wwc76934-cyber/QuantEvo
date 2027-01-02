# QuantEvo P05-Q — 多轮自主研究树完整案例档案（Research Tree）

本报告完整呈现实验三中两个独立金融研究主题在真实 2009–2025 中证 500 面板上的**多轮证据驱动研究树**逐节点演化轨迹。全部原始树结构 JSON、树形视图与一次性留出报告均已归档于 `experiments/p05q/trees/` 与 `experiments/p05q/holdout_vault/`。

> **防泄漏说明**：以下每一棵研究树的全部 4 轮探索均严格在物理截断切片 **Exploration（`2010-01-04` 至 `2019-12-23`，切片物理截止 `2019-12-31`，回测 `2015–2019`）** 内完成，探索期间 2020–2025 数据物理不存在；验证排序仅访问 **Validation（`2020–2022`）**；留出确认仅在冻结 `CandidateLock` 后于 **Sealed Holdout（`2023–2025`）** 开启一次。

---

## 一、研究树案例 1：日内下影线与尾盘承接结构研究

- **研究编号**：`theme1_lower_shadow_multi`
- **原始档案**：[theme1_lower_shadow_multi_tree.json](../../experiments/p05q/trees/theme1_lower_shadow_multi_tree.json) · [树形视图](../../experiments/p05q/trees/theme1_lower_shadow_multi_tree.md) · [一次性留出记录](../../experiments/p05q/holdout_vault/theme1_lower_shadow_multi_sealed.json) · [结构化最终报告](../../experiments/p05q/trees/theme1_lower_shadow_multi_report.md)
- **研究目标**：动态中证 500 中，个股日内下影线所反映的盘中承接结构是否具有独立于传统量价因子的五日预测价值与可交易费后收益？

### 1.1 研究树拓扑结构

```text
[node-01] initial (5d 下影线占比) ── pruned (探索 IC=-0.00752, 换手 19.9x, 1x=-6.15%)
   └─► [node-02] cost_mitigation (20d 上下影线净差额 + 行业中性) ── pruned (换手降至 13.1x, 但全控 IC=-0.00710)
          └─► [node-03] style_neutralization (20d 下影线 - 60d 换手分位, 行业中性) ── SELECTED ★ (探索 IC=+0.02319, 全控=+0.01582)
                 └─► [node-04] asymmetry_decomposition (下跌日条件 where 下影线) ── pruned (探索全控=-0.00272, 1x=-6.18%)
```

### 1.2 探索阶段逐节点记录（仅访问 `2010–2019` 物理切片）

| 节点 | 父节点 | 动作类型 | 独立 Oracle | 核心公式（主项） | 探索期触发证据（为何做这一步） | 探索 IC (`t`) | 探索全控 IC (`t`) | 探索 0x / 1x / 换手 | 获得的真实新信息 |
|---|---|---|---|---|---|---:|---:|---:|---|
| `node-01` | `root` | `initial` | `VERIFIED` | `rank(rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 5))` | 研究目标初始形式化（受益于 P05-Q 新增 `emin/emax` 与 `safe_div`，消除 P05-P `tail` 三臂 0/3 卡死） | `-0.00752` (`-2.64`) | `-0.01970` (`-10.57`) | `-0.32%` / `-6.15%` / `19.9x` | 5 日纯下影线在 2010–2019 实际呈负向且换手极高（19.9x），低波/高波 IC 均为负（`-0.0036/-0.0151`）。 |
| `node-02` | `node-01` | `cost_mitigation` | `VERIFIED` | `neutral(rolling_mean(safe_div((emin(hfq_open, hfq_close) - hfq_low) - (hfq_high - emax(hfq_open, hfq_close)), hfq_high - hfq_low), 20))` | 诊断到 `node-01` 换手 19.9x 且费后严重亏损，转向 20 日上下影线净不对称差额 + 行业中性 | `+0.00539` (`+2.10`) | `-0.00710` (`-3.35`) | `+0.31%` / `-3.57%` / `13.1x` | 方向由负转正、换手下降 34%，毛超额转正（`+0.31%`），但加入风格与行业控制后残差仍显著为负（`-0.00710`）。 |
| `node-03` | `node-02` | `style_neutralization` | `VERIFIED` | `neutral(rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 20) - rolling_mean(ts_rank(turn, 60), 20))` | 诊断到 `node-02` 全控制残差衰减（`corr_vol10=-0.166`），扣减个股自身 60 日换手分位并行业中性化 | **`+0.02319`** (**`+6.36`**) | **`+0.01582`** (**`+5.00`**) | `+0.96%` / `-2.67%` / `12.2x` | 首次在探索期获得显著正向全控制残差（`+0.01582, t=5.00`）与更低换手（`12.2x`），但双周 1x 费后仍为 `-2.67%`。 |
| `node-04` | `node-03` | `asymmetry_decomposition` | `VERIFIED` | `rank(rolling_mean(where(hfq_close < hfq_open, safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 0), 15))` | `node-03` 未全过探索门禁，尝试竞争机制：用 `where(close < open, ...)` 拆分下跌日逢低承接 | `+0.00652` (`+2.06`) | `-0.00272` (`-1.19`) | `-1.48%` / `-6.18%` / `16.1x` | 证伪“仅下跌日下影线即有效承接”假说：毛超额转负且无增量残差。 |

### 1.3 验证排序（`2020–2022`）与一次性封存留出确认（`2023–2025`）

- **验证排序（前 2 名候选）**：
  - `node-03`：验证 IC `+0.01806 (t=3.16)`，全控残差 `+0.00655 (t=1.25)`，毛超额 `+1.02%`，1x 费后 `-2.87%`，换手 `13.10x` → **胜出并冻结 `CandidateLock`（`cee5fc9661effbe48f752cec`）**。
  - `node-02`：验证 IC `+0.00793 (t=1.83)`，全控残差 `-0.00149`，1x 费后 `-3.07%`，换手 `14.96x` → 剪枝。
- **一次性留出结果（`2023-01-09` – `2025-12-23`，717 交易日）**：
  - 主因子 IC `+0.01794 (t=3.05)`，2023–2024 `+0.01255`、2025 `+0.02885`；部分控制残差 `+0.01596 (t=3.08)`；**全控制残差 `+0.00173 (t=0.37)`**；双周回测毛超额 `+2.35%`，**1x 费后 `-1.19%`**，2x 费后 `-4.61%`，换手 `13.58x`；独立 Oracle 最大数值误差 `5.55e-17`（`VERIFIED`），前缀因果误差 `0.0`。
  - **关键反证洞察**：反证项 `neutral(-rolling_mean(ts_rank(turn, 60), 20))` 本身留出 IC 为 `+0.01768 (t=2.91)`，与主项（`+0.01794`）极为接近，诚实揭示该节点增益主要由低换手分位贡献、纯下影线在中证 500 缺乏独立可交易增量 Alpha，最终裁定 `rejects`（5/7 门禁）。

---

## 二、研究树案例 2：日内收益离散度、偏离常态与低换手交互研究

- **研究编号**：`theme2_intraday_dispersion_stability_multi`
- **原始档案**：[theme2_intraday_dispersion_stability_multi_tree.json](../../experiments/p05q/trees/theme2_intraday_dispersion_stability_multi_tree.json) · [树形视图](../../experiments/p05q/trees/theme2_intraday_dispersion_stability_multi_tree.md) · [一次性留出记录](../../experiments/p05q/holdout_vault/theme2_intraday_dispersion_stability_multi_sealed.json) · [结构化最终报告](../../experiments/p05q/trees/theme2_intraday_dispersion_stability_multi_report.md)
- **研究目标**：动态中证 500 中，个股日内收益离散程度及其相对自身常态的偏离是否具有可交易的独立预测价值？请分析风格重叠、换手与真实交易成本。

### 2.1 研究树拓扑结构

```text
[node-01] initial (5d 日内收益标准差取负) ── pruned (探索全控=-0.00883, corr_vol10=-0.691, 换手 18.6x)
   └─► [node-02] cost_mitigation (20d 日内收益标准差取负 + 行业中性) ── SELECTED ★ (探索 IC=+0.03321, 全控=+0.01164, 换手 11.5x)
          └─► [node-03] style_neutralization (5d 离散偏离自身 60d 常态 + 行业中性) ── pruned (corr_vol10 降至 -0.182, 但换手回升至 20.4x)
                 └─► [node-04] asymmetry_decomposition (仅下跌日 20d 日内振幅取负) ── pruned (探索 IC=-0.01117, 1x=-15.93%)
```

### 2.2 探索阶段逐节点记录（仅访问 `2010–2019` 物理切片）

| 节点 | 父节点 | 动作类型 | 独立 Oracle | 核心公式（主项） | 探索期触发证据（为何做这一步） | 探索 IC (`t`) | 探索全控 IC (`t`) | 探索 0x / 1x / 换手 | 获得的真实新信息 |
|---|---|---|---|---|---|---:|---:|---:|---|
| `node-01` | `root` | `initial` | `VERIFIED` | `rank(-rolling_std(hfq_close / hfq_open - 1, 5))` | 初始假设：5 日日内收益离散度越低（定价越平稳）未来收益越高 | `+0.01911` (`+3.88`) | `-0.00883` (`-4.45`) | `-4.38%` / `-9.58%` / `18.6x` | 5 日原始离散度与 `vol10` 强共线（`-0.691`），全控制残差显著为负，且 18.6x 换手拖累回测。 |
| `node-02` | `node-01` | `cost_mitigation` | `VERIFIED` | `neutral(-rolling_std(hfq_close / hfq_open - 1, 20))` | 诊断到 `node-01` 换手高达 `18.6x` 且毛/净超额均为负，改为 20 日中周期行业中性离散度压低换手 | **`+0.03321`** (`+6.79`) | `+0.01164` (`+4.31`) | `-3.82%` / `-7.09%` / **`11.5x`** | 换手大幅下降 **38.4%**，探索 IC 跃升 74%，全控制残差由负转正（`+0.01164, t=4.31`）。 |
| `node-03` | `node-02` | `style_neutralization` | `VERIFIED` | `neutral(-abs(rolling_std(hfq_close / hfq_open - 1, 5) - rolling_mean(rolling_std(hfq_close / hfq_open - 1, 5), 60)))` | 诊断到 `node-02` 仍与 `vol10` 高度相关（`-0.658`），剥离静态水平、改为衡量相对自身 60 日常态的偏离 | `+0.02591` (**`+10.83`**) | **`+0.01237`** (**`+7.21`**) | `-1.18%` / `-7.05%` / `20.4x` | **重大风格剥离发现**：成功将 `corr_vol10` 从 `-0.658` 骤降至 **`-0.182`**，全控 `t` 达 `7.21`；但换手反弹至 `20.4x`，面临“风格纯净度 vs 交易成本”的真实权衡。 |
| `node-04` | `node-03` | `asymmetry_decomposition` | `VERIFIED` | `neutral(-rolling_mean(where(hfq_close < hfq_open, abs(hfq_close / hfq_open - 1), 0), 20))` | 检验竞争机制：仅下跌日（阴线）日内跌幅是否主导低离散溢价 | `-0.01117` (`-2.10`) | `-0.01480` (`-3.91`) | `-12.46%` / `-15.93%` / `13.5x` | 明确证伪“纯下行日内波动主导”假说，证明定价分歧溢价需要对称衡量双向日内离散度。 |

### 2.3 验证排序（`2020–2022`）与一次性封存留出确认（`2023–2025`）

- **验证排序（“低换手 `node-02`” vs “低风格重叠 `node-03`”）**：
  - `node-02`：验证 IC `+0.04086 (t=4.86)`，全控残差 `+0.01298 (t=2.94)`，毛超额 `+7.18%`，**1x 费后 `+3.97%`**，**2x 费后 `+0.86%`**，换手 `10.17x` → **胜出并冻结 `CandidateLock`（`4148e87994867de69578097c`）**。
  - `node-03`：验证 IC `+0.02202 (t=5.64)`，全控残差 `+0.00731 (t=2.49)`，毛超额 `+5.16%`，但 21.9x 高换手导致 **1x 费后 `-1.51%`** → 剪枝（但将其“去 `vol10` 共线性”洞见留存于 `ResearchMemory` 供未来组合研究使用）。
- **一次性留出结果（`2023-01-09` – `2025-12-23`，717 交易日）**：
  - 主因子 IC **`+0.05547 (t=6.48)`**（2023–2024 `+0.06534`、2025 `+0.03549`，分期一致为正）；部分控制残差 `+0.05201 (t=8.15)`；**全控制残差 `+0.02443 (t=5.23)`**（为单轮基线的 2.0 倍）；双周 Top-50 毛超额 `+4.93%`，**1x 费后年化超额 `+1.98%`**（年化收益 `11.60%`、IR `+0.212`、Sharpe `0.611`、Beta `0.842`、换手 **`11.02x`**）；2x 极端成本下为 `-0.89%`。
  - 独立 Oracle 最大数值误差 `3.82e-17`（`VERIFIED`），前缀因果误差 `0.0`，结构化声明通过 100% 校验；因 2x 压力成本门禁未过，程序严格按 7 项联合门槛输出 `rejects`（6/7 通过），同时客观呈现 1x 可交易费后显著改善。

---

## 三、两棵研究树沉淀的 `ResearchMemory` 核心知识

| 知识分类 | 具体沉淀条目 |
|---|---|
| **`verified_facts`（已验证事实）** | 1. 20 日行业中性日内收益标准差在 2010–2019、2020–2022、2023–2025 三段均保持显著正向全控制残差（`t=4.31 / 2.94 / 5.23`），且将换手压至 `10–11.5x`。<br>2. 将 5 日离散转为相对自身 60 日常态偏离可将 `corr_vol10` 从 `-0.658` 降至 `-0.182`，但双周换手维持在 `20–22x`。 |
| **`refuted_hypotheses`（已证伪假设）** | 1. 纯 5 日下影线占比与下跌日条件 `where(close < open)` 下影线在中证 500 均缺乏稳定全控制增量 Alpha。<br>2. 仅衡量下跌日（阴线）20 日日内振幅在探索期显著为负（`IC=-0.01117, 1x=-15.93%`），双向离散稳定度优于单边跌幅。<br>3. 5 日短周期日内离散度/极差虽有高原始 IC，但 19–20x 换手下 1x 费后收益持续为负。 |
| **`unverified_speculations`（待未来检验推测）** | 若未来对 `node-03`（低 `vol10` 重叠的偏离常态因子）施加 20 日平滑或引入调仓缓冲区以压降换手，是否能兼得低风格共线性与 2x 成本韧性？该假设仅登记为未验证推测，不冒充已证实结论。 |

---

## 四、方案 B 真实大模型自主生成的研究树实录（`DeepSeek-V4.1-Flash`）

在方案 B 云端实测中，`deepseek-ai/DeepSeek-V4.1-Flash`（非思考）在主题二自主完成了完整的 4 轮证据驱动研究树（原始档案见 [live_theme2_intraday_dispersion_stability_multi_round_autoresearch_tree.json](../../experiments/p05q/live_cloud/trees/live_theme2_intraday_dispersion_stability_multi_round_autoresearch_tree.json) · [树形视图](../../experiments/p05q/live_cloud/trees/live_theme2_intraday_dispersion_stability_multi_round_autoresearch_tree.md) · [最终报告](../../experiments/p05q/live_cloud/trees/live_theme2_intraday_dispersion_stability_multi_round_autoresearch_report.md)）：

```text
[node-01] initial (5d 离散相对 60d 常态偏离, neutral) ── pruned (探索 full_IC=-0.01138, 1x=-7.09%, 换手 19.7x)
   └─► [node-02] cost_mitigation (20d 平滑 + 120d ts_rank<0.3 低位压缩) ── pruned (换手降至 15.5x, full_IC=-0.00309)
          └─► [node-03] interaction_mechanism (低量拥挤过滤 where(vol/mean60<1) × 离散压缩) ── SELECTED ★ (探索 IC=+0.01553, full_IC=+0.00468, 0x=+4.34%)
                 └─► [node-04] cost_mitigation (20d 均量 + 20d 离散双重平滑) ── pruned (换手降至 16.3x 但信号衰减至 IC=+0.00350)
```

| 节点 | 模型自主决策与触发依据 | 探索集实测（`2010–2019`） | 验证集（`2020–2022`） | 一次性留出（`2023–2025`） |
|---|---|---|---|---|
| `node-01` | 初始构想：相对 60 日常态压缩；预检拦截 `rank`/`neutral` 嵌套后自主改为单一最外层 `neutral` | `IC=+0.00687`, `full=-0.01138`, `1x=-7.09%`, `19.7x` | — | — |
| `node-02` | 读到 `node-01` `corr_vol10=-0.345` 与 `19.7x` 换手，自主加 20 日平滑与 `where(ts_rank<0.3)` 非对称截断 | `IC=+0.00807`, `full=-0.00309`, `1x=-4.77%`, `15.5x` | — | — |
| **`node-03`** | 读到 `node-02` 全控残差仍负，自主提出**非拥挤成交量条件交互**（`vol/mean60<1`）并设 `>=1` 为同构反证 | **`IC=+0.01553 (t=5.77)`**, **`full=+0.00468 (t=2.20)`**, `0x=+4.34%`, `1x=-1.75%`, `19.9x` | `IC=+0.01422 (t=3.88)`, `full=+0.00146`, `0x=+3.71%`, `1x=-2.78%` | `IC=+0.00907 (t=1.80)`, `full=-0.00312`, `0x=+2.21%`, `1x=-3.41%`, `21.74x`（`VERIFIED`，独立终审通过） |
| `node-04` | 读到 `node-03` 换手 `19.9x` 吞噬毛超额，自主尝试 20 日均量与 20 日离散双重平滑压降换手 | `IC=+0.00350`, `full=-0.00080`, `1x=-2.90%`, `16.3x` | `IC=+0.00215`, `full=-0.00558`, `1x=-0.51%` | 剪枝 |

**真实大模型研究树对比洞察**：
- **亮点**：真实模型在 8 次调用、总费用仅 **¥0.0856** 下完全自主地完成了从诊断风格吸收 → 降换手平滑 → 构造成交量条件交互 → 检验平滑代价的完整科研推理链，且最终报告一次性通过独立金融与语义终审。
- **诚实短板**：(1) 在主题一 `multi_round` 中，真实模型在首轮遇到负向信号后，第二轮连续 3 次构造过深嵌套表达式被预检拦截导致探索树止步于 1 个节点；(2) 在主题二中，模型偏好 `183` 日嵌套 `where + ts_rank` 复杂表达式，在探索集显著提升却在 2023–2025 留出期因高换手（`21.74x`）和过拟合自由度而衰减——这与本地简约低换手分支（`11.02x`, 留出 1x `+1.98%`）形成鲜明对照，为下一阶段 Harness RSI 指明了最真实的改进靶点。

