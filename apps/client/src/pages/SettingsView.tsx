import React, { useEffect, useState } from "react";
import { CheckCircle2, ChevronDown, ChevronRight, Lock, Moon, RefreshCw, Save, Shield, Sun, Unlock, XCircle } from "lucide-react";
import type { Capabilities } from "../types/api";

interface SettingsViewProps {
  capabilities: Capabilities | null;
  theme: "light" | "dark";
  onToggleTheme: () => void;
  onRefresh: () => void;
  onSavePersonalBudget: (enabled: boolean, capCny: number, perRunCny: number) => Promise<void>;
}

function StatusRow({
  label,
  value,
  ok,
  sub,
}: {
  label: string;
  value: string;
  ok?: boolean;
  sub?: string;
}) {
  return (
    <div className="flex items-start justify-between gap-4 py-3.5" style={{ borderBottom: "1px solid var(--border-subtle)" }}>
      <div className="min-w-0">
        <div className="text-[13.5px] font-medium">{label}</div>
        {sub && <div className="text-[12px] mt-0.5" style={{ color: "var(--text-muted)" }}>{sub}</div>}
      </div>
      <div className="flex items-center gap-1.5 text-[13px] shrink-0 font-medium">
        {ok === true && <CheckCircle2 size={14} style={{ color: "var(--ok)" }} />}
        {ok === false && <XCircle size={14} style={{ color: "var(--warn)" }} />}
        <span style={{ color: ok === false ? "var(--warn)" : "var(--text-primary)" }}>{value}</span>
      </div>
    </div>
  );
}

