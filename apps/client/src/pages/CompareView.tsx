import React, { useEffect, useRef, useState } from "react";
import * as echarts from "echarts";
import { ArrowUpRight, Check, CheckCircle2, Copy, GitCompareArrows, Plus, X, XCircle } from "lucide-react";
import { api } from "../api/client";
import type { CompareResponse, RunSummary } from "../types/api";
import { StatusBadge } from "../components/BrandMark";

interface CompareViewProps {
  runs: RunSummary[];
  initialIds: string[];
  theme: "light" | "dark";
  onOpenRun: (runId: string) => void;
}

function fmtMetric(val: number | null, fmt: string): string {
  if (val == null || Number.isNaN(val)) return "—";
  if (fmt === "ic") return val.toFixed(5);
  if (fmt === "pct") return `${val >= 0 ? "+" : ""}${(val * 100).toFixed(2)}%`;
  if (fmt === "turn") return `${val.toFixed(2)}x`;
  if (fmt === "cny") return val < 0 ? `-¥${Math.abs(val).toFixed(4)}` : `¥${val.toFixed(4)}`;
  if (fmt === "sec") return `${Math.round(val)}s`;
  return val.toFixed(3);
}

function OverlayChart({
  data,
  theme,
}: {
  data: CompareResponse["period_overlay"];
  theme: "light" | "dark";
}) {
  const ref = useRef<HTMLDivElement>(null);
  const isDark = theme === "dark";

  useEffect(() => {
    const el = ref.current;
    if (!el || data.series.length === 0) return;
    const chart = echarts.init(el, undefined, { renderer: "svg" });
    const palette = isDark
      ? ["#F4F4F5", "#A1A1AA", "#60A5FA", "#F59E0B"]
      : ["#18181B", "#A1A1AA", "#2563EB", "#71717A"];
    const textColor = isDark ? "#A1A1AA" : "#52525B";
    const gridLine = isDark ? "#272930" : "#ECECEF";

    chart.setOption({
      tooltip: {
        trigger: "axis",
        backgroundColor: isDark ? "#18191D" : "#FFFFFF",
        borderColor: isDark ? "#3A3D46" : "#E4E4E7",
        textStyle: { color: isDark ? "#F4F4F5" : "#09090B", fontSize: 12 },
        valueFormatter: (v: unknown) => (typeof v === "number" ? v.toFixed(5) : "—"),
      },
      legend: { top: 0, left: 0, textStyle: { color: textColor, fontSize: 11.5 } },
      grid: { left: 48, right: 16, top: 36, bottom: 26 },
      xAxis: {
        type: "category",
        data: data.categories,
        axisLabel: { color: textColor, fontSize: 11, interval: 0 },
        axisLine: { lineStyle: { color: gridLine } },
      },
      yAxis: {
        type: "value",
        axisLabel: { color: textColor, fontSize: 11, formatter: (v: number) => v.toFixed(3) },
        splitLine: { lineStyle: { color: gridLine, type: "dashed" } },
      },
      series: data.series.map((s, idx) => ({
        name: s.label,
        type: "bar",
        barMaxWidth: 22,
        itemStyle: { color: palette[idx % palette.length], borderRadius: [3, 3, 0, 0] },
        data: s.values,
      })),
    });

    const ro = new ResizeObserver(() => chart.resize());
    ro.observe(el);
    return () => {
      ro.disconnect();
      chart.dispose();
    };
  }, [data, isDark]);

  return <div ref={ref} style={{ width: "100%", height: 240 }} />;
}

