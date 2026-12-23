### Research Tree: `theme1_lower_shadow_single` (single_round_baseline)
- **研究目标**：动态中证500中，个股日内下影线所反映的盘中承接结构是否具有独立于传统量价因子的五日预测价值与可交易费后收益？
- **总实验节点**：1 · **最终选中**：`node-01`
- **停止原因**：达到轮次上限

- **`node-01`** (parent=`root`, action=`initial`, status=`selected`, oracle=`VERIFIED`)
  - 假设：初始假设：过去 5 日平均日内下影线占全天振幅比例越高，表明低位买盘承接越强，未来五日相对表现更强。
  - 相对父节点差异：初始假设起点（根节点）
  - 触发证据：研究目标初始形式化
  - 主公式：`rank(rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 5))`
  - 反证公式：`rank(rolling_mean(safe_div(hfq_high - emax(hfq_open, hfq_close), hfq_high - hfq_low), 5))`
  - 探索集结果 (`exploration`): RankIC=-0.00752 (t=-2.64) · 全控制残差=-0.01970 (t=-10.57) · 回测=0x=-0.32%, 1x=-6.15%, turn=19.9x
  - 新增信息：探索集主因子 RankIC=-0.00752 (t=-2.64)；全控制残差 IC=-0.01970 (t=-10.57)；探索期双周回测毛超额 -0.32% / 1x 费后 -6.15% (换手 19.9x)；最大风格相关为 corr_vol10=-0.214；低波/高波市场状态 IC=-0.0036/-0.0151。
