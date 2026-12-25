import React, { useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  ArrowDown,
  ArrowUp,
  BarChart3,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Clock,
  Code2,
  Coins,
  Copy,
  FileText,
  FlaskConical,
  GitCompareArrows,
  GitFork,
  PanelRightOpen,
  Pause,
  Play,
  RotateCcw,
  ShieldCheck,
  XCircle,
} from "lucide-react";
import type { AskResponse, Capabilities, ProcessEvent, ProductSession, RunDetail } from "../types/api";
import { BrandMark, StatusBadge } from "../components/BrandMark";
import { MarkdownView } from "../components/MarkdownView";
import { ArtifactPanel, type ArtifactTab } from "../components/ArtifactPanel";

interface WorkspaceViewProps {
  run: RunDetail | null;
  session: ProductSession | null;
  loading: boolean;
  capabilities: Capabilities | null;
  theme: "light" | "dark";
  onAskEvidence: (runId: string, question: string) => Promise<AskResponse>;
  onSendDraftNote: (sessionId: string, text: string) => Promise<void>;
  onOpenLaunchModal: (question: string, mode: string, harness: string, budget: number) => void;
  onExportMarkdown: (runId: string) => void;
  onCloneDraft: (run: RunDetail) => void;
  onCompareRun?: (runId: string) => void;
  onRecomputeNav?: (runId: string) => Promise<void>;
  onPauseRun?: (runId: string) => Promise<void>;
  onResumeRun?: (runId: string) => Promise<void>;
  onRefreshRun?: (runId: string) => void;
}

