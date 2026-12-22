import React, { useState } from "react";
import {
  AlertTriangle,
  BarChart3,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Code2,
  Copy,
  Download,
  FileText,
  FlaskConical,
  GitCompareArrows,
  GitFork,
  ListChecks,
  Maximize2,
  Minimize2,
  Printer,
  ShieldCheck,
  X,
  XCircle,
} from "lucide-react";
import type { RunDetail } from "../types/api";
import { StatusBadge } from "./BrandMark";
import { MarkdownView } from "./MarkdownView";
import { ResearchCharts } from "./ResearchCharts";

export type ArtifactTab = "overview" | "plan" | "experiments" | "charts" | "code" | "evidence" | "report";

interface ArtifactPanelProps {
  run: RunDetail;
  activeTab: ArtifactTab;
  onTabChange: (tab: ArtifactTab) => void;
  fullscreen: boolean;
  onToggleFullscreen: () => void;
  onClose: () => void;
  onExportMarkdown: () => void;
  onCloneDraft: (run: RunDetail) => void;
  onCompareRun?: (runId: string) => void;
  canRecomputeNav?: boolean;
  navLoading?: boolean;
  navError?: string | null;
  onRecomputeNav?: () => void;
  theme: "light" | "dark";
}

const TABS: { id: ArtifactTab; label: string; icon: React.ComponentType<{ size?: number }> }[] = [
  { id: "overview", label: "概览", icon: FileText },
  { id: "plan", label: "研究计划", icon: ListChecks },
  { id: "experiments", label: "实验", icon: FlaskConical },
  { id: "charts", label: "图表", icon: BarChart3 },
  { id: "code", label: "代码", icon: Code2 },
  { id: "evidence", label: "证据", icon: ShieldCheck },
  { id: "report", label: "报告", icon: FileText },
];

const PLAN_FIELD_LABELS: Record<string, string> = {
  hypothesis: "核心经济假设与竞争解释",
  signal: "主因子数学表达式",
  challenge: "反证对照表达式与检验目标",
  fields: "引用数据字段",
  history: "历史连续性口径",
  lookback: "回看窗口长度（交易日）",
  min_names: "最小截面有效股票数",
  target: "前瞻收益目标",
  timing: "时间端点与因果口径",
  sample: "样本池与交易过滤",
  missing: "缺失值与极值处理",
  order: "计算与截面标准化顺序",
  controls: "风险控制变量",
  degenerate: "退化截面处理",
  decision: "事前冻结的判定规则",
};

function fmtNum(v: number | null | undefined, digits = 4): string {
  if (typeof v !== "number" || Number.isNaN(v)) return "—";
  return v.toFixed(digits);
}

function fmtPct(v: number | null | undefined): string {
  if (typeof v !== "number" || Number.isNaN(v)) return "—";
  return `${v >= 0 ? "+" : ""}${(v * 100).toFixed(2)}%`;
}

