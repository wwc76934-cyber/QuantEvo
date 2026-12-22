import React from "react";
import type { StatusInfo } from "../types/api";

export function BrandMark({ size = 24 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" fill="none" aria-hidden="true">
      <rect width="32" height="32" rx="8" fill="var(--accent)" />
      <circle cx="15" cy="15" r="7.4" stroke="#FAF9F6" strokeWidth="2.2" />
      <path d="M19.8 19.8L25 25" stroke="#FAF9F6" strokeWidth="2.2" strokeLinecap="round" />
      <path d="M11.2 17.5L14.2 13.6L16.7 15.6L19.6 11.4" stroke="#FAF9F6" strokeWidth="1.95" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

const TONE_STYLES: Record<StatusInfo["tone"], { color: string; bg: string }> = {
  success: { color: "var(--ok)", bg: "var(--ok-bg)" },
  info: { color: "var(--info)", bg: "var(--info-bg)" },
  warning: { color: "var(--warn)", bg: "var(--warn-bg)" },
  danger: { color: "var(--danger)", bg: "var(--danger-bg)" },
  neutral: { color: "var(--text-secondary)", bg: "var(--bg-subtle)" },
};

export function StatusBadge({ status, compact = false }: { status: StatusInfo; compact?: boolean }) {
  const st = TONE_STYLES[status.tone] || TONE_STYLES.neutral;
  return (
    <span
      title={status.explanation}
      className="inline-flex items-center gap-1.5 rounded-full font-medium whitespace-nowrap"
      style={{
        color: st.color,
        backgroundColor: st.bg,
        fontSize: compact ? "11.5px" : "12px",
        padding: compact ? "2px 8px" : "3px 10px",
      }}
    >
      <span className="w-1.5 h-1.5 rounded-full shrink-0" style={{ backgroundColor: st.color }} />
      {status.label}
    </span>
  );
}
