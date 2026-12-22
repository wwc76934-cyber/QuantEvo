import React, { useEffect, useRef } from "react";
import * as echarts from "echarts";
import type { ChartsPayload } from "../types/api";
import { Info } from "lucide-react";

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

export function ResearchCharts({ charts, theme }: { charts: ChartsPayload; theme: "light" | "dark" }) {
  const isDark = theme === "dark";
  const textColor = isDark ? "#A8ABB2" : "#575550";
  const gridLine = isDark ? "#282C34" : "#EAE8E1";
  const mainColor = isDark ? "#44B5AD" : "#0F5C58";
  const chalColor = isDark ? "#7F94B0" : "#7A8999";
  const negColor = isDark ? "#D97575" : "#B04646";
  const posColor = isDark ? "#55BD93" : "#1D6B4F";
  const tooltipBg = isDark ? "#1F2228" : "#FFFFFF";
  const tooltipBorder = isDark ? "#383D47" : "#DDDAD1";

  const baseTooltip = {
    trigger: "axis" as const,
    backgroundColor: tooltipBg,
    borderColor: tooltipBorder,
    textStyle: { color: isDark ? "#EDEDEB" : "#191918", fontSize: 12 },
  };

  const hasAny = Boolean(charts.period_ic || charts.incremental_controls || charts.risk_exposure || charts.cost_scenarios);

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
      {charts.period_ic && (
        <section>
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
          <div className="grid grid-cols-4 gap-3 mb-3 py-2.5 px-3 rounded-lg" style={{ background: "var(--bg-subtle)" }}>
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
                  itemStyle: { color: isDark ? "#E0A64B" : "#945D14" },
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

      <div
        className="flex items-start gap-2.5 px-3.5 py-2.5 rounded-lg text-[12px]"
        style={{ background: "var(--bg-subtle)", color: "var(--text-secondary)", border: "1px solid var(--border-subtle)" }}
      >
        <Info size={14} className="shrink-0 mt-0.5" style={{ color: "var(--text-muted)" }} />
        <span>{charts.nav_notice}</span>
      </div>
    </div>
  );
}
