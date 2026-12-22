# 模型诊断

[只读目录快照](../../experiments/p05o/available.json)记录 92 个条目，其中包括 deepseek-ai/DeepSeek-V4.1-Flash、DeepSeek-V4-Pro、GLM-5.2、GLM-5.3 及 GLM-5.3-Flash。目录可见仅能证明列出该型号。未验证余额、付费推理、工具调用或实际响应模型，不推断模型优劣。

核对 [SiliconFlow 对话接口](https://docs.siliconflow.cn/docs/api/chat-completions-post)、[Flash 模型页](https://cloud-rd.siliconflow.cn/models/deepseek-ai%2FDeepSeek-V4.1-Flash) 和 [价格页](https://www.siliconflow.cn/pricing)。本阶段只为 Flash 短诊断显式开启 enable_thinking，正式研究均关闭。Pro 为优先高能力候选。GLM 仅核对目录，未纳入付费清单。未使用 DeepSeek V3.2 或 Qwen2。

[诊断程序](../../quantevo/p05o/diagnostics.py)在正式对照后运行。每种模式一个相同的合成工具请求，最多 4096 输出 token，观察经济假设、表达式、嵌套窗口、反证、结构化调用、字段冲突修复和组合解释。分别存储请求 token、总输出 token、供应商报告的推理 token、可见字符、参数字符、调用次数与结算金额。未报告推理细分时留空。工具参数长度不等同于 token。响应中断或工具参数不全如实保留，不补抽。

当前三种模式均未发起计费请求，费用为零。未测量推理开关效果，不能判定模型能力是否仍是主要瓶颈。
