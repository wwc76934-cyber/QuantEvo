# 失败模式与研究机会

每条都来自真实运行，附运行 ID 和可核查证据。归因分为：模型、Harness、数据、工具、研究环境（含我方配置）、评测器。

## 1. 失败清单

| # | 失败 | 运行 | 最早出错环节 | 归因 | 独立证据 |
|---|---|---|---|---|---|
| F1 | 单个 bash 调用跑重脚本超过 25 分钟，模型干等，40 分钟超时，零交付 | B-pi-…5096 | 第 4 轮实验（组合测试） | Harness（无命令超时、无时间感知） | `trace/sessions` 最后一条是 14:32 的 bash 调用，容器 CPU 100% 直到被杀 |
| F2 | 同一任务在 harness v2 下 21 分钟完成，评测通过 | B-pi-…dd2f | — | — | 同任务、同模型、同数据的成功轨迹，与 F1 构成对照 |
| F3 | RD-Agent 生成的 VOL10 索引错位，CoSTEER 判为成功并进入 SOTA | rdagent-…0324 | 代码生成 | 模型（pandas groupby-rolling 索引语义）+ Agent 自检不足 | 评测器前缀检验 5/5 截断点全部不一致 |
| F4 | RD-Agent 反馈把 0.07% → 1.04% 年化超额称为"15 倍提升""强烈支持"；第 1 轮 IC 与 Rank IC 都降了仍接受 | rdagent-…0324 | 反馈 | 模型 + RD-Agent 反馈设计（用测试段、只看少数指标） | `trace/rdagent_trace.json` 中两条 `HypothesisFeedback`；`qlib_res.csv` 中 ICIR 0.10–0.14 |
| F5 | Pi 的最终因子公式与理由方向相反（实际偏好"缩量下跌"） | C-pi-…8f58 | 结果解释 | 模型 | `submission/factor.py` 与 `claims.json.hypothesis` 对读 |
| F6 | Pi 在 35 个变体中选最好一个，开发期 t 5.97，封存 2024–2025 t 1.12 | C-pi-…8f58 | 实验设计（多重选择） | 模型 + 任务（没有要求留出验证段） | `grade.json.finance` |
| F7 | 第一次 RD-Agent 两轮回测全部失败：test_end 是最后一个交易日，Qlib 回测读下一天越界 | rdagent-…393d | 实验配置 | 研究环境（我方配置） | `trace/stdout.log` 中 IndexError 2336 |
| F8 | RD-Agent 在容器内调用 Docker 生成数据、调试样本取不在区间内的股票 | rdagent-…3c9b、…1149 | 启动 | 研究环境 + RD-Agent 对 Qlib 官方数据的隐含假设 | `run.json.status_detail` |
| F9 | 评测器 grader-1 漏过 `bfill(limit=3)` 稀疏泄漏 | 对照 `leak_bfill` | 评测 | 评测器 | `experiments/p02/grader_controls/v1/` |
| F10 | 工具包 toolkit-1 不是配对样本 Spearman | 单元测试 | 工具 | 工具 | `tests/test_toolkit.py` |
| F11 | 模型账户余额用尽，RD-Agent 每次调用重试 10 次 | 16:22 UTC 之后所有运行 | 基础设施 | 研究环境 | 台账 402 记录 |
| F12 | visible 面板含 56 只 2024 年后才入选的股票（4,967 行），出现本身透露未来入选 | 由 A-pi-…1256 发现 | 快照构建 | 研究环境（我方数据构建） | `experiments/p02/data/audit_claim_check.json` |
| F13 | 交易日历含 2018-06-18（端午休市） | 由 A-pi-…1256 发现 | 源数据 | 数据 | 同上；P01 也未发现 |
| F14 | RD-Agent 接受标准不一致：一次 IC 降、收益升判接受，另一次 IC 升、收益降判拒绝 | rdagent-…0324、…0a35 | 反馈 | RD-Agent 反馈设计 + 模型 | 两次运行的 `HypothesisFeedback` 与 `qlib_res.csv` |
| F15 | 评测器把"显著反向"的 `not_supported` 判为不一致 | D-pi-…ee90 | 评测 | 评测器 | `grade.json` 与 [人工复核](../../experiments/p02/manual_review.md) |
| F16 | 同任务两次结果差异大：C 一次封存期失效（t 1.12）、一次成立（t 3.63） | C-pi-…8f58、…4778 | — | 模型随机性 | 两次 `grade.json` |

