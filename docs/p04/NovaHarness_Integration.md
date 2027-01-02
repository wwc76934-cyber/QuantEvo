# QuantEvo P04 — NovaHarness 开源集成与领域扩展说明

- 上游仓库：https://github.com/NashnovaResearch/NovaHarness
- 论文：https://arxiv.org/abs/2612.07186
- 锁定提交：`86983a3b6a4fea2191ffa719022cbeb767397e4f`（启动前通过 `quantevo/p04/nova_bridge.py:verify_upstream` 强校验 `HEAD` 及 `src/rsi`、`bundle.py` 零本地修改）

## 1. 组件四分类清单

| 分类 | 具体组件 | 在 QuantEvo P04 中的实际角色 |
|---|---|---|
| **直接复用** | `src/evaluator/runtime/official/freeform/bundle.py` (`pack`/`unpack`/`files`/`diff`) | 冻结与打包 `agents/p04/h0/` 及候选补丁，保证不可变 SHA-256 哈希与统一 Diff |
| **直接复用** | `src/rsi/minibatch/adapters.py` (`Adapter`) | `QuantEvoAdapter` 直接继承上游 `Adapter`，使 QuantEvo 成为 NovaHarness 的真实领域环境 |
| **直接复用** | `src/rsi/minibatch/freeform.py` & `freeform_proposer.py` (`Work`) | 候选改动在隔离工作副本中由 Proposer 通过 `listing`/`read`/`grep`/`write`/`edit`/`delete` 自主编辑 |
| **直接复用** | `src/rsi/attr_agent/agent.py` (`Agent`) & `tools.py` (`Session`/`Run`/`Files`) | 多轮工具调用归因与提案主循环，复用其原子调用缓存、重放及 receipt 统计 |
| **直接复用** | `src/rsi/minibatch/item_contrast.py` & `decision.py` & `grade_rule.py` | 轨迹压缩、整场失败分流、对照任务规划与谓词匹配 |
| **直接复用** | `src/rsi/minibatch/pool.py` & `factorial_fit.py` | 开关可达性 (`never_on`)、随机化采样 (`sample`)、设计矩阵可识别性 (`estimable`) 及固定效应效应估计 (`fit`) |
| **直接复用** | `src/rsi/experience.py` (`load`/`save`/`render_pool`) | 跨进化轮次持久化与渲染经验规则，供下一轮 Proposer 避免重复反证改动 |
| **薄适配** | `quantevo/p04/nova_bridge.py` | 校验上游提交并在 Windows 上仅在进程内注入最小 `fcntl` 兼容层（不改动上游源码） |
| **薄适配** | `quantevo/p04/gateway_server.py:GatewayTransport` | 将 NovaHarness `Agent.transport.call(...)` 接入 QuantEvo 的 SQLite 预算与故障隔离网关 |
| **薄适配** | `quantevo/p04/attribution.py:materialize_nova_case` | 将 QuantEvo 公开运行目录无泄漏地投影为 NovaHarness `Run`/`Files` 目录 |
| **薄适配** | `quantevo/p04/adapter.py:QuantEvoAdapter` | 将 `rollout`/`attribute`/`propose`/`check`/`distill` 连接到 Docker Pi 与独立评测平面 |
| **量化领域扩展** | `quantevo/p04/gateway_book.py` (`BookV2`) | 8 类故障分类、全局致命熔断与局部瞬时故障隔离、不确定请求保守计费、区组恢复策略 |
| **量化领域扩展** | `quantevo/p04/judge.py` (`BlockProbeStore` + `grade_run_p04`) | 同区组共享隐藏截断探针、额外随机探针、4 维度非加权评测、探索性/验证性/确认性证据分层 |
| **量化领域扩展** | `quantevo/p04/trajectory.py` + `agents/p04/h0/evaluate.py` + `qe-harness-p04.ts` | 实验链 SHA-256 快照归档、未追踪 Bash 显式标记、无效中间实验下游污染追踪 |
| **量化领域扩展** | `quantevo/p04/diagnostics.py` + `QuantDiagnosisSession` | 完整窗口检查、时间截断检查、双股票单调性、四象限叙事检验、单点反事实代码修复 |
| **量化领域扩展** | `quantevo/p04/proposer.py:GuardedProposerSession` | 不可变边界守卫（禁止修改 judge/worker/gateway/secret/private/oracle/budget）+ 静态 AST 检查 |
| **量化领域扩展** | `quantevo/p04/pool_admission.py` | 两级准入 + 人工审核闸门 (`Human Review Gate`) + 私测独立保管缺口上限 (`provisional_shadow_admitted`) |
| **暂不引入** | `minibatch/loop.py` 无人值守自动合并守护进程 | P04 明确禁止无人监督自动晋级与改写正式 H0 |
| **暂不引入** | 网页搜索归因子阶段 / 向量记忆库 / 自动 SFT/RL 训练循环 | 与当前日频量化研究核心瓶颈不匹配或尚未满足数据/权限/独立验收条件 |

## 2. 部署与运行命令

```powershell
# 1. 零模型费用：验证 P03/P04 单元测试、NovaHarness 集成与 5 案例 D0/D1/D2 诊断
D:\QuantProjects\QuantEvo\.lab\env\Scripts\python.exe -m pytest -v tests/test_p04.py tests/test_p03.py tests/test_p03_evidence.py tests/test_toolkit.py
D:\QuantProjects\QuantEvo\.lab\env\Scripts\python.exe -m scripts.p04_diagnostics

# 2. 真实模型运行（需负责人明确授权预算并配置 QUANTEVO_SECRET_ENV）
D:\QuantProjects\QuantEvo\.lab\env\Scripts\python.exe -m scripts.p04_rsi_loop --mode live --rounds 2 --budget-cny <AUTHORIZED_CNY>
```
