"use client";

import { fillComposer } from "./api";

const STARTERS: [string, string][] = [
  ["研究一个因子", "帮我研究过去 20 日异常放量能否预测中证500股票未来 5 日收益，控制行业、市值和短期反转后再验证。"],
  ["检验交易假设", "检验这个假设：换手率长期偏低的股票，未来 5 日收益更高。请先写出什么结果算否定。"],
  ["分析回测结果", "读取最近一次回测，解释为什么 IC 和扣费后的收益可能不一致。"],
  ["比较研究方案", "比较我最近两个因子版本：公式、IC、换手和回撤各有什么变化？"],
  ["继续上次研究", "列出最近的实验，从最有价值的一个继续研究。"],
];

export function Starters() {
  return (
    <div className="qe-starters">
      {STARTERS.map(([label, prompt]) => (
        <button key={label} type="button" onClick={() => fillComposer(prompt)}>{label}</button>
      ))}
    </div>
  );
}
