# QuantEvo P02 · 可信研究环境与真实 Agent 基线（2026-12-15，待独立评审）

P01 的 `README.md` 受 `SHA256SUMS` 保护，未改动；P02 的入口在这里。

从 [阶段报告](docs/p02/P02_Report.md) 开始读。部署与运行见 [环境说明](docs/p02/Environment.md)。

| 结果 | 数字 |
|---|---|
| 真实闭环 | RD-Agent 2 轮 1 次；Pi 多轮研究 3 次 |
| 隔离检查 | 12/12 通过 |
| 评测器对照 | 9/9 通过（grader-2） |
| 结论审查任务 | Pi 5/5 |
| 模型花费 | 8.22 元（保守台账，含失败） |
| 未完成 | 重复运行；D、A 任务（余额用尽） |

验收命令：

```powershell
python scripts/verify.py
.lab/env/Scripts/python.exe tests/security/check_sandbox.py
.lab/env/Scripts/python.exe -m pytest tests/test_toolkit.py -q
.lab/env/Scripts/python.exe tests/test_grader_controls.py
```
