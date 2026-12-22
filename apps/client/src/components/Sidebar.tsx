import React, { useMemo, useState } from "react";
import {
  Archive,
  BookOpen,
  Check,
  Edit3,
  GitCompareArrows,
  Home,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  Plus,
  Search,
  Settings,
  Star,
  Sun,
  Trash2,
  X,
} from "lucide-react";
import type { ProductSession, RunSummary } from "../types/api";
import { BrandMark } from "./BrandMark";

export type ActiveNav = "home" | "workspace" | "archive" | "compare" | "settings";

interface SidebarProps {
  collapsed: boolean;
  onToggleCollapse: () => void;
  activeNav: ActiveNav;
  onNavigate: (nav: ActiveNav) => void;
  sessions: ProductSession[];
  activeSessionId: string | null;
  activeRunId: string | null;
  featuredRuns: RunSummary[];
  onNewResearch: () => void;
  onSelectSession: (s: ProductSession) => void;
  onSelectRun: (runId: string) => void;
  onRenameSession: (id: string, title: string) => void;
  onToggleStar: (id: string, starred: boolean) => void;
  onArchiveSession: (id: string) => void;
  onDeleteSession: (id: string) => void;
  theme: "light" | "dark";
  onToggleTheme: () => void;
  backendOnline: boolean;
  archiveTotal: number | null;
}

function groupLabel(iso: string): string {
  const dt = new Date(iso);
  const diffDays = (Date.now() - dt.getTime()) / (1000 * 60 * 60 * 24);
  if (diffDays < 1) return "今天";
  if (diffDays < 7) return "近 7 天";
  return "更早";
}

