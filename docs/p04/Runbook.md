# QuantEvo P04 复核与运行手册（Runbook）

## 1. 环境前置与只读边界

- 开发分支：`p04/human-supervised-rsi`（基于 P03 验收提交 `bf75e55f3ea6acd44f9d9ddc5fb1e4ea1851b766`）
- 上游 NovaHarness 锁定提交：`86983a3b6a4fea2191ffa719022cbeb767397e4f`（只读挂载或进程内加载，严禁修改上游源码）
- 本地数据与共享账本：默认从 `.lab` 或工作树主仓 `D:\QuantProjects\QuantEvo\.lab` 读取，支持 `QUANTEVO_LAB` 环境变量显式指定；P01–P03 历史目录与 `p03.db` 严格只读。
- 私有合成测试卷 `qe-p03-private-synthetic`：保持封存未挂载，任何研究、诊断或 Proposer 容器均禁止访问。

## 2. 零模型费用离线验收（Layer 1）

```powershell
# 1) 历史基线完整性复核（P01–P03 不受破坏）
D:\QuantProjects\QuantEvo\.lab\env\Scripts\python.exe -m scripts.p03_verify

# 2) P03 + P04 全部 31 项单元与端到端集成测试（含 8 类故障注入与模拟双轮 RSI 闭环）
D:\QuantProjects\QuantEvo\.lab\env\Scripts\python.exe -m pytest -v tests/test_p04.py tests/test_p03.py tests/test_p03_evidence.py tests/test_toolkit.py

# 3) 生成 NovaHarness 集成审计、P03 开放轨迹污染链、5 案例 D0/D1/D2 诊断基准及学习准备度报告
D:\QuantProjects\QuantEvo\.lab\env\Scripts\python.exe -m scripts.p04_diagnostics
```

## 3. 真实模型 RSI 闭环运行（Layer 2–6，需负责人预算授权）

执行真实模型运行前，必须满足：
1. 负责人明确批准 P04 新增预算额度（不得自动挪用 P01–P03 历史账本剩余差额）。
2. 在运行环境中设置 `QUANTEVO_SECRET_ENV` 指向包含 `LLM_BASE_URL` 与 `LLM_API_KEY` 的本地密钥文件（密钥永不入仓、永不打印、永不传入研究容器）。
3. 通过 `--budget-cny` 传入本次获批的硬上限：

```powershell
$env:QUANTEVO_SECRET_ENV = "<path-to-local-secret.env>"
D:\QuantProjects\QuantEvo\.lab\env\Scripts\python.exe -m scripts.p04_rsi_loop --mode live --rounds 2 --budget-cny <AUTHORIZED_CNY>
```

## 4. 故障隔离与回滚核查

- **单次请求断连 / 超时 / 用量缺失**：仅在 `p04.db` 中对该单次票据保守按上界计为 `uncertain` 并隔离在对应 run，不再误伤同批其他并发臂。
- **瞬时 5xx / 429**：仅在确认上游未计费且未开始流式返回时进行有限退避重试；超过阈值触发可恢复 `transient_cooldown`，而非永久全局熔断。
- **致命故障（401 / 402 / 403 / 全局预算耗尽）**：立即锁定 `breaker_state.fatal`，安全中止所有新转发。
- **候选回滚**：正式基线 `agents/p04/h0/` 在整个 P04 过程中保持不可变；任意候选均隔离在 `experiments/p04/candidates/<id>/`，拒绝或出现副作用时直接保留 `agents/p04/h0/` 即可完成零成本可验证回滚。
