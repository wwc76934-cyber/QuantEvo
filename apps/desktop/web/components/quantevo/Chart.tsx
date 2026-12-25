"use client";

import { useEffect, useRef } from "react";

export type Line = { name: string; data: (number | null)[]; type?: "line" | "bar" };

/** ECharts with hover, zoom, legend, full screen (double click) and PNG export. Loaded on first use. */
export function Chart({ title, x, lines, height = 240, percent = false }: {
  title: string; x: string[]; lines: Line[]; height?: number; percent?: boolean;
}) {
  const box = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let chart: { setOption(o: unknown): void; resize(): void; dispose(): void } | undefined;
    let gone = false;
    const observer = new ResizeObserver(() => chart?.resize());
    void import("echarts").then((echarts) => {
      if (gone || !box.current) return;
      const css = getComputedStyle(document.documentElement);
      const ink = css.getPropertyValue("--text-muted").trim() || "#71717a";
      const grid = css.getPropertyValue("--border").trim() || "#e4e4e7";
      const fmt = (v: number) => (percent ? `${(v * 100).toFixed(1)}%` : String(Math.round(v * 1000) / 1000));
      chart = echarts.init(box.current, undefined, { renderer: "canvas" });
      chart.setOption({
        animation: false,
        color: ["#0f766e", "#a1a1aa", "#b45309", "#1e40af", "#9f1239"],
        textStyle: { fontFamily: css.getPropertyValue("--font-ui") || "Segoe UI, Microsoft YaHei" },
        grid: { left: 52, right: 12, top: 34, bottom: 46 },
        legend: { top: 0, right: 36, textStyle: { color: ink, fontSize: 12 }, itemWidth: 12, itemHeight: 8 },
        toolbox: { right: 0, top: -4, itemSize: 13, feature: { saveAsImage: { name: title, title: "导出图片" } } },
        tooltip: { trigger: "axis", valueFormatter: (v: number) => (v == null ? "—" : fmt(v)) },
        dataZoom: [{ type: "inside" }, { type: "slider", height: 14, bottom: 6, borderColor: grid, fillerColor: "rgba(120,120,128,0.14)", dataBackground: { lineStyle: { color: grid }, areaStyle: { color: grid } }, selectedDataBackground: { lineStyle: { color: ink }, areaStyle: { color: grid } }, handleStyle: { color: ink, borderColor: ink }, moveHandleSize: 0, textStyle: { color: ink }, showDetail: false }],
        xAxis: { type: "category", data: x, axisLabel: { color: ink }, axisLine: { lineStyle: { color: grid } } },
        yAxis: { type: "value", scale: true, axisLabel: { color: ink, formatter: fmt }, splitLine: { lineStyle: { color: grid } } },
        series: lines.map((l) => ({ name: l.name, type: l.type ?? "line", data: l.data, showSymbol: false, lineStyle: { width: 1.5 } })),
      });
      observer.observe(box.current);
    });
    return () => {
      gone = true;
      observer.disconnect();
      chart?.dispose();
    };
  }, [title, x, lines, percent]);

  return (
    <figure className="qe-chart">
      <figcaption>
        {title}
        <button type="button" onClick={() => void box.current?.parentElement?.requestFullscreen()}>全屏</button>
      </figcaption>
      <div ref={box} style={{ height }} />
    </figure>
  );
}
