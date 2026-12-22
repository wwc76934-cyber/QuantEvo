import React from "react";
import type { StatusInfo } from "../types/api";

export function BrandMark({ size = 24 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" fill="none" aria-hidden="true">
      <rect width="32" height="32" rx="8" fill="var(--accent)" />
      <circle cx="15" cy="15" r="7.4" stroke="var(--accent-fg)" strokeWidth="2.2" />
      <path d="M19.8 19.8L25 25" stroke="var(--accent-fg)" strokeWidth="2.2" strokeLinecap="round" />
      <path d="M11.2 17.5L14.2 13.6L16.7 15.6L19.6 11.4" stroke="var(--accent-fg)" strokeWidth="1.95" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

const DOT_COLORS: Record<StatusInfo["tone"], string> = {
  success: "var(--ok)",
  info: "var(--text-primary)",
  warning: "var(--warn)",
  danger: "var(--danger)",
  neutral: "var(--text-muted)",
};

export function StatusBadge({ status, compact = false }: { status: StatusInfo; compact?: boolean }) {
  const dotColor = DOT_COLORS[status.tone] || DOT_COLORS.neutral;
  return (
    <span
      title={status.explanation}
      className="inline-flex items-center gap-1.5 rounded-full font-medium whitespace-nowrap"
      style={{
        color: status.tone === "danger" ? "var(--danger)" : "var(--text-secondary)",
        backgroundColor: "var(--bg-surface)",
        border: "1px solid var(--border-subtle)",
        fontSize: compact ? "11.5px" : "12px",
        padding: compact ? "2px 8px" : "3px 10px",
      }}
    >
      <span className="w-1.5 h-1.5 rounded-full shrink-0" style={{ backgroundColor: dotColor }} />
      {status.label}
    </span>
  );
}
