# QuantEvo P05-G 最终验收报告（`P05G_FINAL_REPORT.md`）

## 首页核心指标仪表盘

| 指标项 | 实测结果与可核验值 |
|---|---|
| **1. 实际使用的主模型与供应商** | `deepseek-ai/DeepSeek-V4.1-Flash`（SiliconFlow 中国区，`temperature=0.4`，`enable_thinking=false`；全程 234 次已结算调用返回模型身份 100% 一致、`reasoning_tokens = 0`；零 `DeepSeek-V3.2` / `Qwen2*` 调用） |
| **2. 本阶段实际消耗人民币金额** | 共享 SQLite 账本 `p05g_shared.sqlite3` 保守总计 **`¥7.977416` / `¥10.00` 授权上限**（237 次调用：234 次实结 `¥7.085684` + 3 次超时/中断保守全额预占 `¥0.891732`，剩余 `¥2.022584`，零熔断） |
| **3. 真实自主研究运行场次** | 有效正式场次 **9 场**（P2 六场干净交错试点 + P4 两场 `B2` 在线对照验证 + 1 场真实用户单命令 CLI 演示 `p05g-user-cli-demo`）+ 1 次连通性探测 + 1 次独立 Proposer 调用；另有 9 场工程/重启中止尝试均完整封存不覆盖 |
| **4. `B0` / `B1` / `S` 有效完成率** | **`B0 = 0/2`、`B1 = 0/2`、`S = 0/2`（合计 `0/6`）**；900s 中间检查点交付 `report.md` 均为 `0/6`；用户 CLI 演示 `p05g-user-cli-demo` 产出 12.9 KB 正式 `report.md`（通过阶段 1–2，因指纹口径与 Unicode 减号未过阶段 3） |
| **5. `B1` 相对 `B0` 的任务级变化** | `valid_complete` 逐题差值 **`0.0`**（`both_fail = 2`）；过程纪律显著优于 `B0`（Task 1 `B1` 0 报错/0 重复/4 组完整回测 vs `B0` 12 次裸调/6 次重复/仅 1 次探针回测；Task 2 `B1` 严格事前登记 vs `B0` 否），但单场费用更贵（Task 1 `+¥0.4045`、Task 2 `+¥0.0816`） |
| **6. `B1` 与 `S` 的任务级不一致率** | `valid_complete` 任务级不一致率 **`0.0`**（`both_fail = 2`），但过程行为随机波动极大（Task 1 `B1` 0 报错 vs `S` 5 连报错；Task 2 `B1` 事前登记 vs `S` 19 次裸调 + 4 次真实前视泄漏） |
| **7. 报告数值核验通过率** | 离线 P0 回归 **8/8 负例全部拦截、正例全通过**（[`tests/test_p05g.py`](../../tests/test_p05g.py)）；P2 六场未产出 `report.md`（0/6）；`p05g-user-cli-demo` 报告暴露 HMAC 指纹字段名差异与 Unicode 减号 `−` 解析摩擦 |
| **8. 致命违规率与主要失败模式** | P2 六场致命违规率 **`5/6 (83.3%)`**（仅 Task 1 `B1` 零致命违规）；主要失败模式：(1) 24 轮/1200s 耗尽导致报告未交付（6/6），(2) 最终 `factor.py` 与已回测版本不一致（5/6），(3) `WorkerExecutionError: exit_code=1` 盲调（3/6），(4) 绕开 CLI 裸调端口导致重复/泄漏（3/6） |
| **9. 是否生成并验证了真实自主 `B2` 候选** | **是**：基于 6 条真实失败轨迹由独立 Proposer 自主生成 [`b2-auto-db3c77f1`](../../experiments/p05g/candidates/b2-auto-db3c77f1/)（哈希 `41f701b7...`，成本 `¥0.0373`），通过 4/4 预检闸门与真实独立目录加载，并完成 2 场真实在线验证（`STALE_EVIDENCE` 触发 50/36 次），但因触发自身证伪条件 #1 已明确 **REJECT（拒绝晋级）** |
| **10. 历史基线冻结状态** | **100% 冻结未改动**：`H0` (`0cf4bf78...`)、`R1_shadow` (`27678933...`)、`D0` (`0d5aa44f...`)、上游 `NovaHarness` (`86983a3b...`)、P05-D `decision.json` (`billing_closed=true`) 与 P01–P05-F 历史实验记录均原样保留 |
| **11. 剩余阻塞项** | (1) 24 轮预算下缺少硬性末期阶段门控导致复杂研究收口率仍为 0/6；(2) 隔离 Worker `exit_code=1` 缺乏可读异常类/行号与本地冒烟自测；(3) `claims.json` 中 `receipt_fingerprint`（规范 JSON SHA vs `hmac_sha256`）及 Unicode 减号 `−` 需在下一轮工程收口中统一；(4) SiliconFlow 个人账户无服务端独立 Key 硬限额（依赖客户端共享账本 + `enable_thinking=false` + 熔断器） |
| **12. 诚实成熟度定级** | **L2 — 已实现独立模型真实自主运行，但有效完成率或质量不足**（绝不虚标 L3/L4/L5） |

