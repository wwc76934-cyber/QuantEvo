import type { AskResponse, Capabilities, ProductSession, RunDetail, RunSummary } from "../types/api";

export class ApiError extends Error {
  status: number;
  payload?: unknown;
  constructor(message: string, status: number, payload?: unknown) {
    super(message);
    this.status = status;
    this.payload = payload;
  }
}

async function req<T>(url: string, init?: RequestInit): Promise<T> {
  let resp: Response;
  try {
    resp = await fetch(url, {
      headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
      ...init,
    });
  } catch {
    throw new ApiError("无法连接到本地 QuantEvo 后端服务，请确认服务已启动（127.0.0.1:8765）。", 0);
  }
  const ct = resp.headers.get("content-type") || "";
  const isJson = ct.includes("application/json");
  const body = isJson ? await resp.json() : await resp.text();
  if (!resp.ok) {
    const msg =
      (typeof body === "object" && body !== null && "detail" in body && String((body as { detail: unknown }).detail)) ||
      (typeof body === "string" && body) ||
      `请求失败 (${resp.status})`;
    throw new ApiError(msg, resp.status, body);
  }
  return body as T;
}

export const api = {
  health: () => req<{ status: string; time_utc: string }>("/api/health"),
  capabilities: () => req<Capabilities>("/api/capabilities"),

  listRuns: (params?: { stage?: string; status?: string; q?: string }) => {
    const sp = new URLSearchParams();
    if (params?.stage) sp.set("stage", params.stage);
    if (params?.status) sp.set("status", params.status);
    if (params?.q) sp.set("q", params.q);
    const qs = sp.toString();
    return req<{ total: number; status_counts: Record<string, number>; runs: RunSummary[] }>(`/api/runs${qs ? `?${qs}` : ""}`);
  },
  getRun: (runId: string) => req<RunDetail>(`/api/runs/${encodeURIComponent(runId)}`),
  askRun: (runId: string, question: string) =>
    req<AskResponse>(`/api/runs/${encodeURIComponent(runId)}/ask`, {
      method: "POST",
      body: JSON.stringify({ question }),
    }),
  exportRunMarkdown: async (runId: string): Promise<string> => {
    const resp = await fetch(`/api/runs/${encodeURIComponent(runId)}/export`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ format: "markdown" }),
    });
    if (!resp.ok) throw new ApiError("导出失败", resp.status);
    return resp.text();
  },

  listSessions: (params?: { include_archived?: boolean; q?: string }) => {
    const sp = new URLSearchParams();
    if (params?.include_archived) sp.set("include_archived", "true");
    if (params?.q) sp.set("q", params.q);
    const qs = sp.toString();
    return req<{ sessions: ProductSession[] }>(`/api/sessions${qs ? `?${qs}` : ""}`);
  },
  createSession: (data: {
    question: string;
    title?: string;
    kind?: "draft" | "archive_view" | "live";
    linked_run_id?: string | null;
    mode?: string;
    harness?: string;
    model?: string;
    budget_cny?: number;
  }) => req<{ session: ProductSession }>("/api/sessions", { method: "POST", body: JSON.stringify(data) }),
  updateSession: (id: string, data: { title?: string; starred?: boolean; archived?: boolean; question?: string }) =>
    req<{ session: ProductSession }>(`/api/sessions/${encodeURIComponent(id)}`, { method: "PATCH", body: JSON.stringify(data) }),
  appendMessage: (id: string, role: "user" | "assistant" | "system", content: string) =>
    req<{ session: ProductSession }>(`/api/sessions/${encodeURIComponent(id)}/messages`, {
      method: "POST",
      body: JSON.stringify({ role, content }),
    }),
  deleteSession: (id: string) =>
    req<{ deleted: boolean; note: string }>(`/api/sessions/${encodeURIComponent(id)}`, { method: "DELETE" }),

  launchResearch: (data: {
    question: string;
    mode: string;
    harness: string;
    model: string;
    budget_cny: number;
    launch_mode: "draft" | "live";
    session_id?: string | null;
    confirm_budget_awareness?: boolean;
  }) =>
    req<{ launched: boolean; mode: string; session?: ProductSession; message?: string; preflight?: unknown }>("/api/research", {
      method: "POST",
      body: JSON.stringify(data),
    }),
};
