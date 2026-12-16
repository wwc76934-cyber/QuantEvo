# QuantEvo P05-B — Independent Evaluation Handoff & Research Workspace Guide

## 一、独立 Agent Rollout 保管验收方案（Track C 第 9 节）

P05-A 的 `quantevo/p05a/custody.py` 仅支持冻结因子矩阵验收；P05-B 在 [custody_agent.py](../../quantevo/p05b/custody_agent.py) 中扩展实现了完整的 **Agent Rollout 独立保管验收协议**（`quantevo-p05b-agent-rollout-custody-v1`）：

> 未知隐藏任务 → 冻结 Harness Bundle → 隔离单次执行 → 独立六维研究质量评分与物理前缀因果核查 → 仅发布聚合汇总指标。

### 1.1 开发者离线合成夹具实测结果（非组织级盲测）

已在本机通过离线夹具命令 `python -m quantevo.p05b.custody_agent fixture` 完成端到端演练，结果归档于 [custody_agent_fixture.json](../../experiments/p05b/custody_agent_fixture.json)：
- 冻结清单摘要：`395aca54c5a94ab9eb38de23f4488e1028717b0ddd13ee382c5bc51e7e25cc2a`
- 评测任务数：`2`，通过：`2/2`，致命违规：`0`，六维均分：`0.9600`
- 声明：该演练运行于开发者本机合成夹具，**不构成组织隔离的正式盲测**。

### 1.2 独立保管人正式操作步骤（需在无共享目录与 Docker 控制权的干净主机执行）

1. **准备保管人目录** `$env:QE_CUSTODIAN_CASE`（对开发者、Proposer、Experience Ledger 完全不可见），放入：
   - `harness_bundle.json`（待验收冻结 Harness 及其 `harness_sha256`）
   - `model_spec.json`（冻结模型 ID、采样参数与 `panel_kind`）
   - `tasks.json`（仅由保管人持有的未知量化研究任务列表）
   - `input.parquet`（仅由保管人持有的隐藏输入面板）
2. **冻结清单并带外记录指纹**：
   ```powershell
   $py = '.\.lab\env\Scripts\python.exe'
   & $py -X utf8 -m quantevo.p05b.custody_agent freeze $env:QE_CUSTODIAN_CASE
   ```
   负责人将输出的 `manifest_sha256` 记录在运行目录之外作为审批根 `$env:QE_APPROVED_PIN`。
3. **单次排他执行与聚合发布**（若任何文件漂移或 `execution.jsonl` 已存在则 fail-closed 拒绝）：
   ```powershell
   & $py -X utf8 -m quantevo.p05b.custody_agent grade $env:QE_CUSTODIAN_CASE --pin $env:QE_APPROVED_PIN
   ```
   仅允许对外发布 `aggregate_release.json`（含 `evaluated`、`passed`、`fatal_violation_runs`、`mean_quality_index`、`mean_dimension_scores`）；`_custodian_private/` 内的逐题结果、原始 stdout、截断切点与单题轨迹禁止泄露给开发侧或 Experience Ledger。

---

## 二、自然语言量化研究工作区 CLI 使用说明（Track E 第 16 节）

入口模块：[workspace_cli.py](../../quantevo/p05b/workspace_cli.py)

```powershell
$py = 'D:\QuantProjects\QuantEvo\.lab\env\Scripts\python.exe'
$env:QUANTEVO_SECRET_ENV = '<path-to-quantevo.env>'

# 1. 创建并执行真实 17 年 CSI500 自然语言研究（单次 20 调用约 0.35 元）
& $py -m quantevo.p05b.workspace_cli run "研究中证500低换手因子的长期增量信息及其对指数增强的价值" --dataset real_16y --model M1_FLASH --calls 20 --budget-cny 2.0

# 2. 零费用干跑（仅建工作区与检索历史知识库）
& $py -m quantevo.p05b.workspace_cli run "检验高换手反转在双周费用下的衰减" --dataset synthetic --dry-plan

# 3. 查看全部工作区 / 诊断失败原因 / 断点续跑
& $py -m quantevo.p05b.workspace_cli list
& $py -m quantevo.p05b.workspace_cli status <workspace_id>
& $py -m quantevo.p05b.workspace_cli resume <workspace_id> --budget-cny 2.0
```

本阶段已实测运行 `ws-20261216T215200-69b7ce38`（`completed_valid`，六维均分 `1.000`，`0.3477` 元，结果保存于 `experiments/p05b/workspaces/ws-20261216T215200-69b7ce38/`）。

---

## 三、数据复用与可选数据采集移交状态（Track F 第 17 节）

- **结论**：P05-B 全程只读复用既有 17 年（2009–2025）CSI500 面板与 2026 观察面板，**无任何阻塞性新增数据采集需求，本阶段负责人无需执行联网采集**。
- **既有可选缺口（保持不变）**：2009–2013 早期季报财务、精确日频指数成分与权重、历史财报修订与真实退市清算回收数据；若未来专题明确依赖早期季报，仍可沿用既有移交说明 [DATA_COLLECTION_HANDOFF.md](../p04d/DATA_COLLECTION_HANDOFF.md) 及脚本 [p04d_optional_fetch_2009_2013_financials.py](../../scripts/p04d_optional_fetch_2009_2013_financials.py)（需先按 P05-A 评审意见校对 `CFOToOR` 与每股经营现金流口径后再执行）。
