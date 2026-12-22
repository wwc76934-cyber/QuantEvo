# 使用、核验与复算

在仓库根目录用已配置的项目 Python 环境运行。实证复算需要原有 Docker 隔离镜像、授权行情面板及原始本地研究档案。公开仓库提供脱敏证据。没有原面板也能核对公式、审查结论与执行纯计算测试。

## 查看现有结果，无需付费

先读[汇总](../../experiments/p05o/summary.json)、[工具与费用明细](../../experiments/p05o/measurement.json)、[最终成绩](../../experiments/p05o/results.json)。唯一提交的 [trend-c](../../experiments/p05o/runs/trend-c/report.md) 未通过终审。ask 只检索已提交实验的签名证据，不能把有报告等同于验收通过。

```powershell
python -m pytest -q tests/test_p05o.py tests/test_p05o_audit.py
python -m quantevo research --study-o --help
python -m quantevo monitor trend-c --study-o
python -m quantevo ask trend-c "主项与反证的分期表现如何？" --study-o
python -m quantevo assess trend-c --study-o
```

## 复算、审计与核账

下列操作仅在存有完整本地档案的环境使用。导出目录需不存在。此次已实际导出到 .lab/p05o/exports/trend-c。重放该目录会先验证清单和三份回执，然后按原判据在独立公式核验处返回 formula mismatch。这个错误是保留的实验结果，不能把修复后的计算图替换进去。

```powershell
python -m quantevo export trend-c .lab/p05o/exports/trend-c-copy --study-o
python -m quantevo replay .lab/p05o/exports/trend-c-copy --study-o
```

在原始环境重建脱敏目录的顺序如下。score 核对研究链、盲审、重建和诊断请求的票据及指纹。summary 在全体启动上汇总。recheck 只对未提交但完成计算的任务重放相同源码，不增补提交。audit 核对冻结条件和工具数，precision 对比输入精度，verify 只读核 K 至 O 账本和导出清单。这些命令均不调用在线模型，但会重写相应的本地统计文件。

```powershell
python -m quantevo score --study-o
python -m quantevo.p05o.summary
python -m quantevo.p05o.recheck
python -m quantevo.p05o.audit
python -m quantevo.p05o.precision
python -m quantevo.p05o.verify
```

单独检查容器和历史回放时使用以下命令。smoke 验证暂停、恢复和重复停止，integration 使用合成面板、脚本回复和测试用 Top20。offline 读取 N 的五份历史记录并在合成面板预检。

```powershell
python -m quantevo.p05o.smoke
python -m quantevo.p05o.integration
python -m quantevo.p05o.offline
```

## 本次付费运行记录

本次明示授权上限为 5.97 元，K 至 O 累计不得超过 20 元。凭证由 QUANTEVO_SECRET_ENV 指向本地已有文件，阶段环境变量 P05O_AUTHORIZED 设为 5.97。先运行 `python -m quantevo.p05o.batch`，全部十二场结束后才运行 `python -m quantevo.p05o.diagnostics`。任务编号及次序见[前瞻清单](../../experiments/p05o/design.json)。账本、密钥、原始会话与行情不入 Git。不要删除账本、清空结果或换号重试正式失败题。

后续独立研究须有适用的费用授权。以下命令仅示意自然语言入口，未在本次对照中执行。

```powershell
python -m quantevo research "近期日内价格路径与次周相对收益有关吗？请自主检验竞争解释。" --study-o --harness O --id my-study
```

需要自由 Python 时选 --harness N，加 --preflight-plan 即为 B。改变已封存方法须另给 --id、--supersedes 和至少十字的 --reason。pause 和 resume 加原编号及 --study-o 可暂停和恢复会话，恢复可能继续计费。