function ToolEventRow({ ev }: { ev: ProcessEvent }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="rounded-lg overflow-hidden" style={{ border: "1px solid var(--border-subtle)", background: "var(--bg-surface)" }}>
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="w-full flex items-center justify-between gap-3 px-3.5 py-2 text-left text-[12.5px] cursor-pointer hover:bg-[var(--bg-subtle)] transition-colors"
      >
        <div className="flex items-center gap-2 min-w-0">
          {open ? <ChevronDown size={13.5} style={{ color: "var(--text-muted)" }} /> : <ChevronRight size={13.5} style={{ color: "var(--text-muted)" }} />}
          {ev.status === "ok" ? (
            <CheckCircle2 size={13.5} style={{ color: "var(--ok)" }} />
          ) : ev.status === "warning" ? (
            <AlertCircle size={13.5} style={{ color: "var(--warn)" }} />
          ) : (
            <XCircle size={13.5} style={{ color: "var(--danger)" }} />
          )}
          <span className="font-medium truncate" style={{ color: "var(--text-primary)" }}>{ev.title}</span>
        </div>
        <div className="flex items-center gap-3 shrink-0 text-[11.5px] tabular-nums" style={{ color: "var(--text-muted)" }}>
          {ev.seconds != null && <span>{ev.seconds.toFixed(1)}s</span>}
          {ev.cost_cny != null && <span>¥{ev.cost_cny.toFixed(4)}</span>}
        </div>
      </button>
      {open && (
        <div className="px-4 py-2.5 text-[12px] space-y-1.5" style={{ borderTop: "1px solid var(--border-subtle)", background: "var(--bg-subtle)" }}>
          <div style={{ color: "var(--text-secondary)" }}>
            <span className="font-medium">摘要：</span>{ev.summary}
          </div>
          <div style={{ color: "var(--text-muted)" }}>
            <span className="font-medium">底层工具：</span>
            <span className="font-mono-code">{ev.tool}</span>
            {ev.tokens != null && <span> · Token：{ev.tokens.toLocaleString()}</span>}
          </div>
          <pre
            className="p-2.5 rounded-md overflow-x-auto font-mono-code text-[11.5px] max-h-52"
            style={{ background: "var(--bg-surface)", border: "1px solid var(--border-subtle)", color: "var(--text-secondary)" }}
          >
            {JSON.stringify(ev.detail, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}

export function WorkspaceView({
  run,
  session,
  loading,
  capabilities,
  theme,
  onAskEvidence,
  onSendDraftNote,
  onOpenLaunchModal,
  onExportMarkdown,
  onCloneDraft,
  onCompareRun,
  onRecomputeNav,
  onPauseRun,
  onResumeRun,
  onRefreshRun,
}: WorkspaceViewProps) {
  const [panelOpen, setPanelOpen] = useState(true);
  const [panelTab, setPanelTab] = useState<ArtifactTab>("overview");
  const [panelWidth, setPanelWidth] = useState(520);
  const [fullscreen, setFullscreen] = useState(false);
  const [input, setInput] = useState("");
  const [asking, setAsking] = useState(false);
  const [askHistory, setAskHistory] = useState<{ q: string; res: AskResponse }[]>([]);
  const [askErr, setAskErr] = useState<string | null>(null);
  const [navLoading, setNavLoading] = useState(false);
  const [navError, setNavError] = useState<string | null>(null);
  const [liveEvents, setLiveEvents] = useState<ProcessEvent[] | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [showScrollBtn, setShowScrollBtn] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  // Reset local ask history when switching runs
  useEffect(() => {
    setAskHistory([]);
    setAskErr(null);
    setNavError(null);
    setNavLoading(false);
    setLiveEvents(null);
    setFullscreen(false);
    if (run) {
      setPanelOpen(true);
      setPanelTab("overview");
    } else {
      setPanelOpen(false);
    }
  }, [run?.id, session?.id]);

  // Live SSE streaming for personal active runs
  useEffect(() => {
    if (!run || run.origin !== "live" || !["queued", "running", "pausing"].includes(run.status_raw || "")) {
      return;
    }
    const es = new EventSource(`/api/runs/${encodeURIComponent(run.id)}/events`);
    es.addEventListener("step", (ev) => {
      try {
        const parsed = JSON.parse((ev as MessageEvent).data) as ProcessEvent;
        setLiveEvents((prev) => {
          const base = prev || [];
          if (base.some((x) => x.id === parsed.id)) return base;
          return [...base, parsed];
        });
      } catch {
        // ignore malformed event
      }
    });
    es.addEventListener("complete", () => {
      es.close();
      onRefreshRun?.(run.id);
    });
    es.onerror = () => {
      es.close();
    };
    return () => es.close();
  }, [run?.id, run?.origin, run?.status_raw, onRefreshRun]);

  const handleComputeNav = async () => {
    if (!run || !onRecomputeNav || navLoading) return;
    setNavLoading(true);
    setNavError(null);
    try {
      await onRecomputeNav(run.id);
    } catch (err) {
      setNavError(err instanceof Error ? err.message : "本地复算逐日净值失败");
    } finally {
      setNavLoading(false);
    }
  };

  const canRecomputeNav = Boolean(
    run &&
      capabilities?.nav_recompute_ready &&
      run.code_files.some((cf) => cf.filename === "exp1.py" && cf.content.includes("def compute("))
  );
  const displayEvents = liveEvents && liveEvents.length > (run?.events.length || 0) ? liveEvents : run?.events || [];

  const handleScroll = () => {
    const el = scrollRef.current;
    if (!el) return;
    setShowScrollBtn(el.scrollHeight - el.scrollTop - el.clientHeight > 220);
  };

  const scrollToBottom = () => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  };

  const openArtifact = (tab: ArtifactTab) => {
    setPanelTab(tab);
    setPanelOpen(true);
  };

  const copyMsg = (id: string, text: string) => {
    navigator.clipboard?.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 1500);
  };

  const startResize = (e: React.MouseEvent) => {
    e.preventDefault();
    const startX = e.clientX;
    const startW = panelWidth;
    const onMove = (ev: MouseEvent) => {
      const next = Math.min(Math.max(startW + (startX - ev.clientX), 380), 820);
      setPanelWidth(next);
    };
    const onUp = () => {
      window.removeEventListener("mousemove", onMove);
      window.removeEventListener("mouseup", onUp);
    };
    window.addEventListener("mousemove", onMove);
    window.addEventListener("mouseup", onUp);
  };

  const handleFollowUp = async () => {
    const q = input.trim();
    if (!q || asking) return;
    setAskErr(null);
    if (run) {
      setAsking(true);
      setInput("");
      try {
        const res = await onAskEvidence(run.id, q);
        setAskHistory((prev) => [...prev, { q, res }]);
        setTimeout(scrollToBottom, 50);
      } catch (err) {
        setAskErr(err instanceof Error ? err.message : "检索签名证据失败");
      } finally {
        setAsking(false);
      }
    } else if (session) {
      setAsking(true);
      setInput("");
      try {
        await onSendDraftNote(session.id, q);
        setTimeout(scrollToBottom, 50);
      } finally {
        setAsking(false);
      }
    }
  };

  if (loading || (!run && !session)) {
    return (
      <div className="flex-1 flex items-center justify-center text-[13.5px]" style={{ color: "var(--text-muted)" }}>
        {loading ? "正在加载研究档案与签名证据…" : "正在恢复研究会话…"}
      </div>
    );
  }

  if (fullscreen && run) {
    return (
      <div className="flex-1 h-full min-w-0">
        <ArtifactPanel
          run={run}
          activeTab={panelTab}
          onTabChange={setPanelTab}
          fullscreen
          onToggleFullscreen={() => setFullscreen(false)}
          onClose={() => { setFullscreen(false); setPanelOpen(false); }}
          onExportMarkdown={() => onExportMarkdown(run.id)}
          onCloneDraft={onCloneDraft}
          onCompareRun={onCompareRun}
          canRecomputeNav={canRecomputeNav}
          navLoading={navLoading}
          navError={navError}
          onRecomputeNav={handleComputeNav}
          theme={theme}
        />
      </div>
    );
  }

  // Synthesize calm assistant summary for archived run
  const summaryMarkdown = run
    ? [
        `已完成对 **${run.title}** 的证据整理。当前最终状态：**${run.status_info.label}**。`,
        "",
        run.status_info.explanation,
        "",
        run.key_metrics.mean_ic != null
          ? `- **主因子表现**：全期 Rank IC \`${run.key_metrics.mean_ic.toFixed(5)}\`（NW t=\`${run.key_metrics.nw_t10?.toFixed(2) ?? "—"}\`），全控制残差 IC \`${run.key_metrics.full_ic?.toFixed(5) ?? "—"}\`。`
          : "- **因子计算**：该研究在完成主因子评估前已中止。",
        run.key_metrics.excess_1x != null
          ? `- **策略回测**：双周 Top-50 组合 1x 费后年化超额 \`${(run.key_metrics.excess_1x * 100).toFixed(2)}%\`（0x \`${((run.key_metrics.excess_0x ?? 0) * 100).toFixed(2)}%\`，2x \`${((run.key_metrics.excess_2x ?? 0) * 100).toFixed(2)}%\`），年化单边换手 \`${run.key_metrics.turnover?.toFixed(2) ?? "—"}x\`，IR \`${run.key_metrics.ir?.toFixed(3) ?? "—"}\`。`
          : "- **策略回测**：未完成双周组合回测。",
        run.evidence.failure_reasons.length > 0
          ? `\n> **关键审查/失败提示**：${run.evidence.failure_reasons[0]}`
          : "",
      ]
        .filter(Boolean)
        .join("\n")
    : "";

  return (
    <div className="flex-1 flex h-full min-w-0 overflow-hidden">
      {/* Center Conversation & Process Stream */}
      <div className="flex-1 flex flex-col h-full min-w-[360px] relative">
        {/* Top Bar */}
        <header
          className="no-print flex items-center justify-between gap-3 px-5 py-2.5 shrink-0"
          style={{ borderBottom: "1px solid var(--border-subtle)", background: "var(--bg-canvas)" }}
        >
          <div className="flex items-center gap-2.5 min-w-0">
            <h2 className="text-[14px] font-semibold truncate">{run ? run.title : session?.title || "研究草稿"}</h2>
            {run ? (
              <StatusBadge status={run.status_info} compact />
            ) : (
              <span className="text-[11.5px] px-2 py-0.5 rounded-full" style={{ background: "var(--bg-subtle)", color: "var(--text-secondary)" }}>
                本地草稿 · 未付费
              </span>
            )}
          </div>
          <div className="flex items-center gap-3 shrink-0 text-[12px] tabular-nums" style={{ color: "var(--text-muted)" }}>
            {run && (
              <>
                {run.seconds != null && (
                  <span className="hidden md:inline-flex items-center gap-1">
                    <Clock size={12.5} />
                    {Math.round(run.seconds)}s
                  </span>
                )}
                <span className="hidden md:inline-flex items-center gap-1">
                  <Coins size={12.5} />
                  ¥{run.cost_cny.toFixed(4)}
                </span>
                {run.can_pause && onPauseRun && (
                  <button
                    type="button"
                    onClick={() => onPauseRun(run.id)}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-[12px] font-medium cursor-pointer hover:bg-[var(--bg-hover)]"
                    style={{ background: "var(--bg-surface)", border: "1px solid var(--border-strong)", color: "var(--text-primary)" }}
                  >
                    <Pause size={12.5} />
                    <span>安全暂停</span>
                  </button>
                )}
                {run.can_resume && onResumeRun && (
                  <button
                    type="button"
                    onClick={() => onResumeRun(run.id)}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-[12px] font-medium cursor-pointer"
                    style={{ background: "var(--accent)", color: "var(--accent-fg)" }}
                  >
                    <RotateCcw size={12.5} />
                    <span>恢复运行</span>
                  </button>
                )}
                {!panelOpen && (
                  <button
                    type="button"
                    onClick={() => setPanelOpen(true)}
                    className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-[12px] font-medium cursor-pointer hover:bg-[var(--bg-hover)]"
                    style={{ background: "var(--bg-surface)", border: "1px solid var(--border-subtle)", color: "var(--text-primary)" }}
                  >
                    <PanelRightOpen size={13.5} style={{ color: "var(--text-primary)" }} />
                    <span>打开成果面板</span>
                  </button>
                )}
              </>
            )}
            {session && !run && (
              <button
                type="button"
                onClick={() => onOpenLaunchModal(session.question, session.mode, session.harness, session.budget_cny)}
                className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg text-[12px] font-medium cursor-pointer"
                style={{ background: "var(--accent)", color: "var(--accent-fg)" }}
              >
                <Play size={12.5} />
                <span>启动真实研究</span>
              </button>
            )}
          </div>
        </header>

        {/* Scrollable Conversation Thread */}
        <div ref={scrollRef} onScroll={handleScroll} className="flex-1 overflow-y-auto px-5 py-6">
          <div className="mx-auto max-w-[760px] space-y-6">
            {run ? (
              <>
                {/* User Research Question Bubble */}
                <div className="flex justify-end">
                  <div
                    className="max-w-[85%] px-4 py-3 rounded-2xl text-[14px] leading-relaxed"
                    style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-subtle)", color: "var(--text-primary)" }}
                  >
                    {run.question}
                  </div>
                </div>

                {/* Agent Execution Timeline */}
                <div className="flex items-start gap-3">
                  <div className="mt-0.5 shrink-0">
                    <BrandMark size={24} />
                  </div>
                  <div className="flex-1 min-w-0 space-y-4">
                    <div className="space-y-1.5">
                      <div className="text-[12px] font-medium" style={{ color: "var(--text-muted)" }}>
                        研究执行过程（{displayEvents.length} 项可审计步骤 · 模型 {run.model || "DeepSeek-V4.1-Flash"}）
                      </div>
                      <div className="space-y-1.5">
                        {displayEvents.map((ev) => (
                          <ToolEventRow key={ev.id} ev={ev} />
                        ))}
                      </div>
                    </div>

                    {/* Agent Synthesis Response */}
                    <div className="pt-1">
                      <MarkdownView content={summaryMarkdown} />
                      <div className="flex items-center gap-2 mt-2">
                        <button
                          type="button"
                          onClick={() => copyMsg("summary", summaryMarkdown)}
                          className="inline-flex items-center gap-1 text-[11.5px] px-2 py-0.5 rounded hover:bg-[var(--bg-hover)] cursor-pointer"
                          style={{ color: "var(--text-muted)" }}
                        >
                          {copiedId === "summary" ? <Check size={12} /> : <Copy size={12} />}
                          <span>{copiedId === "summary" ? "已复制" : "复制摘要"}</span>
                        </button>
                        <button
                          type="button"
                          onClick={() => onCloneDraft(run)}
                          className="inline-flex items-center gap-1 text-[11.5px] px-2 py-0.5 rounded hover:bg-[var(--bg-hover)] cursor-pointer"
                          style={{ color: "var(--text-muted)" }}
                        >
                          <GitFork size={12} />
                          <span>基于此创建新研究草稿</span>
                        </button>
                        {onCompareRun && (
                          <button
                            type="button"
                            onClick={() => onCompareRun(run.id)}
                            className="inline-flex items-center gap-1 text-[11.5px] px-2 py-0.5 rounded hover:bg-[var(--bg-hover)] cursor-pointer"
                            style={{ color: "var(--text-muted)" }}
                          >
                            <GitCompareArrows size={12} />
                            <span>对比其他版本</span>
                          </button>
                        )}
                      </div>
                    </div>

                    {/* Clickable Inline Artifact Links */}
                    <div className="flex flex-wrap gap-2 pt-1">
                      {[
                        { tab: "report" as const, icon: FileText, label: run.has_report ? "阅读完整研究报告" : "查看报告/草稿状态" },
                        { tab: "charts" as const, icon: BarChart3, label: "查看实证图表" },
                        { tab: "experiments" as const, icon: FlaskConical, label: "对比主因子与反证" },
                        { tab: "code" as const, icon: Code2, label: `查看因子源码 (${run.code_files.length})` },
                        { tab: "evidence" as const, icon: ShieldCheck, label: "核验审计证据" },
                      ].map(({ tab, icon: Icon, label }) => (
                        <button
                          key={tab}
                          type="button"
                          onClick={() => openArtifact(tab)}
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-[12.5px] font-medium cursor-pointer transition-colors hover:bg-[var(--accent-soft)]"
                          style={{
                            background: "var(--bg-surface)",
                            border: "1px solid var(--border-strong)",
                            color: "var(--text-primary)",
                          }}
                        >
                          <Icon size={13.5} style={{ color: "var(--accent)" }} />
                          <span>{label}</span>
                        </button>
                      ))}
                    </div>
                  </div>
                </div>

                {/* Signed-Evidence Follow-up Q&A History */}
                {askHistory.map((item, idx) => (
                  <React.Fragment key={idx}>
                    <div className="flex justify-end">
                      <div
                        className="max-w-[85%] px-4 py-2.5 rounded-2xl text-[13.5px]"
                        style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-subtle)" }}
                      >
                        {item.q}
                      </div>
                    </div>
                    <div className="flex items-start gap-3">
                      <div className="mt-0.5 shrink-0">
                        <BrandMark size={24} />
                      </div>
                      <div className="flex-1 min-w-0">
                        <MarkdownView content={item.res.answer_markdown} />
                        <div className="mt-1.5 text-[11.5px]" style={{ color: "var(--text-muted)" }}>
                          来源：控制端签名证据检索（`quantevo ask` 语义，非模型自由续写）
                        </div>
                      </div>
                    </div>
                  </React.Fragment>
                ))}
              </>
            ) : session ? (
              <>
                {/* Draft Session Thread */}
                {session.messages.map((m) => (
                  <div key={m.id} className={m.role === "user" ? "flex justify-end" : "flex items-start gap-3"}>
                    {m.role !== "user" && (
                      <div className="mt-0.5 shrink-0">
                        <BrandMark size={24} />
                      </div>
                    )}
                    <div
                      className={m.role === "user" ? "max-w-[85%] px-4 py-3 rounded-2xl text-[14px]" : "flex-1 min-w-0"}
                      style={
                        m.role === "user"
                          ? { background: "var(--bg-subtle)", border: "1px solid var(--border-subtle)" }
                          : undefined
                      }
                    >
                      <MarkdownView content={m.content} />
                    </div>
                  </div>
                ))}
                <div className="flex items-start gap-3">
                  <div className="mt-0.5 shrink-0">
                    <BrandMark size={24} />
                  </div>
                  <div
                    className="flex-1 p-4 rounded-xl space-y-2.5 text-[13px]"
                    style={{ background: "var(--bg-surface)", border: "1px solid var(--border-subtle)" }}
                  >
                    <div className="font-semibold">本地研究草稿已就绪（零费用）</div>
                    <p style={{ color: "var(--text-secondary)" }}>
                      当前会话配置为 <strong>{session.mode}</strong> 模式、方案 <strong>{session.harness}</strong>、单次研究预算上限{" "}
                      <strong className="tabular-nums">¥{session.budget_cny.toFixed(2)}</strong>。您可以在下方补充研究假设、备忘或约束条件；准备好后点击右上角「启动真实研究」检查运行环境与预算隔离状态。
                    </p>
                    {capabilities && !capabilities.live_research_ready && (
                      <div className="text-[12px] pt-1" style={{ color: "var(--warn)" }}>
                        当前真实付费执行默认处于保护锁定状态（未占用 P05-O 预算），可在「设置与环境」中查看解锁条件。
                      </div>
                    )}
                  </div>
                </div>
              </>
            ) : null}

            {askErr && (
              <div className="p-3 rounded-lg text-[12.5px]" style={{ background: "var(--danger-bg)", color: "var(--danger)" }}>
                {askErr}
              </div>
            )}
          </div>
        </div>

        {/* Floating Scroll to Bottom */}
        {showScrollBtn && (
          <button
            type="button"
            onClick={scrollToBottom}
            title="返回最新消息"
            className="no-print absolute right-6 bottom-24 p-2 rounded-full cursor-pointer"
            style={{ background: "var(--bg-surface)", border: "1px solid var(--border-strong)", boxShadow: "var(--shadow-sm)", color: "var(--text-secondary)" }}
          >
            <ArrowDown size={15} />
          </button>
        )}

        {/* Bottom Follow-up Input */}
        <div className="no-print px-5 pb-4 pt-2 shrink-0" style={{ background: "var(--bg-canvas)" }}>
          <div className="mx-auto max-w-[760px]">
            <div
              className="flex items-end gap-2 px-3.5 py-2 rounded-xl"
              style={{ background: "var(--bg-surface)", border: "1px solid var(--border-strong)", boxShadow: "var(--shadow-sm)" }}
            >
              <textarea
                rows={1}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    handleFollowUp();
                  }
                }}
                placeholder={
                  run
                    ? "检索已签名证据（例如：主因子与反证的分期表现如何？交易成本与换手率是多少？）"
                    : "补充研究想法、备忘或控制变量要求…"
                }
                className="flex-1 resize-none bg-transparent outline-none text-[13.5px] py-1 max-h-28"
                style={{ color: "var(--text-primary)" }}
              />
              <button
                type="button"
                disabled={!input.trim() || asking}
                onClick={handleFollowUp}
                className="p-2 rounded-lg cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed shrink-0"
                style={{ background: "var(--accent)", color: "var(--accent-fg)" }}
              >
                <ArrowUp size={14} />
              </button>
            </div>
            <div className="mt-1.5 px-1 text-[11.5px]" style={{ color: "var(--text-muted)" }}>
              {run
                ? "说明：对历史档案提问仅执行控制端签名证据检索（`quantevo ask`），不产生模型费用，非开放式多轮对话。"
                : "补充内容仅保存至本地草稿会话，不会自动触发模型 API 调用。"}
            </div>
          </div>
        </div>
      </div>

      {/* Resizable Drag Handle + Right Artifact Panel */}
      {run && panelOpen && (
        <>
          <div
            onMouseDown={startResize}
            className="no-print w-1.5 cursor-col-resize hover:bg-[var(--accent-soft)] transition-colors shrink-0"
            title="拖动调整右侧研究面板宽度"
          />
          <div className="h-full shrink-0" style={{ width: panelWidth, maxWidth: "60vw" }}>
            <ArtifactPanel
              run={run}
              activeTab={panelTab}
              onTabChange={setPanelTab}
              fullscreen={false}
              onToggleFullscreen={() => setFullscreen(true)}
              onClose={() => setPanelOpen(false)}
              onExportMarkdown={() => onExportMarkdown(run.id)}
              onCloneDraft={onCloneDraft}
              onCompareRun={onCompareRun}
              canRecomputeNav={canRecomputeNav}
              navLoading={navLoading}
              navError={navError}
              onRecomputeNav={handleComputeNav}
              theme={theme}
            />
          </div>
        </>
      )}
    </div>
  );
}