---

## 一、P0 阻塞性工程缺陷修复验收

在发起任何云端付费调用前，全部 4 类 P0 评审阻塞项均已完成修复并通过独立回归测试（[`tests/test_p05g.py`](../../tests/test_p05g.py)）：

1. **报告数值核验 V3（[`quantevo/p05g/grounding.py`](../../quantevo/p05g/grounding.py)）**：彻底替代 P05-F 字符串子串匹配；建立绑定 `experiment_id`、`metric_name`、`signed_value`、`unit`、`data_snapshot`、`source_code_hash`、`receipt_fingerprint` 的结构化引用校验，并结合边界/符号/单位敏感正文解析，成功复现并拒绝 IC 正负号翻转（`-0.05087` vs `+0.05087`）及全部 8 类强制负例。
2. **六阶段金融研究验收（[`quantevo/p05g/acceptance.py`](../../quantevo/p05g/acceptance.py)）**：显式区分 6 个验收状态；以控制端时间戳与 SHA-256 记录首次假设事前登记（淘汰 `notes.md` 长度判定）；校验最终 `factor.py` 与已评估/回测代码一致性；从回执与源码 AST 动态提取对比描述符（零硬编码日期/股票池/成本）；分别落实 Task 1 机制研究与 Task 2 开放探索的具体任务清单。
3. **任务级配对统计（[`quantevo/p05g/pilot.py`](../../quantevo/p05g/pilot.py)）**：改为严格按 `task_id` 逐题配对，在 `Task1(B1=1,S=0)`、`Task2(B1=0,S=1)` 反例下准确报告 `b1_s_task_disagreement_rate = 1.0`，并在汇总前强制校验模型、面板、预算、运行模式与唯一性。
4. **数据边界、共享账本与真实 `B2` 加载（[`billing.py`](../../quantevo/p05g/billing.py)、[`delivery_v3.py`](../../quantevo/p05g/delivery_v3.py)、[`runtime.py`](../../quantevo/p05g/runtime.py)）**：`synthetic_only` 硬拦截非合成面板与真实回执；严格 `urlparse + ipaddress` 回环校验；全链路共享单一 SQLite 账本 `p05g_shared.sqlite3`；明确标注 `8192` 推理预留为客户端保守估计而非供应商保证；`B2` 真正从独立候选目录加载并在导出前重检工作区一致性；已修复 `docs/p05f/*.md` 全部 20 处本地绝对路径链接。

---

## 二、在线实测期间发现并修复的工程问题台账（与 RSI 严格区分）

以下全部属于**人工基础设施工程修复**，不计入任何 RSI 收益；相关中止尝试均原样封存，不删除、不覆盖：

| 编号 | 发现时机 | 真实故障现象 | 工程根因与修复 | 历史封存证据 |
|---|---|---|---|---|
| **EF-01** | P2 首次尝试（6 场均在 C1–C2 中止，合计 `¥0.0754`） | `egress_blocked: JSONDecodeError` | Agent 正常读取 `/evaluate.py` 源码时，其中的字符串字面量 `'QE_TRUSTED_RECEIPT_JSON:'` 触发了 `delivery_v3.py` 的子串匹配；改为与 `enforce_egress_boundary_v31` 一致的严格行首匹配并补充回归测试 | [`pilot_attempt1_archived_egress_parse_bug.json`](../../experiments/p05g/pilot_attempt1_archived_egress_parse_bug.json) |
| **EF-02** | P2 Run 2 `B1` 被宿主机重启中断后审查（`¥0.2102`） | `B1` 的 `notes.md` 出现历史 `IC≈0.005` 线索 | `DualMemoryStore._seed_initial()` 预置了 P05-A/B 低换手+动量历史数字；在 `runtime.py` 增加 `_sanitize_pilot_memory_g` 彻底过滤 Task 1 与 P05-E 禁区词并补充防泄漏回归测试 | [`runs/p05g-task1_mechanis-B1-c6b5b2_interrupted_kb_leak/`](../../experiments/p05g/runs/p05g-task1_mechanis-B1-c6b5b2_interrupted_kb_leak/) |
| **EF-03** | P2 Run 4 Task 2 `S` 中止（`¥0.1036`） | `PermissionError: Unknown bridge endpoint: /health` | Agent 自主向 `127.0.0.1:8199/health` 发送探测导致宿主进程抛出异常；改为向容器返回 HTTP 403 `{"fault": 403}` | [`runs/p05g-task2_open_dis-S-b59405_aborted_unknown_endpoint/`](../../experiments/p05g/runs/p05g-task2_open_dis-S-b59405_aborted_unknown_endpoint/) |
| **EF-04** | P2 Run 6 Task 2 `B0` 中止 | `KeyError: 'code'` | `B0` 直接向 `/evaluate` POST 空 JSON `{}`；在 `runtime.py` 增加 `isinstance(body, dict)` 与空 `code` 字段校验 | [`runs/p05g-task2_open_dis-B0-0c4109_aborted_missing_code_key/`](../../experiments/p05g/runs/p05g-task2_open_dis-B0-0c4109_aborted_missing_code_key/) |
| **EF-05** | P2 Run 6 Task 2 `B0` 第 14 轮中断 | `numpy._ArrayMemoryError (53 MiB)` | 宿主机 16GB 内存峰值触发；在每次 `/evaluate`/`/backtest` 后调用 `gc.collect()` 并从第 14 轮与第 21 轮断点无损恢复完成 Run 6 | [`runs/p05g-task2_open_dis-B0-8da52f/`](../../experiments/p05g/runs/p05g-task2_open_dis-B0-8da52f/) |
| **EF-06** | 用户 CLI 演示 `p05g-user-cli-demo` 第 20 轮 | `Estimated input tokens (134148) > 131072` | 客户端按 UTF-8 字节 `1.15x` 估算中文对话偏高（实际仅 ~32K token，模型原生 1M 上下文）；调整配置保护线至 `262144` 并通过 `quantevo resume` 顺利续跑输出 12.9 KB `report.md` | [`user_cli_export/`](../../experiments/p05g/user_cli_export/) |

