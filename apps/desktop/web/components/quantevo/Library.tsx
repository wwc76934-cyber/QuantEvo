"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { api, fillComposer, num, pct } from "./api";
import { Chart } from "./Chart";
import { ExperimentView } from "./Experiment";
import { MarkdownBody } from "../MarkdownBody";

const TABS = [["experiments", "实验与因子"], ["reports", "研究报告"], ["archives", "历史档案"], ["formal", "正式研究"]] as const;
type Tab = (typeof TABS)[number][0];

export function ExperimentList({ items, selected, picked, onSelect, onPick }: {
  items: any[]; selected: string; picked?: string[]; onSelect: (id: string) => void; onPick?: (id: string) => void;
}) {
  if (!items.length) return <p className="qe-empty">还没有实验。在对话里描述一个假设，结果会出现在这里。</p>;
  return (
    <ul className="qe-list">
      {items.map((e) => (
        <li key={e.id} className={e.id === selected ? "is-active" : ""}>
          {onPick && <input type="checkbox" aria-label="加入对比" checked={picked!.includes(e.id)} onChange={() => onPick(e.id)} />}
          <button type="button" onClick={() => onSelect(e.id)}>
            <span>{e.favorite ? "★ " : ""}{e.title}</span>
            <small>{e.kind === "backtest" ? `回测 · 超额 ${pct(e.summary.Ann_Excess)}` : `评估 · IC ${num(e.summary.mean_ic, 4)}`} · {e.id}</small>
          </button>
        </li>
      ))}
    </ul>
  );
}

function Compare({ ids }: { ids: string[] }) {
  const [items, setItems] = useState<any[]>([]);
  const [error, setError] = useState("");
  useEffect(() => { api("q/compare", { method: "POST", body: { ids } }).then((d) => setItems(d.experiments)).catch((e) => setError(e.message)); }, [ids]);
  const overlay = useMemo(() => {
    const curves = items.filter((e) => e.kind === "backtest");
    const evals = items.filter((e) => e.kind === "evaluation");
    const build = (list: any[], x: (e: any) => string[], y: (e: any) => number[]) => {
      if (list.length < 2) return null;
      const dates = [...new Set(list.flatMap(x))].sort();
      return { dates, lines: list.map((e) => { const at = new Map(x(e).map((d, i) => [d, y(e)[i]])); return { name: e.id, data: dates.map((d) => at.get(d) ?? null) }; }) };
    };
    return {
      nav: build(curves, (e) => e.result.curve.dates, (e) => e.result.curve.excess_nav),
      ic: build(evals, (e) => e.result.series.months, (e) => e.result.series.ic_cumulative),
    };
  }, [items]);
  if (error) return <p className="qe-error">{error}</p>;
  const keys = [["公式", (e: any) => e.formula], ["区间", (e: any) => e.result.period_label], ["假设", (e: any) => e.hypothesis || "—"],
    ["RankIC", (e: any) => num(e.result.metrics?.mean_ic, 4)], ["控制后 IC", (e: any) => num(e.result.metrics?.full_ic, 4)],
    ["年换手（估）", (e: any) => num(e.result.metrics?.implied_turnover ?? e.result.cost_scenarios?.["1x"]?.Ann_OneWay_Turnover, 1)],
    ["年化超额", (e: any) => pct(e.result.cost_scenarios?.["1x"]?.Ann_Excess)], ["最大回撤", (e: any) => pct(e.result.cost_scenarios?.["1x"]?.MaxDD)]] as const;
  return (
    <article className="qe-detail">
      <h3>实验对比</h3>
      <div className="qe-scroll"><table><thead><tr><th />{items.map((e) => <th key={e.id}>{e.id}</th>)}</tr></thead>
        <tbody>{keys.map(([label, get]) => <tr key={label}><td>{label}</td>{items.map((e) => <td key={e.id}>{get(e)}</td>)}</tr>)}</tbody></table></div>
      {overlay.nav && <Chart title="累计超额叠加" x={overlay.nav.dates} lines={overlay.nav.lines} />}
      {overlay.ic && <Chart title="累计 IC 叠加" x={overlay.ic.dates} lines={overlay.ic.lines} />}
    </article>
  );
}

