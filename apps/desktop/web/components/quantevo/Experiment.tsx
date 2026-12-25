"use client";

import { useEffect, useMemo, useState } from "react";
import { api, fillComposer, num, pct } from "./api";
import { Chart } from "./Chart";

type Tile = [string, string];

function Tiles({ items }: { items: Tile[] }) {
  return <dl className="qe-tiles">{items.map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>;
}

function Evaluation({ result }: { result: any }) {
  const m = result.metrics;
  const s = result.series;
  const icLines = useMemo(() => [{ name: "月均 RankIC", data: s.ic_monthly, type: "bar" as const }], [s]);
  const cumLines = useMemo(() => [{ name: "累计月均 IC", data: s.ic_cumulative }], [s]);
  const groupLines = useMemo(() => Object.entries(s.group_nav as Record<string, number[]>).map(([name, data]) => ({ name, data })), [s]);
  const spread = useMemo(() => [{ name: "G5 − G1（毛收益）", data: s.long_short_nav }], [s]);
  return (
    <>
      <Tiles items={[
        ["RankIC", num(m.mean_ic, 4)], ["NW t 值", num(m.nw_t10, 2)], ["ICIR（年化）", num(m.icir, 2)],
        ["控制后 IC", num(m.full_ic, 4)], ["控制后 t", num(m.full_ctrl_t10, 2)], ["覆盖率", pct(m.coverage, 1)],
        ["年换手（估）", num(m.implied_turnover, 1)], ["IC 为正占比", pct(m.positive_ic_ratio, 1)], ["有效天数", String(m.days)],
      ]} />
      <Chart title="IC 时间序列" x={s.months} lines={icLines} />
      <Chart title="累计 IC" x={s.months} lines={cumLines} />
      <Chart title="分组净值（G5 为因子值最高组）" x={s.group_dates} lines={groupLines} />
      <Chart title="多空净值" x={s.group_dates} lines={spread} />
      <h4>因子衰减</h4>
      <table><thead><tr><th>持有天数</th>{result.decay.map((d: any) => <th key={d.horizon}>{d.horizon}</th>)}</tr></thead>
        <tbody><tr><td>RankIC</td>{result.decay.map((d: any) => <td key={d.horizon}>{num(d.rank_ic, 4)}</td>)}</tr></tbody></table>
      <h4>风格相关与分年度</h4>
      <table><tbody>
        {([["5 日收益", "corr_ret5"], ["波动率", "corr_vol10"], ["低换手", "corr_low_turn60"], ["动量", "corr_mom_230_20"], ["市值", "corr_log_float_mv"], ["市场 Beta", "corr_rolling_beta60"]] as const)
          .map(([label, key]) => <tr key={key}><td>{label}</td><td>{num(m[key])}</td></tr>)}
      </tbody></table>
      <table><thead><tr><th>年份</th><th>RankIC</th><th>t 值</th></tr></thead><tbody>
        {Object.entries(m.subperiods as Record<string, any>).map(([year, v]) => <tr key={year}><td>{year}</td><td>{num(v.mean_ic, 4)}</td><td>{num(v.nw_t10, 2)}</td></tr>)}
      </tbody></table>
    </>
  );
}

function Backtest({ result }: { result: any }) {
  const c = result.curve;
  const one = result.cost_scenarios["1x"];
  const nav = useMemo(() => [{ name: "策略", data: c.nav }, { name: "基准", data: c.bench_nav }], [c]);
  const excess = useMemo(() => [{ name: "累计超额", data: c.excess_nav }], [c]);
  const drawdown = useMemo(() => [{ name: "回撤", data: c.drawdown }], [c]);
  return (
    <>
      <Tiles items={[
        ["年化收益", pct(one.Ann_Return)], ["年化超额", pct(one.Ann_Excess)], ["信息比率", num(one.IR, 2)],
        ["最大回撤", pct(one.MaxDD)], ["年化波动", pct(one.Ann_Vol)], ["Beta", num(one.ExPost_Beta, 2)],
        ["单边换手/年", num(one.Ann_OneWay_Turnover, 1)], ["Sharpe", num(one.Sharpe, 2)], ["跟踪误差", pct(one.Tracking_Error)],
      ]} />
      <p className="qe-muted">{result.strategy} · 基准 {result.benchmark} · {c.start} 至 {c.end}</p>
      <Chart title="累计净值" x={c.dates} lines={nav} />
      <Chart title="累计超额" x={c.dates} lines={excess} />
      <Chart title="动态回撤" x={c.dates} lines={drawdown} percent height={180} />
      <h4>交易成本敏感性</h4>
      <table><thead><tr><th>费率</th><th>年化收益</th><th>年化超额</th><th>IR</th></tr></thead><tbody>
        {Object.entries(result.cost_scenarios as Record<string, any>).map(([k, v]) =>
          <tr key={k}><td>{k === "0x" ? "费前" : k}</td><td>{pct(v.Ann_Return)}</td><td>{pct(v.Ann_Excess)}</td><td>{num(v.IR, 2)}</td></tr>)}
      </tbody></table>
      {result.yearly_table?.length > 0 && <>
        <h4>年度表现</h4>
        <table><thead><tr>{Object.keys(result.yearly_table[0]).map((k) => <th key={k}>{k}</th>)}</tr></thead><tbody>
          {result.yearly_table.map((row: any, i: number) => <tr key={i}>{Object.entries(row).map(([k, v]: [string, any]) =>
            <td key={k}>{typeof v === "number" && !/year|年/i.test(k) ? num(v) : String(v)}</td>)}</tr>)}
        </tbody></table>
      </>}
    </>
  );
}

export function ExperimentView({ id, onChanged }: { id: string; onChanged?: () => void }) {
  const [item, setItem] = useState<any>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    setItem(null);
    setError("");
    api(`q/experiments/${id}`).then(setItem).catch((e) => setError(e.message));
  }, [id]);

  if (error) return <p className="qe-error">{error}</p>;
  if (!item) return <p className="qe-muted">正在读取实验…</p>;
  return (
    <article className="qe-detail">
      <h3>{item.title}</h3>
      <p className="qe-muted">{item.result.period_label} · {item.created.slice(0, 10)}{item.parent_id ? ` · 改自 ${item.parent_id}` : ""}</p>
      {item.hypothesis && <p><b>假设</b>　{item.hypothesis}</p>}
      <pre className="qe-formula">{item.formula}</pre>
      <div className="qe-actions">
        <button type="button" onClick={() => fillComposer(`基于实验 ${item.id}（${item.formula}）继续研究：`)}>在对话中继续</button>
        <button type="button" onClick={() => api(`q/experiments/${id}/favorite`, { method: "POST" }).then((next) => { setItem(next); onChanged?.(); })}>{item.favorite ? "取消收藏" : "收藏"}</button>
        {["md", "html", "csv", "json", "py"].map((f) => <a key={f} href={`/api/quant/q/experiments/${id}/export?format=${f}`} download>{f.toUpperCase()}</a>)}
      </div>
      {item.kind === "backtest" ? <Backtest result={item.result} /> : <Evaluation result={item.result} />}
      <h4>限制</h4>
      <ul className="qe-muted">{item.result.notes.map((n: string) => <li key={n}>{n}</li>)}</ul>
    </article>
  );
}
