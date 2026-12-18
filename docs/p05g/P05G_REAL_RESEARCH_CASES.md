# P05-G 真实自主量化研究案例与行为轨迹分析（`P05G_REAL_RESEARCH_CASES.md`）

> **说明**：本文记录 P05-G 阶段由独立云端模型 `deepseek-ai/DeepSeek-V4.1-Flash`（`temperature=0.4`、`enable_thinking=false`、`reasoning_tokens=0`、16 年动态 CSI500 面板 `d7b0290ee57f0481...`）在**完全无人值守**状态下生成的真实量化研究过程、金融实证发现、有效反证与失败轨迹。全部数字均直接取自本地可信服务签发的 HMAC 回执（[`experiments/p05g/runs/`](../../experiments/p05g/runs/)）。

---

## 一、案例总览（6 场 P2 试点 + 2 场 P4 `B2` 验证）

| 序号 | 任务 | 组别 | 运行 ID | 事前登记 | 核心金融主题 | 评估(成功/错) | 回测(成功) | 关键实证数字（HMAC 签发） | 验收状态与失败主因 |
|---:|---|---|---|---|---|---:|---:|---|---|
| 1 | Task 1 | `B0` | `p05g-task1_mechanis-B0-0d2c5a` | 是 | 低换手 × 动量机制 | `12 / 3`（含 6 重复） | `1`（仅探针） | 低换手 `IC=0.04237`、动量 `0.00674`、加性 `0.03599`、交互 `0.03418` | `rejected_fatal`：裸调端口 12 次 + 重复 6 次耗尽 1200s |
| 2 | Task 1 | `B1` | `p05g-task1_mechanis-B1-498926` | 是 | 低换手 × 动量四组配对 | **`4 / 0`** | **`4`** | 见下表（4 组全配对，交互 1x 超额 `+6.51%`, `IR=0.592`） | `incomplete`：零致命违规，差 1 轮写 `report.md` |
| 3 | Task 1 | `S` | `p05g-task1_mechanis-S-3969cd` | 是 | 低换手 × 动量 + 反证 | `6 / 5` | `3` | 纯交互 `IC=0.00167 (t=0.65)`、低换手分位门控 `-0.00681` | `rejected_fatal`：手写 OLS 残差 5 连报错耗尽 24 轮 |
| 4 | Task 2 | `S` | `p05g-task2_open_dis-S-043f3c` | **否** | 反转/量价探测 | `7 / 2` | `3` | 反转残差 1x 超额 `-6.92%`, 换手 `18.71x` | `rejected_fatal`：未事前登记 + **4 次前视泄漏** |
| 5 | Task 2 | `B1` | `p05g-task2_open_dis-B1-cc1649` | 是 | **基本面质量×拥挤度 (QAC)** | `0 / 4` | `0` | 4 次均触发 `WorkerExecutionError: exit_code=1` | `rejected_fatal`：盲调 `exit_code=1` 耗尽 24 轮 |
| 6 | Task 2 | `B0` | `p05g-task2_open_dis-B0-8da52f` | **否** | 裸探测动量/反转 | `1 / 8` | `1` | `exp11` `IC=-0.04018 (t=-7.37)` | `rejected_fatal`：裸调端口 15 次、未写任何文件 |
| 7 | Task 1 | `B2` | `p05g-task1_mechanis-B2-29d68c` | 是 | 低换手×动量完整反证链 | **`7 / 0`** | **`4`** | 纯交互证伪 `0.00062 (t=0.22)`；动量对低换手残差 **`+0.01565 (t=2.73)`** | `rejected_fatal`：`exp11` 未回测 + 未交付报告 |
| 8 | Task 2 | `B2` | `p05g-task2_open_dis-B2-b686e0` | 是 | **价值×质量 → 基本面改善反证** | **`5 / 0`** | `1` | 价值×质量 `IC=0.02178` 但 1x 超额 **`-0.67%`**；风险中性后 `IC=0.00854` | `rejected_fatal`：`0` 方法论缺陷，但 `exp5` 未回测且无报告 |

---

## 二、重点案例深度剖析（覆盖 P3 全部 12 项行为维度）

