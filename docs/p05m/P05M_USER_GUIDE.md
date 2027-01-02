# P05-M 使用及复核

[阶段结果](P05M_FINAL_REPORT.md)与[验收约定](P05M_PROTOCOL.md)分开保存。使用仓库已有研究环境，完整运行需要本地 Pi、隔离执行服务、获授权的同版本数据面板和既有网关配置。公开记录支持查阅代码、聚合指标、报告和评分，无法单靠 GitHub 从零重算受限行情。

## 自然语言入口

下列命令只展示调用方式。发起新研究会产生费用，须核对授权、网关余额与同一共享账本。冻结档案的目录应与新研究分开，避免重新生成的汇总覆盖原始实验。主进程检查 P05M_AUTHORIZED 值为 8，不沿用 L 环境变量。旧账本仍须保留，不能靠重建账本恢复额度。

```text
python -m quantevo research "在动态中证500中，近期成交股数的变化能否预测未来五日相对表现？请自主选择方法并设计同样本反证，检验交易成本。" --study-m --harness M --mode semi-open --id example-m
python -m quantevo monitor example-m --study-m
python -m quantevo assess example-m --study-m
```

每次调用显式指定 --study-m。research 指定 M 或对照 L，默认研究链预算 1.50 元，审查和参考实现独立计费并共用阶段上限。研究员填写事前方案、编写主项和挑战、调用工具、撰写报告及提交。工程提交成功才进入终审与复建。源码与结论裁决须绑定实际提交的包摘要，不能用自动审查代替。未提交的草稿只用于分析。

新 M 会话继续检查固定五日目标和七项门槛。事前方案要求字段名与公式一致，最短历史为含当日的 1 至 252 行，共同截面下限在 30 至 60 名之间。可选当日活跃或全窗连续活跃。合成检查只提供有限反例，不会替作者生成研究公式。

## 核对已有档案

在含原始本地记录的工作区，以下命令无需新增模型调用。导出目的目录必须尚不存在，复算需要隔离环境和相同版本的面板。最后两个模块针对本阶段冻结的两批实验，分别验证首批与前瞻证据，并重新生成脱敏核对文件。回放历史时保留原会话标识。

```text
python -m quantevo assess shares-m --study-m
python -m quantevo export shares-m .lab/p05m/exports/check-shares --study-m
python -m quantevo replay .lab/p05m/exports/check-shares --study-m
python -m quantevo.p05m.verify
python -m quantevo.p05m.finalize
python -m pytest -q tests/test_p05m.py
```

只查看公开结果时，从[总表](../../experiments/p05m/results.json)的 task 进入对应的 [runs 目录](../../experiments/p05m/runs)。notes.md 是事前约定，exp 文件是实际代码，raw.md 是原稿，audit.json 含回执摘要及检查结果。已提交研究另有正式报告和复建记录。研究结论、工程提交、数值复现和完整验收分栏核对，不能互相替代。