export function ArtifactPanel({
  run,
  activeTab,
  onTabChange,
  fullscreen,
  onToggleFullscreen,
  onClose,
  onExportMarkdown,
  onCloneDraft,
  onCompareRun,
  canRecomputeNav = false,
  navLoading = false,
  navError = null,
  onRecomputeNav,
  theme,
}: ArtifactPanelProps) {
  const [selectedCodeId, setSelectedCodeId] = useState<string>(run.code_files[0]?.id || "");
  const [copiedCode, setCopiedCode] = useState(false);
  const [showRawJson, setShowRawJson] = useState(false);

  const activeCode = run.code_files.find((c) => c.id === selectedCodeId) || run.code_files[0] || null;
  const mainExp = run.experiments.find((e) => e.experiment === run.roles?.main) || run.experiments.find((e) => e.role === "main");
  const chalExp = run.experiments.find((e) => e.experiment === run.roles?.challenge) || run.experiments.find((e) => e.role === "challenge");
  const btExp = run.experiments.find((e) => e.experiment === run.roles?.bt) || run.experiments.find((e) => e.role === "bt" || e.name === "bt");

  const copyCode = () => {
    if (!activeCode) return;
    navigator.clipboard?.writeText(activeCode.content);
    setCopiedCode(true);
    setTimeout(() => setCopiedCode(false), 1600);
  };

  return (
    <div
      className="flex flex-col h-full min-w-0"
      style={{ background: "var(--bg-surface)", borderLeft: fullscreen ? "none" : "1px solid var(--border-subtle)" }}
    >
      {/* Header */}
      <div
        className="no-print flex items-center justify-between gap-2 px-4 py-2.5 shrink-0"
        style={{ borderBottom: "1px solid var(--border-subtle)" }}
      >
        <div className="flex items-center gap-2.5 min-w-0">
          <span className="font-semibold text-[13.5px] truncate">{run.title}</span>
          <StatusBadge status={run.status_info} compact />
        </div>
        <div className="flex items-center gap-1 shrink-0">
          {onCompareRun && (
            <button
              type="button"
              onClick={() => onCompareRun(run.id)}
              title="与其他研究进行指标与代码 Diff 对比"
              className="p-1.5 rounded-md cursor-pointer hover:bg-[var(--bg-hover)] transition-colors"
              style={{ color: "var(--text-secondary)" }}
            >
              <GitCompareArrows size={14} />
            </button>
          )}
          <button
            type="button"
            onClick={() => onCloneDraft(run)}
            title="基于此研究创建新的草稿"
            className="inline-flex items-center gap-1 p-1.5 2xl:px-2 2xl:py-1 rounded-md text-[12px] cursor-pointer hover:bg-[var(--bg-hover)] transition-colors"
            style={{ color: "var(--text-secondary)" }}
          >
            <GitFork size={13.5} />
            <span className="hidden 2xl:inline">衍生草稿</span>
          </button>
          <button
            type="button"
            onClick={onExportMarkdown}
            title="导出 Markdown 报告"
            className="p-1.5 rounded-md cursor-pointer hover:bg-[var(--bg-hover)]"
            style={{ color: "var(--text-secondary)" }}
          >
            <Download size={14} />
          </button>
          <button
            type="button"
            onClick={() => window.print()}
            title="打印或另存为 PDF"
            className="p-1.5 rounded-md cursor-pointer hover:bg-[var(--bg-hover)]"
            style={{ color: "var(--text-secondary)" }}
          >
            <Printer size={14} />
          </button>
          <button
            type="button"
            onClick={onToggleFullscreen}
            title={fullscreen ? "退出全屏阅读" : "全屏阅读"}
            className="p-1.5 rounded-md cursor-pointer hover:bg-[var(--bg-hover)]"
            style={{ color: "var(--text-secondary)" }}
          >
            {fullscreen ? <Minimize2 size={14} /> : <Maximize2 size={14} />}
          </button>
          <button
            type="button"
            onClick={onClose}
            title="关闭成果面板"
            className="p-1.5 rounded-md cursor-pointer hover:bg-[var(--bg-hover)]"
            style={{ color: "var(--text-secondary)" }}
          >
            <X size={15} />
          </button>
        </div>
      </div>

      {/* Tab Bar */}
      <div
        className="no-print flex items-center gap-0.5 px-3 overflow-x-auto shrink-0"
        style={{ borderBottom: "1px solid var(--border-subtle)", background: "var(--bg-canvas)" }}
      >
        {TABS.map(({ id, label }) => {
          const active = activeTab === id;
          return (
            <button
              key={id}
              type="button"
              onClick={() => onTabChange(id)}
              className="relative px-3 py-2 text-[12.5px] font-medium whitespace-nowrap cursor-pointer transition-colors"
              style={{ color: active ? "var(--accent)" : "var(--text-secondary)" }}
            >
              {label}
              {active && (
                <span
                  className="absolute left-2 right-2 bottom-0 h-[2px] rounded-full"
                  style={{ background: "var(--accent)" }}
                />
              )}
            </button>
          );
        })}
      </div>

      {/* Tab Content */}
      <div className="flex-1 overflow-y-auto px-5 py-5">
        {/* 1. OVERVIEW */}
        {activeTab === "overview" && (
          <div className="space-y-6 max-w-3xl">
            <div>
              <div className="text-[11.5px] font-medium uppercase tracking-wider mb-1.5" style={{ color: "var(--text-muted)" }}>
                研究问题
              </div>
              <p className="text-[14.5px] leading-relaxed font-medium">{run.question}</p>
              <p className="text-[12.5px] mt-2" style={{ color: "var(--text-secondary)" }}>
                {run.status_info.explanation}
              </p>
            </div>

            {/* Key Metrics Strip — calm horizontal grid, NO noisy box soup */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 py-4" style={{ borderTop: "1px solid var(--border-subtle)", borderBottom: "1px solid var(--border-subtle)" }}>
              {[
                { label: "主因子 Rank IC", value: fmtNum(run.key_metrics.mean_ic, 5), sub: run.key_metrics.nw_t10 != null ? `NW t = ${fmtNum(run.key_metrics.nw_t10, 2)}` : "—" },
                { label: "全控制残差 IC", value: fmtNum(run.key_metrics.full_ic, 5), sub: run.key_metrics.full_ctrl_t10 != null ? `NW t = ${fmtNum(run.key_metrics.full_ctrl_t10, 2)}` : "—" },
                { label: "1x 费后年化超额", value: fmtPct(run.key_metrics.excess_1x), sub: run.key_metrics.ir != null ? `IR = ${fmtNum(run.key_metrics.ir, 3)}` : "未回测" },
                { label: "年化单边换手", value: run.key_metrics.turnover != null ? `${fmtNum(run.key_metrics.turnover, 2)}x` : "—", sub: run.key_metrics.beta != null ? `Beta = ${fmtNum(run.key_metrics.beta, 3)}` : "—" },
              ].map((m) => (
                <div key={m.label}>
                  <div className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>{m.label}</div>
                  <div className="text-[17px] font-semibold tabular-nums mt-0.5">{m.value}</div>
                  <div className="text-[11.5px] tabular-nums" style={{ color: "var(--text-secondary)" }}>{m.sub}</div>
                </div>
              ))}
            </div>

            {/* Three-way validity separation (Section 13 #6) */}
            <div className="space-y-2">
              <div className="text-[12px] font-semibold" style={{ color: "var(--text-primary)" }}>
                因子有效性 · 策略盈利性 · 研究验收区分
              </div>
              <div className="grid grid-cols-3 gap-2.5 text-[12.5px]">
                {[
                  { label: "因子统计显著性", ok: run.validity_separation.factor_signal_valid, okTxt: "达到阈值", noTxt: "未达阈值" },
                  { label: "组合费后盈利性", ok: run.validity_separation.strategy_tradable_profitable, okTxt: "1x/2x 均为正", noTxt: "费后未盈利" },
                  { label: "研究独立审查", ok: run.validity_separation.research_audit_passed, okTxt: "全部通过", noTxt: "未通过/待复核" },
                ].map((x) => (
                  <div key={x.label} className="px-3 py-2 rounded-lg" style={{ background: "var(--bg-subtle)" }}>
                    <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>{x.label}</div>
                    <div className="font-medium mt-0.5 flex items-center gap-1.5" style={{ color: x.ok ? "var(--ok)" : "var(--text-secondary)" }}>
                      {x.ok ? <CheckCircle2 size={13} /> : <XCircle size={13} style={{ color: "var(--text-muted)" }} />}
                      {x.ok ? x.okTxt : x.noTxt}
                    </div>
                  </div>
                ))}
              </div>
              <p className="text-[12.5px]" style={{ color: "var(--text-secondary)" }}>
                {run.validity_separation.summary_note}
              </p>
            </div>

            {/* Main vs Challenge hypothesis summary */}
            {(mainExp || chalExp) && (
              <div className="space-y-3 pt-4" style={{ borderTop: "1px solid var(--border-subtle)" }}>
                <div className="text-[12px] font-semibold">主因子与反证设计</div>
                {mainExp && (
                  <div className="text-[13px]">
                    <span className="font-medium" style={{ color: "var(--accent)" }}>主因子 ({mainExp.experiment})：</span>
                    <span style={{ color: "var(--text-secondary)" }}>{mainExp.hypothesis || "已注册主信号"}</span>
                  </div>
                )}
                {chalExp && (
                  <div className="text-[13px]">
                    <span className="font-medium" style={{ color: "var(--text-primary)" }}>反证因子 ({chalExp.experiment})：</span>
                    <span style={{ color: "var(--text-secondary)" }}>{chalExp.hypothesis || "已注册反证对照"}</span>
                  </div>
                )}
              </div>
            )}

            {/* Failure / Veto reasons if any */}
            {run.evidence.failure_reasons.length > 0 && (
              <div
                className="p-3.5 rounded-lg space-y-1.5"
                style={{ background: "var(--danger-bg)", border: "1px solid var(--border-subtle)" }}
              >
                <div className="flex items-center gap-1.5 text-[12.5px] font-semibold" style={{ color: "var(--danger)" }}>
                  <AlertTriangle size={14} />
                  <span>未通过审查 / 失败与否决原因</span>
                </div>
                <ul className="list-disc pl-5 text-[12.5px] space-y-1" style={{ color: "var(--text-primary)" }}>
                  {run.evidence.failure_reasons.slice(0, 6).map((r, i) => (
                    <li key={i}>{r}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}

        {/* 2. PLAN */}
        {activeTab === "plan" && (
          <div className="space-y-5 max-w-3xl">
            <div className="flex items-center justify-between">
              <h3 className="text-[14px] font-semibold">事前冻结研究方案</h3>
              <span className="text-[12px]" style={{ color: "var(--text-muted)" }}>
                {run.preregistration?.preregistered_before_first_eval ? "已在首次计算前封存" : "未检测到事前封存标记"}
              </span>
            </div>

            {run.plan.structured ? (
              <div className="divide-y" style={{ borderColor: "var(--border-subtle)" }}>
                {Object.entries(run.plan.structured).map(([k, v]) => (
                  <div key={k} className="py-3 grid grid-cols-1 sm:grid-cols-12 gap-2" style={{ borderColor: "var(--border-subtle)" }}>
                    <div className="sm:col-span-4 text-[12.5px] font-medium" style={{ color: "var(--text-secondary)" }}>
                      {PLAN_FIELD_LABELS[k] || k}
                    </div>
                    <div className="sm:col-span-8 text-[13px] break-words">
                      {Array.isArray(v) ? v.join(", ") : String(v)}
                    </div>
                  </div>
                ))}
              </div>
            ) : run.plan.raw ? (
              <MarkdownView content={run.plan.raw} />
            ) : (
              <p className="text-[13px]" style={{ color: "var(--text-muted)" }}>该研究记录中未保存独立的事前方案文档。</p>
            )}

            {/* Actual Gate Checklist (NO fake percentage bar!) */}
            {run.evidence.gates.length > 0 && (
              <div className="pt-4" style={{ borderTop: "1px solid var(--border-subtle)" }}>
                <h4 className="text-[13px] font-semibold mb-2.5">联合筛选条件实测状态</h4>
                <div className="space-y-1.5">
                  {run.evidence.gates.map((g, idx) => (
                    <div key={idx} className="flex items-center justify-between gap-3 py-1.5 text-[12.5px]">
                      <span className="flex items-center gap-2">
                        {g.passed ? (
                          <CheckCircle2 size={14} style={{ color: "var(--ok)" }} />
                        ) : (
                          <XCircle size={14} style={{ color: "var(--danger)" }} />
                        )}
                        <span>{g.label}</span>
                      </span>
                      <span className="font-mono-code text-[11.5px]" style={{ color: "var(--text-muted)" }}>
                        {g.comparison}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* 3. EXPERIMENTS */}
        {activeTab === "experiments" && (
          <div className="space-y-6">
            <div>
              <h3 className="text-[14px] font-semibold mb-3">主因子与反证因子并排对比</h3>
              {mainExp || chalExp ? (
                <div className="overflow-x-auto">
                  <table className="w-full text-[13px] tabular-nums" style={{ borderCollapse: "collapse" }}>
                    <thead>
                      <tr style={{ borderBottom: "1px solid var(--border-strong)", color: "var(--text-secondary)" }}>
                        <th className="text-left py-2 pr-4 font-medium">核心指标</th>
                        <th className="text-right py-2 px-3 font-medium">主因子 ({mainExp?.experiment || "—"})</th>
                        <th className="text-right py-2 pl-3 font-medium">反证因子 ({chalExp?.experiment || "—"})</th>
                      </tr>
                    </thead>
                    <tbody>
                      {[
                        ["全期平均 Rank IC", "mean_ic", 5],
                        ["Newey-West t(10)", "nw_t10", 3],
                        ["前期 IC (2010–2016)", "early_ic", 5],
                        ["中期 IC (2017–2021)", "mid_ic", 5],
                        ["后期 IC (2022–2025)", "late_ic", 5],
                        ["部分控制残差 IC", "partial_ic", 5],
                        ["部分控制 NW t(10)", "partial_t", 3],
                        ["全控制增量残差 IC", "full_ic", 5],
                        ["全控制增量 NW t(10)", "full_ctrl_t10", 3],
                        ["低波市场 IC", "causal_low_vol_ic", 5],
                        ["高波市场 IC", "causal_high_vol_ic", 5],
                        ["隐含双周换手 (x)", "implied_turnover", 2],
                        ["有效交易日数", "days", 0],
                      ].map(([label, key, dec]) => (
                        <tr key={String(key)} style={{ borderBottom: "1px solid var(--border-subtle)" }}>
                          <td className="py-2 pr-4" style={{ color: "var(--text-secondary)" }}>{label}</td>
                          <td className="py-2 px-3 text-right font-medium">{fmtNum(mainExp?.metrics?.[String(key)], Number(dec))}</td>
                          <td className="py-2 pl-3 text-right">{fmtNum(chalExp?.metrics?.[String(key)], Number(dec))}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <p className="text-[13px]" style={{ color: "var(--text-muted)" }}>当前研究尚未完成主因子或反证实验计算。</p>
              )}
            </div>

            {btExp && (
              <div className="pt-4" style={{ borderTop: "1px solid var(--border-subtle)" }}>
                <h3 className="text-[14px] font-semibold mb-2.5">策略回测详情 ({btExp.experiment} · 双周 Top-50)</h3>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-[13px]">
                  {[
                    ["0x 毛年化超额", fmtPct(btExp.metrics?.excess_0x)],
                    ["1x 标准费后超额", fmtPct(btExp.metrics?.excess_1x)],
                    ["2x 压力费后超额", fmtPct(btExp.metrics?.excess_2x)],
                    ["组合年化收益", fmtPct(btExp.metrics?.ann_return)],
                    ["信息比率 IR", fmtNum(btExp.metrics?.ir, 3)],
                    ["夏普比率", fmtNum(btExp.metrics?.sharpe, 3)],
                    ["年化单边换手", btExp.metrics?.turnover != null ? `${fmtNum(btExp.metrics.turnover, 2)}x` : "—"],
                    ["事后 Beta", fmtNum(btExp.metrics?.beta, 3)],
                  ].map(([k, v]) => (
                    <div key={k} className="px-3 py-2 rounded-lg" style={{ background: "var(--bg-subtle)" }}>
                      <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>{k}</div>
                      <div className="font-semibold tabular-nums mt-0.5">{v}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="pt-4" style={{ borderTop: "1px solid var(--border-subtle)" }}>
              <h3 className="text-[14px] font-semibold mb-2.5">全部实验记录（{run.experiments.length} 项）</h3>
              <div className="space-y-2">
                {run.experiments.map((e) => (
                  <div
                    key={e.experiment}
                    className="p-3 rounded-lg text-[12.5px] flex flex-col gap-1"
                    style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-subtle)" }}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold font-mono-code">
                        {e.experiment} · {e.role || e.name}
                      </span>
                      <span className="text-[11.5px] tabular-nums" style={{ color: "var(--text-muted)" }}>
                        状态：{e.status} · 耗时：{e.seconds ? `${e.seconds.toFixed(1)}s` : "—"} · SHA：{(e.code || "").slice(0, 10)}
                      </span>
                    </div>
                    {e.hypothesis && <div style={{ color: "var(--text-secondary)" }}>{e.hypothesis}</div>}
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* 4. CHARTS */}
        {activeTab === "charts" && (
          <ResearchCharts
            charts={run.charts}
            theme={theme}
            canRecomputeNav={canRecomputeNav}
            navLoading={navLoading}
            navError={navError}
            onRecomputeNav={onRecomputeNav}
          />
        )}

        {/* 5. CODE */}
        {activeTab === "code" && (
          <div className="space-y-3">
            {run.code_files.length === 0 ? (
              <p className="text-[13px]" style={{ color: "var(--text-muted)" }}>当前研究尚未保存可查看的因子源码。</p>
            ) : (
              <>
                <div className="flex items-center justify-between gap-2 flex-wrap">
                  <div className="flex items-center gap-1.5 flex-wrap">
                    {run.code_files.map((cf) => {
                      const active = activeCode?.id === cf.id;
                      return (
                        <button
                          key={cf.id}
                          type="button"
                          onClick={() => setSelectedCodeId(cf.id)}
                          className="px-2.5 py-1 rounded-md text-[12px] font-medium cursor-pointer transition-colors"
                          style={{
                            background: active ? "var(--accent-soft)" : "var(--bg-subtle)",
                            color: active ? "var(--accent)" : "var(--text-secondary)",
                            border: active ? "1px solid var(--accent-border)" : "1px solid var(--border-subtle)",
                          }}
                        >
                          {cf.label}
                        </button>
                      );
                    })}
                  </div>
                  <button
                    type="button"
                    onClick={copyCode}
                    className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[12px] cursor-pointer hover:bg-[var(--bg-hover)]"
                    style={{ border: "1px solid var(--border-subtle)", color: "var(--text-secondary)" }}
                  >
                    {copiedCode ? <Check size={13} /> : <Copy size={13} />}
                    <span>{copiedCode ? "已复制" : "复制代码"}</span>
                  </button>
                </div>
                {activeCode && (
                  <div className="rounded-lg overflow-hidden" style={{ border: "1px solid var(--border-subtle)", background: "var(--bg-subtle)" }}>
                    <div
                      className="flex items-center justify-between px-3.5 py-1.5 text-[11.5px] font-mono-code"
                      style={{ borderBottom: "1px solid var(--border-subtle)", color: "var(--text-muted)" }}
                    >
                      <span>{activeCode.filename}</span>
                      {activeCode.sha256 && <span>SHA-256: {activeCode.sha256.slice(0, 16)}</span>}
                    </div>
                    <div className="overflow-x-auto p-3.5">
                      <table className="w-full font-mono-code text-[12.5px] leading-[1.65]" style={{ borderCollapse: "collapse" }}>
                        <tbody>
                          {activeCode.content.split("\n").map((line, i) => (
                            <tr key={i}>
                              <td
                                className="select-none pr-4 text-right align-top tabular-nums"
                                style={{ color: "var(--text-muted)", width: 34 }}
                              >
                                {i + 1}
                              </td>
                              <td className="whitespace-pre">{line || " "}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}
              </>
            )}
          </div>
        )}

        {/* 6. EVIDENCE */}
        {activeTab === "evidence" && (
          <div className="space-y-6 max-w-3xl">
            <div>
              <h3 className="text-[14px] font-semibold mb-3">独立核验与审查矩阵</h3>
              {run.evidence.checks.length === 0 ? (
                <p className="text-[13px]" style={{ color: "var(--text-muted)" }}>尚未运行完整独立核验流水线。</p>
              ) : (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  {run.evidence.checks.map((ck) => (
                    <div
                      key={ck.key}
                      className="flex items-center justify-between px-3 py-2 rounded-lg text-[13px]"
                      style={{ background: "var(--bg-subtle)" }}
                    >
                      <span>{ck.label}</span>
                      <span
                        className="inline-flex items-center gap-1 text-[12px] font-medium"
                        style={{ color: ck.passed ? "var(--ok)" : "var(--danger)" }}
                      >
                        {ck.passed ? <CheckCircle2 size={14} /> : <XCircle size={14} />}
                        {ck.passed ? "通过" : "未通过"}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {run.evidence.source_audit && (
              <div className="pt-4 space-y-2" style={{ borderTop: "1px solid var(--border-subtle)" }}>
                <h4 className="text-[13px] font-semibold">源审计结论</h4>
                <p className="text-[13px] leading-relaxed" style={{ color: "var(--text-secondary)" }}>
                  {String((run.evidence.source_audit as { reason?: string }).reason || "无附加说明")}
                </p>
              </div>
            )}

            <div className="pt-4 space-y-2" style={{ borderTop: "1px solid var(--border-subtle)" }}>
              <h4 className="text-[13px] font-semibold">研究成本与数据溯源</h4>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-[12.5px]">
                <div>
                  <div style={{ color: "var(--text-muted)" }}>研究调用费</div>
                  <div className="font-medium tabular-nums">¥{run.cost_breakdown.research_cny.toFixed(4)}</div>
                </div>
                <div>
                  <div style={{ color: "var(--text-muted)" }}>独立审查费</div>
                  <div className="font-medium tabular-nums">
                    ¥{(run.cost_breakdown.draft_cny + run.cost_breakdown.final_cny + run.cost_breakdown.reference_cny).toFixed(4)}
                  </div>
                </div>
                <div>
                  <div style={{ color: "var(--text-muted)" }}>总计费用</div>
                  <div className="font-semibold tabular-nums">¥{run.cost_breakdown.total_cny.toFixed(4)}</div>
                </div>
                <div>
                  <div style={{ color: "var(--text-muted)" }}>数据快照</div>
                  <div className="font-mono-code text-[11.5px]">{(run.panel_sha256 || "—").slice(0, 12)}</div>
                </div>
              </div>
            </div>

            {/* Collapsible Raw JSON */}
            <div className="pt-4" style={{ borderTop: "1px solid var(--border-subtle)" }}>
              <button
                type="button"
                onClick={() => setShowRawJson((v) => !v)}
                className="inline-flex items-center gap-1.5 text-[12.5px] font-medium cursor-pointer"
                style={{ color: "var(--text-secondary)" }}
              >
                {showRawJson ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                <span>查看原始审计 JSON（高级详情）</span>
              </button>
              {showRawJson && (
                <pre
                  className="mt-2 p-3 rounded-lg overflow-x-auto font-mono-code text-[11.5px] leading-relaxed max-h-[380px]"
                  style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-subtle)" }}
                >
                  {JSON.stringify(run.evidence.raw_audit_summary, null, 2)}
                </pre>
              )}
            </div>
          </div>
        )}

        {/* 7. REPORT */}
        {activeTab === "report" && (
          <div className="max-w-3xl mx-auto pb-8">
            {run.report_md ? (
              <>
                {run.report_is_draft && (
                  <div
                    className="mb-4 px-3.5 py-2.5 rounded-lg text-[12.5px]"
                    style={{ background: "var(--warn-bg)", color: "var(--warn)" }}
                  >
                    提示：该研究未完成终审正式报告，下方展示的是中止前生成的草稿版本（`raw.md`）。
                  </div>
                )}
                <MarkdownView content={run.report_md} />
              </>
            ) : (
              <div className="py-12 text-center space-y-2" style={{ color: "var(--text-muted)" }}>
                <p className="text-[14px]">该研究尚未生成完整报告文档。</p>
                <p className="text-[12.5px]">您可以切换到「实验」「图表」或「证据」标签页查看已完成的部分实证成果与中止原因。</p>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
