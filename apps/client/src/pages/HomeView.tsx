import React, { useEffect, useRef } from "react";
import { ArrowUp, ArrowUpRight, Paperclip, Sparkles } from "lucide-react";
import type { Capabilities, RunSummary } from "../types/api";
import { BrandMark, StatusBadge } from "../components/BrandMark";

const EXAMPLE_PROMPTS = [
  "中证500中成交量突然放大但价格没有明显上涨的股票，未来一周是否存在超额收益？",
  "过去一个月波动率较低的股票，是否具有更加稳定的风险调整后收益？",
  "股票连续上涨与间断上涨，对未来短期收益的预测能力是否存在差异？",
  "请研究成交金额变化与短期反转效应之间的关系。",
];

interface HomeViewProps {
  draftText: string;
  onDraftChange: (v: string) => void;
  mode: string;
  onModeChange: (v: string) => void;
  harness: string;
  onHarnessChange: (v: string) => void;
  budgetCny: number;
  onBudgetChange: (v: number) => void;
  capabilities: Capabilities | null;
  recentRuns: RunSummary[];
  onSubmitDraft: () => void;
  onRequestLiveLaunch: () => void;
  onOpenRun: (runId: string) => void;
  onOpenArchive: () => void;
}

export function HomeView({
  draftText,
  onDraftChange,
  mode,
  onModeChange,
  harness,
  onHarnessChange,
  budgetCny,
  onBudgetChange,
  capabilities,
  recentRuns,
  onSubmitDraft,
  onRequestLiveLaunch,
  onOpenRun,
  onOpenArchive,
}: HomeViewProps) {
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 220)}px`;
  }, [draftText]);

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      if (draftText.trim().length >= 6) {
        onSubmitDraft();
      }
    }
  };

  const pickExample = (q: string) => {
    onDraftChange(q);
    setTimeout(() => {
      textareaRef.current?.focus();
    }, 0);
  };

  const primaryModel = capabilities?.models?.[0];
  const liveReady = Boolean(capabilities?.live_research_ready);

  return (
    <div className="flex-1 overflow-y-auto px-6 py-10 sm:py-14">
      <div className="mx-auto w-full max-w-[760px] flex flex-col">
        {/* Calm Brand & Greeting */}
        <div className="flex flex-col items-center text-center mb-8">
          <div className="mb-3.5">
            <BrandMark size={38} />
          </div>
          <h1 className="text-[24px] sm:text-[26px] font-semibold tracking-tight" style={{ color: "var(--text-primary)" }}>
            今天想验证哪个量化研究想法？
          </h1>
          <p className="mt-1.5 text-[13.5px]" style={{ color: "var(--text-secondary)" }}>
            输入自然语言研究问题，由智能体自主设计因子与反证、执行隔离回测并交付可核验证据。
          </p>
        </div>

        {/* Main Research Composer */}
        <div
          className="rounded-2xl transition-shadow"
          style={{
            background: "var(--bg-surface)",
            border: "1px solid var(--border-strong)",
            boxShadow: "var(--shadow-md)",
          }}
        >
          <div className="px-4 pt-3.5 pb-2">
            <textarea
              ref={textareaRef}
              rows={3}
              value={draftText}
              onChange={(e) => onDraftChange(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="例如：检验中证500成分股中低换手与中期动量组合的独立预测价值，控制行业、市值、Beta与流动性暴露……"
              className="w-full resize-none bg-transparent outline-none text-[14.5px] leading-relaxed"
              style={{ color: "var(--text-primary)", minHeight: 84 }}
            />
          </div>

          {/* Composer Toolbar */}
          <div
            className="flex flex-wrap items-center justify-between gap-2 px-3.5 py-2.5 rounded-b-2xl"
            style={{ borderTop: "1px solid var(--border-subtle)", background: "var(--bg-canvas)" }}
          >
            <div className="flex flex-wrap items-center gap-2 text-[12px]">
              {/* Mode selector */}
              <select
                aria-label="研究模式"
                value={mode}
                onChange={(e) => onModeChange(e.target.value)}
                className="px-2.5 py-1 rounded-lg outline-none cursor-pointer"
                style={{ background: "var(--bg-surface)", border: "1px solid var(--border-subtle)", color: "var(--text-primary)" }}
              >
                <option value="semi-open">半开放研究</option>
                <option value="controlled">受控检验</option>
                <option value="open">开放探索</option>
              </select>

              {/* Harness selector */}
              <select
                aria-label="执行方案"
                value={harness}
                onChange={(e) => onHarnessChange(e.target.value)}
                className="px-2.5 py-1 rounded-lg outline-none cursor-pointer"
                style={{ background: "var(--bg-surface)", border: "1px solid var(--border-subtle)", color: "var(--text-primary)" }}
              >
                <option value="O">原生配对图 (O)</option>
                <option value="N">自由 Python (N)</option>
              </select>

              {/* Budget selector */}
              <select
                aria-label="单次预算"
                value={budgetCny}
                onChange={(e) => onBudgetChange(Number(e.target.value))}
                className="px-2.5 py-1 rounded-lg outline-none cursor-pointer tabular-nums"
                style={{ background: "var(--bg-surface)", border: "1px solid var(--border-subtle)", color: "var(--text-primary)" }}
              >
                <option value={0.5}>预算 ¥0.50</option>
                <option value={1.0}>预算 ¥1.00</option>
                <option value={1.5}>预算 ¥1.50</option>
              </select>

              {/* Real Model Pill */}
              <span
                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg"
                style={{ background: "var(--bg-subtle)", color: "var(--text-secondary)" }}
                title={primaryModel?.note || "已验证研究模型"}
              >
                <Sparkles size={12} style={{ color: "var(--accent)" }} />
                <span>{primaryModel?.name || "DeepSeek V4.1 Flash"}</span>
              </span>

              {/* Future file upload slot — explicitly disabled, honest tooltip */}
              <button
                type="button"
                disabled
                title="自定义数据文件上传将在后续版本开放"
                className="p-1.5 rounded-lg opacity-40 cursor-not-allowed"
                style={{ color: "var(--text-muted)" }}
              >
                <Paperclip size={14} />
              </button>
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={draftText.trim().length < 6}
                onClick={onRequestLiveLaunch}
                className="px-3 py-1.5 rounded-lg text-[12.5px] font-medium transition-opacity cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed"
                style={{ background: "var(--bg-surface)", border: "1px solid var(--border-strong)", color: "var(--text-secondary)" }}
                title={liveReady ? "确认预算后启动本地真实研究" : "查看真实研究启动条件与安全隔离状态"}
              >
                真实运行…
              </button>
              <button
                type="button"
                disabled={draftText.trim().length < 6}
                onClick={onSubmitDraft}
                title="创建研究草稿会话（Enter 发送，Shift+Enter 换行，不产生模型费用）"
                className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-[12.5px] font-medium transition-colors cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed"
                style={{ background: "var(--accent)", color: "#FAF9F6" }}
              >
                <span>创建研究</span>
                <ArrowUp size={14} />
              </button>
            </div>
          </div>
        </div>

        {/* Subtle hint bar */}
        <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 mt-2.5 px-1 text-[11.5px]" style={{ color: "var(--text-muted)" }}>
          <span>Enter 创建研究草稿 · Shift + Enter 换行 · 草稿自动保存且零费用</span>
          <span>
            {liveReady ? "本地真实运行就绪" : "当前为离线档案与草稿模式（已保护 P05-O 预算）"}
          </span>
        </div>

        {/* Curated Example Prompts (click populates only — NEVER auto-submits!) */}
        <div className="mt-8">
          <div className="text-[12px] font-medium mb-2.5 px-0.5" style={{ color: "var(--text-muted)" }}>
            精选研究示例（点击填入输入框，可自由编辑）
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            {EXAMPLE_PROMPTS.map((q, i) => (
              <button
                key={i}
                type="button"
                onClick={() => pickExample(q)}
                className="text-left px-3.5 py-2.5 rounded-xl text-[13px] leading-snug cursor-pointer transition-colors hover:bg-[var(--bg-hover)]"
                style={{ background: "var(--bg-surface)", border: "1px solid var(--border-subtle)", color: "var(--text-secondary)" }}
              >
                {q}
              </button>
            ))}
          </div>
        </div>

        {/* Recent Real Historical Research */}
        {recentRuns.length > 0 && (
          <div className="mt-9">
            <div className="flex items-center justify-between mb-2.5 px-0.5">
              <span className="text-[12px] font-medium" style={{ color: "var(--text-muted)" }}>
                最近真实研究档案（直接点击查看完整过程与报告）
              </span>
              <button
                type="button"
                onClick={onOpenArchive}
                className="inline-flex items-center gap-1 text-[12px] font-medium cursor-pointer hover:underline"
                style={{ color: "var(--accent)" }}
              >
                <span>查看全部档案</span>
                <ArrowUpRight size={13} />
              </button>
            </div>
            <div
              className="rounded-xl overflow-hidden divide-y"
              style={{ background: "var(--bg-surface)", border: "1px solid var(--border-subtle)", borderColor: "var(--border-subtle)" }}
            >
              {recentRuns.slice(0, 5).map((r) => (
                <button
                  key={r.id}
                  type="button"
                  onClick={() => onOpenRun(r.id)}
                  className="w-full text-left flex items-center justify-between gap-4 px-4 py-3 cursor-pointer transition-colors hover:bg-[var(--bg-subtle)]"
                  style={{ borderColor: "var(--border-subtle)" }}
                >
                  <div className="min-w-0 flex-1">
                    <div className="text-[13.5px] font-medium truncate" style={{ color: "var(--text-primary)" }}>
                      {r.title}
                    </div>
                    <div className="text-[12px] truncate mt-0.5" style={{ color: "var(--text-muted)" }}>
                      {r.slug} · {r.key_metrics.mean_ic != null ? `Rank IC ${r.key_metrics.mean_ic.toFixed(4)}` : "未完成评估"}
                      {r.key_metrics.excess_1x != null ? ` · 1x 超额 ${(r.key_metrics.excess_1x * 100).toFixed(2)}%` : ""}
                    </div>
                  </div>
                  <StatusBadge status={r.status_info} compact />
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
