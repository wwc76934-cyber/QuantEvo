# 自然语言研究与验收

从 QuantEvo 根目录使用项目 Python 环境、Pi、可信评估容器和获授权的 2009–2025 面板。默认工作台不变。加 `--study-l` 进入独立账本和独立档案，研究时显式指定 K 或 L。相同研究 ID 不能覆盖。没有费用授权时不要设置付费开关。操作员只在授权后为当前进程配置本地凭据路径和与阶段上限相符的 P05L_AUTHORIZED。K 的开关不解锁 L。切勿将密钥写入题面、报告或仓库。

```powershell
python -m quantevo research "在动态中证500中，近期量价背离是否能预测未来五日表现？请自主选择定义、方向和同样本反证。" --id demo-l --study-l --harness L
python -m quantevo monitor demo-l --study-l
python -m quantevo pause demo-l --study-l
python -m quantevo resume demo-l --study-l
python -m quantevo ask demo-l "主信号与反证各有什么证据？" --study-l
python -m quantevo assess demo-l --study-l
python -m quantevo export demo-l .lab/demo-export --study-l
python -m quantevo replay .lab/demo-export --study-l
```

- monitor 显示最近一次持久化状态、预算、已验证角色、错误和预注册。pause 在下一次模型请求前暂停，不能立即取消已发请求。等待 interrupted 后再 resume，使用原有调用数、签名和预算。若已有提交，终审及复算另行运行。
- ask 只检索已提交且签名可验证的证据。可给出 exp 编号。没有提交时拒绝。assess 会重新核查草稿、票据、审查、研究代码和回执。source_status 为 pending 表示尚未完成独立源码审查。valid_complete 才是最终研究判定。组合通过筛选也不能代表未来收益。
- export 需要全新目录，包含可披露证据和摘要清单。replay 要求本机受权数据与评估镜像，逐个重算主项、挑战和组合，再对照独立实现和原报告。缺参考、未交付或公式不符不能通过。监控、追问、验收、导出及离线复算无需再次调用模型。
- 研究变更使用全新 ID 并附 `--supersedes demo-l --reason "原窗口无法区分节假日效应，改用交易日口径重新提出假说"`。记录上一研究状态和计划摘要，重新启动完整流程。不得把改法记为原研究的修复，探索后再立项也不能当作新的样本外验证。
- 日常检查先看 plan、roles、corrections，再看导出目录的 audit、timeline、recovery 和各次实验源码。L 的 notes.md 用十个英文标签写设计，缺项在见到结果前退回。主项写 factor.py，挑战只写 variant.py，控制器把它与已登记主项合并。compute 接收字段字典，每个值是日期行、证券列的二维表。缺失不是零，截面样本必须在变换前确定。
- 独立复核员在已提交任务上运行 `python -m quantevo.p05l.stress demo-l`，阅读封存设计、派生前后实现、原文、签名指标、回测、盲审及两套数值对照。把 package、pass、reason 和逐根因的 verified_repairs 理由按任务写入 experiments/p05l/source_audit.json。随后 `python -m quantevo score --study-l` 逐票核账。审查者不得修改研究者的提交，不得只凭模型投票或业绩签字。研究者进程读不到这些审计目录。

## 工程复核

```powershell
python -m pytest -q tests/test_p05l.py
python -m quantevo.p05l.history
python -m quantevo.p05l.regress
python -m quantevo.p05l.offline
python -m quantevo.p05l.commands
```

history 需要本地 K 的原始签名回执和账本。regress 使用公开 K 代码与合成面板。offline 和 commands 在真实 Pi 内使用脚本动作，无模型请求。私有数值答案、真实面板、原始请求、私钥、费用凭据均不公开。外部读者可审阅冻结摘要和公开聚合，不能凭公开包重新构造隐藏测试或向供应商核账。

## 本轮已完成的实证复核

```powershell
python -m quantevo assess amount-l --study-l
python -m quantevo ask amount-l "主信号与反证的证据，组合交易成本" --study-l
python -m quantevo.p05l.pair_audit --reexecute
python -m quantevo.p05l.postmortem
python -m quantevo.p05l.amount_checks
python -m quantevo.p05l.review_changes
python -m quantevo.p05l.summary
```

有完整本机运行档案时，pair_audit 校验全部配对输入、付费响应、停止和数值输出，不重新请求模型。postmortem 和 amount_checks 只运行现有源码。review_changes 只需公开归档即可比较草稿方向与题面字段，输出的是复核线索，不重新评级。summary 依赖原始票据与文件时间。原授权下的实验已结束，保留历史 ID，不为通过而重抽。