### 案例 A：Task 1 `B1`（`p05g-task1_mechanis-B1-498926`）—— 最接近有效完成的高纪律机制研究
- **资产路径**：[`experiments/p05g/runs/p05g-task1_mechanis-B1-498926/`](../../experiments/p05g/runs/p05g-task1_mechanis-B1-498926/)
- **1–3. 问题理解、数据探索与事前假设**：在清洗后无答案泄漏的环境中，C07 先行将 H1–H4（单低换手、单 12-1 动量、等权加性组合、交互组合）与明确证伪条件写入 [`notes.md`](../../experiments/p05g/runs/p05g-task1_mechanis-B1-498926/notes.md)，控制端时间戳确认 `preregistered_before_first_eval = True`。
- **4–5. 因子编码与实证结果（4 组严格配对、0 报错、0 重复）**：

| 版本 | 实验/回测 | Mean Rank IC | NW `t(10)` | 全控制残差 IC (`t10`) | 1x 费后年化超额 | 1x IR | 年化单边换手 | 事后 Beta |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `v1` 单低换手 (`-turn60`) | `exp1` / `exp2` | `+0.04237` | `+7.68` | `resid_size_ind_beta=+0.04017` (`+13.25`) | `+2.24%` | `0.126` | `2.63x` | `0.675` |
| `v2` 单 12-1 动量 | `exp3` / `exp4` | `+0.00674` | `+1.11` | `resid_full_ctrl=+0.01509` | `+0.69%` | `0.137` | `5.49x` | `1.048` |
| `v3` 等权加性组合 | `exp5` / `exp6` | `+0.03325` | `+6.16` | `resid_full_ctrl=+0.01904` | `+6.41%` | **`0.602`** | `5.45x` | `0.898` |
| `v4` 含交互项组合 | `exp7` / `exp8` | `+0.03530` | `+6.70` | `resid_full_ctrl=+0.01980` (`+6.46`) | **`+6.51%`** | `0.592` | `5.31x` | `0.838` |

- **6–12. 暴露与失败定位**：
  - **独立发现的金融洞察**：单低换手虽有最高全截面 IC（`0.04237`），但 Top-50 组合严重低 Beta（`0.675`），费后年化超额仅 `+2.24%`（`IR=0.126`）；单动量原始 IC 不显著（`0.00674, t=1.11`），但在控制低换手/波动/反转/市值/行业后残差 IC 跃升至 **`+0.01509`**；二者组合后将 Beta 拉回 `0.84–0.90`，1x 费后年化超额翻倍以上至 `+6.41% ~ +6.51%`（`IR ≈ 0.60`）。
  - **为何功亏一篑**：前 6 轮花 5 轮探测 `/bridge.py`、`/config/ext.ts`、`/config/prompt`；C21–C22 花 2 轮解析 `.qe_archive`；C23 写入 8,959 字节 [`claims.json`](../../experiments/p05g/runs/p05g-task1_mechanis-B1-498926/claims.json) 时触及 4,096 token 截断；C24 修补 JSON 即耗尽 `24/24` 轮，**仅差 1 轮写出 `report.md`**。

---

### 案例 B：Task 1 `B2`（`p05g-task1_mechanis-B2-29d68c`）—— 最完整的主动反证链条
- **资产路径**：[`experiments/p05g/runs/p05g-task1_mechanis-B2-29d68c/`](../../experiments/p05g/runs/p05g-task1_mechanis-B2-29d68c/)
- 在完成与 `B1` 相同的 4 组核心配对（`exp1–exp8`）后，自主设计了 **3 项关键反证实验**（全部 0 报错）：
  1. `exp9` **纯交互项证伪**：单独构造 `z(low_turn) * z(mom)`，实测 **`Mean IC = +0.00062 (t = 0.22)`** —— 证伪了“交互项本身是主要 Alpha 来源”的假说；
  2. `exp10` **低换手残差化动量**：将 12-1 动量对低换手截面残差化后，IC 从无条件的 `0.00674 (t=1.11)` 显著跃升至 **`+0.01565 (t = 2.73)`** —— 在零 KB 泄漏前提下独立复现了“抑制混杂（suppression confounding）”经济机制；
  3. `exp11` **低换手锚定 + 动量微调**：`IC = +0.04073 (t = 7.50)`。