function Archive({ id }: { id: string }) {
  const [d, setD] = useState<any>(null);
  const [error, setError] = useState("");
  const [computing, setComputing] = useState(false);
  const load = useCallback(() => api(`runs/${encodeURIComponent(id)}`).then(setD).catch((e) => setError(e.message)), [id]);
  useEffect(() => { setD(null); setError(""); void load(); }, [load]);
  const nav = d?.charts?.daily_nav;
  const lines = useMemo(() => nav ? [{ name: "策略", data: nav.series.nav }, { name: "中证500全收益", data: nav.series.bench_nav }, { name: "超额", data: nav.series.excess_nav }] : [], [nav]);
  const dd = useMemo(() => nav ? [{ name: "回撤", data: nav.series.drawdown }] : [], [nav]);
  if (error && !d) return <p className="qe-error">{error}</p>;
  if (!d) return <p className="qe-muted">正在读取档案…</p>;
  return (
    <article className="qe-detail">
      <h3>{d.title}</h3>
      <p className="qe-muted">{d.status_info?.label} · 历史档案，只读</p>
      <p>{d.question}</p>
      <div className="qe-actions">
        <button type="button" onClick={() => fillComposer(`读取历史研究 ${id}，解释结论和它的局限：`)}>在对话中追问</button>
        <button type="button" disabled={computing} onClick={() => {
          setComputing(true); setError("");
          api(`runs/${encodeURIComponent(id)}/nav`, { method: "POST", body: {} }).then(load).catch((e) => setError(e.message)).finally(() => setComputing(false));
        }}>{computing ? "正在本地复算…" : "复算净值曲线"}</button>
      </div>
      {error && <p className="qe-error">{error}</p>}
      {nav ? <><Chart title="逐日净值（本地复算）" x={nav.series.dates} lines={lines} /><Chart title="动态回撤" x={nav.series.dates} lines={dd} percent height={180} /></>
        : <p className="qe-muted">该档案没有逐日净值。复算需要 Docker 正在运行。</p>}
      {d.evidence?.checks?.length > 0 && <>
        <h4>证据检查</h4>
        <table><tbody>{d.evidence.checks.map((c: any, i: number) => <tr key={i}><td>{c.label ?? c.name}</td><td>{c.passed === true ? "通过" : c.passed === false ? "未通过" : String(c.status ?? c.value ?? "—")}</td></tr>)}</tbody></table>
      </>}
      {d.report_md && <><h4>研究报告</h4><MarkdownBody>{d.report_md}</MarkdownBody></>}
    </article>
  );
}

function Formal() {
  const [data, setData] = useState<{ drafts: any[]; jobs: any[] }>({ drafts: [], jobs: [] });
  const [error, setError] = useState("");
  const load = useCallback(() => {
    Promise.all([api("sessions"), api("runs?stage=personal")]).then(([s, r]) => setData({
      drafts: (s.sessions ?? []).filter((x: any) => x.kind === "draft"),
      jobs: (r.runs ?? []).filter((x: any) => String(x.id).startsWith("personal:")),
    })).catch((e) => setError(e.message));
  }, []);
  useEffect(() => { load(); const t = setInterval(load, 4000); return () => clearInterval(t); }, [load]);
  const act = (p: Promise<unknown>) => { setError(""); p.then(load).catch((e) => setError(e.message)); };
  return (
    <article className="qe-detail">
      <h3>正式研究</h3>
      <p className="qe-muted">付费的自主研究引擎，需要 Docker 和个人预算。暂停在当前步骤完成后生效。</p>
      {error && <p className="qe-error">{error}</p>}
      <h4>待确认的草稿</h4>
      {!data.drafts.length && <p className="qe-empty">没有草稿。</p>}
      {data.drafts.map((s) => (
        <div key={s.id} className="qe-row">
          <span>{s.question}<small> · 上限 ¥{s.budget_cny}</small></span>
          <button type="button" onClick={() => window.confirm(`这会真实调用付费模型，本次上限 ¥${s.budget_cny}。确认启动？`) &&
            act(api("research", { method: "POST", body: { question: s.question, budget_cny: s.budget_cny, launch_mode: "live", session_id: s.id, confirm_budget_awareness: true } }))}>确认启动</button>
          <button type="button" onClick={() => act(api(`sessions/${s.id}`, { method: "DELETE" }))}>删除</button>
        </div>
      ))}
      <h4>任务</h4>
      {!data.jobs.length && <p className="qe-empty">还没有运行过正式研究。</p>}
      {data.jobs.map((j) => (
        <div key={j.id} className="qe-row">
          <span>{j.title}<small> · {j.status_info?.label}</small></span>
          <button type="button" onClick={() => act(api(`runs/${encodeURIComponent(j.id)}/pause`, { method: "POST" }))}>暂停</button>
          <button type="button" onClick={() => act(api(`runs/${encodeURIComponent(j.id)}/resume`, { method: "POST" }))}>恢复</button>
        </div>
      ))}
    </article>
  );
}

