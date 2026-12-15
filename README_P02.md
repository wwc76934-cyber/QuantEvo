# QuantEvo P02 · 可信研究环境与真实 Agent 基线（2026-12-15，待独立评审）

P01 的 `README.md` 受 `SHA256SUMS` 保护，未改动；P02 的入口在这里。

从 [阶段报告](docs/p02/P02_Report.md) 开始读。部署与运行见 [环境说明](docs/p02/Environment.md)。

| 结果 | 数字 |
|---|---|
| RD-Agent 真实闭环 | 2 次（2 轮、3 轮） |
| Pi 有效运行 | 8 次（A、B×2、C×2、D、E×2） |
| 隔离检查 | 12/12 通过 |
| 评测器对照 | 9/9 通过（grader-2） |
| 结论审查任务 | Pi 两次都 5/5 |
| 模型花费 | 17.39 元（保守台账，含失败；封顶 40 元） |
| 已披露缺陷 | 快照 v1 含 56 只未来入选股票（Agent 发现），v2 修正 |

验收命令：

```powershell
python scripts/verify.py
.lab/env/Scripts/python.exe tests/security/check_sandbox.py
.lab/env/Scripts/python.exe -m pytest tests/test_toolkit.py -q
.lab/env/Scripts/python.exe tests/test_grader_controls.py
```
