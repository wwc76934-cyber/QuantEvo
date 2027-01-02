### Research Tree: `live_theme1_lower_shadow_single_round` (live_llm_single_round)
- **研究目标**：动态中证500中，个股日内下影线所反映的盘中承接结构是否具有独立于传统量价因子的五日预测价值与可交易费后收益？
- **总实验节点**：1 · **最终选中**：`node-01`
- **停止原因**：达到轮次上限

- **`node-01`** (parent=`root`, action=`initial`, status=`selected`, oracle=`VERIFIED`)
  - 假设：中证500成分股中，日内下影线占当日振幅的比例相对自身近20日常态的偏离越大，说明盘中低位承接越强、抛压被吸收，未来5个交易日收益越高；该信息在剔除当日振幅与换手率水平后仍具独立预测力，且费后仍为正。
  - 相对父节点差异：首轮初始节点，无父节点；构建下影线占振幅比例相对自身常态偏离的承接强度因子，反证式改用振幅与换手率代理
  - 触发证据：无前轮反馈（首轮独立抽样）
  - 主公式：`rank(safe_div(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low) - rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 20), rolling_std(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 20)))`
  - 反证公式：`rank(safe_div(hfq_high - hfq_low, lag(hfq_close, 1)) * turn)`
  - 探索集结果 (`exploration`): RankIC=-0.00572 (t=-2.84) · 全控制残差=-0.00909 (t=-6.11) · 回测=0x=-3.38%, 1x=-9.38%, turn=21.2x
  - 新增信息：探索集主因子 RankIC=-0.00572 (t=-2.84)；全控制残差 IC=-0.00909 (t=-6.11)；探索期双周回测毛超额 -3.38% / 1x 费后 -9.38% (换手 21.2x)；最大风格相关为 corr_ret5=-0.028；低波/高波市场状态 IC=-0.0053/-0.0065。
