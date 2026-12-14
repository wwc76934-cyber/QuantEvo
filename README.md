# QuantEvo · P01 技术基线评审包

**2026-12-14　待独立评审　P02 未启动**

建议以 **Qlib + 独立评测** 为主线。先交付能重算、能解释失败的日频研究任务，再从实际任务判断是否需要通用 Agent Runtime。首选专项对照 RD-Agent(Q)，产品参考 Vibe-Trading，搜索方法参考 QuantaAlpha。备选为单一通用 Runtime 调用专项研究进程。现有证据不足以给自主研究能力排名。

## 评审摘要

- **最影响项目的发现是数据截断。** 固定 80 只样本中有 20 只行情提前结束。结束后首个和其后所有已查快照均无这些股票。调出后持仓如何清算必须先解决，不能把删行后的收益当成真实业绩。
- **数值能重现，决策输入却可能失真。** 两次实验逐日输出完全一致。Qlib 原生报告的非零年化收益经 RD 读取脚本保留，在 bandit 解析时变为零。独立校验应延伸到 Agent 真正收到的反馈。
- **项目版本比产品名称更重要。** Vibe v0.1.20 仍注册研究 Autopilot，当日开发分支已移除旧入口。QuantaAlpha 绑定旧版 RD-Agent，函数级负期限制不一致。claw 公开访问 404。
- **研究失败可有价值。** 两个年度均为负 Rank IC，计算正确。把有效负例、程序错误、数据阻塞与夸大结论分开，才有可用的学习轨迹。NovaHarness 的依赖开关实测会破坏边际均衡，优先验证诊断和受控配对。
- **验证边界。** 共 23 个项目地址，17 个本地源码快照。七次受控运行共 275.938 秒，包含一次依赖失败，修复后所选 16 个上游测试均通过。零外部模型调用，无实盘、无新增服务费用。没有端到端自主实验、隔离盲评、模型成本比较或完整 RSI 成绩。

## 阅读顺序

|要做的判断|材料|
|---|---|
|主体、备选、准入及反证条件|[架构决策 ADR-001](docs/Architecture_Decision.md)|
|为什么这些候选值得比较|[生态调研](docs/Open_Source_Landscape.md) · [版本及许可索引](research/source_manifest/README.md) · [取证补记](research/source_manifest/verification-notes.md)|
|判断能否追到代码|[源码审查](docs/Architecture_Review.md)|
|是否真的跑过，哪里失败|[实验与成本](docs/Reproduction_Report.md) · [结果](research/results/) · [日志](research/traces/)|
|哪些数据可用，何时补采|[数据报告](docs/Data_Feasibility.md)|
|如何保持评测独立和适配 NovaHarness|[评测与 RSI](docs/Benchmark_RSI.md)|
|哪些问题有研究价值|[研究机会](docs/Research_Opportunities.md)|
|下一步要验收什么|[P02 预案](docs/P02_Development_Plan.md)|

## 本地复核

在项目根目录用 PowerShell 运行。第一条只查提交的实验记录、校验和及文档链接，不需网络、模型或行情。第二条附加核对本机 264 个开发文件。第三条核对五个用于实验的上游源码版本及已跟踪文件。哈希证明内容一致，不能证明数据已获转授权或原始记录无偏。

```powershell
python scripts/verify.py
python scripts/verify.py --data
python scripts/restore.py
```

已有虚拟环境和源码位于本机 `.lab`，不纳入交付包。重新部署需要 CPython 3.11.16、uv 和 Git。以下安装命令仅用于全新解包目录。指定的 Git 提交若上游不可达，保留现有冻结副本。`scripts/sources.py` 是初次取证工具，使用当前 HEAD，不能用来恢复历史证据。

```powershell
python scripts/restore.py --fetch
uv venv .lab/env --python 3.11.16
uv pip install --python .lab/env/Scripts/python.exe -r configs/requirements-final.lock
uv pip install --python .lab/env/Scripts/python.exe --no-deps --target .lab/qa-pin rdagent==0.8.0
```

按下列顺序在同级已有 `csi500-alpha/data/raw` 的本机重跑。原始版本锁为 `requirements.lock`，probes、record 及首次 labtest 在其上增加 fuzzywuzzy 0.18.0、regex 2026.12.10、shellingham 1.5.4、tiktoken 0.14.0、typer 0.29.3。最终锁另含解决 labtest 导入失败的五个包。复跑推荐最终锁。跨版本、系统、BLAS 或供应商快照变更应开新批次，不能覆盖原记录。

```powershell
.lab/env/Scripts/python.exe scripts/audit.py compare
.lab/env/Scripts/python.exe scripts/audit.py compare
.lab/env/Scripts/python.exe scripts/audit.py probes
.lab/env/Scripts/python.exe scripts/audit.py record
.lab/env/Scripts/python.exe scripts/audit.py labtest
.lab/env/Scripts/python.exe scripts/audit.py coverage
```

新运行按 UTC 时间戳追加。probes、record、coverage 故意引用最早成功的比较记录以保持输入固定，脚本内累计预算含原始运行。独立核验新输出请比较新旧目录中 daily.csv、diagnostic.csv、inputs.json 的 SHA-256，时间戳和 MLflow ID 会变化。`scripts/verify.py` 只验收 P01 封存批次。不得把本地日志、数据派生物或评测答案发布到未经授权的远端。
