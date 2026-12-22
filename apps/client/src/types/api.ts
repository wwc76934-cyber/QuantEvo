export interface StatusInfo {
  code: string;
  label: string;
  tone: "success" | "info" | "warning" | "danger" | "neutral";
  explanation: string;
}

export interface KeyMetrics {
  mean_ic: number | null;
  nw_t10: number | null;
  full_ic: number | null;
  full_ctrl_t10: number | null;
  excess_1x: number | null;
  excess_0x: number | null;
  excess_2x: number | null;
  turnover: number | null;
  ir: number | null;
  sharpe: number | null;
  beta: number | null;
}

export interface RunSummary {
  id: string;
  stage: string;
  stage_label: string;
  slug: string;
  featured: boolean;
  title: string;
  question: string;
  arm: string | null;
  mode: string | null;
  model: string | null;
  status_raw: string | null;
  status_info: StatusInfo;
  valid_complete: boolean;
  verdict: string | null;
  calls: number | null;
  seconds: number | null;
  cost_cny: number;
  has_report: boolean;
  experiment_count: number;
  checks: Record<string, boolean>;
  key_metrics: KeyMetrics;
  errors: string[];
  source_reason: string | null;
  origin: "archive" | "live";
}

export interface ProcessEvent {
  id: string;
  step: number;
  title: string;
  tool: string;
  status: "ok" | "warning" | "error";
  seconds: number | null;
  tokens: number | null;
  cost_cny: number | null;
  summary: string;
  experiments?: string[];
  detail: Record<string, unknown>;
}

export interface ExperimentItem {
  name?: string;
  experiment: string;
  role?: string;
  code?: string;
  hypothesis?: string;
  source?: string;
  status?: string;
  seconds?: number;
  at_call?: number;
  metrics?: Record<string, number | null>;
}

export interface CodeFile {
  id: string;
  filename: string;
  label: string;
  role: string;
  language: string;
  sha256?: string | null;
  content: string;
}

export interface DailyNavPayload {
  run_id: string;
  code_sha256: string;
  computed_utc: string;
  engine: string;
  benchmark_name: string;
  total_trading_days: number;
  sampled_points: number;
  start_date: string;
  end_date: string;
  summary: {
    final_nav: number;
    final_bench_nav: number;
    final_excess_nav: number;
    max_drawdown: number;
    max_drawdown_date: string;
    excess_max_drawdown: number;
    excess_max_drawdown_date: string;
    recomputed_ann_excess: number | null;
    archived_ann_excess: number | null;
    consistent_with_archive: boolean | null;
    recomputed_ir: number | null;
    recomputed_sharpe: number | null;
  };
  series: {
    dates: string[];
    nav: number[];
    bench_nav: number[];
    excess_nav: number[];
    drawdown: number[];
    excess_drawdown: number[];
  };
  yearly_table: Record<string, unknown>[];
}

export interface ChartsPayload {
  period_ic: {
    categories: string[];
    main: (number | null)[];
    challenge: (number | null)[] | null;
  } | null;
  incremental_controls: {
    categories: string[];
    main_ic: (number | null)[];
    main_t: (number | null)[];
    challenge_ic: (number | null)[] | null;
    challenge_t: (number | null)[] | null;
  } | null;
  risk_exposure: {
    labels: string[];
    main: (number | null)[];
    challenge: (number | null)[] | null;
  } | null;
  cost_scenarios: {
    scenarios: string[];
    ann_excess: (number | null)[];
    ann_return: number | null;
    ir: number | null;
    sharpe: number | null;
    turnover: number | null;
    beta: number | null;
    sample_period: string;
  } | null;
  has_daily_nav: boolean;
  daily_nav?: DailyNavPayload | null;
  nav_notice: string;
}

export interface RunDetail extends RunSummary {
  panel_sha256: string | null;
  roles: Record<string, string>;
  preregistration: Record<string, unknown>;
  can_pause?: boolean;
  can_resume?: boolean;
  attachments?: AttachmentItem[];
  cost_breakdown: {
    research_cny: number;
    reference_cny: number;
    draft_cny: number;
    final_cny: number;
    total_cny: number;
  };
  validity_separation: {
    factor_signal_valid: boolean;
    strategy_tradable_profitable: boolean;
    research_audit_passed: boolean;
    summary_note: string;
  };
  plan: {
    format: "empty" | "json" | "markdown";
    raw: string;
    structured: Record<string, unknown> | null;
  };
  events: ProcessEvent[];
  experiments: ExperimentItem[];
  charts: ChartsPayload;
  code_files: CodeFile[];
  report_md: string | null;
  report_is_draft: boolean;
  discussion_raw: string | null;
  evidence: {
    checks: { key: string; label: string; passed: boolean }[];
    gates: { label: string; comparison: string; passed: boolean }[];
    failure_reasons: string[];
    finance_audit: Record<string, unknown> | null;
    semantic_audit: Record<string, unknown> | null;
    source_audit: Record<string, unknown> | null;
    replication: Record<string, unknown> | null;
    reference: Record<string, unknown> | null;
    recheck: Record<string, unknown> | null;
    recovery: Record<string, unknown> | null;
    raw_audit_summary: Record<string, unknown>;
  };
}

