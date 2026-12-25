import React, { useCallback, useEffect, useState } from "react";
import { AlertTriangle, RefreshCw } from "lucide-react";
import { api } from "./api/client";
import type { AttachmentItem, Capabilities, ProductSession, RunDetail, RunSummary } from "./types/api";
import { Sidebar, type ActiveNav } from "./components/Sidebar";
import { LaunchModal } from "./components/LaunchModal";
import { HomeView } from "./pages/HomeView";
import { WorkspaceView } from "./pages/WorkspaceView";
import { ArchiveView } from "./pages/ArchiveView";
import { CompareView } from "./pages/CompareView";
import { SettingsView } from "./pages/SettingsView";

const LS_THEME = "quantevo_ui01_theme";
const LS_DRAFT = "quantevo_ui01_draft";
const LS_STATE = "quantevo_ui01_nav_state";

function fileToBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const res = String(reader.result || "");
      const idx = res.indexOf(",");
      resolve(idx >= 0 ? res.slice(idx + 1) : res);
    };
    reader.onerror = () => reject(new Error("读取本地文件失败"));
    reader.readAsDataURL(file);
  });
}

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
  const [compareIds, setCompareIds] = useState<string[]>([]);

  const [draftText, setDraftText] = useState<string>(() => localStorage.getItem(LS_DRAFT) || "");
  const [mode, setMode] = useState("semi-open");
  const [harness, setHarness] = useState("O");
  const [budgetCny, setBudgetCny] = useState(1.0);
  const [draftAttachments, setDraftAttachments] = useState<AttachmentItem[]>([]);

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
  }>({ open: false, question: "", mode: "semi-open", harness: "O", budget: 1.0 });

  const showToast = useCallback((msg: string) => {
    setToast(msg);
    setTimeout(() => setToast((cur) => (cur === msg ? null : cur)), 3400);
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

  const reloadRun = useCallback((rid: string) => {
    setRunLoading(true);
    api
      .getRun(rid)
      .then((det) => setActiveRun(det))
      .catch(() => setActiveRun(null))
      .finally(() => setRunLoading(false));
  }, []);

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

  const openCompareWith = (ids: string[]) => {
    const clean = ids.filter(Boolean);
    if (clean.length === 1) {
      const peer = runs.find((r) => r.id !== clean[0] && r.featured)?.id || runs.find((r) => r.id !== clean[0])?.id;
      setCompareIds(peer ? [clean[0], peer] : clean);
    } else {
      setCompareIds(clean.slice(0, 4));
    }
    setActiveNav("compare");
  };

  const handleUploadAttachment = async (file: File) => {
    try {
      const b64 = await fileToBase64(file);
      const res = await api.uploadAttachment(file.name, b64);
      setDraftAttachments((prev) => [res.attachment, ...prev]);
      showToast(`已导入本地附件：${res.attachment.filename}（${res.attachment.analysis.summary}）`);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "上传附件失败");
    }
  };

  const handleRemoveAttachment = async (id: string) => {
    setDraftAttachments((prev) => prev.filter((a) => a.id !== id));
    try {
      await api.deleteAttachment(id);
    } catch {
      // ignore if already removed
    }
  };

  const handleSubmitDraft = async () => {
    const q = draftText.trim();
    if (q.length < 6) return;
    try {
      const res = await api.launchResearch({
        question: q,
        mode,
        harness,
        model: "deepseek-ai/DeepSeek-V4.1-Flash",
        budget_cny: budgetCny,
        launch_mode: "draft",
        attachment_ids: draftAttachments.map((a) => a.id),
      });
      if (res.session) {
        setSessions((prev) => [res.session!, ...prev.filter((x) => x.id !== res.session!.id)]);
        setDraftText("");
        setDraftAttachments([]);
        openSession(res.session);
        showToast("已创建本地研究草稿（零费用）");
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : "创建研究草稿失败");
    }
  };

  const handleConfirmLiveLaunch = async () => {
    try {
      const res = await api.launchResearch({
        question: launchModal.question,
        mode: launchModal.mode,
        harness: launchModal.harness,
        model: "deepseek-ai/DeepSeek-V4.1-Flash",
        budget_cny: launchModal.budget,
        launch_mode: "live",
        attachment_ids: draftAttachments.map((a) => a.id),
        confirm_budget_awareness: true,
      });
      setLaunchModal((m) => ({ ...m, open: false }));
      if (res.launched && res.run) {
        if (res.session) {
          setSessions((prev) => [res.session!, ...prev.filter((x) => x.id !== res.session!.id)]);
        }
        setDraftText("");
        setDraftAttachments([]);
        await loadBootstrap();
        openRun(res.run.id);
        showToast(res.message || "已启动隔离个人研究");
      } else if (res.message) {
        showToast(res.message);
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : "真实研究已被安全拦截");
    }
  };

  const handleExportMarkdown = async (runId: string) => {
    try {
      const md = await api.exportRunMarkdown(runId);
      const blob = new Blob([md], { type: "text/markdown;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${runId.replace(/[^a-zA-Z0-9_-]/g, "_")}.md`;
      a.click();
      URL.revokeObjectURL(url);
      showToast("已导出 Markdown 研究报告");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "导出失败");
    }
  };

  const handleCloneDraft = async (run: RunDetail) => {
    try {
      const res = await api.createSession({
        question: run.question,
        title: `${run.title}（新版本草稿）`,
        kind: "draft",
        mode: run.mode || "semi-open",
        harness: run.arm === "N" ? "N" : "O",
        budget_cny: 1.0,
      });
      setSessions((prev) => [res.session, ...prev]);
      openSession(res.session);
      showToast("已基于历史档案创建独立研究草稿（未改动原始记录）");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "创建草稿失败");
    }
  };

  const handleRecomputeNav = async (runId: string) => {
    const res = await api.computeRunNav(runId, false);
    if (res.daily_nav) {
      setActiveRun((prev) => {
        if (!prev || prev.id !== runId) return prev;
        return {
          ...prev,
          charts: {
            ...prev.charts,
            has_daily_nav: true,
            daily_nav: res.daily_nav,
          },
        };
      });
      showToast("已完成 2017–2025 真实逐日净值与回撤复算（¥0.00）");
    }
  };

  const handlePauseRun = async (runId: string) => {
    try {
      const res = await api.pauseRun(runId);
      setActiveRun(res.run);
      showToast("已发送安全暂停信号，等待当前检查点落盘");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "暂停失败");
    }
  };

  const handleResumeRun = async (runId: string) => {
    try {
      const res = await api.resumeRun(runId);
      setActiveRun(res.run);
      showToast("已从检查点恢复隔离个人研究");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "恢复失败");
    }
  };

  const handleSavePersonalBudget = async (enabled: boolean, capCny: number, perRunCny: number) => {
    await api.updatePersonalBudget({ enabled, cap_cny: capCny, per_run_default_cny: perRunCny });
    await loadBootstrap();
    showToast(enabled ? `个人独立账本已启用（上限 ¥${capCny.toFixed(2)}）` : "已锁定个人付费执行");
  };

  const activeSession = sessions.find((s) => s.id === activeSessionId) || null;
  const featuredRuns = runs.filter((r) => r.featured);

  return (
    <div className="flex h-full w-full overflow-hidden" style={{ background: "var(--bg-canvas)", color: "var(--text-primary)" }}>
      <Sidebar
        collapsed={sidebarCollapsed}
        onToggleCollapse={() => setSidebarCollapsed((v) => !v)}
        activeNav={activeNav}
        onNavigate={(nav) => {
          setActiveNav(nav);
          if (nav === "home") {
            setActiveSessionId(null);
            setActiveRunId(null);
          }
        }}
        sessions={sessions}
        activeSessionId={activeSessionId}
        activeRunId={activeRunId}
        featuredRuns={featuredRuns}
        onNewResearch={() => {
          setActiveSessionId(null);
          setActiveRunId(null);
          setActiveNav("home");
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
          showToast("已归档产品会话（底层研究档案不受影响）");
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
            attachments={draftAttachments}
            onUploadAttachment={handleUploadAttachment}
            onRemoveAttachment={handleRemoveAttachment}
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
            onCompareRun={(rid) => openCompareWith([rid])}
            onRecomputeNav={handleRecomputeNav}
            onPauseRun={handlePauseRun}
            onResumeRun={handleResumeRun}
            onRefreshRun={reloadRun}
          />
        )}

        {activeNav === "archive" && (
          <ArchiveView
            runs={runs}
            onOpenRun={openRun}
            onCompareSelected={(ids) => openCompareWith(ids)}
          />
        )}

        {activeNav === "compare" && (
          <CompareView
            runs={runs}
            initialIds={compareIds}
            theme={theme}
            onOpenRun={openRun}
          />
        )}

        {activeNav === "settings" && (
          <SettingsView
            capabilities={capabilities}
            theme={theme}
            onToggleTheme={() => setTheme((t) => (t === "light" ? "dark" : "light"))}
            onRefresh={loadBootstrap}
            onSavePersonalBudget={handleSavePersonalBudget}
          />
        )}

        {toast && (
          <div
            className="no-print fixed top-4 right-5 px-4 py-2 rounded-lg text-[12.5px] font-medium z-50"
            style={{
              background: "var(--accent)",
              color: "var(--accent-fg)",
              boxShadow: "var(--shadow-md)",
            }}
          >
            {toast}
          </div>
        )}
      </main>

      <LaunchModal
        open={launchModal.open}
        onClose={() => setLaunchModal((m) => ({ ...m, open: false }))}
        question={launchModal.question}
        mode={launchModal.mode}
        harness={launchModal.harness}
        model="deepseek-ai/DeepSeek-V4.1-Flash"
        budgetCny={launchModal.budget}
        attachmentCount={draftAttachments.length}
        capabilities={capabilities}
        onSaveDraft={async () => {
          setLaunchModal((m) => ({ ...m, open: false }));
          if (draftText.trim().length >= 6) {
            await handleSubmitDraft();
          } else {
            showToast("已保留当前本地草稿");
          }
        }}
        onConfirmLive={handleConfirmLiveLaunch}
      />
    </div>
  );
}
