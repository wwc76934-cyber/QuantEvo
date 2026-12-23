# 个人研究运行接口 qe.research.v1

入口为 `quantevo.p05p.product.Runtime`。UI-03 可以在本地后端建立一个对象，序列化同一任务的写操作，把只读快照传给前端。不要把供应商密钥、研究进程日志或私有路径暴露到浏览器。本次未改动客户端或服务器。

```python
from pathlib import Path
from quantevo.p05p.product import Runtime

root = Path.home() / "QuantEvo-personal"
runtime = Runtime(root, root / "billing" / "personal.sqlite3")
job = runtime.create("分析近期日内收益离散程度与未来五日相对收益的关系，设计同样本反证并评估成本。")
view = runtime.snapshot(job)
assert view["schema"] == "qe.research.v1" and not view["verified"]
```

上例只创建任务。获得**单独的个人授权**后，使用同一路径和账本以 `cap=获批总额, consent=True` 重新构造对象，再调用 `worker = runtime.start(job)`。总额单位为元，涵盖该账本所有任务及独立复核。create 的 budget 是单研究链额度，默认 1.5，允许 0.01 至 1.5，过低可能无法通过预占。mode 接受 A、B、C。不要从 P05-P 批次环境复制预算。目录必须专用、在共享实验根之外，账本须位于目录内，首次绑定后拒绝换账本。运行用可信本地目录，不提供不受信多租户隔离。

## 生命周期与字段

|调用或字段|语义|
|---|---|
|create → job|持久化原题、模式和额度，返回 p- 加随机 UUID 十六进制串。保留该键，重复创建是新任务。|
|start → Popen|返回子进程。由后端保留句柄并检查 poll 和退出码。首次启动拒绝覆盖已有目录。若停在 launch_pending 且子进程退出，查本机 jobs 日志。|
|pause(job)|仅 running 或 awaiting_model 写入暂停标记。等待安全点，当前调用仍可能计费。不要强杀后自动重发。|
|start(job, resume=True)|仅 interrupted 或 ready 允许请求恢复。等待原进程退出，保留同一工作区、链、已用额度及历史，遇到未结票先对账。|
|snapshot(job)|轮询只读。job 对应主 run_id 的 k- 后缀，chain_id 取运行记录，独立复核有单独票据。|
|status / pause_requested / stop / unavailable|运行状态、暂停请求、终止原因、不可识别说明。created、launch_pending 阶段可能还没有研究状态文件。|
|events / routing|原生工具事件与阶段路由记录，可按数组位置增量展示。路由决定可能先于调用结算。|
|metrics / report / submitted|已绑定包的分实验指标、提交后报告与提交标记。未绑定时允许空，进行中请展示工具阶段。|
|reviews / replication|金融及语义复核分别可为 true、false 或空。复建单独展示，空表示尚无结果。|
|verified / screen|只有独立审计文件与提交包绑定一致且 valid_complete 成立才显示完整验收。screen 是历史七项筛选，拒绝假设也可能是有效研究。|
|fees / charged_micro|每票包含运行、链、角色、尝试、状态、输入、总生成、推理 token 和保守微元金额。保留预占，不把 pending 当作零费用。|

子进程清除阶段授权变量并注入个人根目录、账本及个人授权。旧 CLI 仍按单进程初始化阶段模块，故禁止在 Web 进程内切换 activate。面板、隔离服务、Pi 与密钥查找仍依赖既有本机环境。个人任务不会自动纳入冻结批次评分。未提供匹配的独立审计文件前保持未验收，接入方不得通过手工写入状态来升级。快照读取信任本机审计文件，不能替代对导出包的签名复算。

本轮验证覆盖离线创建、状态读取和授权边界。真实付费实验走批次 CLI，未借用批次授权实测个人付费启动、崩溃恢复或多用户并发。
