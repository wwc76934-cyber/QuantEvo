### Research Tree: `live_theme1_lower_shadow_multi_round_autoresearch` (live_llm_multi_round_autoresearch)
- **研究目标**：动态中证500中，个股日内下影线所反映的盘中承接结构是否具有独立于传统量价因子的五日预测价值与可交易费后收益？
- **总实验节点**：1 · **最终选中**：`node-01`
- **停止原因**：达到轮次上限

- **`node-01`** (parent=`root`, action=`initial`, status=`selected`, oracle=`VERIFIED`)
  - 假设：个股日内下影线长度（emin(open,close)-low）相对其近20日自身常态（滚动均值与滚动标准差）的标准化偏离，反映盘中低位承接强度；该偏离越高，未来5日收益越高，且该预测力在剔除传统量价因子（换手、成交额、波动、振幅、隔夜跳空）后仍显著，费后仍具可交易性。
  - 相对父节点差异：首轮无父节点；本步首次将下影线相对自身波动/振幅的常态偏离作为盘中承接强度代理，并与量价因子做正交化对照
  - 触发证据：无前轮反馈（首轮独立提出）
  - 主公式：`rank(safe_div(emin(hfq_open, hfq_close) - hfq_low, rolling_std(emin(hfq_open, hfq_close) - hfq_low, 20)) - safe_div(rolling_mean(emin(hfq_open, hfq_close) - hfq_low, 20), rolling_std(emin(hfq_open, hfq_close) - hfq_low, 20)) * 0 + safe_div(emin(hfq_open, hfq_close) - hfq_low, rolling_std(emin(hfq_open, hfq_close) - hfq_low, 20)))`
  - 反证公式：`rank(safe_div(hfq_high - emax(hfq_open, hfq_close), rolling_std(hfq_high - emax(hfq_open, hfq_close), 20)))`
  - 探索集结果 (`exploration`): RankIC=-0.01491 (t=-7.33) · 全控制残差=-0.01109 (t=-7.74) · 回测=0x=-8.04%, 1x=-13.54%, turn=20.6x
  - 新增信息：探索集主因子 RankIC=-0.01491 (t=-7.33)；全控制残差 IC=-0.01109 (t=-7.74)；探索期双周回测毛超额 -8.04% / 1x 费后 -13.54% (换手 20.6x)；最大风格相关为 corr_ret5=+0.103；低波/高波市场状态 IC=-0.0099/-0.0245。