export function CompareView({ runs, initialIds, theme, onOpenRun }: CompareViewProps) {
  const isDark = theme === "dark";
  const [selectedIds, setSelectedIds] = useState<string[]>(() => {
    if (initialIds.length >= 2) return initialIds.slice(0, 4);
    const defaults = ["p05k:h1-e1", "p05o:trend-c"].filter((id) => runs.some((r) => r.id === id));
    if (defaults.length >= 2) return defaults;
    return runs.slice(0, 2).map((r) => r.id);
  });
  const [result, setResult] = useState<CompareResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [addCandidate, setAddCandidate] = useState("");
  const [copiedDiff, setCopiedDiff] = useState(false);

  // Sync if runs finish loading after mount
  useEffect(() => {
    if (selectedIds.length < 2 && runs.length >= 2) {
      const defaults = ["p05k:h1-e1", "p05o:trend-c"].filter((id) => runs.some((r) => r.id === id));
      setSelectedIds(defaults.length >= 2 ? defaults : runs.slice(0, 2).map((r) => r.id));
    }
  }, [runs, selectedIds.length]);

  useEffect(() => {
    if (initialIds.length >= 2) {
      setSelectedIds(initialIds.slice(0, 4));
    }
  }, [initialIds]);

  useEffect(() => {
    if (selectedIds.length < 2) {
      setResult(null);
      return;
    }
    let cancelled = false;
    setLoading(true);
    setError(null);
    api
      .compareRuns(selectedIds)
      .then((res) => {
        if (!cancelled) setResult(res);
      })
      .catch((err) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "对比加载失败");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [selectedIds]);

  const replaceSlot = (idx: number, nextId: string) => {
    if (!nextId || selectedIds.includes(nextId)) return;
    setSelectedIds((prev) => prev.map((id, i) => (i === idx ? nextId : id)));
  };

  const addRun = () => {
    if (!addCandidate || selectedIds.includes(addCandidate) || selectedIds.length >= 4) return;
    setSelectedIds((prev) => [...prev, addCandidate]);
    setAddCandidate("");
  };

  const removeSlot = (idx: number) => {
    if (selectedIds.length <= 2) return;
    setSelectedIds((prev) => prev.filter((_, i) => i !== idx));
  };

  const copyDiff = () => {
    if (!result?.code_diff) return;
    navigator.clipboard?.writeText(result.code_diff.unified_lines.join("\n"));
    setCopiedDiff(true);
    setTimeout(() => setCopiedDiff(false), 1600);
  };

  return (
    <div className="flex-1 overflow-y-auto px-6 py-7">
      <div className="mx-auto max-w-[1120px] space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <GitCompareArrows size={18} style={{ color: "var(--text-primary)" }} />
              <h1 className="text-[20px] font-semibold tracking-tight">研究版本对比与代码差异</h1>
            </div>
            <p className="text-[13px] mt-1" style={{ color: "var(--text-secondary)" }}>
              横向对比 2 至 4 项研究的核心统计量、交易成本、审计检查矩阵、分期 Rank IC 与主因子代码差异（零模型费用）。
            </p>
          </div>
        </div>

        {/* Selector Bar */}
        <div
          className="rounded-xl p-3.5 flex flex-wrap items-center gap-2.5"
          style={{ background: "var(--bg-surface)", border: "1px solid var(--border-subtle)" }}
        >
          {selectedIds.map((rid, idx) => (
            <div
              key={`${rid}-${idx}`}
              className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg"
              style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-subtle)" }}
            >
              <span className="text-[11px] font-semibold px-1.5 py-0.5 rounded" style={{ background: "var(--bg-surface)", color: "var(--text-secondary)" }}>
                {String.fromCharCode(65 + idx)}
              </span>
              <select
                aria-label={`选择对比研究 ${String.fromCharCode(65 + idx)}`}
                value={rid}
                onChange={(e) => replaceSlot(idx, e.target.value)}
                className="bg-transparent outline-none text-[12.5px] max-w-[230px] truncate cursor-pointer"
                style={{ color: "var(--text-primary)" }}
              >
                {runs.map((r) => (
                  <option key={r.id} value={r.id} disabled={r.id !== rid && selectedIds.includes(r.id)}>
                    {r.slug} ({r.stage.toUpperCase()}) · {r.title.slice(0, 18)}
                  </option>
                ))}
              </select>
              {selectedIds.length > 2 && (
                <button
                  type="button"
                  onClick={() => removeSlot(idx)}
                  title="移出对比"
                  className="p-0.5 rounded hover:bg-[var(--bg-hover)] cursor-pointer"
                  style={{ color: "var(--text-muted)" }}
                >
                  <X size={12} />
                </button>
              )}
            </div>
          ))}

          {selectedIds.length < 4 && (
            <div className="flex items-center gap-1.5">
              <select
                aria-label="新增对比研究"
                value={addCandidate}
                onChange={(e) => setAddCandidate(e.target.value)}
                className="px-2.5 py-1.5 rounded-lg text-[12.5px] outline-none cursor-pointer max-w-[200px]"
                style={{ background: "var(--bg-surface)", border: "1px solid var(--border-subtle)", color: "var(--text-secondary)" }}
              >
                <option value="">+ 添加第 {selectedIds.length + 1} 项对比…</option>
                {runs
                  .filter((r) => !selectedIds.includes(r.id))
                  .map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.slug} ({r.stage.toUpperCase()}) · {r.title.slice(0, 16)}
                    </option>
                  ))}
              </select>
              {addCandidate && (
                <button
                  type="button"
                  onClick={addRun}
                  className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-[12px] font-medium cursor-pointer"
                  style={{ background: "var(--accent)", color: "var(--accent-fg)" }}
                >
                  <Plus size={12.5} /> 加入
                </button>
              )}
            </div>
          )}
        </div>

        {error && (
          <div className="p-3 rounded-lg text-[13px]" style={{ background: "var(--danger-bg)", color: "var(--danger)" }}>
            {error}
          </div>
        )}

        {loading && !result && (
          <div className="py-12 text-center text-[13px]" style={{ color: "var(--text-muted)" }}>
            正在计算多版本指标与代码差异…
          </div>
        )}

        {result && (
          <>
            {/* Run Overview Strip */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {result.runs.map((r, idx) => (
                <div
                  key={r.id}
                  className="rounded-xl p-4 flex items-start justify-between gap-3"
                  style={{ background: "var(--bg-surface)", border: "1px solid var(--border-subtle)" }}
                >
                  <div className="min-w-0 space-y-1">
                    <div className="flex items-center gap-2">
                      <span
                        className="text-[11px] font-semibold px-1.5 py-0.5 rounded"
                        style={{ background: "var(--bg-subtle)", color: "var(--text-primary)" }}
                      >
                        {String.fromCharCode(65 + idx)}
                      </span>
                      <span className="font-semibold text-[13.5px] truncate">{r.title}</span>
                    </div>
                    <div className="text-[12px] font-mono-code" style={{ color: "var(--text-muted)" }}>
                      {r.slug} · {r.stage.toUpperCase()} · 方案 {r.harness || "—"} · 审查 {r.checks_passed}/{r.checks_total}
                    </div>
                    <div className="pt-1">
                      <StatusBadge status={r.status_info} compact />
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => onOpenRun(r.id)}
                    className="inline-flex items-center gap-1 text-[12px] px-2.5 py-1 rounded-lg cursor-pointer hover:bg-[var(--bg-hover)] shrink-0"
                    style={{ border: "1px solid var(--border-subtle)", color: "var(--text-secondary)" }}
                  >
                    打开 <ArrowUpRight size={12.5} />
                  </button>
                </div>
              ))}
            </div>

            {/* Metrics Table */}
            <section
              className="rounded-xl overflow-hidden"
              style={{ background: "var(--bg-surface)", border: "1px solid var(--border-subtle)" }}
            >
              <div className="px-4 py-3 text-[13.5px] font-semibold" style={{ borderBottom: "1px solid var(--border-subtle)" }}>
                核心实证指标与资源开销对比
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-[13px] tabular-nums" style={{ borderCollapse: "collapse" }}>
                  <thead>
                    <tr
                      className="text-left text-[12px]"
                      style={{ background: "var(--bg-subtle)", borderBottom: "1px solid var(--border-subtle)", color: "var(--text-secondary)" }}
                    >
                      <th className="py-2.5 px-4 font-medium">对比指标</th>
                      {result.runs.map((r, i) => (
                        <th key={r.id} className="py-2.5 px-3 text-right font-medium">
                          {String.fromCharCode(65 + i)} · {r.slug}
                        </th>
                      ))}
                      <th className="py-2.5 px-4 text-right font-medium">差值 (B − A)</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.metric_rows.map((row) => (
                      <tr key={row.key} style={{ borderBottom: "1px solid var(--border-subtle)" }}>
                        <td className="py-2.5 px-4" style={{ color: "var(--text-secondary)" }}>{row.label}</td>
                        {row.values.map((v, i) => (
                          <td key={i} className="py-2.5 px-3 text-right font-medium">
                            {fmtMetric(v, row.format)}
                          </td>
                        ))}
                        <td
                          className="py-2.5 px-4 text-right font-medium"
                          style={{
                            color:
                              row.delta_b_minus_a == null
                                ? "var(--text-muted)"
                                : (row.higher_better ? row.delta_b_minus_a > 0 : row.delta_b_minus_a < 0)
                                ? "var(--ok)"
                                : row.delta_b_minus_a === 0
                                ? "var(--text-muted)"
                                : "var(--danger)",
                          }}
                        >
                          {row.delta_b_minus_a != null
                            ? `${row.delta_b_minus_a > 0 ? "+" : ""}${fmtMetric(row.delta_b_minus_a, row.format).replace(/^\+/, "")}`
                            : "—"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>

            {/* Period IC Overlay */}
            {result.period_overlay.series.length > 0 && (
              <section
                className="rounded-xl p-4"
                style={{ background: "var(--bg-surface)", border: "1px solid var(--border-subtle)" }}
              >
                <div className="flex items-baseline justify-between mb-2">
                  <h3 className="text-[13.5px] font-semibold">分期与波动率状态 Rank IC 叠加对比</h3>
                  <span className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>中证500 2010–2025</span>
                </div>
                <OverlayChart data={result.period_overlay} theme={theme} />
              </section>
            )}

            {/* Audit Matrix */}
            {result.check_keys.length > 0 && (
              <section
                className="rounded-xl overflow-hidden"
                style={{ background: "var(--bg-surface)", border: "1px solid var(--border-subtle)" }}
              >
                <div className="px-4 py-3 text-[13.5px] font-semibold" style={{ borderBottom: "1px solid var(--border-subtle)" }}>
                  独立审计与复算门禁对照
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-[12.5px]" style={{ borderCollapse: "collapse" }}>
                    <thead>
                      <tr style={{ background: "var(--bg-subtle)", borderBottom: "1px solid var(--border-subtle)", color: "var(--text-secondary)" }}>
                        <th className="py-2 px-4 text-left font-medium">检查维度</th>
                        {result.runs.map((r, i) => (
                          <th key={r.id} className="py-2 px-3 text-center font-medium">
                            {String.fromCharCode(65 + i)} · {r.slug}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {result.check_keys.map((ck) => (
                        <tr key={ck.key} style={{ borderBottom: "1px solid var(--border-subtle)" }}>
                          <td className="py-2 px-4" style={{ color: "var(--text-secondary)" }}>{ck.label}</td>
                          {result.runs.map((r) => {
                            const val = r.checks[ck.key];
                            return (
                              <td key={r.id} className="py-2 px-3 text-center">
                                {val === true ? (
                                  <CheckCircle2 size={14} className="inline" style={{ color: "var(--ok)" }} />
                                ) : val === false ? (
                                  <XCircle size={14} className="inline" style={{ color: "var(--danger)" }} />
                                ) : (
                                  <span style={{ color: "var(--text-muted)" }}>—</span>
                                )}
                              </td>
                            );
                          })}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            )}

            {/* Unified Code Diff (A vs B) */}
            {result.code_diff && (
              <section
                className="rounded-xl overflow-hidden"
                style={{ background: "var(--bg-surface)", border: "1px solid var(--border-subtle)" }}
              >
                <div
                  className="flex flex-wrap items-center justify-between gap-2 px-4 py-3"
                  style={{ borderBottom: "1px solid var(--border-subtle)" }}
                >
                  <div className="flex items-center gap-3 text-[13px]">
                    <span className="font-semibold">主因子源码差异（A vs B）</span>
                    <span className="font-mono-code text-[12px]" style={{ color: "var(--text-muted)" }}>
                      {result.code_diff.left_file} → {result.code_diff.right_file}
                    </span>
                    {result.code_diff.identical ? (
                      <span className="text-[11.5px] px-2 py-0.5 rounded" style={{ background: "var(--bg-subtle)", color: "var(--text-secondary)" }}>
                        源码完全一致
                      </span>
                    ) : (
                      <span className="text-[12px] font-mono-code tabular-nums">
                        <span style={{ color: "var(--ok)" }}>+{result.code_diff.added_lines}</span>{" "}
                        <span style={{ color: "var(--danger)" }}>−{result.code_diff.removed_lines}</span>
                      </span>
                    )}
                  </div>
                  {!result.code_diff.identical && (
                    <button
                      type="button"
                      onClick={copyDiff}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-[12px] cursor-pointer hover:bg-[var(--bg-hover)]"
                      style={{ border: "1px solid var(--border-subtle)", color: "var(--text-secondary)" }}
                    >
                      {copiedDiff ? <Check size={12.5} /> : <Copy size={12.5} />}
                      <span>{copiedDiff ? "已复制 Diff" : "复制 Diff"}</span>
                    </button>
                  )}
                </div>

                <div className="overflow-x-auto max-h-[420px] font-mono-code text-[12px] leading-relaxed py-2">
                  {result.code_diff.identical ? (
                    <div className="px-4 py-6 text-center text-[12.5px]" style={{ color: "var(--text-muted)" }}>
                      两项研究的主因子代码逐字一致，无行级差异。
                    </div>
                  ) : (
                    result.code_diff.unified_lines.map((line, idx) => {
                      const isAdd = line.startsWith("+") && !line.startsWith("+++");
                      const isDel = line.startsWith("-") && !line.startsWith("---");
                      const isHunk = line.startsWith("@@");
                      return (
                        <div
                          key={idx}
                          className="px-4 whitespace-pre"
                          style={{
                            background: isAdd
                              ? isDark ? "rgba(74, 222, 128, 0.1)" : "rgba(22, 163, 74, 0.08)"
                              : isDel
                              ? isDark ? "rgba(248, 113, 113, 0.1)" : "rgba(220, 38, 38, 0.07)"
                              : isHunk
                              ? "var(--bg-subtle)"
                              : "transparent",
                            color: isAdd
                              ? "var(--ok)"
                              : isDel
                              ? "var(--danger)"
                              : isHunk
                              ? "var(--text-muted)"
                              : "var(--text-primary)",
                          }}
                        >
                          {line || " "}
                        </div>
                      );
                    })
                  )}
                </div>
              </section>
            )}
          </>
        )}
      </div>
    </div>
  );
}
