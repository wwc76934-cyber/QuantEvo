# QuantEvo P04-c — 可信研究边界与角色模型专项报告（Track A & Track B）

## 一、T01：P04-b 数据外发事件处置与恢复边界

- **事件核查产物**：`experiments/p04c/incident_disposition.json`（由 `quantevo/p04c/incident.py` 生成，**未重发任何历史原始行情，未自动联系外部供应商**）。
- **已确认事实**：P04-b R2 阶段两场运行（`e8330229`, `a4453750`）在工具输出最小化实施前，通过原始工具结果向 SiliconFlow 转发了含 `SH/SZ` 证券代码的行情片段；现有日志未见密钥、封存私测卷或隐藏答案外发，但不能排除日志截断之外的未记录披露，已按“可能已向 SiliconFlow 披露”归档并保留本地原始证据，是否需向供应商提出数据删除请求交由负责人人工决策。
- **恢复授权与边界**：负责人明确批准**方案 B + 选项 2**（授权真实 CSI500 可见面板在 `TrustedStatsService` HMAC 签名回执与全消息网关外发边界回归通过后恢复联网研究，硬预算 `40.00` 元独立入账）。同时保留 `quantevo/p04c/synth_panel.py` 合成金融面板（`SYN0001..SYN0080`）供离线与无真实数据依赖测试复用。

## 二、T02：最小可信统计回执与四层信任架构

```mermaid
flowchart LR
    PI["Agent Runtime (Pi Docker, --internal)"] -->|"POST /_stats/evaluate (factor.py)"| GW["P04-c Gateway (BookV3 + enforce_egress_boundary)"]
    GW -->|"X-QE-Stats-Auth"| SC["Host TrustedStatsSidecar"]
    SC -->|"factor.py (zero creds)"| WK["Untrusted Worker (worker_p04, --network none, --read-only)"]
    WK -->|"factor DataFrame"| SC
    SC -->|"HMAC-SHA256 Signed Receipt"| GW
    GW -->|"QE_TRUSTED_RECEIPT_JSON"| PI
    GW -->|"Verified Aggregate Stats Only"| SF["SiliconFlow External API"]
```

- **核心实现**：
  - `quantevo/p04c/receipts.py`：`TrustedStatsService` 严格在独立无网只读 `worker_p04` 容器中执行 `factor.py`（**彻底无宿主机 `exec()`**），生成含实验 ID、运行 ID、数据快照哈希、代码哈希、时间、nonce、评估器版本及 `HMAC-SHA256` 签名的 `qe-receipt-v1` 回执；`enforce_egress_boundary()` 逐条审查 `system`/`user`/`assistant`/`tool` 及 `tool_calls.arguments`，绑定 `(run_id, task_id, tool_call_id)` 防跨运行/跨任务/跨调用重放，同时支持合法多轮对话历史中的既有回执。
  - **可观测统计契约**：单运行最多 `24` 次查询、数值截断 `4–5` 位小数、最小横截面 `30` / 最小格数 `10` 抑制，返回覆盖率、分位数、RankIC/NW-t/年度 IC、五分位收益与利差、高低市场波动率状态、与 `vol10`/`ret5`/`amount12` 的基线相关、以及顶十分位四象限占比。
  - **10 项独立安全回归（`tests/test_p04c.py` 全部通过）**：(1) 合法回执验签放行；(2) 伪造/篡改 HMAC 拦截；(3) 错误 `run_id`/`task_id` 拦截；(4) 跨调用重放拦截；(5) 过期回执拦截；(6) 工具输出中的原始行情行/代码过滤；(7) `assistant` 文本与 `tool_call` 参数夹带证券代码/行情拦截；(8) 密钥与 `qe-p03-private-synthetic` 路径引用全消息拦截；(9) 单运行查询次数上限拦截；(10) `read("/evaluate.py")` 源码读取安全遮蔽（修复首轮 L1 中发现的 `malformed_receipt_json` 误判缺陷）及 `bash` 检查脚本 `FAIL:` 诊断首行安全透传。
- **剩余边界限制（诚实披露）**：Pi 交互式 `bash` 容器仍持有指向本地 `qe-gateway` 的短时 `QE_RUN_KEY`（无法直连外部网络或获取 HMAC 签名密钥/供应商 API Key），而不可信 `factor.py` 在独立无网无凭据的 `worker_p04` 中运行；有限回归测试不能保证杜绝一切隐蔽低带宽重构通道。