export function SettingsView({ capabilities, theme, onToggleTheme, onRefresh, onSavePersonalBudget }: SettingsViewProps) {
  const [showAdvanced, setShowAdvanced] = useState(false);
  const pb = capabilities?.personal_budget;
  const [pbEnabled, setPbEnabled] = useState(Boolean(pb?.enabled));
  const [pbCap, setPbCap] = useState(pb ? String(pb.cap_cny) : "5.00");
  const [pbPerRun, setPbPerRun] = useState(pb ? String(pb.per_run_default_cny) : "1.00");
  const [savingPb, setSavingPb] = useState(false);
  const [pbErr, setPbErr] = useState<string | null>(null);

  useEffect(() => {
    if (pb) {
      setPbEnabled(pb.enabled);
      setPbCap(pb.cap_cny > 0 ? pb.cap_cny.toFixed(2) : "5.00");
      setPbPerRun(pb.per_run_default_cny.toFixed(2));
    }
  }, [pb?.enabled, pb?.cap_cny, pb?.per_run_default_cny]);

  const handleSaveBudget = async () => {
    setPbErr(null);
    const capVal = Number(pbCap);
    const perVal = Number(pbPerRun);
    if (Number.isNaN(capVal) || Number.isNaN(perVal)) {
      setPbErr("请输入合法的金额数字。");
      return;
    }
    setSavingPb(true);
    try {
      await onSavePersonalBudget(pbEnabled, pbEnabled ? capVal : 0.0, perVal);
    } catch (err) {
      setPbErr(err instanceof Error ? err.message : "保存失败");
    } finally {
      setSavingPb(false);
    }
  };

  return (
    <div className="flex-1 overflow-y-auto px-6 py-7">
      <div className="mx-auto max-w-[780px] space-y-8">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-[20px] font-semibold tracking-tight">设置与运行环境</h1>
            <p className="text-[13px] mt-1" style={{ color: "var(--text-secondary)" }}>
              管理纯白/深色外观、独立个人预算账本、本地研究依赖状态及 P05-O 隔离边界。前端严禁接触任何 API 密钥明文。
            </p>
          </div>
          <button
            type="button"
            onClick={onRefresh}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-[12.5px] font-medium cursor-pointer hover:bg-[var(--bg-hover)]"
            style={{ background: "var(--bg-surface)", border: "1px solid var(--border-strong)" }}
          >
            <RefreshCw size={13} />
            <span>重新检测</span>
          </button>
        </div>

        {/* Appearance */}
        <section>
          <h2 className="text-[12px] font-semibold uppercase tracking-wider mb-2" style={{ color: "var(--text-muted)" }}>
            外观主题
          </h2>
          <div
            className="rounded-xl px-4 py-3 flex items-center justify-between"
            style={{ background: "var(--bg-surface)", border: "1px solid var(--border-subtle)" }}
          >
            <div>
              <div className="text-[13.5px] font-medium">界面配色模式</div>
              <div className="text-[12px]" style={{ color: "var(--text-muted)" }}>
                默认采用极简纯白浅色主视觉，支持随时切换完整深色模式
              </div>
            </div>
            <button
              type="button"
              onClick={onToggleTheme}
              className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-[12.5px] font-medium cursor-pointer hover:bg-[var(--bg-hover)]"
              style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-strong)", color: "var(--text-primary)" }}
            >
              {theme === "light" ? <Moon size={14} /> : <Sun size={14} />}
              <span>{theme === "light" ? "当前：纯白浅色（切换深色）" : "当前：深色（切换纯白浅色）"}</span>
            </button>
          </div>
        </section>

        {/* Independent Personal Budget Ledger (UI-02) */}
        <section>
          <h2 className="text-[12px] font-semibold uppercase tracking-wider mb-2" style={{ color: "var(--text-muted)" }}>
            个人独立预算账本（与 P05-O 完全解耦）
          </h2>
          <div className="rounded-xl p-4 space-y-4" style={{ background: "var(--bg-surface)", border: "1px solid var(--border-subtle)" }}>
            <div className="flex items-start justify-between gap-4">
              <div className="flex items-start gap-2.5">
                {pb?.enabled ? (
                  <Unlock size={15} className="shrink-0 mt-0.5" style={{ color: "var(--ok)" }} />
                ) : (
                  <Lock size={15} className="shrink-0 mt-0.5" style={{ color: "var(--text-muted)" }} />
                )}
                <div>
                  <div className="text-[13.5px] font-medium">
                    个人实时研究开关：{pb?.enabled ? `已启用（余额 ¥${pb.remaining_cny.toFixed(2)} / ¥${pb.cap_cny.toFixed(2)}）` : "默认锁定（零意外消费）"}
                  </div>
                  <div className="text-[12px] mt-0.5" style={{ color: "var(--text-secondary)" }}>
                    账本文件：<code className="font-mono-code">{pb?.ledger_name || "personal.sqlite3"}</code> · 已记账{" "}
                    <span className="tabular-nums font-medium">¥{(pb?.spent_cny ?? 0).toFixed(4)}</span>（{pb?.tickets ?? 0} 条票据）。
                    与 <code className="font-mono-code">.lab/p05o/ledger/shared.sqlite3</code> 物理隔离。
                  </div>
                </div>
              </div>
              <label className="inline-flex items-center gap-2 text-[12.5px] font-medium cursor-pointer shrink-0">
                <input
                  type="checkbox"
                  checked={pbEnabled}
                  onChange={(e) => setPbEnabled(e.target.checked)}
                />
                <span>允许个人付费研究</span>
              </label>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2" style={{ borderTop: "1px solid var(--border-subtle)" }}>
              <label className="space-y-1 text-[12px]">
                <span style={{ color: "var(--text-secondary)" }}>个人账本总上限（人民币 ¥）</span>
                <input
                  type="number"
                  min={0}
                  max={200}
                  step={0.5}
                  disabled={!pbEnabled}
                  value={pbCap}
                  onChange={(e) => setPbCap(e.target.value)}
                  className="w-full px-3 py-1.5 rounded-lg outline-none text-[13px] tabular-nums disabled:opacity-50"
                  style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-strong)", color: "var(--text-primary)" }}
                />
              </label>
              <label className="space-y-1 text-[12px]">
                <span style={{ color: "var(--text-secondary)" }}>单次默认研究上限（¥0.10 – ¥1.50）</span>
                <input
                  type="number"
                  min={0.1}
                  max={1.5}
                  step={0.1}
                  value={pbPerRun}
                  onChange={(e) => setPbPerRun(e.target.value)}
                  className="w-full px-3 py-1.5 rounded-lg outline-none text-[13px] tabular-nums"
                  style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-strong)", color: "var(--text-primary)" }}
                />
              </label>
            </div>

            {pbErr && (
              <div className="text-[12px]" style={{ color: "var(--danger)" }}>{pbErr}</div>
            )}

            <div className="flex items-center justify-between pt-1">
              <span className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
                启用后仍需服务端配置 API 凭据及 Docker 环境，并在每次启动前二次确认预算。
              </span>
              <button
                type="button"
                disabled={savingPb}
                onClick={handleSaveBudget}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-[12.5px] font-medium cursor-pointer disabled:opacity-50"
                style={{ background: "var(--accent)", color: "var(--accent-fg)" }}
              >
                <Save size={13} />
                <span>{savingPb ? "保存中…" : "保存个人预算设置"}</span>
              </button>
            </div>
          </div>
        </section>

        {/* Runtime Environment */}
        <section>
          <h2 className="text-[12px] font-semibold uppercase tracking-wider mb-2" style={{ color: "var(--text-muted)" }}>
            本地运行环境与数据状态
          </h2>
          <div className="rounded-xl px-4" style={{ background: "var(--bg-surface)", border: "1px solid var(--border-subtle)" }}>
            <StatusRow
              label="工作区与产品分支"
              value={capabilities ? `${capabilities.git.branch} (${capabilities.git.commit})` : "检测中…"}
              sub={`${capabilities?.app_version || "QuantEvo UI-02"} · Python ${capabilities?.python_version || "—"}`}
              ok={Boolean(capabilities)}
            />
            <StatusRow
              label="Docker 隔离计算环境"
              value={capabilities?.docker.running ? `运行中 (v${capabilities.docker.version})` : "未运行"}
              sub={capabilities?.docker.running ? `Pi 镜像 (${capabilities.docker.pi_image})：${capabilities.docker.pi_image_ready ? "已就绪" : "缺失"}` : capabilities?.docker.detail}
              ok={Boolean(capabilities?.docker.running && capabilities?.docker.pi_image_ready)}
            />
            <StatusRow
              label="中证500 历史行情面板与宽表缓存 (2009–2025)"
              value={
                capabilities?.panel.available
                  ? `就绪 (面板 ${capabilities.panel.size_mb} MB${capabilities.panel.wide_cache_ready ? ` · 宽表 ${capabilities.panel.wide_cache_mb} MB` : ""})`
                  : "本地未挂载"
              }
              sub={
                capabilities?.nav_recompute_ready
                  ? "支持零模型费用本地复算 2017–2025 真实逐日净值与回撤曲线"
                  : "离线研究档案不依赖原始行情面板，随时可完整浏览"
              }
              ok={Boolean(capabilities?.panel.available)}
            />
            <StatusRow
              label="模型供应商凭据（SiliconFlow）"
              value={capabilities?.api_credentials.configured ? "已配置（仅服务端可见）" : "未配置"}
              sub="出于安全要求，API 密钥绝不会发送至浏览器、LocalStorage 或日志"
              ok={Boolean(capabilities?.api_credentials.configured)}
            />
            <div className="py-3.5 flex items-start justify-between gap-4">
              <div>
                <div className="text-[13.5px] font-medium">已验证可用模型</div>
                <div className="text-[12px] mt-0.5" style={{ color: "var(--text-muted)" }}>
                  仅展示真实已接入模型（已禁用 DeepSeek V3.2）
                </div>
              </div>
              <div className="text-right">
                <div className="text-[13px] font-medium">DeepSeek V4.1 Flash</div>
                <div className="text-[11.5px] font-mono-code" style={{ color: "var(--text-muted)" }}>
                  deepseek-ai/DeepSeek-V4.1-Flash · 1M ctx
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* P05-O Isolation */}
        <section>
          <h2 className="text-[12px] font-semibold uppercase tracking-wider mb-2" style={{ color: "var(--text-muted)" }}>
            P05-O 正式研究主线隔离状态
          </h2>
          <div className="rounded-xl p-4 space-y-2.5" style={{ background: "var(--bg-surface)", border: "1px solid var(--border-subtle)" }}>
            <div className="flex items-start gap-2.5 text-[13px]">
              <Shield size={16} className="shrink-0 mt-0.5" style={{ color: "var(--text-primary)" }} />
              <div>
                <div className="font-medium">P05-O 正式实验主线严格只读隔离</div>
                <p className="text-[12.5px] mt-0.5" style={{ color: "var(--text-secondary)" }}>
                  {capabilities?.p05o_isolation.note}
                </p>
                <p className="text-[12px] mt-1" style={{ color: "var(--text-muted)" }}>
                  P05-O 历史账本只读观测：
                  {capabilities?.p05o_isolation.p05o_ledger_ro.p05o_spent_cny != null
                    ? ` 本地 P05-O 已记账 ¥${capabilities.p05o_isolation.p05o_ledger_ro.p05o_spent_cny.toFixed(4)}（K–O 累计上限 ¥20.00，只读保护）`
                    : capabilities?.p05o_isolation.p05o_ledger_ro.p05o_cumulative_cny != null
                    ? ` 归档 K–O 累计 ¥${capabilities.p05o_isolation.p05o_ledger_ro.p05o_cumulative_cny.toFixed(4)} / ¥20.00（只读保护）`
                    : " 只读保护模式"}
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* Advanced Diagnostics */}
        <section>
          <button
            type="button"
            onClick={() => setShowAdvanced((v) => !v)}
            className="inline-flex items-center gap-1.5 text-[12.5px] font-medium cursor-pointer"
            style={{ color: "var(--text-secondary)" }}
          >
            {showAdvanced ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
            <span>高级调试信息与 CLI 适配映射</span>
          </button>
          {showAdvanced && capabilities && (
            <div
              className="mt-2.5 rounded-xl p-4 space-y-2 font-mono-code text-[12px]"
              style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-subtle)", color: "var(--text-secondary)" }}
            >
              {Object.entries(capabilities.cli_entrypoints).map(([k, cmd]) => (
                <div key={k} className="flex flex-col sm:flex-row sm:items-center gap-1 sm:gap-3">
                  <span className="font-semibold w-24 shrink-0" style={{ color: "var(--text-primary)" }}>{k}</span>
                  <span className="break-all">{cmd}</span>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
