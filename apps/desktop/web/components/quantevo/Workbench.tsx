"use client";

import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { api } from "./api";
import { ExperimentView } from "./Experiment";
import { ExperimentList, Library } from "./Library";
import { Settings } from "./Settings";

type View = "chat" | "library" | "settings";

const ICONS: Record<string, string> = {
  chat: "M4 5h16v11H9l-5 4z",
  library: "M4 4h5v16H4zM11 4h4v16h-4zM17 5l3-.6 2 15-3 .6z",
  panel: "M3 4h18v16H3zM14 4v16",
  settings: "M4 7h10M18 7h2M14 5v4M4 17h2M10 17h10M6 15v4",
};

/**
 * Wraps Pi Web's shell with the research rail, library, settings and the result panel.
 * The chat stays mounted under the other views so a running turn is never interrupted.
 */
export function Workbench({ children }: { children: ReactNode }) {
  const [view, setView] = useState<View>("chat");
  const [items, setItems] = useState<any[]>([]);
  const [open, setOpen] = useState(false);
  const [selected, setSelected] = useState("");
  const [width, setWidth] = useState(440);
  const [wide, setWide] = useState(false);
  const seen = useRef({ session: "", count: 0 });

  const refresh = useCallback(async () => {
    const session = new URLSearchParams(window.location.search).get("session") ?? "";
    const list = session ? (await api(`q/experiments?session_id=${encodeURIComponent(session)}`)).experiments : [];
    const previous = seen.current;
    seen.current = { session, count: list.length };
    setItems(list);
    if (session !== previous.session) {
      setSelected(list[0]?.id ?? "");
      setOpen(list.length > 0 && window.innerWidth >= 1280);
    } else if (list.length > previous.count) {
      // A new result arrived in this conversation: show it.
      setSelected(list[0].id);
      setOpen(true);
    }
  }, []);

  useEffect(() => {
    const tick = () => void refresh().catch(() => {});
    tick();
    const timer = setInterval(tick, 2500);
    return () => clearInterval(timer);
  }, [refresh]);

  const drag = (event: React.PointerEvent) => {
    const move = (e: PointerEvent) => setWidth(Math.min(Math.max(window.innerWidth - e.clientX, 340), Math.max(340, window.innerWidth - 820)));
    const up = () => { window.removeEventListener("pointermove", move); window.removeEventListener("pointerup", up); };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
    event.preventDefault();
  };

  const rail = (key: string, label: string, active: boolean, onClick: () => void) => (
    <button type="button" key={key} className={active ? "is-active" : ""} title={label} onClick={onClick}>
      <svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" aria-hidden="true"><path d={ICONS[key]} /></svg>
      <span>{label}</span>
    </button>
  );

  return (
    <div className="qe-shell">
      <nav className="qe-rail" aria-label="主导航">
        {rail("chat", "对话", view === "chat", () => setView("chat"))}
        {rail("library", "研究库", view === "library", () => setView("library"))}
        {rail("panel", "结果", view === "chat" && open, () => { setView("chat"); setOpen(view !== "chat" || !open); })}
        <span className="qe-grow" />
        {rail("settings", "设置", view === "settings", () => setView("settings"))}
      </nav>
      <div className="qe-stage">
        <div className="qe-chat" style={{ visibility: view === "chat" ? "visible" : "hidden" }}>{children}</div>
        {view !== "chat" && (
          <div className="qe-overlay" onClick={(e) => { if ((e.target as HTMLElement).closest(".qe-actions button")?.textContent?.startsWith("在对话中")) setView("chat"); }}>
            {view === "library" ? <Library /> : <Settings />}
          </div>
        )}
      </div>
      {view === "chat" && open && (
        <aside className={wide ? "qe-panel is-wide" : "qe-panel"} style={{ width }}>
          <div className="qe-resize" onPointerDown={drag} role="separator" aria-orientation="vertical" />
          <header>
            <h2>本次研究</h2>
            <button type="button" onClick={() => setWide((w) => !w)}>{wide ? "还原" : "放大"}</button>
            <button type="button" onClick={() => setOpen(false)}>关闭</button>
          </header>
          <div className="qe-panel-body">
            <ExperimentList items={items} selected={selected} onSelect={setSelected} />
            {selected && <ExperimentView id={selected} />}
          </div>
        </aside>
      )}
    </div>
  );
}