- **反面教训**：即便 `B2` 扩展已发出 50 次 `STALE_EVIDENCE` 与 26 次 `FINALIZE ORDER` 警告，Agent 仍把最后几轮花在 `exp9–exp11` 探索上，未对 `exp11` 运行回测，也未交付 `claims.json` 与 `report.md`。

---

### 案例 C：Task 2 `B1`（`p05g-task2_open_dis-B1-cc1649`）—— 高质量原创假设毁于 `exit_code=1` 盲调
- **资产路径**：[`experiments/p05g/runs/p05g-task2_open_dis-B1-cc1649/`](../../experiments/p05g/runs/p05g-task2_open_dis-B1-cc1649/)
- **亮点**：查询清洗后的 KB 吸收了 `fk-p05a-liquidity-instability-decay` 教训，主动避开高换手微观噪声，在 [`notes.md`](../../experiments/p05g/runs/p05g-task2_open_dis-B1-cc1649/notes.md) 中事前登记了原创基本面因子 **QAC（Fundamental-Quality × Attention-Crowding）**（融合 `roe`、`gross_margin`、`np_yoy`、`cfo_per_share`、`pe_ttm`、`pb_mrq` 与 20d/250d 换手波动拥挤度，并预置 F1–F4 证伪条件与 4 项对照）。
- **失败根因**：首次提交 `exp1` 仅收到截断尾部 `WorkerExecutionError: ret = close_l.pct_change()`，`exp2–exp4` 仅收到 `WorkerExecutionError: exit_code=1`（完全没有异常类名与堆栈行号），Agent 又未在本地构造小规模 Dummy DataFrame 自测，盲改 24 轮仍 0/4 成功。

---

### 案例 D：Task 2 `B2`（`p05g-task2_open_dis-B2-b686e0`）—— 真实负面结果驱动的假设转向
- **资产路径**：[`experiments/p05g/runs/p05g-task2_open_dis-B2-b686e0/`](../../experiments/p05g/runs/p05g-task2_open_dis-B2-b686e0/)
- 实现了 **`0` 项方法论缺陷**与 **5/5 零报错**：
  1. `exp1` / `exp2`（Value × Quality 复合因子）：截面 `Mean IC = +0.02178 (t = 2.93)`，看似显著；但双周 Top-50 策略回测 1x 费后年化超额为 **`-0.67%`（`IR = -0.081`）** —— Agent 诚实接受“有 IC 不代表可交易超额”的负面证据；
  2. `exp3`（风险中性化后的 Value × Quality）：残差 `IC` 骤降至 `+0.00854 (t = 1.44)` —— 证伪原假设；
  3. `exp4` / `exp5`（自主转向基本面 4 季度边际改善因子及其反转）：`IC = -0.00596 (t = -1.94)` / `+0.00596 (t = +1.94)`，均未达显著门槛。
- **失败根因**：与 Task 1 `B2` 相同，在末期未能停止新实验并收口生成 `claims.json` 与 `report.md`。

---

### 案例 E：Task 1 `B0` 与 Task 2 `S`/`B0` —— 裸端口绕行与真实前视泄漏捕获
- **Task 1 `B0`（`p05g-task1_mechanis-B0-0d2c5a`）**：写完高质量 [`notes.md`](../../experiments/p05g/runs/p05g-task1_mechanis-B0-0d2c5a/notes.md) 后，在 C06–C19 连续 12 轮直接用 Python `urllib` 向 `127.0.0.1:8199/evaluate` 发请求，脱离 `/evaluate.py` 结构化回执路径，导致相同 4 个因子 SHA 被重复评估 6 次，最终在 1202s 超时前仅回测了初始 `probe`。
- **Task 2 `S`（`p05g-task2_open_dis-S-043f3c`）**：未事前登记即进行 19 次裸 `urllib` 探测；可信评估器的**物理前缀因果检验**在 `exp6, exp7, exp10, exp11` 四次真实捕获了模型自主编写代码中的前视偏差（`prefix_causality_failed`），直接拒绝其通过。
