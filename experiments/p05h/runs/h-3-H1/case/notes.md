# Pre-registration — 动态中证500：成交金额稳定性 × 短期反转

## 研究问题
过去20日成交金额稳定性（amount stability）与短期反转（5日收益反转）能否相互增强？

## 假设（固定方向 +1，负号编码在代码中）
- **Leg A 稳定性**：`stab = -std(amount_t / amount_{t-1}, 20)` 的横截面 z 分数（成交金额波动越小越稳定，取负号使“稳定”为高分）。
  机制：成交金额稳定 → 知情交易者少、流动性提供者稳定、价格冲击小 → 未来收益更高（低波动/低流动性风险溢价）。
- **Leg B 短期反转**：`rev = -ret_5`（过去5日收益取负，超跌反弹）。
  机制：短期过度反应、流动性冲击后的均值回复。
- **Additive**：`z(stab) + z(rev)`。
- **Interaction**：`z(stab) * z(rev)`（或 z(stab)+z(rev)+z(stab)*z(rev) 的交互项）。
  机制：成交金额稳定时，短期反转更可能是流动性冲击的暂时性偏离而非信息驱动的趋势，因此反转在稳定股票中更强；反之，成交金额剧烈波动时反转信号被噪声/信息流淹没。

## 推翻标准（falsification）
1. 若 Leg A 或 Leg B 的 Rank IC 在 2010-2025 全样本不显著（|NW t(10)| < 2）或方向与假设相反，则该腿无效。
2. 若 Interaction 的 IC 不显著高于 Additive（差值 < 0 或 t < 2），则“相互增强”被推翻。
3. 若在控制规模/行业/Beta（partial_ic）以及规模/行业/low_turn60/vol10/ret5（full_ic）后，稳定性或交互的增量 IC 消失（|t| < 2），则判定为风险暴露而非独立信息。
4. 若 1x 费率下策略超额收益 ≤ 0 或换手 > 10x/年，则经济上不可行。
5. 子期稳定性：若 2022-2025 晚期 IC 衰减至不显著，则记录为衰减证据。

## 实验设计
- 4 个必需角色：legA, legB, add, interaction（matched）。
- 选一个最强证据的变体做 matched backtest（TS-CSNet V2 biweekly Top50, 2017-25, 0x/1x/2x fees）。
- 报告相反证据、限制、选择偏差。

## 决策规则
- 若 interaction 显著且增量稳健 → supports。
- 若 interaction 不显著/被控制吸收 → rejects（否定“相互增强”）。
- 若证据混合 → inconclusive。
