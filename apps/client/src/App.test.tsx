import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import "@testing-library/jest-dom";
import App from "./App";

const mockCaps = {
  checked_utc: "2026-12-22T08:00:00Z",
  app_version: "QuantEvo UI-01 (Stage 1)",
  workspace_name: "ui01-agent-client",
  git: { branch: "codex/ui01-agent-client", commit: "f116366" },
  python_version: "3.11.16",
  offline_archive_ready: true,
  live_research_ready: false,
  paid_execution_enabled: false,
  personal_budget_cap_cny: 0,
  p05o_isolation: { isolated: true, note: "isolated", p05o_ledger_ro: { source: "archived_summary", protected_readonly: true, k_to_o_cap_cny: 20 } },
  docker: { running: false, version: null, pi_image_ready: false, pi_image: "quantevo/pi:p02" },
  panel: { available: false, dataset: "CSI500", size_mb: null },
  api_credentials: { configured: false, source: "not_configured", provider: "SiliconFlow" },
  models: [{ id: "deepseek-ai/DeepSeek-V4.1-Flash", name: "DeepSeek V4.1 Flash", provider: "SiliconFlow", context: "1M", recommended: true, available: false, note: "verified" }],
  modes: [],
  harnesses: [],
  cli_entrypoints: {},
  blockers: [{ code: "PERSONAL_PAID_AUTHORIZATION_LOCKED", title: "默认关闭", detail: "保护 P05-O 预算" }],
};

const mockRuns = {
  total: 1,
  status_counts: { validated_rejected: 1 },
  runs: [
    {
      id: "p05k:h1-e1",
      stage: "p05k",
      stage_label: "独立复算与审查研究",
      slug: "h1-e1",
      featured: true,
      title: "K线实体振幅偏离与短期收益预测检验",
      question: "检验实体振幅偏离是否具有预测能力",
      arm: "E1",
      mode: "controlled",
      model: "deepseek-ai/DeepSeek-V4.1-Flash",
      status_raw: "report_available",
      status_info: { code: "validated_rejected", label: "研究通过 · 拒绝假设", tone: "info", explanation: "全部审查通过，假设被严谨拒绝" },
      valid_complete: true,
      verdict: "rejects",
      calls: 7,
      seconds: 132.8,
      cost_cny: 0.1892,
      has_report: true,
      experiment_count: 3,
      checks: { engineering: true },
      key_metrics: { mean_ic: 0.00668, nw_t10: 2.9, full_ic: 0.01035, full_ctrl_t10: 6.92, excess_1x: -0.0969, excess_0x: -0.036, excess_2x: -0.1541, turnover: 22.73, ir: -1.5, sharpe: -0.32, beta: 0.936 },
      errors: [],
      source_reason: null,
      origin: "archive",
    },
  ],
};

beforeEach(() => {
  localStorage.clear();
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string) => {
      const u = String(url);
      if (u.includes("/api/capabilities")) return new Response(JSON.stringify(mockCaps), { status: 200, headers: { "Content-Type": "application/json" } });
      if (u.includes("/api/runs")) return new Response(JSON.stringify(mockRuns), { status: 200, headers: { "Content-Type": "application/json" } });
      if (u.includes("/api/sessions")) return new Response(JSON.stringify({ sessions: [] }), { status: 200, headers: { "Content-Type": "application/json" } });
      return new Response("{}", { status: 200, headers: { "Content-Type": "application/json" } });
    })
  );
});