## 三、T03—T06：预算预留修复、Proposer 契约升级与角色模型实测

### 3.1 BookV3 逐请求保守预算预留（T04）

| 模型 | P04-b 单次最大预占 | P04-c `BookV3` 典型单次预占 | 压缩倍数 | P04-c 实测总调用 / 结算 / 不确定 | 上界突破次数 |
|---|---|---|---|---|---|
| `zai-org/GLM-5.3` (`M2`) | `9.392128` 元 | **`0.614928` 元** | **`15.27×`** | `3` / `3` / `0`（`0.209052` 元） | **`0`** |
| `zai-org/GLM-5.3-Flash` (`M1`) | ~`0.94` 元 | **`0.061493` 元** | `~15×` | `185` / `181` / `4`（`1.570301` 元） | **`0`** |
| `deepseek-ai/DeepSeek-V3.2` (`M0`) | ~`0.55` 元 | **`0.088` 元** | `~6×` | `56` / `56` / `0`（`0.889528` 元） | **`0`** |

- 完整离线验证与边界测试见 `experiments/p04c/budget_audit.json` 与 `experiments/p04c/accounting.json`。

### 3.2 工具契约升级与精细化路径权限（T05 & T06）

- **Proposer 契约升级（`quantevo/p04c/proposer_c.py`）**：继续直接复用 NovaHarness `minibatch.freeform_proposer.Work`、`attr_agent.agent.Agent`、`bundle` 与 `changed_values`，补齐 1-based 行号 `read_file`、单轮最多 `6` 动作、`12` 轮 / `18` 次调用预算、真实 `/checks/<name>.py` 绝对路径挂载契约，以及隔离 Docker `run_public_tests`（仅开放 12 项公开测试，严格隔离 6 项隐藏反例）。
- **精细化路径白名单（`quantevo/p04c/permissions.py`）**：以规范化路径白名单替代 P04-b 粗粒度 `budget` 关键词封杀，合法允许 `skills/budget_awareness.md` 等研究预算感知技能，同时严格拒绝符号链接、路径穿越、编辑 `evaluate.py` 及控制面引用（`tests/test_p04c.py` 已独立验证）。

### 3.3 高能力 Proposer 专项对照（T07 & T10）

同父 Harness `H0`、同真实失败证据（`d0cabfdf`, `b9a52e6a`）、同 `4f349ec1` 缺陷反馈与 `18` 次调用预算下：

| 维度 | `GLM-5.3-Flash` (`M1`) | `GLM-5.3` (`M2`) |
|---|---|---|
| 候选 ID | `repair-M1-...-be959e32` | `repair-M2-...-bf1458a3` |
| API 调用 / 工具调用 / `run_public_tests` | `7` / `11` / **`1`** | `3` / `9` / **`0`** |
| 实际费用 | **`0.061751` 元** | `0.209052` 元（`3.39×`） |
| Gate 1（静态/权限/前提） | `PASS` | `PASS` |
| Gate 2（独立 Docker 语义测试） | **公开 `12/12` + 隐藏 `6/6`** | 公开 `9/12` + 隐藏 `5/6` |
| Gate 3（字面 CLI + 离线 Pi 可达性） | **`PASS`（exit 0）** | `FAIL`（exit 2，未改 `base.md`） |
| 失败/成功根因 | Round 3 单轮完成写盘+自检+公测通过，Round 4 复核，Round 5 提交合法 `final` | Round 0 schema 偏差；Round 1 只读；Round 2 **未执行任何写盘与公测即输出“幻觉式 `final`”** |

### 3.4 跨模型 Research Agent 对照（`M1` vs `M0`）

- **`GLM-5.3-Flash`（`M1`）**：16 场受控实验有效完成率 `12/16 = 75.0%`（候选臂 `7/8 = 87.5%`），均耗 `0.067` 元/场，100% 稳定遵循工具协议。
- **`DeepSeek-V3.2`（`M0`）**：4 场跨模型对照（`experiments/p04c/cross_model_M0.json`）**4/4 撞上 14 次调用上限**，仅 `H0 amount_dev` 1 场有效完成（`25.0%`），均耗 `0.222` 元/场（`3.3×` 成本）。候选在 `amount_dev` 上虽成功触发 `/checks/trials_reconcile.py` 并检出 `2 != 1` 差异，但受限于调用耗尽无法修复 `claims.json`。