export function Sidebar({
  collapsed,
  onToggleCollapse,
  activeNav,
  onNavigate,
  sessions,
  activeSessionId,
  activeRunId,
  featuredRuns,
  onNewResearch,
  onSelectSession,
  onSelectRun,
  onRenameSession,
  onToggleStar,
  onArchiveSession,
  onDeleteSession,
  theme,
  onToggleTheme,
  backendOnline,
  archiveTotal,
}: SidebarProps) {
  const [query, setQuery] = useState("");
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editText, setEditText] = useState("");

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return sessions;
    return sessions.filter((s) => s.title.toLowerCase().includes(q) || s.question.toLowerCase().includes(q));
  }, [sessions, query]);

  const starred = useMemo(() => filtered.filter((s) => s.starred), [filtered]);
  const grouped = useMemo(() => {
    const groups: Record<string, ProductSession[]> = {};
    for (const s of filtered.filter((x) => !x.starred)) {
      const g = groupLabel(s.updated_utc);
      (groups[g] ||= []).push(s);
    }
    return groups;
  }, [filtered]);

  const startEdit = (s: ProductSession, e: React.MouseEvent) => {
    e.stopPropagation();
    setEditingId(s.id);
    setEditText(s.title);
  };

  const commitEdit = (id: string) => {
    if (editText.trim()) onRenameSession(id, editText.trim());
    setEditingId(null);
  };

  if (collapsed) {
    return (
      <aside
        className="no-print flex flex-col items-center justify-between py-3 shrink-0 select-none"
        style={{ width: 56, background: "var(--bg-sidebar)", borderRight: "1px solid var(--border-subtle)" }}
      >
        <div className="flex flex-col items-center gap-2.5">
          <button
            type="button"
            onClick={onToggleCollapse}
            title="展开侧边栏"
            className="p-2 rounded-lg cursor-pointer transition-colors hover:bg-[var(--bg-hover)]"
            style={{ color: "var(--text-secondary)" }}
          >
            <PanelLeftOpen size={18} />
          </button>
          <button
            type="button"
            onClick={onNewResearch}
            title="新建研究"
            className="p-2 rounded-lg cursor-pointer transition-colors"
            style={{ background: "var(--accent)", color: "var(--accent-fg)" }}
          >
            <Plus size={17} />
          </button>
          <div className="w-6 my-1" style={{ borderTop: "1px solid var(--border-subtle)" }} />
          {[
            { id: "home" as const, icon: Home, label: "研究首页" },
            { id: "archive" as const, icon: BookOpen, label: "研究档案" },
            { id: "settings" as const, icon: Settings, label: "设置与环境" },
          ].map(({ id, icon: Icon, label }) => (
            <button
              key={id}
              type="button"
              onClick={() => onNavigate(id)}
              title={label}
              className="p-2 rounded-lg cursor-pointer transition-colors"
              style={{
                background: activeNav === id ? "var(--bg-hover)" : "transparent",
                color: activeNav === id ? "var(--text-primary)" : "var(--text-secondary)",
              }}
            >
              <Icon size={17} />
            </button>
          ))}
        </div>
        <button
          type="button"
          onClick={onToggleTheme}
          title={theme === "light" ? "切换深色模式" : "切换浅色模式"}
          className="p-2 rounded-lg cursor-pointer hover:bg-[var(--bg-hover)]"
          style={{ color: "var(--text-secondary)" }}
        >
          {theme === "light" ? <Moon size={16} /> : <Sun size={16} />}
        </button>
      </aside>
    );
  }

  const renderSessionRow = (s: ProductSession) => {
    const active = activeNav === "workspace" && activeSessionId === s.id;
    const isEditing = editingId === s.id;
    return (
      <div
        key={s.id}
        onClick={() => !isEditing && onSelectSession(s)}
        className="group flex items-center justify-between gap-1.5 px-2.5 py-1.5 rounded-lg cursor-pointer transition-colors text-[13px]"
        style={{
          background: active ? "var(--bg-hover)" : "transparent",
          color: active ? "var(--text-primary)" : "var(--text-secondary)",
        }}
      >
        {isEditing ? (
          <div className="flex items-center gap-1 flex-1 min-w-0" onClick={(e) => e.stopPropagation()}>
            <input
              autoFocus
              value={editText}
              onChange={(e) => setEditText(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") commitEdit(s.id);
                if (e.key === "Escape") setEditingId(null);
              }}
              className="w-full px-1.5 py-0.5 text-[12.5px] rounded outline-none"
              style={{ background: "var(--bg-surface)", border: "1px solid var(--accent)", color: "var(--text-primary)" }}
            />
            <button type="button" onClick={() => commitEdit(s.id)} className="p-0.5 cursor-pointer" style={{ color: "var(--ok)" }}>
              <Check size={13} />
            </button>
            <button type="button" onClick={() => setEditingId(null)} className="p-0.5 cursor-pointer" style={{ color: "var(--text-muted)" }}>
              <X size={13} />
            </button>
          </div>
        ) : (
          <>
            <span className="truncate flex-1">{s.title}</span>
            <div className="hidden group-hover:flex items-center gap-0.5 shrink-0">
              <button
                type="button"
                title={s.starred ? "取消收藏" : "收藏"}
                onClick={(e) => { e.stopPropagation(); onToggleStar(s.id, !s.starred); }}
                className="p-1 rounded hover:bg-[var(--bg-surface)] cursor-pointer"
                style={{ color: s.starred ? "var(--warn)" : "var(--text-muted)" }}
              >
                <Star size={12} fill={s.starred ? "currentColor" : "none"} />
              </button>
              <button
                type="button"
                title="重命名"
                onClick={(e) => startEdit(s, e)}
                className="p-1 rounded hover:bg-[var(--bg-surface)] cursor-pointer"
                style={{ color: "var(--text-muted)" }}
              >
                <Edit3 size={12} />
              </button>
              <button
                type="button"
                title="归档会话"
                onClick={(e) => { e.stopPropagation(); onArchiveSession(s.id); }}
                className="p-1 rounded hover:bg-[var(--bg-surface)] cursor-pointer"
                style={{ color: "var(--text-muted)" }}
              >
                <Archive size={12} />
              </button>
              <button
                type="button"
                title="移除会话记录（不影响底层研究档案）"
                onClick={(e) => { e.stopPropagation(); onDeleteSession(s.id); }}
                className="p-1 rounded hover:bg-[var(--bg-surface)] cursor-pointer"
                style={{ color: "var(--danger)" }}
              >
                <Trash2 size={12} />
              </button>
            </div>
          </>
        )}
      </div>
    );
  };

  return (
    <aside
      className="no-print flex flex-col shrink-0 h-full select-none"
      style={{ width: 258, background: "var(--bg-sidebar)", borderRight: "1px solid var(--border-subtle)" }}
    >
      {/* Top Header */}
      <div className="flex items-center justify-between px-3.5 pt-3.5 pb-2.5">
        <button
          type="button"
          onClick={() => onNavigate("home")}
          className="flex items-center gap-2 cursor-pointer"
        >
          <BrandMark size={24} />
          <span className="font-semibold text-[15px] tracking-tight" style={{ color: "var(--text-primary)" }}>
            QuantEvo
          </span>
        </button>
        <button
          type="button"
          onClick={onToggleCollapse}
          title="收起侧边栏"
          className="p-1.5 rounded-lg cursor-pointer hover:bg-[var(--bg-hover)] transition-colors"
          style={{ color: "var(--text-muted)" }}
        >
          <PanelLeftClose size={16} />
        </button>
      </div>

      {/* Primary Action */}
      <div className="px-3 pb-2.5">
        <button
          type="button"
          onClick={onNewResearch}
          className="w-full flex items-center justify-center gap-2 py-2 px-3 rounded-lg text-[13px] font-medium cursor-pointer transition-colors"
          style={{ background: "var(--bg-surface)", border: "1px solid var(--border-strong)", color: "var(--text-primary)", boxShadow: "var(--shadow-sm)" }}
        >
          <Plus size={15} style={{ color: "var(--accent)" }} />
          <span>新建研究</span>
        </button>
      </div>

      {/* Search */}
      <div className="px-3 pb-2.5">
        <div
          className="flex items-center gap-2 px-2.5 py-1.5 rounded-lg"
          style={{ background: "var(--bg-surface)", border: "1px solid var(--border-subtle)" }}
        >
          <Search size={13.5} style={{ color: "var(--text-muted)" }} />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="搜索历史会话..."
            className="w-full bg-transparent outline-none text-[12.5px]"
            style={{ color: "var(--text-primary)" }}
          />
          {query && (
            <button type="button" onClick={() => setQuery("")} className="cursor-pointer" style={{ color: "var(--text-muted)" }}>
              <X size={12} />
            </button>
          )}
        </div>
      </div>

      {/* Primary Nav */}
      <nav className="px-2.5 space-y-0.5 pb-2" style={{ borderBottom: "1px solid var(--border-subtle)" }}>
        {[
          { id: "home" as const, icon: Home, label: "研究首页", count: undefined },
          { id: "archive" as const, icon: BookOpen, label: "研究档案", count: archiveTotal },
          { id: "compare" as const, icon: GitCompareArrows, label: "研究对比", count: undefined },
          { id: "settings" as const, icon: Settings, label: "设置与环境", count: undefined },
        ].map(({ id, icon: Icon, label, count }) => {
          const active = activeNav === id;
          return (
            <button
              key={id}
              type="button"
              onClick={() => onNavigate(id)}
              className="w-full flex items-center justify-between px-2.5 py-1.5 rounded-lg text-[13px] font-medium cursor-pointer transition-colors"
              style={{
                background: active ? "var(--bg-hover)" : "transparent",
                color: active ? "var(--text-primary)" : "var(--text-secondary)",
              }}
            >
              <span className="flex items-center gap-2.5">
                <Icon size={15.5} style={{ color: active ? "var(--accent)" : "var(--text-muted)" }} />
                {label}
              </span>
              {count !== undefined && (
                <span className="text-[11px] tabular-nums px-1.5 py-0.5 rounded-md" style={{ background: "var(--bg-subtle)", color: "var(--text-muted)" }}>
                  {count === null ? "—" : count}
                </span>
              )}
            </button>
          );
        })}
      </nav>

      {/* Scrollable Sessions + Featured Real Archives */}
      <div className="flex-1 overflow-y-auto px-2.5 py-3 space-y-4">
        {starred.length > 0 && (
          <div>
            <div className="px-2.5 mb-1 text-[11px] font-medium uppercase tracking-wider" style={{ color: "var(--text-muted)" }}>
              收藏研究
            </div>
            <div className="space-y-0.5">{starred.map(renderSessionRow)}</div>
          </div>
        )}

        {Object.entries(grouped).map(([label, list]) => (
          <div key={label}>
            <div className="px-2.5 mb-1 text-[11px] font-medium uppercase tracking-wider" style={{ color: "var(--text-muted)" }}>
              {label}
            </div>
            <div className="space-y-0.5">{list.map(renderSessionRow)}</div>
          </div>
        ))}

        <div>
          <div className="px-2.5 mb-1 flex items-center justify-between">
            <span className="text-[11px] font-medium uppercase tracking-wider" style={{ color: "var(--text-muted)" }}>
              重点历史档案
            </span>
          </div>
          <div className="space-y-0.5">
            {featuredRuns.slice(0, 6).map((r) => {
              const active = activeNav === "workspace" && activeRunId === r.id && !activeSessionId;
              return (
                <button
                  key={r.id}
                  type="button"
                  onClick={() => onSelectRun(r.id)}
                  className="w-full text-left flex items-center justify-between gap-2 px-2.5 py-1.5 rounded-lg text-[12.5px] cursor-pointer transition-colors hover:bg-[var(--bg-hover)]"
                  style={{
                    background: active ? "var(--bg-hover)" : "transparent",
                    color: active ? "var(--text-primary)" : "var(--text-secondary)",
                  }}
                >
                  <span className="truncate flex-1">{r.title}</span>
                  <span
                    className="w-1.5 h-1.5 rounded-full shrink-0"
                    title={r.status_info.label}
                    style={{
                      background:
                        r.status_info.tone === "success"
                          ? "var(--ok)"
                          : r.status_info.tone === "info"
                          ? "var(--info)"
                          : r.status_info.tone === "warning"
                          ? "var(--warn)"
                          : "var(--danger)",
                    }}
                  />
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* Footer */}
      <div
        className="flex items-center justify-between px-3.5 py-2.5 text-[12px]"
        style={{ borderTop: "1px solid var(--border-subtle)", color: "var(--text-muted)" }}
      >
        <div className="flex items-center gap-1.5">
          <span
            className="w-2 h-2 rounded-full"
            style={{ background: backendOnline ? "var(--ok)" : "var(--danger)" }}
          />
          <span>{backendOnline ? "本地服务已连接" : "后端离线"}</span>
        </div>
        <button
          type="button"
          onClick={onToggleTheme}
          title={theme === "light" ? "切换深色主题" : "切换浅色主题"}
          className="inline-flex items-center gap-1 px-2 py-1 rounded-md cursor-pointer hover:bg-[var(--bg-hover)] transition-colors"
          style={{ color: "var(--text-secondary)" }}
        >
          {theme === "light" ? <Moon size={13.5} /> : <Sun size={13.5} />}
          <span>{theme === "light" ? "深色" : "浅色"}</span>
        </button>
      </div>
    </aside>
  );
}
