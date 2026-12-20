# 统一研究工作台

从仓库根目录运行，使用项目 Python 环境、已有 Pi 镜像和可信评估镜像。完整研究需要获授权的本地 2009–2025 面板、Docker 和可用的 SiliconFlow 账户。行情路径为 `.lab/p04d/panel_long_2009_2025.parquet`，SHA-256 为 `d7b0290ee57f048189beca7897abe72f974bad9c672da1fd45f4dc7c597b25b4`。仓库不提供原始行情、密钥、私有会话或签名密钥。

## 发起新研究

```powershell
python -m quantevo --help
python -m quantevo research "研究流动性冲击与未来收益的关系" --id liquidity-demo --mode semi-open --budget 1.50
python -m quantevo research "自主设计一个能被证伪的选股观点" --id idea-demo --mode open
```

默认 K。controlled 由用户明确方向约束、期限与对照要求，需与公共五日协议兼容。semi-open 仅给主题。open 只给目标。上述示例不触发题库。每次使用新的 ID。产品与预注册试验共用 launch、Pi、工具和评审。试验只由 trial 显式载入题库，保持冻结版本，复算单独调度。旧命令可用 `python -m quantevo legacy --help`。

**本次续跑已结束。** 模型只允许 DeepSeek V4.1 Flash。需有明确授权及现有 QUANTEVO_SECRET_ENV 指向的本机私密配置，P05K_AUTHORIZED 对应阶段总额 20。禁止在命令行或仓库中写入密钥。HTTP 402 后工作台检查共用账本，确认供应商恢复并获准续跑后才可由操作者把 P05K_RESTORED_AFTER 设置为最近一次支付失败的票号。后续 402 会重新锁定。不能删除账本重置开销，不能把账面余量等同供应商余额。

--budget 限单研究链，最高 1.50 元。独立草稿、终审和参考实现另计，所有角色与中断共用阶段账本。客户端事前预占和熔断不是供应商硬限额。预留不足可在名义余额未用完时提前结束。

## 观察与续跑

```powershell
python -m quantevo monitor liquidity-demo
python -m quantevo pause liquidity-demo
python -m quantevo resume liquidity-demo
python -m quantevo assess liquidity-demo
python -m quantevo ask liquidity-demo "组合在不同成本下的超额收益如何"
python -m quantevo export liquidity-demo .lab/export-liquidity
python -m quantevo replay .lab/export-liquidity
```

monitor 可在另一个终端随时查看计划、假设、实验版本、费用、最近资源预估和错误记录。pause 在下一次模型请求边界停下，当前调用仍可产生费用，resume 校验工作区、配置与轨迹后续用原链。硬断电导致的半写记录需要单独核查。正常提交后工作台调用终审与独立参考，成功运行时输出报告。assess 展示交付、复算、盲审与报告，未经独立源码复核不能标为最终有效。中断的受理稿可以用 reference 加研究 ID 单独发起未完成的参考检查，已存在的复算不会被覆盖。

ask 是本地证据查询，可按主项、挑战、组合或 exp 编号检索签名指标。它不推断表外因果。export 仅写入不存在的新目录，不带原始行情和票据密钥。replay 对有效参考实现和冻结报告执行严格验证，公式不符的包会报错；复现成功也不会推翻原有语义否决。仓库公开案例可直接离线检查。

```powershell
python -m quantevo replay h1-e1
python -m quantevo replay a1-j
python -m pytest -q tests/test_p05k.py
```

本机已对 h1-e1 公开包完成断网复算，三份回执、报告、共同样本及独立重建均匹配。对 a1-j 实测查看、追问、验收、导出和从导出包断网复算。原始研究通过统一入口 trial 无人值守发起。单独的自由文本 research 未另行消耗账户做新题，未验证一键全自动有效交付。

## 研究代码

模型编写 notes.md、factor.py、claims.json 和 report.md。compute(d) 接收字段到日期×证券宽表的映射。也可以通过 variant.py 定义 challenge(d, primary) 从封存主项派生，或用独立 factor.py 自由实现。封存时要写明窗口、缺失、共同掩码、最小样本、退化分母与对照含义。截面处理前过滤当日活跃样本。不能为了得到相同掩码临时把缺失控制量替换成零。组合按统一基准执行，自定义组合只能作为未实测设想。

续跑前快照在 [before_resume](../../experiments/p05k/before_resume)，六场续跑的请求校验、留出配对与增量费用见 [continuation.json](../../experiments/p05k/continuation.json)。本地原始记录在 `.lab/p05k`。复核本阶段全部票据与汇总需要完整本地归档，命令为 `python -m quantevo score`、`python -m quantevo.p05k.analysis` 和 `python -m quantevo.p05k.continuation`，仅在阶段运行目录与本次封存范围一致时执行，不要用追加的日常任务覆写研究快照。