## 2. 哪些值得进入 Harness 优化

按"有真实失败轨迹 + 原因明确 + 可验证"排序：

1. **长命令与时间感知（F1/F2）。** 已有同任务成功与失败轨迹，修改只在 Harness（一个 Pi 扩展），模型、数据、评测器不变。这是最小的可复现 Contrastive Diagnosis 样本。验证目标：重复 n 次，v1 与 v2 的超时率和交付率。
2. **因子代码的前缀自检（F3）。** 把评测器的前缀不变性检验做成 Agent 可调用的工具（不暴露封存数据，只在 visible 上截断）。验证目标：同一任务中错位或泄漏代码进入最终结果的比例。
3. **结论与证据一致性（F4/F5/F6）。** 要求 claims 中写方向、留出段、试验次数，由工具自动给出多重检验后的门槛。验证目标：封存期支持率、夸大结论比例。
4. **快照 v2（F12、F13）。** 只保留 visible 截止前已入选的股票，删除休市日。这是环境修正，不是 Harness 改动，应在 P03 实验前完成。
5. RD-Agent 原生反馈用测试段做选择（F4、F14），是方法设计问题，不是 Harness 参数；作为研究对照记录，不在 P03 修改它。

## 3. 对 NovaHarness 接口的回答

| 问题 | 回答 | 依据 |
|---|---|---|
| Harness 有清晰的可修改边界吗？ | Pi：有。系统提示、skill、扩展（工具覆盖）、提示词四个位置，都有哈希记录在 `run.json`。RD-Agent：边界在 Python 类和 prompts.yaml，改动面大 | `run.json.environment` |
| 能冻结模型、任务、数据、评测器吗？ | 能。模型 ID 与温度固定；任务在 `tasks/`；数据有 manifest 哈希；评测器有版本号（grader-2）且不挂载给 Agent | 本阶段运行记录 |
| 能独立重复同一任务吗？ | 能，每次新容器、新会话、新运行标签。已有 B、C、E 各 2 次同配置重复，以及 B 的 v1/v2 一组 Harness 对照 | 第 1 节 |
| 轨迹够做 Contrastive Diagnosis 吗？ | Pi 够：每次模型请求和响应全文在网关台账，每步工具调用在会话文件，统一格式在 `steps.jsonl`。RD-Agent 有假设/代码/反馈，但单因子统计要靠我方评测器补 | `trace/` |
| 哪些失败能形成 Evidence Chain？ | F1→F2（Harness 修改→结果变化）、F3（代码→前缀检验→评分）、F6（开发期→封存期） | 第 1 节 |
| 研究产物怎样接报告式评测？ | `claims.json` + `grade.json` 三维分开，正是报告式评测需要的"声称 vs 复算" | [评测体系](Evaluation.md) |
| 非 Pi Runtime 接入要改什么？ | 运行器（`quantevo/runners/`）、轨迹转换（`quantevo/trace/normalize.py`）、Harness 变体的注入方式。数据、网关、评测器不用改 | 代码结构 |
| 复用完整 RSI 还是先用诊断机制？ | 先复用诊断与随机化实验机制。F16 显示同配置两次结果差异很大，每个配置至少需要 3–5 次重复才能判断一个改动是否有效；现有样本不足以驱动自动补丁 | 第 2 节 |

本阶段没有建设自动补丁、实验池、自动合并或自进化循环。