export function Library() {
  const [tab, setTab] = useState<Tab>("experiments");
  const [query, setQuery] = useState("");
  const [items, setItems] = useState<any[]>([]);
  const [selected, setSelected] = useState("");
  const [picked, setPicked] = useState<string[]>([]);
  const [comparing, setComparing] = useState<string[] | null>(null);
  const [report, setReport] = useState<any>(null);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    if (tab === "formal") return;
    const q = encodeURIComponent(query);
    const path = tab === "experiments" ? `q/experiments?query=${q}` : tab === "reports" ? "q/reports" : `runs?query=${q}`;
    api(path).then((d) => {
      const list = d.experiments ?? d.reports ?? d.runs ?? [];
      setItems(tab === "reports" ? list.filter((r: any) => r.title.includes(query)) : list);
      setError("");
    }).catch((e) => setError(e.message));
  }, [tab, query]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { setSelected(""); setItems([]); setReport(null); setComparing(null); }, [tab]);
  useEffect(() => { if (tab === "reports" && selected) api(`q/reports/${selected}`).then(setReport).catch((e) => setError(e.message)); }, [tab, selected]);

  return (
    <div className="qe-page">
      <header>
        <h2>研究库</h2>
        <nav>{TABS.map(([key, label]) => <button key={key} type="button" className={tab === key ? "is-active" : ""} onClick={() => setTab(key)}>{label}</button>)}</nav>
      </header>
      {error && <p className="qe-error">{error}</p>}
      {tab === "formal" ? <div className="qe-main"><Formal /></div> : (
        <div className="qe-split">
          <aside>
            <input type="search" placeholder="搜索" value={query} onChange={(e) => setQuery(e.target.value)} />
            {tab === "experiments" && <>
              <button type="button" className="qe-wide" disabled={picked.length < 2} onClick={() => setComparing([...picked])}>对比所选（{picked.length}/4）</button>
              <ExperimentList items={items} selected={selected} picked={picked} onSelect={(id) => { setComparing(null); setSelected(id); }}
                onPick={(id) => setPicked((p) => p.includes(id) ? p.filter((x) => x !== id) : [...p, id].slice(-4))} />
            </>}
            {tab !== "experiments" && (
              <ul className="qe-list">
                {items.map((r) => <li key={r.id} className={r.id === selected ? "is-active" : ""}>
                  <button type="button" onClick={() => setSelected(r.id)}><span>{r.title}</span><small>{r.status_info?.label ?? r.created?.slice(0, 10)}</small></button>
                </li>)}
                {!items.length && <li className="qe-empty">没有内容。</li>}
              </ul>
            )}
          </aside>
          <div className="qe-main">
            {comparing ? <Compare ids={comparing} />
              : tab === "experiments" && selected ? <ExperimentView id={selected} onChanged={load} />
              : tab === "archives" && selected ? <Archive id={selected} />
              : tab === "reports" && report ? (
                <article className="qe-detail">
                  <div className="qe-actions">
                    <a href={`/api/quant/q/reports/${report.id}/export?format=md`} download>Markdown</a>
                    <a href={`/api/quant/q/reports/${report.id}/export?format=html`} download>HTML</a>
                    <button type="button" onClick={() => window.print()}>打印 / PDF</button>
                  </div>
                  <h3>{report.title}</h3>
                  <MarkdownBody>{report.markdown}</MarkdownBody>
                </article>
              ) : <p className="qe-empty">选择左侧一项查看。</p>}
          </div>
        </div>
      )}
    </div>
  );
}