export interface SessionMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  meta?: Record<string, unknown>;
  created_utc: string;
}

export interface ProductSession {
  id: string;
  title: string;
  question: string;
  kind: "draft" | "archive_view" | "live";
  linked_run_id: string | null;
  mode: string;
  harness: string;
  model: string;
  budget_cny: number;
  starred: boolean;
  archived: boolean;
  messages: SessionMessage[];
  attachment_ids?: string[];
  created_utc: string;
  updated_utc: string;
}

export interface AttachmentItem {
  id: string;
  filename: string;
  ext: string;
  size_bytes: number;
  sha256: string;
  uploaded_utc: string;
  analysis: {
    kind: string;
    summary: string;
    rows?: number;
    cols?: number;
    columns?: string[];
    numeric_columns?: string[];
    date_range?: [string, string] | null;
    lines?: number;
    functions?: string[];
    syntax_ok?: boolean;
    preview?: string;
    privacy_note?: string;
  };
}

export interface PersonalBudgetStatus {
  enabled: boolean;
  cap_cny: number;
  per_run_default_cny: number;
  spent_cny: number;
  remaining_cny: number;
  tickets: number;
  ledger_name: string;
  isolated_from_p05o: boolean;
  updated_utc?: string | null;
}

export interface Capabilities {
  checked_utc: string;
  app_version: string;
  workspace_name: string;
  git: { branch: string; commit: string };
  python_version: string;
  offline_archive_ready: boolean;
  live_research_ready: boolean;
  nav_recompute_ready?: boolean;
  paid_execution_enabled: boolean;
  personal_budget_cap_cny: number;
  personal_budget?: PersonalBudgetStatus;
  p05o_isolation: {
    isolated: boolean;
    note: string;
    p05o_ledger_ro: {
      source: string;
      protected_readonly: boolean;
      p05o_tickets?: number;
      p05o_spent_cny?: number | null;
      p05o_cumulative_cny?: number | null;
      k_to_o_cap_cny: number;
    };
  };
  docker: {
    running: boolean;
    version: string | null;
    pi_image_ready: boolean;
    pi_image: string;
    detail?: string;
  };
  panel: {
    available: boolean;
    dataset: string;
    size_mb: number | null;
    wide_cache_ready?: boolean;
    wide_cache_mb?: number | null;
  };
  api_credentials: {
    configured: boolean;
    source: string;
    provider: string;
  };
  models: {
    id: string;
    name: string;
    provider: string;
    context: string;
    recommended: boolean;
    available: boolean;
    note: string;
  }[];
  modes: { id: string; label: string; description: string }[];
  harnesses: { id: string; label: string; description: string }[];
  cli_entrypoints: Record<string, string>;
  blockers: { code: string; title: string; detail: string }[];
}

export interface CompareResponse {
  runs: {
    id: string;
    slug: string;
    stage: string;
    title: string;
    question: string;
    harness: string | null;
    model: string | null;
    status_info: StatusInfo;
    verdict: string | null;
    valid_complete: boolean;
    checks_passed: number;
    checks_total: number;
    checks: Record<string, boolean>;
    cost_cny: number | null;
    seconds: number | null;
    calls: number | null;
  }[];
  metric_rows: {
    key: string;
    label: string;
    format: "ic" | "pct" | "num" | "turn" | "cny" | "sec";
    higher_better: boolean;
    values: (number | null)[];
    delta_b_minus_a: number | null;
  }[];
  period_overlay: {
    categories: string[];
    series: { run_id: string; label: string; values: (number | null)[] }[];
  };
  check_keys: { key: string; label: string }[];
  code_diff: {
    left_run: string;
    right_run: string;
    left_file: string;
    right_file: string;
    identical: boolean;
    added_lines: number;
    removed_lines: number;
    unified_lines: string[];
    left_code: string;
    right_code: string;
  } | null;
}

export interface AskResponse {
  run_id: string;
  question: string;
  answer_markdown: string;
  evidence: Record<string, unknown> | string[];
  gates?: { label: string; comparison: string; passed: boolean }[];
  verdict?: string | null;
  status_info?: StatusInfo;
  scope: string;
}
