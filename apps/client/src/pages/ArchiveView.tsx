import React, { useMemo, useState } from "react";
import { ArrowUpRight, Search, X } from "lucide-react";
import type { RunSummary } from "../types/api";
import { StatusBadge } from "../components/BrandMark";

interface ArchiveViewProps {
  runs: RunSummary[];
  onOpenRun: (runId: string) => void;
}

const STATUS_FILTERS = [
  { code: "", label: "全部档案" },
  { code: "validated_rejected", label: "研究通过 · 拒绝假设" },
  { code: "audit_vetoed", label: "被审计否决" },
  { code: "review_failed", label: "审查未过" },
  { code: "computed_pending_review", label: "计算完成 · 待复核" },
  { code: "report_failed_exhausted", label: "报告未通过" },
  { code: "budget_interrupted", label: "中途/预算中断" },
];

export function ArchiveView({ runs, onOpenRun }: ArchiveViewProps) {
  const [query, setQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState("");

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return runs.filter((r) => {
      if (statusFilter && r.status_info.code !== statusFilter) return false;
      if (q) {
        const hay = `${r.title} ${r.slug} ${r.question} ${r.status_info.label}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [runs, query, statusFilter]);

  return (
    <div className="flex-1 overflow-y-auto px-6 py-7">
      <div className="mx-auto max-w-[1080px] space-y-5">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="text-[20px] font-semibold tracking-tight">历史研究档案</h1>
            <p className="text-[13px] mt-1" style={{ color: "var(--text-secondary)" }}>
              直接读取仓库中真实的脱敏研究档案（共 {runs.length} 项），完整保留通过、假设被拒绝、审计否决与中途失败状态。
            </p>
          </div>
          <div
            className="flex items-center gap-2 px-3 py-1.5 rounded-lg w-full sm:w-72"
            style={{ background: "var(--bg-surface)", border: "1px solid var(--border-strong)" }}
          >
            <Search size={14} style={{ color: "var(--text-muted)" }} />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="按研究问题、编号或状态搜索…"
              className="w-full bg-transparent outline-none text-[13px]"
              style={{ color: "var(--text-primary)" }}
            />
            {query && (
              <button type="button" onClick={() => setQuery("")} className="cursor-pointer" style={{ color: "var(--text-muted)" }}>
                <X size={13} />
              </button>
            )}
          </div>
        </div>

        {/* Status Filter Pills */}
        <div className="flex flex-wrap gap-1.5">
          {STATUS_FILTERS.map((f) => {
            const active = statusFilter === f.code;
            return (
              <button
                key={f.code || "all"}
                type="button"
                onClick={() => setStatusFilter(f.code)}
                className="px-3 py-1 rounded-full text-[12px] font-medium cursor-pointer transition-colors"
                style={{
                  background: active ? "var(--accent-soft)" : "var(--bg-surface)",
                  color: active ? "var(--accent)" : "var(--text-secondary)",
                  border: active ? "1px solid var(--accent-border)" : "1px solid var(--border-subtle)",
                }}
              >
                {f.label}
              </button>
            );
          })}
        </div>

        {/* Clean Scannable Table (Zero card soup!) */}
        <div
          className="rounded-xl overflow-hidden"
          style={{ background: "var(--bg-surface)", border: "1px solid var(--border-subtle)" }}
        >
          <div className="overflow-x-auto">
            <table className="w-full text-[13px]" style={{ borderCollapse: "collapse" }}>
              <thead>
                <tr
                  className="text-left text-[12px]"
                  style={{ background: "var(--bg-subtle)", borderBottom: "1px solid var(--border-subtle)", color: "var(--text-secondary)" }}
                >
                  <th className="py-2.5 px-4 font-medium">研究主题与问题</th>
                  <th className="py-2.5 px-3 font-medium whitespace-nowrap">真实状态</th>
                  <th className="py-2.5 px-3 font-medium text-right whitespace-nowrap">主因子 IC</th>
                  <th className="py-2.5 px-3 font-medium text-right whitespace-nowrap">1x 年化超额</th>
                  <th className="py-2.5 px-3 font-medium text-right whitespace-nowrap">费用</th>
                  <th className="py-2.5 px-4 font-medium text-right whitespace-nowrap">操作</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((r) => (
                  <tr
                    key={r.id}
                    onClick={() => onOpenRun(r.id)}
                    className="cursor-pointer transition-colors hover:bg-[var(--bg-subtle)]"
                    style={{ borderBottom: "1px solid var(--border-subtle)" }}
                  >
                    <td className="py-3 px-4 max-w-[420px]">
                      <div className="flex items-center gap-2">
                        <span className="font-medium truncate" style={{ color: "var(--text-primary)" }}>{r.title}</span>
                        {r.featured && (
                          <span
                            className="text-[10.5px] px-1.5 py-0.5 rounded font-medium shrink-0"
                            style={{ background: "var(--accent-soft)", color: "var(--accent)" }}
                          >
                            重点样本
                          </span>
                        )}
                      </div>
                      <div className="text-[12px] truncate mt-0.5" style={{ color: "var(--text-muted)" }}>
                        <span className="font-mono-code mr-1.5">{r.slug}</span>
                        {r.question}
                      </div>
                    </td>
                    <td className="py-3 px-3 whitespace-nowrap">
                      <StatusBadge status={r.status_info} compact />
                    </td>
                    <td className="py-3 px-3 text-right tabular-nums whitespace-nowrap">
                      {r.key_metrics.mean_ic != null ? r.key_metrics.mean_ic.toFixed(4) : "—"}
                    </td>
                    <td className="py-3 px-3 text-right tabular-nums whitespace-nowrap">
                      {r.key_metrics.excess_1x != null ? `${(r.key_metrics.excess_1x * 100).toFixed(2)}%` : "—"}
                    </td>
                    <td className="py-3 px-3 text-right tabular-nums whitespace-nowrap" style={{ color: "var(--text-secondary)" }}>
                      ¥{r.cost_cny.toFixed(3)}
                    </td>
                    <td className="py-3 px-4 text-right whitespace-nowrap">
                      <span className="inline-flex items-center gap-1 text-[12.5px] font-medium" style={{ color: "var(--accent)" }}>
                        打开 <ArrowUpRight size={13} />
                      </span>
                    </td>
                  </tr>
                ))}
                {filtered.length === 0 && (
                  <tr>
                    <td colSpan={6} className="py-10 text-center text-[13px]" style={{ color: "var(--text-muted)" }}>
                      没有符合当前筛选条件的历史研究档案。
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
