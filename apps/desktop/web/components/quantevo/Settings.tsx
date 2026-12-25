"use client";

import { useEffect, useState } from "react";
import { api } from "./api";

const FIELDS: [string, string, "text" | "number"][] = [
  ["base_url", "API 地址", "text"], ["model", "默认模型", "text"],
  ["price_input", "输入单价（元 / 百万 token）", "number"], ["price_output", "输出单价（元 / 百万 token）", "number"],
  ["max_output_tokens", "单次最大输出 token", "number"], ["context_window", "上下文长度", "number"],
  ["temperature", "温度", "number"], ["daily_cap_cny", "每日上限（元）", "number"],
  ["session_cap_cny", "单个会话上限（元）", "number"], ["data_dir", "行情数据目录（留空用默认）", "text"],
];

export function Settings() {
  const [data, setData] = useState<any>(null);
  const [form, setForm] = useState<Record<string, any>>({});
  const [budget, setBudget] = useState({ enabled: false, cap_cny: 0, per_run_default_cny: 1 });
  const [key, setKey] = useState("");
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);

  const apply = (d: any) => {
    setData(d);
    setForm(d.settings);
    setBudget({ enabled: d.usage.enabled, cap_cny: d.usage.cap_cny, per_run_default_cny: d.usage.per_run_default_cny });
  };
  const run = (p: Promise<unknown>, ok: string) => p.then(() => api("q/settings")).then((d) => { apply(d); setMessage({ ok: true, text: ok }); })
    .catch((e) => setMessage({ ok: false, text: e.message }));
  useEffect(() => { api("q/settings").then(apply).catch((e) => setMessage({ ok: false, text: e.message })); }, []);

  if (!data) return <div className="qe-page"><p className={message ? "qe-error" : "qe-muted"}>{message?.text ?? "正在读取设置…"}</p></div>;
  const u = data.usage;
  return (
    <div className="qe-page">
      <header><h2>模型、预算与数据</h2></header>
      <div className="qe-main qe-form">
        {message && <p role="status" className={message.ok ? "qe-ok" : "qe-error"}>{message.text}</p>}
        <section>
          <h3>费用</h3>
          <dl className="qe-tiles">
            {[["累计花费", `¥${u.spent_cny.toFixed(4)}`], ["今天", `¥${u.today_cny.toFixed(4)}`], ["剩余额度", `¥${u.remaining_cny.toFixed(2)}`],
              ["模型调用", String(u.calls)], ["输入 token", String(u.input_tokens)], ["输出 token", String(u.output_tokens)]]
              .map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}
          </dl>
          <label className="qe-check"><input type="checkbox" checked={budget.enabled} onChange={(e) => setBudget({ ...budget, enabled: e.target.checked })} />允许付费调用模型</label>
          <label>个人总预算（元）<input type="number" min={0} max={200} step={0.5} value={budget.cap_cny} onChange={(e) => setBudget({ ...budget, cap_cny: Number(e.target.value) })} /></label>
          <label>正式研究单次默认上限（元）<input type="number" min={0.1} max={1.5} step={0.1} value={budget.per_run_default_cny} onChange={(e) => setBudget({ ...budget, per_run_default_cny: Number(e.target.value) })} /></label>
          <button type="button" onClick={() => run(api("personal-budget", { method: "PATCH", body: budget }), "预算已保存")}>保存预算</button>
        </section>
        <section>
          <h3>API Key</h3>
          <p className="qe-muted">{data.has_key ? "已保存在 Windows 凭据管理器。" : "尚未配置。只存进 Windows 凭据管理器，不写入任何文件。"}</p>
          <input type="password" autoComplete="off" placeholder="粘贴 API Key" value={key} onChange={(e) => setKey(e.target.value)} />
          <div className="qe-actions">
            <button type="button" disabled={!key} onClick={() => run(api("q/key", { method: "PUT", body: { api_key: key } }).then(() => setKey("")), "API Key 已保存")}>保存</button>
            <button type="button" disabled={!data.has_key} onClick={() => run(api("q/key", { method: "PUT", body: { api_key: "" } }), "API Key 已删除")}>删除</button>
            <button type="button" onClick={() => api("q/test-connection", { method: "POST" })
              .then((r) => setMessage({ ok: true, text: `连接正常（免费接口）。${r.model_listed ? "默认模型可用。" : "模型列表里没有默认模型。"}` }))
              .catch((e) => setMessage({ ok: false, text: e.message }))}>测试连接（不收费）</button>
          </div>
        </section>
        <section>
          <h3>模型与数据</h3>
          {FIELDS.map(([name, label, type]) => (
            <label key={name}>{label}
              <input type={type} step="any" value={form[name] ?? ""} onChange={(e) => setForm({ ...form, [name]: type === "number" ? Number(e.target.value) : e.target.value })} />
            </label>
          ))}
          <p className="qe-muted">更换 API 地址会删除已保存的 Key。模型与上下文改动在重启应用后生效。</p>
          <button type="button" onClick={() => run(api("q/settings", { method: "PATCH", body: form }), "设置已保存")}>保存设置</button>
        </section>
        <section>
          <h3>本地数据</h3>
          <p>{data.dataset.name}：{data.dataset.available ? `可用，${data.dataset.securities} 只股票，${data.dataset.trading_days} 个交易日` : "未找到"}</p>
          <p className="qe-muted">{data.dataset.path} · 研究区间 {data.dataset.research_range} · {data.dataset.sealed}</p>
        </section>
      </div>
    </div>
  );
}