---

## 三、真实用户 CLI 主路径端到端验证（Section 8）

使用唯一 CLI 入口 [`quantevo/p05g/cli.py`](../../quantevo/p05g/cli.py) 完整执行并实测验证了 5 步真实用户路径（会话 `p05g-user-cli-demo`，真实云端 `DeepSeek-V4.1-Flash`，总耗费 `¥1.2610` / `592.75s` / `23/24` 轮）：

1. **单命令发起自然语言研究**：`python -m quantevo research "基于中证500历史数据，检验60日平均换手率（低换手方向）与20日收益率波动率（低波方向）..." --name p05g-user-cli-demo --arm B1 --mode autonomous_cloud_model ...`
2. **运行中实时查询状态与费用**：实测运行中调用 `python -m quantevo status p05g-user-cli-demo`，实时返回 `process_status=running`、`calls_used=5/24`、`cny_spent=¥0.0851` 及 `preregistered_before_first_eval=true`；
3. **断点恢复与正式研究报告输出**：通过 `python -m quantevo resume p05g-user-cli-demo` 续跑并成功生成 12,968 字节面向人类量化研究者的专业报告（[`experiments/p05g/user_cli_export/report.md`](../../experiments/p05g/user_cli_export/report.md)）——实证发现低换手×低波复合因子截面 `Mean Rank-IC = +0.05206 (t = 8.43)`、全控制残差 `IC = +0.01670 (t = 8.78)`，但诚实给出负向策略实现结论（双周 Top50 1x 费后年化超额 `-1.03%`，换手 `7.92x`，2x 费后 `-3.24%`），并拒绝了被支配的 v2 变体；
4. **资产列出与一致性校验导出**：实测 `python -m quantevo report`、`assets` 与 `export --dest experiments/p05g/user_cli_export`，导出全部 12 份资产（含 4 份签发回执与源码）且确认 `workspace_drifted_after_completion = false`。
5. **诚实记录的剩余摩擦**：控制端对 `p05g-user-cli-demo` 给出 `rejected_fatal`（阶段 1–2 通过，阶段 3 未过），原因清晰可定位——Agent 在 `claims.json` 中填写了回执内的 `hmac_sha256` 而非规范 JSON 哈希作为 `receipt_fingerprint`，且报告正文中使用了 Unicode 减号 `−3.24%`（`U+2212`）而非 ASCII `-3.24%`。

---

## 四、关联交付文档索引

- 真实自主量化研究案例与 12 维行为分析：[`docs/p05g/P05G_REAL_RESEARCH_CASES.md`](./P05G_REAL_RESEARCH_CASES.md)
- Harness 实证增量价值分析（`B0` vs `B1` vs `S` 逐题配对）：[`docs/p05g/P05G_HARNESS_VALUE_ANALYSIS.md`](./P05G_HARNESS_VALUE_ANALYSIS.md)
- 真实失败归因与自主 Harness RSI 实验（`b2-auto-db3c77f1` 预检、在线验证与证伪）：[`docs/p05g/P05G_FAILURE_AND_RSI.md`](./P05G_FAILURE_AND_RSI.md)
- 自动化完整性校验脚本：[`scripts/p05g_verify.py`](../../scripts/p05g_verify.py)
- 关键实验产物：[`connectivity_probe.json`](../../experiments/p05g/connectivity_probe.json)、[`pilot_results.json`](../../experiments/p05g/pilot_results.json)、[`behavioral_analysis.json`](../../experiments/p05g/behavioral_analysis.json)、[`rsi_proposal.json`](../../experiments/p05g/rsi_proposal.json)、[`b2_validation_results.json`](../../experiments/p05g/b2_validation_results.json)、[`user_cli_export/`](../../experiments/p05g/user_cli_export/)
