import React, { useState } from "react";
import { CheckCircle2, ChevronDown, ChevronRight, Lock, Moon, RefreshCw, Shield, Sun, XCircle } from "lucide-react";
import type { Capabilities } from "../types/api";

interface SettingsViewProps {
  capabilities: Capabilities | null;
  theme: "light" | "dark";
  onToggleTheme: () => void;
  onRefresh: () => void;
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

export function SettingsView({ capabilities, theme, onToggleTheme, onRefresh }: SettingsViewProps) {
  const [showAdvanced, setShowAdvanced] = useState(false);

  return (
    <div className="flex-1 overflow-y-auto px-6 py-7">
      <div className="mx-auto max-w-[780px] space-y-8">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-[20px] font-semibold tracking-tight">设置与运行环境</h1>
            <p className="text-[13px] mt-1" style={{ color: "var(--text-secondary)" }}>
              管理界面外观、查看本地研究依赖状态及 P05-O 预算隔离边界。前端严禁接触任何 API 密钥明文。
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
                默认采用低疲劳浅色阅读主题，支持随时切换完整深色模式
              </div>
            </div>
            <button
              type="button"
              onClick={onToggleTheme}
              className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-[12.5px] font-medium cursor-pointer"
              style={{ background: "var(--bg-subtle)", border: "1px solid var(--border-strong)", color: "var(--text-primary)" }}
            >
              {theme === "light" ? <Moon size={14} /> : <Sun size={14} />}
              <span>{theme === "light" ? "当前：浅色（切换深色）" : "当前：深色（切换浅色）"}</span>
            </button>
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
              sub={`独立产品工作区：${capabilities?.workspace_name || "—"} · Python ${capabilities?.python_version || "—"}`}
              ok={Boolean(capabilities)}
            />
            <StatusRow
              label="Docker 隔离计算环境"
              value={capabilities?.docker.running ? `运行中 (v${capabilities.docker.version})` : "未运行"}
              sub={capabilities?.docker.running ? `Pi 镜像 (${capabilities.docker.pi_image})：${capabilities.docker.pi_image_ready ? "已就绪" : "缺失"}` : capabilities?.docker.detail}
              ok={Boolean(capabilities?.docker.running && capabilities?.docker.pi_image_ready)}
            />
            <StatusRow
              label="中证500 历史行情面板 (2009–2025)"
              value={capabilities?.panel.available ? `可用 (${capabilities.panel.size_mb} MB)` : "本地未挂载"}
              sub="离线研究档案不依赖原始行情面板，随时可完整浏览"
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

        {/* Budget & P05-O Isolation */}
        <section>
          <h2 className="text-[12px] font-semibold uppercase tracking-wider mb-2" style={{ color: "var(--text-muted)" }}>
            预算安全与 P05-O 隔离边界
          </h2>
          <div className="rounded-xl p-4 space-y-3" style={{ background: "var(--bg-surface)", border: "1px solid var(--border-subtle)" }}>
            <div className="flex items-start gap-2.5 text-[13px]">
              <Shield size={16} className="shrink-0 mt-0.5" style={{ color: "var(--accent)" }} />
              <div>
                <div className="font-medium">P05-O 正式实验主线严格隔离</div>
                <p className="text-[12.5px] mt-0.5" style={{ color: "var(--text-secondary)" }}>
                  {capabilities?.p05o_isolation.note}
                </p>
              </div>
            </div>
            <div className="flex items-start gap-2.5 text-[13px] pt-2" style={{ borderTop: "1px solid var(--border-subtle)" }}>
              <Lock size={15} className="shrink-0 mt-0.5" style={{ color: "var(--warn)" }} />
              <div>
                <div className="font-medium">
                  真实付费执行：{capabilities?.paid_execution_enabled ? `已显式解锁 (上限 ¥${capabilities.personal_budget_cap_cny.toFixed(2)})` : "默认关闭（零意外消费）"}
                </div>
                <p className="text-[12.5px] mt-0.5" style={{ color: "var(--text-secondary)" }}>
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
            <div className="mt-2.5 rounded-xl p-4 space-y-3" style={{ background: "var(--bg-surface)", border: "1px solid var(--border-subtle)" }}>
              <div className="text-[12px] font-medium" style={{ color: "var(--text-secondary)" }}>底层 QuantEvo 受控 CLI 入口</div>
              <div className="space-y-1.5 font-mono-code text-[11.5px]" style={{ color: "var(--text-secondary)" }}>
                {Object.entries(capabilities.cli_entrypoints).map(([k, cmd]) => (
                  <div key={k} className="flex gap-2">
                    <span className="w-20 shrink-0" style={{ color: "var(--accent)" }}>{k}</span>
                    <span className="break-all">{cmd}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
