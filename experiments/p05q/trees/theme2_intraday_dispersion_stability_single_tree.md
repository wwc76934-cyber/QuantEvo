### Research Tree: `theme2_intraday_dispersion_stability_single` (single_round_baseline)
- **研究目标**：动态中证500中，个股日内收益离散程度及其相对自身常态的偏离是否具有可交易的独立预测价值？请分析风格重叠、换手与真实交易成本。
- **总实验节点**：1 · **最终选中**：`node-01`
- **停止原因**：达到轮次上限

- **`node-01`** (parent=`root`, action=`initial`, status=`selected`, oracle=`VERIFIED`)
  - 假设：初始假设：过去 5 日日内收益标准差越低（定价越平稳），越少受短期噪声冲击，未来五日相对收益越高。
  - 相对父节点差异：初始假设起点（根节点）
  - 触发证据：研究目标初始形式化
  - 主公式：`rank(-rolling_std(hfq_close / hfq_open - 1, 5))`
  - 反证公式：`rank(-rolling_mean(abs(hfq_close / hfq_open - 1), 5))`
  - 探索集结果 (`exploration`): RankIC=0.01911 (t=3.88) · 全控制残差=-0.00883 (t=-4.45) · 回测=0x=-4.38%, 1x=-9.58%, turn=18.6x
  - 新增信息：探索集主因子 RankIC=0.01911 (t=3.88)；全控制残差 IC=-0.00883 (t=-4.45)；探索期双周回测毛超额 -4.38% / 1x 费后 -9.58% (换手 18.6x)；最大风格相关为 corr_vol10=-0.691；低波/高波市场状态 IC=0.0233/0.0110。
