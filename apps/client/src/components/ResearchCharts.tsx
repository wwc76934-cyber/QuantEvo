import React, { useEffect, useRef } from "react";
import * as echarts from "echarts";
import type { ChartsPayload } from "../types/api";
import { CheckCircle2, Info, Loader2, TrendingUp } from "lucide-react";

function EChartBox({ option, height = 250 }: { option: echarts.EChartsOption; height?: number }) {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const chart = echarts.init(el, undefined, { renderer: "svg" });
    chart.setOption(option);
    const ro = new ResizeObserver(() => chart.resize());
    ro.observe(el);
    return () => {
      ro.disconnect();
      chart.dispose();
    };
  }, [option]);

  return <div ref={ref} style={{ width: "100%", height }} />;
}

interface ResearchChartsProps {
  charts: ChartsPayload;
  theme: "light" | "dark";
  canRecomputeNav?: boolean;
  navLoading?: boolean;
  navError?: string | null;
  onRecomputeNav?: () => void;
}

export function ResearchCharts({
  charts,
  theme,
  canRecomputeNav = false,
  navLoading = false,
  navError = null,
  onRecomputeNav,
}: ResearchChartsProps) {
  const isDark = theme === "dark";
  // Pure monochrome editorial palette matching Antigravity / Codex desktop aesthetic
  const textColor = isDark ? "#A1A1AA" : "#52525B";
  const gridLine = isDark ? "#272930" : "#ECECEF";
  const mainColor = isDark ? "#F4F4F5" : "#18181B";
  const chalColor = isDark ? "#71717A" : "#A1A1AA";
  const excessLineColor = isDark ? "#60A5FA" : "#2563EB";
  const negColor = isDark ? "#F87171" : "#DC2626";
  const posColor = isDark ? "#4ADE80" : "#15803D";
  const accentLine = isDark ? "#D4D4D8" : "#52525B";
  const tooltipBg = isDark ? "#18191D" : "#FFFFFF";
  const tooltipBorder = isDark ? "#3A3D46" : "#E4E4E7";

  const baseTooltip = {
    trigger: "axis" as const,
    backgroundColor: tooltipBg,
    borderColor: tooltipBorder,
    textStyle: { color: isDark ? "#F4F4F5" : "#09090B", fontSize: 12 },
  };

  const nav = charts.daily_nav;
  const hasAny = Boolean(nav || charts.period_ic || charts.incremental_controls || charts.risk_exposure || charts.cost_scenarios);

  if (!hasAny) {
    return (
      <div className="py-12 text-center" style={{ color: "var(--text-muted)" }}>
        <p className="text-[14px]">当前研究尚无可供绘制的已签名实证指标。</p>
        <p className="text-[12.5px] mt-1">完成主因子、反证实验或组合回测后，图表将自动呈现。</p>
      </div>
    );
  }

  return (
    <div className="space-y-7 pb-6">
      {/* 0. Genuine Daily NAV & Underwater Drawdown (TS-CSNet V2 local zero-cost recomputation) */}
      {nav ? (
        <section className="space-y-5">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <div className="flex items-center gap-2">
              <h4 className="text-[13.5px] font-semibold">策略累计净值与基准对比（1x 标准费率）</h4>
              {nav.summary.consistent_with_archive && (
                <span
                  className="inline-flex items-center gap-1 text-[11px] px-2 py-0.5 rounded-full"
                  style={{ border: "1px solid var(--border-subtle)", color: "var(--ok)", background: "var(--bg-surface)" }}
                >
                  <CheckCircle2 size={11} /> 与归档 1x 超额一致
                </span>
              )}
            </div>
            <span className="text-[11.5px] tabular-nums" style={{ color: "var(--text-muted)" }}>
              {nav.start_date} 至 {nav.end_date} · {nav.total_trading_days} 交易日
            </span>
          </div>

          <div
            className="grid grid-cols-2 sm:grid-cols-4 gap-3 py-2.5 px-3 rounded-lg"
            style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-subtle)" }}
          >
            {[
              ["策略终值 (1x)", nav.summary.final_nav.toFixed(3)],
              ["基准终值 (H00905)", nav.summary.final_bench_nav.toFixed(3)],
              ["策略最大回撤", `${(nav.summary.max_drawdown * 100).toFixed(2)}%`],
              ["超额最大回撤", `${(nav.summary.excess_max_drawdown * 100).toFixed(2)}%`],
            ].map(([lbl, val]) => (
              <div key={lbl}>
                <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>{lbl}</div>
                <div className="text-[14px] font-semibold tabular-nums mt-0.5">{val}</div>
              </div>
            ))}
          </div>

          <EChartBox
            height={240}
            option={{
              tooltip: {
                ...baseTooltip,
                valueFormatter: (v: unknown) => (typeof v === "number" ? v.toFixed(4) : "—"),
              },
              legend: { top: 0, left: 0, textStyle: { color: textColor, fontSize: 11.5 } },
              grid: { left: 46, right: 16, top: 34, bottom: 26 },
              xAxis: {
                type: "category",
                data: nav.series.dates,
                axisLabel: { color: textColor, fontSize: 10.5, formatter: (v: string) => v.slice(0, 7) },
                axisLine: { lineStyle: { color: gridLine } },
              },
              yAxis: {
                type: "value",
                scale: true,
                axisLabel: { color: textColor, fontSize: 11, formatter: (v: number) => v.toFixed(2) },
                splitLine: { lineStyle: { color: gridLine, type: "dashed" } },
              },
              series: [
                {
                  name: "双周 Top-50 策略 (1x)",
                  type: "line",
                  showSymbol: false,
                  lineStyle: { width: 2, color: mainColor },
                  itemStyle: { color: mainColor },
                  data: nav.series.nav,
                },
                {
                  name: "中证500全收益基准",
                  type: "line",
                  showSymbol: false,
                  lineStyle: { width: 1.5, type: "dashed", color: chalColor },
                  itemStyle: { color: chalColor },
                  data: nav.series.bench_nav,
                },
                {
                  name: "相对基准超额净值",
                  type: "line",
                  showSymbol: false,
                  lineStyle: { width: 1.6, color: excessLineColor },
                  itemStyle: { color: excessLineColor },
                  data: nav.series.excess_nav,
                },
              ],
            }}
          />

          <div className="pt-4" style={{ borderTop: "1px solid var(--border-subtle)" }}>
            <div className="flex items-baseline justify-between mb-2">
              <h4 className="text-[13.5px] font-semibold">动态回撤曲线（Underwater Drawdown）</h4>
              <span className="text-[11.5px] tabular-nums" style={{ color: "var(--text-muted)" }}>
                策略最深 {nav.summary.max_drawdown_date} · 超额最深 {nav.summary.excess_max_drawdown_date}
              </span>
            </div>
            <EChartBox
              height={185}
              option={{
                tooltip: {
                  ...baseTooltip,
                  valueFormatter: (v: unknown) => (typeof v === "number" ? `${(v * 100).toFixed(2)}%` : "—"),
                },
                legend: { top: 0, left: 0, textStyle: { color: textColor, fontSize: 11.5 } },
                grid: { left: 50, right: 16, top: 32, bottom: 26 },
                xAxis: {
                  type: "category",
                  data: nav.series.dates,
                  axisLabel: { color: textColor, fontSize: 10.5, formatter: (v: string) => v.slice(0, 7) },
                  axisLine: { lineStyle: { color: gridLine } },
                },
                yAxis: {
                  type: "value",
                  max: 0,
                  axisLabel: { color: textColor, fontSize: 10.5, formatter: (v: number) => `${(v * 100).toFixed(0)}%` },
                  splitLine: { lineStyle: { color: gridLine, type: "dashed" } },
                },
                series: [
                  {
                    name: "策略动态回撤",
                    type: "line",
                    showSymbol: false,
                    lineStyle: { width: 1.5, color: negColor },
                    itemStyle: { color: negColor },
                    areaStyle: { color: isDark ? "rgba(248,113,113,0.12)" : "rgba(220,38,38,0.08)" },
                    data: nav.series.drawdown,
                  },
                  {
                    name: "超额动态回撤",
                    type: "line",
                    showSymbol: false,
                    lineStyle: { width: 1.4, type: "dashed", color: accentLine },
                    itemStyle: { color: accentLine },
                    data: nav.series.excess_drawdown,
                  },
                ],
              }}
            />
          </div>
        </section>
      ) : (
        <section
          className="rounded-xl p-4 flex flex-wrap items-center justify-between gap-3"
          style={{ background: "var(--bg-surface)", border: "1px solid var(--border-subtle)" }}
        >
          <div className="flex items-start gap-2.5 min-w-0 flex-1">
            <Info size={15} className="shrink-0 mt-0.5" style={{ color: "var(--text-muted)" }} />
            <div className="text-[12.5px] leading-relaxed" style={{ color: "var(--text-secondary)" }}>
              <div>{charts.nav_notice}</div>
              {navError && <div className="mt-1" style={{ color: "var(--danger)" }}>{navError}</div>}
            </div>
          </div>
          {canRecomputeNav && onRecomputeNav && (
            <button
              type="button"
              disabled={navLoading}
              onClick={onRecomputeNav}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-[12px] font-medium cursor-pointer transition-opacity disabled:opacity-50 shrink-0"
              style={{ background: "var(--accent)", color: "var(--accent-fg)" }}
            >
              {navLoading ? <Loader2 size={13} className="animate-spin" /> : <TrendingUp size={13} />}
              <span>{navLoading ? "正在本地隔离复算 (~35s)…" : "本地复算逐日净值与回撤 (¥0.00)"}</span>
            </button>
          )}
        </section>
      )}

      {charts.period_ic && (
        <section className="pt-5" style={{ borderTop: "1px solid var(--border-subtle)" }}>
          <div className="flex items-baseline justify-between mb-2">
            <h4 className="text-[13.5px] font-semibold">分期与波动率状态 Rank IC</h4>
            <span className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
              单位：截面 Spearman Rank IC（中证500 2010–2025）
            </span>
          </div>
          <EChartBox
            height={235}
            option={{
              tooltip: {
                ...baseTooltip,
                valueFormatter: (v: unknown) => (typeof v === "number" ? v.toFixed(5) : "—"),
              },
              legend: { top: 0, right: 0, textStyle: { color: textColor, fontSize: 11.5 } },
              grid: { left: 48, right: 16, top: 34, bottom: 28 },
              xAxis: {
                type: "category",
                data: charts.period_ic.categories,
                axisLabel: { color: textColor, fontSize: 11, interval: 0 },
                axisLine: { lineStyle: { color: gridLine } },
              },
              yAxis: {
                type: "value",
                axisLabel: { color: textColor, fontSize: 11, formatter: (v: number) => v.toFixed(3) },
                splitLine: { lineStyle: { color: gridLine, type: "dashed" } },
              },
              series: [
                {
                  name: "主因子",
                  type: "bar",
                  barMaxWidth: 26,
                  itemStyle: { color: mainColor, borderRadius: [3, 3, 0, 0] },
                  data: charts.period_ic.main,
                },
                ...(charts.period_ic.challenge
                  ? [
                      {
                        name: "反证因子",
                        type: "bar" as const,
                        barMaxWidth: 26,
                        itemStyle: { color: chalColor, borderRadius: [3, 3, 0, 0] },
                        data: charts.period_ic.challenge,
                      },
                    ]
                  : []),
              ],
            }}
          />
        </section>
      )}

      {charts.cost_scenarios && (
        <section className="pt-5" style={{ borderTop: "1px solid var(--border-subtle)" }}>
          <div className="flex items-baseline justify-between mb-2">
            <h4 className="text-[13.5px] font-semibold">组合交易成本情景（年化超额收益）</h4>
            <span className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
              {charts.cost_scenarios.sample_period}
            </span>
          </div>
          <div
            className="grid grid-cols-4 gap-3 mb-3 py-2.5 px-3 rounded-lg"
            style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-subtle)" }}
          >
            {[
              ["信息比率 (IR)", charts.cost_scenarios.ir != null ? charts.cost_scenarios.ir.toFixed(3) : "—"],
              ["夏普比率", charts.cost_scenarios.sharpe != null ? charts.cost_scenarios.sharpe.toFixed(3) : "—"],
              ["年化单边换手", charts.cost_scenarios.turnover != null ? `${charts.cost_scenarios.turnover.toFixed(2)}x` : "—"],
              ["事后 Beta", charts.cost_scenarios.beta != null ? charts.cost_scenarios.beta.toFixed(3) : "—"],
            ].map(([lbl, val]) => (
              <div key={lbl}>
                <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>{lbl}</div>
                <div className="text-[14px] font-semibold tabular-nums mt-0.5">{val}</div>
              </div>
            ))}
          </div>
          <EChartBox
            height={210}
            option={{
              tooltip: {
                ...baseTooltip,
                valueFormatter: (v: unknown) => (typeof v === "number" ? `${(v * 100).toFixed(2)}%` : "—"),
              },
              grid: { left: 54, right: 20, top: 18, bottom: 28 },
              xAxis: {
                type: "category",
                data: charts.cost_scenarios.scenarios,
                axisLabel: { color: textColor, fontSize: 11.5 },
                axisLine: { lineStyle: { color: gridLine } },
              },
              yAxis: {
                type: "value",
                axisLabel: { color: textColor, fontSize: 11, formatter: (v: number) => `${(v * 100).toFixed(1)}%` },
                splitLine: { lineStyle: { color: gridLine, type: "dashed" } },
              },
              series: [
                {
                  name: "年化超额收益",
                  type: "bar",
                  barMaxWidth: 42,
                  data: charts.cost_scenarios.ann_excess.map((v) => ({
                    value: v,
                    itemStyle: { color: (v ?? 0) >= 0 ? posColor : negColor, borderRadius: (v ?? 0) >= 0 ? [3, 3, 0, 0] : [0, 0, 3, 3] },
                  })),
                },
              ],
            }}
          />
        </section>
      )}

      {charts.incremental_controls && (
        <section className="pt-5" style={{ borderTop: "1px solid var(--border-subtle)" }}>
          <div className="flex items-baseline justify-between mb-2">
            <h4 className="text-[13.5px] font-semibold">增量控制检验（残差 Rank IC 与 NW t 值）</h4>
            <span className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
              左轴 Rank IC · 右轴 NW t(10)
            </span>
          </div>
          <EChartBox
            height={235}
            option={{
              tooltip: baseTooltip,
              legend: { top: 0, left: 0, textStyle: { color: textColor, fontSize: 11.5 } },
              grid: { left: 48, right: 42, top: 38, bottom: 28 },
              xAxis: {
                type: "category",
                data: charts.incremental_controls.categories,
                axisLabel: { color: textColor, fontSize: 11, interval: 0 },
                axisLine: { lineStyle: { color: gridLine } },
              },
              yAxis: [
                {
                  type: "value",
                  axisLabel: { color: textColor, fontSize: 10.5, formatter: (v: number) => v.toFixed(3) },
                  splitLine: { lineStyle: { color: gridLine, type: "dashed" } },
                },
                {
                  type: "value",
                  axisLabel: { color: textColor, fontSize: 10.5 },
                  splitLine: { show: false },
                },
              ],
              series: [
                {
                  name: "主因子 IC",
                  type: "bar",
                  barMaxWidth: 28,
                  itemStyle: { color: mainColor, borderRadius: [3, 3, 0, 0] },
                  data: charts.incremental_controls.main_ic,
                },
                {
                  name: "主因子 NW t",
                  type: "line",
                  yAxisIndex: 1,
                  symbolSize: 7,
                  itemStyle: { color: accentLine },
                  lineStyle: { color: accentLine, width: 1.8 },
                  data: charts.incremental_controls.main_t,
                },
              ],
            }}
          />
        </section>
      )}

      {charts.risk_exposure && (
        <section className="pt-5" style={{ borderTop: "1px solid var(--border-subtle)" }}>
          <div className="flex items-baseline justify-between mb-2">
            <h4 className="text-[13.5px] font-semibold">风格风险暴露（与基准因子的秩相关性）</h4>
            <span className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
              范围 [-1, 1]
            </span>
          </div>
          <EChartBox
            height={220}
            option={{
              tooltip: {
                ...baseTooltip,
                valueFormatter: (v: unknown) => (typeof v === "number" ? v.toFixed(4) : "—"),
              },
              legend: { top: 0, right: 0, textStyle: { color: textColor, fontSize: 11.5 } },
              grid: { left: 86, right: 20, top: 28, bottom: 24 },
              xAxis: {
                type: "value",
                axisLabel: { color: textColor, fontSize: 11 },
                splitLine: { lineStyle: { color: gridLine, type: "dashed" } },
              },
              yAxis: {
                type: "category",
                data: charts.risk_exposure.labels,
                axisLabel: { color: textColor, fontSize: 11.5 },
                axisLine: { lineStyle: { color: gridLine } },
              },
              series: [
                {
                  name: "主因子",
                  type: "bar",
                  barMaxWidth: 14,
                  itemStyle: { color: mainColor },
                  data: charts.risk_exposure.main,
                },
                ...(charts.risk_exposure.challenge
                  ? [
                      {
                        name: "反证因子",
                        type: "bar" as const,
                        barMaxWidth: 14,
                        itemStyle: { color: chalColor },
                        data: charts.risk_exposure.challenge,
                      },
                    ]
                  : []),
              ],
            }}
          />
        </section>
      )}
    </div>
  );
}
