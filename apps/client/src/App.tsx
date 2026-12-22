import React, { useCallback, useEffect, useState } from "react";
import { AlertTriangle, RefreshCw } from "lucide-react";
import { api } from "./api/client";
import type { Capabilities, ProductSession, RunDetail, RunSummary } from "./types/api";
import { Sidebar, type ActiveNav } from "./components/Sidebar";
import { LaunchModal } from "./components/LaunchModal";
import { HomeView } from "./pages/HomeView";
import { WorkspaceView } from "./pages/WorkspaceView";
import { ArchiveView } from "./pages/ArchiveView";
import { SettingsView } from "./pages/SettingsView";

const LS_THEME = "quantevo_ui01_theme";
const LS_DRAFT = "quantevo_ui01_draft";
const LS_STATE = "quantevo_ui01_nav_state";

export default function App() {
  const [theme, setTheme] = useState<"light" | "dark">(() => {
    const saved = localStorage.getItem(LS_THEME);
    return saved === "dark" ? "dark" : "light";
  });
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

  const savedNav = (() => {
    try {
      return JSON.parse(localStorage.getItem(LS_STATE) || "{}");
    } catch {
      return {};
    }
  })();

  const [activeNav, setActiveNav] = useState<ActiveNav>(savedNav.activeNav || "home");
  const [activeRunId, setActiveRunId] = useState<string | null>(savedNav.activeRunId || null);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(savedNav.activeSessionId || null);

  const [draftText, setDraftText] = useState<string>(() => localStorage.getItem(LS_DRAFT) || "");
  const [mode, setMode] = useState("semi-open");
  const [harness, setHarness] = useState("O");
  const [budgetCny, setBudgetCny] = useState(1.5);

  const [backendOnline, setBackendOnline] = useState(true);
  const [capabilities, setCapabilities] = useState<Capabilities | null>(null);
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [runsLoaded, setRunsLoaded] = useState(false);
  const [sessions, setSessions] = useState<ProductSession[]>([]);
  const [activeRun, setActiveRun] = useState<RunDetail | null>(null);
  const [runLoading, setRunLoading] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  const [launchModal, setLaunchModal] = useState<{
    open: boolean;
    question: string;
    mode: string;
    harness: string;
    budget: number;
  }>({ open: false, question: "", mode: "semi-open", harness: "O", budget: 1.5 });

  const showToast = useCallback((msg: string) => {
    setToast(msg);
    setTimeout(() => setToast((cur) => (cur === msg ? null : cur)), 3200);
  }, []);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem(LS_THEME, theme);
  }, [theme]);

  useEffect(() => {
    localStorage.setItem(LS_DRAFT, draftText);
  }, [draftText]);

  useEffect(() => {
    localStorage.setItem(LS_STATE, JSON.stringify({ activeNav, activeRunId, activeSessionId }));
  }, [activeNav, activeRunId, activeSessionId]);

  const loadBootstrap = useCallback(async () => {
    try {
      const [caps, runsRes, sessRes] = await Promise.all([api.capabilities(), api.listRuns(), api.listSessions()]);
      setCapabilities(caps);
      setRuns(runsRes.runs);
      setRunsLoaded(true);
      setSessions(sessRes.sessions);
      setActiveSessionId((curSid) => {
        if (curSid && !sessRes.sessions.some((s) => s.id === curSid)) {
          setActiveNav((curNav) => (curNav === "workspace" ? "home" : curNav));
          return null;
        }
        return curSid;
      });
      setBackendOnline(true);
    } catch {
      setBackendOnline(false);
    }
  }, []);

  useEffect(() => {
    loadBootstrap();
  }, [loadBootstrap]);

  // Restore active run after refresh or when selected
  useEffect(() => {
    if (activeNav !== "workspace" || !activeRunId) {
      setActiveRun(null);
      return;
    }
    let cancelled = false;
    setRunLoading(true);
    api
      .getRun(activeRunId)
      .then((det) => {
        if (!cancelled) setActiveRun(det);
      })
      .catch(() => {
        if (!cancelled) setActiveRun(null);
      })
      .finally(() => {
        if (!cancelled) setRunLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [activeNav, activeRunId]);

  const openRun = (runId: string) => {
    setActiveSessionId(null);
    setActiveRunId(runId);
    setActiveNav("workspace");
  };

  const openSession = (s: ProductSession) => {
    setActiveSessionId(s.id);
    setActiveRunId(s.linked_run_id || null);
    setActiveNav("workspace");
  };

  const handleSubmitDraft = async () => {
    const q = draftText.trim();
    if (q.length < 6) return;
    try {
      const res = await api.launchResearch({
        question: q,
        mode,
        harness,
        model: capabilities?.models?.[0]?.id || "deepseek-ai/DeepSeek-V4.1-Flash",
        budget_cny: budgetCny,
        launch_mode: "draft",
      });
      if (res.session) {
        setSessions((prev) => [res.session!, ...prev]);
        setDraftText("");
        setActiveRunId(null);
        setActiveSessionId(res.session.id);
        setActiveNav("workspace");
        showToast("已创建本地研究草稿（零模型费用）");
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : "创建草稿失败");
    }
  };

  const handleCloneDraft = async (r: RunDetail) => {
    const q = `基于历史研究「${r.title}」（${r.slug}）继续探索：${r.question}`;
    try {
      const res = await api.createSession({
        question: q,
        title: `延续：${r.title.slice(0, 20)}`,
        kind: "draft",
        mode: r.mode === "controlled" || r.mode === "open" ? r.mode : "semi-open",
        harness: "O",
        budget_cny: 1.5,
      });
      setSessions((prev) => [res.session, ...prev]);
      setActiveRunId(null);
      setActiveSessionId(res.session.id);
      setActiveNav("workspace");
      showToast("已基于历史档案创建独立研究草稿");
    } catch {
      showToast("创建衍生草稿失败");
    }
  };

  const handleExportMarkdown = async (runId: string) => {
    try {
      const md = await api.exportRunMarkdown(runId);
      const blob = new Blob([md], { type: "text/markdown;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${runId.replace(/[:/]/g, "_")}_report.md`;
      a.click();
      URL.revokeObjectURL(url);
      showToast("已导出 Markdown 研究报告");
    } catch {
      showToast("导出报告失败");
    }
  };

  const activeSession = sessions.find((s) => s.id === activeSessionId) || null;
  const featuredRuns = runs.filter((r) => r.featured);

  return (
    <div className="flex h-full w-full overflow-hidden">
      <Sidebar
        collapsed={sidebarCollapsed}
        onToggleCollapse={() => setSidebarCollapsed((v) => !v)}
        activeNav={activeNav}
        onNavigate={(nav) => setActiveNav(nav)}
        sessions={sessions}
        activeSessionId={activeSessionId}
        activeRunId={activeRunId}
        featuredRuns={featuredRuns.length > 0 ? featuredRuns : runs.slice(0, 6)}
        onNewResearch={() => {
          setActiveNav("home");
          setActiveRunId(null);
          setActiveSessionId(null);
        }}
        onSelectSession={openSession}
        onSelectRun={openRun}
        onRenameSession={async (id, title) => {
          const res = await api.updateSession(id, { title });
          setSessions((prev) => prev.map((x) => (x.id === id ? res.session : x)));
        }}
        onToggleStar={async (id, starred) => {
          const res = await api.updateSession(id, { starred });
          setSessions((prev) => prev.map((x) => (x.id === id ? res.session : x)));
        }}
        onArchiveSession={async (id) => {
          await api.updateSession(id, { archived: true });
          setSessions((prev) => prev.filter((x) => x.id !== id));
          if (activeSessionId === id) setActiveNav("home");
          showToast("已归档产品会话（底层档案不受影响）");
        }}
        onDeleteSession={async (id) => {
          const res = await api.deleteSession(id);
          setSessions((prev) => prev.filter((x) => x.id !== id));
          if (activeSessionId === id) setActiveNav("home");
          showToast(res.note);
        }}
        theme={theme}
        onToggleTheme={() => setTheme((t) => (t === "light" ? "dark" : "light"))}
        backendOnline={backendOnline}
        archiveTotal={runsLoaded ? runs.length : null}
      />

      <main className="flex-1 flex flex-col h-full min-w-0 overflow-hidden relative">
        {/* Backend Offline Banner */}
        {!backendOnline && (
          <div
            className="no-print flex items-center justify-between px-5 py-2.5 text-[12.5px] shrink-0"
            style={{ background: "var(--danger-bg)", color: "var(--danger)", borderBottom: "1px solid var(--border-subtle)" }}
          >
            <span className="flex items-center gap-2">
              <AlertTriangle size={14} />
              无法连接到本地 QuantEvo 后端服务（127.0.0.1:8765），请运行 start-quantevo.ps1 启动服务。
            </span>
            <button
              type="button"
              onClick={loadBootstrap}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md font-medium cursor-pointer"
              style={{ background: "var(--bg-surface)", color: "var(--text-primary)" }}
            >
              <RefreshCw size={12} /> 重试连接
            </button>
          </div>
        )}

        {activeNav === "home" && (
          <HomeView
            draftText={draftText}
            onDraftChange={setDraftText}
            mode={mode}
            onModeChange={setMode}
            harness={harness}
            onHarnessChange={setHarness}
            budgetCny={budgetCny}
            onBudgetChange={setBudgetCny}
            capabilities={capabilities}
            recentRuns={featuredRuns.length > 0 ? featuredRuns : runs.slice(0, 5)}
            onSubmitDraft={handleSubmitDraft}
            onRequestLiveLaunch={() =>
              setLaunchModal({ open: true, question: draftText.trim(), mode, harness, budget: budgetCny })
            }
            onOpenRun={openRun}
            onOpenArchive={() => setActiveNav("archive")}
          />
        )}

        {activeNav === "workspace" && (
          <WorkspaceView
            run={activeRun}
            session={activeSession}
            loading={runLoading}
            capabilities={capabilities}
            theme={theme}
            onAskEvidence={(runId, q) => api.askRun(runId, q)}
            onSendDraftNote={async (sid, text) => {
              const res = await api.appendMessage(sid, "user", text);
              setSessions((prev) => prev.map((x) => (x.id === sid ? res.session : x)));
            }}
            onOpenLaunchModal={(q, m, h, b) => setLaunchModal({ open: true, question: q, mode: m, harness: h, budget: b })}
            onExportMarkdown={handleExportMarkdown}
            onCloneDraft={handleCloneDraft}
          />
        )}

        {activeNav === "archive" && <ArchiveView runs={runs} onOpenRun={openRun} />}

        {activeNav === "settings" && (
          <SettingsView
            capabilities={capabilities}
            theme={theme}
            onToggleTheme={() => setTheme((t) => (t === "light" ? "dark" : "light"))}
            onRefresh={loadBootstrap}
          />
        )}

        {/* Calm Toast — top-right so it NEVER overlaps bottom composer helper text */}
        {toast && (
          <div
            role="status"
            className="no-print fixed top-4 right-5 z-50 px-4 py-2 rounded-lg text-[12.5px] font-medium"
            style={{ background: "var(--text-primary)", color: "var(--bg-canvas)", boxShadow: "var(--shadow-md)" }}
          >
            {toast}
          </div>
        )}
      </main>

      <LaunchModal
        open={launchModal.open}
        onClose={() => setLaunchModal((prev) => ({ ...prev, open: false }))}
        question={launchModal.question}
        mode={launchModal.mode}
        harness={launchModal.harness}
        model={capabilities?.models?.[0]?.id || "deepseek-ai/DeepSeek-V4.1-Flash"}
        budgetCny={launchModal.budget}
        capabilities={capabilities}
        onSaveDraft={async () => {
          setLaunchModal((prev) => ({ ...prev, open: false }));
          if (activeNav === "home") await handleSubmitDraft();
          else showToast("已保留本地草稿（零模型费用）");
        }}
        onConfirmLive={async () => {
          try {
            await api.launchResearch({
              question: launchModal.question,
              mode: launchModal.mode,
              harness: launchModal.harness,
              model: capabilities?.models?.[0]?.id || "deepseek-ai/DeepSeek-V4.1-Flash",
              budget_cny: launchModal.budget,
              launch_mode: "live",
              confirm_budget_awareness: true,
            });
          } catch (err) {
            showToast(err instanceof Error ? err.message : "启动被安全拦截");
          } finally {
            setLaunchModal((prev) => ({ ...prev, open: false }));
          }
        }}
      />
    </div>
  );
}
