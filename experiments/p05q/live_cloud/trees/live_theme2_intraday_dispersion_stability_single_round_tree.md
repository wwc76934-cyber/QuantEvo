### Research Tree: `live_theme2_intraday_dispersion_stability_single_round` (live_llm_single_round)
- **研究目标**：动态中证500中，个股日内收益离散程度及其相对自身常态的偏离是否具有可交易的独立预测价值？请分析风格重叠、换手与真实交易成本。
- **总实验节点**：1 · **最终选中**：`node-01`
- **停止原因**：达到轮次上限

- **`node-01`** (parent=`root`, action=`initial`, status=`selected`, oracle=`VERIFIED`)
  - 假设：个股日内收益（hfq_close/hfq_open-1）近20日横截面离散度若显著高于其自身60日常态（日内交易节奏异常放大），反映短期信息冲击与分歧加剧，未来5日收益偏低；离散度被压缩至常态以下（分歧收敛、日内定价平稳）的股票未来5日收益更高。该效应在行业中性化后仍应独立于换手率与波动率风格存在。
  - 相对父节点差异：首轮无父节点；修正为仅最外层一次横截面算子（neutral 包裹 rank 的单一最外层调用），机制仍为日内收益离散度相对自身常态的偏离
  - 触发证据：无前轮反馈（首轮独立抽样）；上一步因 rank 与 neutral 嵌套被预检拦截
  - 主公式：`neutral(-safe_div(rolling_std(hfq_close / hfq_open - 1, 20), rolling_std(hfq_close / hfq_open - 1, 60)))`
  - 反证公式：`neutral(-rolling_mean(hfq_close / hfq_open - 1, 20))`
  - 探索集结果 (`exploration`): RankIC=0.01416 (t=4.87) · 全控制残差=0.00393 (t=1.61) · 回测=0x=-0.87%, 1x=-5.27%, turn=15.1x
  - 新增信息：探索集主因子 RankIC=0.01416 (t=4.87)；全控制残差 IC=0.00393 (t=1.61)；探索期双周回测毛超额 -0.87% / 1x 费后 -5.27% (换手 15.1x)；最大风格相关为 corr_vol10=-0.382；低波/高波市场状态 IC=0.0117/0.0189。
