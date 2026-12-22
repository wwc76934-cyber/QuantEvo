import React, { useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, Lock, ShieldAlert, X } from "lucide-react";
import type { Capabilities } from "../types/api";

interface LaunchModalProps {
  open: boolean;
  onClose: () => void;
  question: string;
  mode: string;
  harness: string;
  model: string;
  budgetCny: number;
  capabilities: Capabilities | null;
  onSaveDraft: () => void;
  onConfirmLive: () => void;
}

export function LaunchModal({
  open,
  onClose,
  question,
  mode,
  harness,
  model,
  budgetCny,
  capabilities,
  onSaveDraft,
  onConfirmLive,
}: LaunchModalProps) {
  const [ackBudget, setAckBudget] = useState(false);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;
  const ready = Boolean(capabilities?.live_research_ready);
  const blockers = capabilities?.blockers || [];

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="发起真实本地研究确认"
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      style={{ background: "rgba(18, 19, 21, 0.45)" }}
      onClick={onClose}
    >
      <div
        className="w-full max-w-lg rounded-xl overflow-hidden"
        style={{ background: "var(--bg-surface)", border: "1px solid var(--border-strong)", boxShadow: "var(--shadow-md)" }}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between px-5 py-3.5" style={{ borderBottom: "1px solid var(--border-subtle)" }}>
          <h3 className="text-[15px] font-semibold">发起真实本地研究确认</h3>
          <button type="button" onClick={onClose} className="p-1 rounded-md cursor-pointer hover:bg-[var(--bg-hover)]" style={{ color: "var(--text-muted)" }}>
            <X size={16} />
          </button>
        </div>

        <div className="px-5 py-4 space-y-4 text-[13px]">
          <div className="p-3 rounded-lg" style={{ background: "var(--bg-subtle)" }}>
            <div className="text-[11.5px] mb-1" style={{ color: "var(--text-muted)" }}>研究问题</div>
            <div className="leading-relaxed">{question}</div>
          </div>

          <div className="grid grid-cols-2 gap-3 text-[12.5px]">
            <div>
              <span style={{ color: "var(--text-muted)" }}>研究模式：</span>
              <span className="font-medium">{mode}（方案 {harness}）</span>
            </div>
            <div>
              <span style={{ color: "var(--text-muted)" }}>模型：</span>
              <span className="font-medium">DeepSeek V4.1 Flash</span>
            </div>
            <div>
              <span style={{ color: "var(--text-muted)" }}>主研究预算上限：</span>
              <span className="font-semibold tabular-nums">¥{budgetCny.toFixed(2)}</span>
            </div>
            <div>
              <span style={{ color: "var(--text-muted)" }}>独立审查预估额外费：</span>
              <span className="tabular-nums">约 ¥0.10–0.20</span>
            </div>
          </div>

          <div className="flex items-start gap-2 text-[12px] p-3 rounded-lg" style={{ background: "var(--info-bg)", color: "var(--info)" }}>
            <ShieldAlert size={15} className="shrink-0 mt-0.5" />
            <span>
              严格隔离承诺：客户端不会复用 P05-O 正式实验授权，也不会写入或消耗 P05-O 正式实验账本。
            </span>
          </div>

          {!ready && (
            <div className="space-y-2">
              <div className="text-[12px] font-semibold flex items-center gap-1.5" style={{ color: "var(--warn)" }}>
                <Lock size={13.5} />
                <span>当前未满足真实付费启动条件（已安全拦截）</span>
              </div>
              <div className="space-y-1.5">
                {blockers.map((b) => (
                  <div key={b.code} className="p-2.5 rounded-lg text-[12px]" style={{ background: "var(--warn-bg)" }}>
                    <div className="font-medium" style={{ color: "var(--warn)" }}>{b.title}</div>
                    <div className="mt-0.5" style={{ color: "var(--text-secondary)" }}>{b.detail}</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {ready && (
            <label className="flex items-start gap-2 text-[12.5px] cursor-pointer">
              <input type="checkbox" checked={ackBudget} onChange={(e) => setAckBudget(e.target.checked)} className="mt-1" />
              <span>我已知晓本次研究将调用模型 API 并产生费用（上限 ¥{budgetCny.toFixed(2)} + 独立审查费）。</span>
            </label>
          )}
        </div>

        <div
          className="flex items-center justify-end gap-2.5 px-5 py-3.5"
          style={{ borderTop: "1px solid var(--border-subtle)", background: "var(--bg-canvas)" }}
        >
          <button
            type="button"
            onClick={onSaveDraft}
            className="px-3.5 py-1.5 rounded-lg text-[13px] font-medium cursor-pointer transition-colors"
            style={{ background: "var(--bg-surface)", border: "1px solid var(--border-strong)", color: "var(--text-primary)" }}
          >
            保存为本地草稿（免费）
          </button>
          <button
            type="button"
            disabled={!ready || !ackBudget}
            onClick={onConfirmLive}
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-[13px] font-medium transition-opacity"
            style={{
              background: "var(--accent)",
              color: "#FAF9F6",
              opacity: ready && ackBudget ? 1 : 0.45,
              cursor: ready && ackBudget ? "pointer" : "not-allowed",
            }}
          >
            {ready ? <CheckCircle2 size={14} /> : <AlertCircle size={14} />}
            <span>启动真实研究</span>
          </button>
        </div>
      </div>
    </div>
  );
}
