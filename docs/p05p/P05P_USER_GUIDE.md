# 从自然语言到可审计结果

正式批次使用独立工作树。开始前请准备仓库已有的 Python 环境、Pi、隔离计算服务、原数据快照和本地签名材料。QUANTEVO_LAB 指向共享实验根，QUANTEVO_SECRET_ENV 仅指向本机密钥文件，禁止放入版本库。冷启动只阅读 Git 中的脱敏材料无需任何授权。

## 只读与离线验证

```powershell
python -m pytest -q tests/test_p05p.py tests/test_p05p_followup.py
python -m quantevo research --study-p --help
python -m quantevo monitor overnight-p --study-p
```

monitor 要求本机已有对应任务目录。可在拥有旧私有回执的实验机运行 `python -m quantevo.p05p.history`，在已配置隔离环境的机器上运行 `python -m quantevo.p05p.integration`。后者使用合成数据和模拟传输，故意在交付前停止，用于检查工具链。二者会写入本地实验汇总，复核时请用单独副本。私有测试不在公开仓库。

## 新任务

个人用户按 [Runtime](P05P_PRODUCT_RUNTIME_API.md) 接入，使用独立目录、账本与明确同意。下面是研究批次入口示例，仅供有独立授权的隔离副本使用。已结算的正式账本不能重置或用于追加抽样。

```powershell
python -m quantevo research "研究成交股数变化与未来五日相对收益，设计反证并评估成本" --study-p --harness P --reasoning A --mode semi-open --id demo --budget 1.5
python -m quantevo monitor demo --study-p
python -m quantevo pause demo --study-p
python -m quantevo resume demo --study-p
```

研究进程在单独终端运行。暂停只针对活动任务，等待安全点和进程退出再恢复。批次必须事先配置获准的 P05P_AUTHORIZED 总额，缺省无付费权限。O 为原生对照，P 为新原生工具，N 保留自由 Python 路径。A 关闭思考，B 在设计和首次解释开启，C 由失败或冲突触发。批处理先执行 diagnostics 后执行 batch，不可覆盖历史运行。不要把实验费用授权复制给个人账户。

## 已提交研究

正式档案中可用的提交编号为 overnight-b。按下例将 demo 替换为该编号即可检查。该案例导出后重放应在三项 matched 后报 formula mismatch，表示保留了失败。

```powershell
python -m quantevo assess demo --study-p
python -m quantevo ask demo "反证和组合的签名结果是什么" --study-p
python -m quantevo export demo D:/ResearchExports/demo --study-p
python -m quantevo replay D:/ResearchExports/demo --study-p
```

ask 只返回已有证据。export 使用空缺的目标路径，replay 校验清单再重算，仍需要本机同版本服务、数据及任务定位。不要把目录的存在当作复算通过。未提交但完成三项计算的研究可用 `python -m quantevo.p05p.recheck overnight-o` 核对同源结果，不授予独立复建或研究通过。

结束后在原账本与原授权上限环境中依次运行 `python -m quantevo score --study-p` 、`python -m quantevo.p05p.summary` 和 `python -m quantevo.p05p.analysis`。这三步对账，不发模型请求。缺票、指纹不符、超额或未结预占时先停止核查。在 [实验目录](../../experiments/p05p/) 查看 results、summary、各题 audit 和独立审查。研究结束、工程提交、研究有效和策略过筛逐层区分。禁止通过改稿、替换公式、跳过独立否决或追加同题抽样改变正式得分。
