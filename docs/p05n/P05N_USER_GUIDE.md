# 从自然语言到独立复核

在仓库现有 Python 环境中运行。真实计算依赖获授权的 2009–25 面板、Pi 容器、隔离计算服务和既有网关配置。公开目录只提供脱敏证据和历史实现，缺少面板时不能重算原始矩阵。P05-N 独立使用本机 .lab/p05n，不能删除或重建账本来恢复额度。

## 不产生模型费用的核查

```text
python -m pytest -q tests/test_p05n.py
python -m quantevo.p05n.evaluate
python -m quantevo.p05n.smoke
python -m quantevo.p05n.history
python -m quantevo.p05n.offline
```

第一项是回归测试，第二项只使用冻结合成案例。第三项使用真实 Pi 及脚本动作检查停机与恢复。后两项需要原始本地档案，验证历史流量、隔离合成板、旧研究表达式和签名报告重建。脚本动作均不计为自主研究。

## 新研究入口

以下示例会调用付费模型。新实验须单独核对授权与数据范围。每个任务使用新编号，不能将以下示例追加到已冻结的研究清单。网关配置在仓库外，QUANTEVO_SECRET_ENV 指向授权配置。付费开关 P05N_AUTHORIZED 只认本阶段额度 8，不能单凭环境变量取得授权。以 -pro 结尾的编号指定 V4 Pro 研究员，其他编号默认 V4.1 Flash，独立审查和参考复建固定 Flash。

```text
python -m quantevo research "在动态中证500中，价格变动的持续性是否包含未来五日可交易的排序信息？请自主设计同样本反证。" --study-n --harness N --id example-n
python -m quantevo monitor example-n --study-n
python -m quantevo pause example-n --study-n
python -m quantevo resume example-n --study-n
python -m quantevo assess example-n --study-n
python -m quantevo ask example-n "组合交易成本如何影响结果" --study-n
python -m quantevo export example-n .lab/p05n/exports/example-n --study-n
python -m quantevo replay .lab/p05n/exports/example-n --study-n
```

只恢复已暂停或待启动的会话，禁止补抽已耗尽的任务。追问面向有效提交的证据，导出到新目录。重算一致只表示数据和程序可以再现，还需检查独立实现、审查结论与源码。score --study-n 在原工作区核账并生成总表，含失败与各独立链。

## 研究员接口

M 使用冻结的分步接口。N 和最小对照 T 写入 notes.md 单个 JSON，声明字段、历史要求、截面下限、目标以及十项研究定义。随后在 signals.py 定义 signals(d) 返回有符号主项与反证的两个宽表。可选 transform(a,b) 在共同样本上计算截面变换。控制器自动包装两项并逐项送入独立工作进程。不能将未来可用性加入研究样本。

研究员按照工具顺序调用主项、反证、选择和回测。N 与 T 最后写 discussion.json，包含 mechanism、method、support、against、alternative、stability、implementation、limits、next。每个值由一组 role.metric 引用与原创段落组成。控制器根据真实回执生成报告、判定和引用，拒绝缺字段、未知引用或篡改。独立审核不接受未解决的未知项。

归档查看顺序为实验总表、单场 audit.json、事前方案、原代码、复建、终审和源码裁决。有工程提交才有正式报告，草稿不具交付效力。N 的 evidence.json 提供每项指标的来源、量纲及讨论引用。建议只在监督下使用，不用于实盘交易。

## 阶段复核与后续试用

本次未形成正式交付，先在[实验档案](../../experiments/p05n/runs)查看各任务的 sealed.md、最后文件、失败记录与讨论草稿。达到 L2 的三项另有 observations.json 和 recheck.json。使用相同本地数据与原始记录时，可以依次运行以下无新增模型费用的核对。最后一步会耗费数分钟计算时间。

```text
python -m quantevo score --study-n
python -m quantevo.p05n.archive
python -m quantevo.p05n.summary
python -m quantevo.p05n.replay
```

实验后的可选 --preflight-plan 仅用于未来的 N 任务。启用时，方案与代码经共同合成预检后、首次真实测量前一起封存。method 段还可引用 plan.signal、plan.challenge、plan.target。正文依然需要独立核对。该选项没有改变本阶段任何真实任务。