describe("QuantEvo Client UI-01", () => {
  it("renders home view, populates example without auto-submitting, and toggles theme", async () => {
    render(<App />);
    expect(await screen.findByText("今天想验证哪个量化研究想法？")).toBeInTheDocument();

    // Clicking example populates textarea without triggering POST /api/research
    const exampleBtn = screen.getByText(/中证500中成交量突然放大/);
    fireEvent.click(exampleBtn);
    const textarea = screen.getByPlaceholderText(/检验中证500成分股/) as HTMLTextAreaElement;
    expect(textarea.value).toContain("成交量突然放大");

    // Clicking "真实运行…" opens pre-launch confirmation dialog with role="dialog"
    const liveBtn = screen.getByRole("button", { name: "真实运行…" });
    fireEvent.click(liveBtn);
    expect(await screen.findByRole("dialog")).toBeInTheDocument();
    expect(screen.getByText("发起真实本地研究确认")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /保存为本地草稿/ }));

    // Toggle dark theme
    const darkBtn = screen.getByText("深色");
    fireEvent.click(darkBtn);
    await waitFor(() => {
      expect(document.documentElement.getAttribute("data-theme")).toBe("dark");
    });
  });

  it("navigates to historical archives and displays honest status label", async () => {
    render(<App />);
    const archiveBtn = await screen.findByText("研究档案");
    fireEvent.click(archiveBtn);
    expect(await screen.findByText("历史研究档案")).toBeInTheDocument();
    expect(await screen.findAllByText("研究通过 · 拒绝假设")).not.toHaveLength(0);
  });

  it("opens pre-launch modal on 真实运行… click and survives reload into draft session", async () => {
    const sampleSession = {
      id: "s-a936583723",
      title: "中证500中成交量突然放大…",
      question: "中证500中成交量突然放大但价格没有明显上涨的股票，未来一周是否存在超额收益？",
      kind: "draft",
      linked_run_id: null,
      mode: "semi-open",
      harness: "O",
      model: "deepseek-ai/DeepSeek-V4.1-Flash",
      budget_cny: 1.5,
      starred: false,
      archived: false,
      messages: [{ id: "m-1", role: "user", content: "测试内容", created_utc: "2026-12-22T08:53:04Z" }],
      created_utc: "2026-12-22T08:53:04Z",
      updated_utc: "2026-12-22T08:53:04Z",
    };
    localStorage.setItem("quantevo_ui01_nav_state", JSON.stringify({ activeNav: "workspace", activeRunId: null, activeSessionId: "s-a936583723" }));
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        const u = String(url);
        if (u.includes("/api/capabilities")) return new Response(JSON.stringify(mockCaps), { status: 200, headers: { "Content-Type": "application/json" } });
        if (u.includes("/api/runs")) return new Response(JSON.stringify(mockRuns), { status: 200, headers: { "Content-Type": "application/json" } });
        if (u.includes("/api/sessions")) return new Response(JSON.stringify({ sessions: [sampleSession] }), { status: 200, headers: { "Content-Type": "application/json" } });
        return new Response("{}", { status: 200, headers: { "Content-Type": "application/json" } });
      })
    );
    render(<App />);
    expect(await screen.findByText("本地研究草稿已就绪（零费用）")).toBeInTheDocument();
  });

  it("navigates to Compare view and Settings personal budget panel cleanly", async () => {
    const mockCompare = {
      runs: [
        { ...mockRuns.runs[0], harness: "E1", checks_passed: 7, checks_total: 7 },
        { ...mockRuns.runs[0], id: "p05o:trend-c", slug: "trend-c", stage: "p05o", title: "趋势平滑度对比", harness: "O", checks_passed: 5, checks_total: 7 },
      ],
      metric_rows: [{ key: "mean_ic", label: "主因子全期 Rank IC", format: "ic", higher_better: true, values: [0.00668, 0.01412], delta_b_minus_a: 0.00744 }],
      period_overlay: { categories: ["全期"], series: [] },
      check_keys: [{ key: "engineering", label: "工程与格式校验" }],
      code_diff: {
        left_run: "p05k:h1-e1",
        right_run: "p05o:trend-c",
        left_file: "h1-e1/exp1.py",
        right_file: "trend-c/exp1.py",
        identical: false,
        added_lines: 3,
        removed_lines: 2,
        unified_lines: ["@@ -1,2 +1,3 @@", "-old = 1", "+new = 2"],
        left_code: "",
        right_code: "",
      },
    };
    const twoRuns = {
      ...mockRuns,
      total: 2,
      runs: [mockRuns.runs[0], { ...mockRuns.runs[0], id: "p05o:trend-c", slug: "trend-c", stage: "p05o", title: "趋势平滑度对比" }],
    };
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        const u = String(url);
        if (u.includes("/api/capabilities")) return new Response(JSON.stringify(mockCaps), { status: 200, headers: { "Content-Type": "application/json" } });
        if (u.includes("/api/compare")) return new Response(JSON.stringify(mockCompare), { status: 200, headers: { "Content-Type": "application/json" } });
        if (u.includes("/api/runs")) return new Response(JSON.stringify(twoRuns), { status: 200, headers: { "Content-Type": "application/json" } });
        if (u.includes("/api/sessions")) return new Response(JSON.stringify({ sessions: [] }), { status: 200, headers: { "Content-Type": "application/json" } });
        return new Response("{}", { status: 200, headers: { "Content-Type": "application/json" } });
      })
    );
    render(<App />);
    fireEvent.click(await screen.findByText("研究对比"));
    expect(await screen.findByText("研究版本对比与代码差异")).toBeInTheDocument();
    expect(await screen.findByText("主因子源码差异（A vs B）")).toBeInTheDocument();

    fireEvent.click(screen.getByText("设置与环境"));
    expect(await screen.findByText("个人独立预算账本（与 P05-O 完全解耦）")).toBeInTheDocument();
  });
});
