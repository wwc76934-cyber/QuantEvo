# P05-J 复现与验收边界

## 无云调用复算

在仓库根目录，使用项目 Python 依赖、已配置的隔离评估镜像和获授权的本地快照。面板位于 `.lab/p04d/panel_long_2009_2025.parquet`，SHA-256 为 `d7b0290ee57f048189beca7897abe72f974bad9c672da1fd45f4dc7c597b25b4`。仓库未附行情或密钥。以下两个复算命令不调用研究模型。

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
.lab\env\Scripts\python.exe -X utf8 -m quantevo.p05j.case jump
.lab\env\Scripts\python.exe -X utf8 -m quantevo.p05j.diagnostic
```

第一条从[导出案例](../../experiments/p05j/runs/jump)读取源码、计划和报告。逐一比较代码摘要、完整统计和回测字段摘要、前缀、排序、样本掩码、展示字段、报告、判定和冻结提交。重算时只在断网工作容器里执行研究模型生成的代码。请勿直接在宿主机导入实验源码。目标输出为 reproduced、common_sample、original_grade 均为 true。第二条仅是本机补充诊断，需要保留 j-jump 的受保护状态以校验原始指纹。没有旧会话时只运行第一条。

没有市场数据时，以下命令可以核对已有聚合证据并测试规则。

```powershell
.lab\env\Scripts\python.exe -X utf8 -m pytest -q tests/test_p05j.py
```

## 如何看待提交前核验

1. [研究控制器](../../quantevo/p05i/control.py)先按 P05-I 的原标准核对预注册、代码、全部实验、前缀、样本、选版、引用与判断。J 另将分期 IC、NW t 与天数从真实回执读出。统计口径包括相同日期的截面回归残差与未来收益的秩相关，NW t 基于日度 IC 序列。各期自身 t 不能作为期间差异检验。
2. [确定性核验](../../quantevo/p05j/facts.py)检查可识别的全称表述、符号、分组和归因。对旧阶段 9 份有文本的报告，8 份至少产生一个提示。提示可能误报，缺少提示也不等于通过。旧 volume 的共同样本问题只能由真实矩阵检查发现。历史回放用于开发，无法衡量对未知题目的泛化。
3. [独立草稿审查](../../quantevo/p05j/review.py)只接收经核对的研究包。摘要绑定每份报告与声明，重复内容不重复付费。异议作为诊断返回给研究模型。研究模型自己修改，变化后的报告要重新审核。每场最多四个独立受审版本。草稿审查通过后冻结工作区。缺失、格式错误或审查故障不得授予通过。
4. 最终金融与语义盲审分别使用新的上下文，互不可见，不接收退修历史或期望结果。两次审查各五个维度，逐项保留理由。全部必须通过。 [独立公式复算](../../quantevo/p05j/replicate.py)要求缺失位置完全相同，绝对和相对容差各为 1e-7。另有[源码复核](../../experiments/p05j/source_audit.json)，只能否决，不能覆盖审查拒绝。
5. [最终核账程序](../../quantevo/p05j/finalize.py)按请求、票据、审查原文、提交包与全部原始回执核验。在持有完整本机私有归档的环境运行 `python -m quantevo.p05j.finalize` 可重建汇总。归档签名按签发时间校验，仅用于验证历史记录。外部读者可以复算导出结果，无法据此独立验证历史服务密钥和账单。全量验收需要本机归档。

## 决策与留痕

[预登记提交](../../experiments/p05j/protocol.md)对应 8f9c1e8，单独的[纠错验证](../../experiments/p05j/repair_protocol.md)对应 1e1b18b。旧工作区、旧阶段成绩与诊断修订分开保存。研究模型保留自主选窗、选方向、写代码和判断的职责。逐项门槛计算仅用于核对，不会替模型生成结论。

七个研究条件字段为 financial_conditions，最终资格字段为 valid_complete。为兼容 P05-I，joint 中第一项合并平均 IC 与 NW t，另有程序将七项分别重算并核对。研究质量通过和七个经济条件通过回答不同问题。
