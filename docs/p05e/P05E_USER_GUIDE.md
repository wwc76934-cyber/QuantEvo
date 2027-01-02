# 在本机使用 QuantEvo 研究工作区

[总报告](P05E_FINAL_REPORT.md) · [开放研究成品](../../experiments/p05e/case/report.md) · [追问成品](../../experiments/p05e/case/follow.md)

目前可直接使用的是**本地协作模式**。Pi 真实执行工具和会话恢复，研究决策由当前操作人或其本地编程助手逐轮提交。没有接入自动回复的前沿模型。只需要看成果时直接读上面两个报告。要复算固定案例可跳到第四节。

## 1. 启动问题

在仓库根使用已有项目 Python 环境，Docker Desktop 需已启动，已有 quantevo/pi:p02、因子镜像、授权 2009–2025 面板及本地 TS-CSNet 依赖。Pi 和因子容器使用 network none。无需设置供应商密钥。工作区名只用英文字母、数字、下划线和短横线。下列命令供 PowerShell 使用。

```powershell
$python = '.lab/env/Scripts/python.exe'
& $python -X utf8 -m quantevo.p05e.desk start study01 --question '研究中证500成分股中低换手与动量组合的超额收益来源，判断控制行业、市值和 Beta 后是否仍有独立价值，并形成完整的研究报告。'
```

第一个终端保持运行。默认 B1 使用 D0、技能、记忆和可信摘要。B0 取消这些附加指导，保留相同的 Pi 工具、市场数据计算权限和受控回测。B3 关闭附加摘要。临时目录在仓库内的 `.lab/p05e/work/study01`，含临时签名材料和原始请求，请留在本机。

## 2. 查看进度和给出下一步

另开终端。status 展示问题、轮次、费用、实验、notes 和已验证摘要。request 显示本轮最后一条投递消息。只有处于 awaiting_local_decision 才能提交一个动作。每次等状态再次变为等待后再提交下一步。

```powershell
$python = '.lab/env/Scripts/python.exe'
& $python -X utf8 -m quantevo.p05e.desk status study01
& $python -X utf8 -m quantevo.p05e.desk request study01
'{"name":"read","args":{"path":"/data/schema.json"}}' | & $python -X utf8 -m quantevo.p05e.desk answer study01
```

可以在本机使用 read、write、edit 和 bash。下一个动作可查询历史，或者写入研究假设、可证伪条件和下一步决策。只提交经过审核的本机操作。不得将请求正文、工作区或市场统计发送到外部服务。

```powershell
'{"name":"bash","args":{"command":"python3 /tools/kb_query.py turnover"}}' | & $python -X utf8 -m quantevo.p05e.desk answer study01
```

因子接口是 `compute(d)`，返回与价格矩阵同索引、同列的 DataFrame。Pi 的工作目录为 /workspace。将方向写入因子并使用 +1。写好 factor.py 后可以分别调用 `python3 /evaluate.py --hypothesis "your hypothesis"` 和 `python3 /tools/backtest.py --label "your variant"`。数据只进入控制端和隔离因子容器。查看 [案例动作](../../experiments/p05e/case/session.json)中的 actions，可了解完整输入结构。保存 notes.md、claims.json、report.md 后发送最终文本结束。

```powershell
'{"text":"已完成本轮研究，结论与限制见报告。"}' | & $python -X utf8 -m quantevo.p05e.desk answer study01
& $python -X utf8 -m quantevo.p05e.desk assets study01
& $python -X utf8 -m quantevo.p05e.desk report study01
```

report_available 只表示有报告文件，仍需核对回执、比较设计和文字。24 个决策请求内含重试和主动中断，发起决策的时间窗口约 20 分钟，包含等待操作人的时间，在途工具可能晚于截止才返回。测试工作区无线上费用，剩余付费授权恒为 0。

## 3. 中断、恢复与继续

在等待决策时发送下方中断动作。在原终端结束且状态显示 interrupted 后执行 resume。它校验快照、沿用原会话和剩余调用。不要在恢复前直接编辑快照。签名回执会过期，过期或快照不符时应停止复核，不能绕过。直接杀死宿主进程可能没有完成持久化，尚无自动恢复保证。

```powershell
'{"interrupt":true}' | & $python -X utf8 -m quantevo.p05e.desk answer study01
& $python -X utf8 -m quantevo.p05e.desk resume study01
```

对已有报告另开追问，终端会输出子工作区名。子会话可读 prior 下的父报告、代码、假设与声明。它们仅作背景，需回溯原回执重新核对。子会话有独立的本地轮次，无新增付费权限。

```powershell
& $python -X utf8 -m quantevo.p05e.desk follow study01 --question '上轮的收益差能否完全归因于手续费？'
```

## 4. 无需逐步回答的复现

下面按需运行。audit 读历史公开记录。faults 用脚本注入故障。replay 复用已公开动作，实际执行三次因子评估和一次三档费用回测，不能用于衡量独立决策能力。study 复算低换手专题。导出会刷新对应结果文件，用时和临时签名摘要会变化。公开仓库不含原始面板、签名密钥或外部依赖检出。

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
& $python -X utf8 -m quantevo.p05e.audit
& $python -X utf8 -m quantevo.p05e.faults
& $python -X utf8 -m quantevo.p05e.replay B0
& $python -X utf8 -m quantevo.p05e.study
& $python -X utf8 -m pytest -q tests --tb=short
```
