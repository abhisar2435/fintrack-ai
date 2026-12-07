import { apiDownload, apiFetch, setAuthToken } from "@/lib/api-client";
import type {
  Budget,
  BudgetHistoryItem,
  BudgetSummary,
  Category,
  CategoryBreakdownItem,
  ChatMessage,
  ChatResponse,
  ConversationSession,
  CSVImportResult,
  FinancialGoal,
  FinancialReport,
  ForecastResponse,
  InsightsDashboard,
  MonthlyTrendPoint,
  NotificationItem,
  PaginatedTransactions,
  RecurringExpenseItem,
  SavedForecast,
  SummaryMetrics,
  Transaction,
  User,
  UserSession,
} from "@/types";

export const authApi = {
  async register(data: { email: string; full_name: string; password: string; currency?: string }) {
    const res = await apiFetch<{ user: User; access_token: string }>("/auth/register", {
      method: "POST",
      body: JSON.stringify(data),
    });
    setAuthToken(res.access_token);
    return res.user;
  },
  async login(data: { email: string; password: string }) {
    const res = await apiFetch<{ user: User; access_token: string }>("/auth/login", {
      method: "POST",
      body: JSON.stringify(data),
    });
    setAuthToken(res.access_token);
    return res.user;
  },
  async loginDemo() {
    const res = await apiFetch<{ user: User; access_token: string }>("/auth/demo", {
      method: "POST",
    });
    setAuthToken(res.access_token);
    return res.user;
  },
  async logout() {
    try {
      await apiFetch("/auth/logout", { method: "POST" });
    } finally {
      setAuthToken(null);
    }
  },
  me: () => apiFetch<User>("/auth/me"),
  updateProfile: (data: {
    full_name?: string;
    currency?: string;
    monthly_income_goal?: number | null;
    savings_goal_pct?: number | null;
  }) => apiFetch<User>("/auth/profile", { method: "PUT", body: JSON.stringify(data) }),
  changePassword: (data: { current_password: string; new_password: string }) =>
    apiFetch<{ message: string }>("/auth/change-password", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  requestPasswordReset: (email: string) =>
    apiFetch<{ message: string; dev_reset_token?: string }>("/auth/password-reset/request", {
      method: "POST",
      body: JSON.stringify({ email }),
    }),
  confirmPasswordReset: (token: string, new_password: string) =>
    apiFetch<{ message: string }>("/auth/password-reset/confirm", {
      method: "POST",
      body: JSON.stringify({ token, new_password }),
    }),
  sessions: () => apiFetch<UserSession[]>("/auth/sessions"),
  revokeSession: (id: string) => apiFetch(`/auth/sessions/${id}`, { method: "DELETE" }),
};

export const transactionsApi = {
  categories: () => apiFetch<Category[]>("/transactions/categories"),
  list: (params: Record<string, string | number | undefined>) => {
    const sp = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "") sp.set(k, String(v));
    });
    return apiFetch<PaginatedTransactions>(`/transactions?${sp.toString()}`);
  },
  create: (data: {
    type: "income" | "expense";
    amount: number;
    category_id?: string | null;
    description: string;
    merchant?: string | null;
    transaction_date: string;
    is_recurring?: boolean;
    recurring_interval?: "weekly" | "monthly" | "yearly" | null;
    notes?: string | null;
  }) => apiFetch<Transaction>("/transactions", { method: "POST", body: JSON.stringify(data) }),
  update: (id: string, data: Record<string, unknown>) =>
    apiFetch<Transaction>(`/transactions/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  remove: (id: string) => apiFetch<void>(`/transactions/${id}`, { method: "DELETE" }),
  importCsv: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return apiFetch<CSVImportResult>("/transactions/import-csv", {
      method: "POST",
      body: fd,
    });
  },
};

export const budgetsApi = {
  summary: (month?: number, year?: number) => {
    const sp = new URLSearchParams();
    if (month) sp.set("month", String(month));
    if (year) sp.set("year", String(year));
    return apiFetch<BudgetSummary>(`/budgets?${sp.toString()}`);
  },
  upsert: (data: {
    category_id?: string | null;
    month: number;
    year: number;
    amount_limit: number;
    alert_threshold_pct?: number;
  }) => apiFetch<Budget>("/budgets", { method: "POST", body: JSON.stringify(data) }),
  remove: (id: string) => apiFetch<void>(`/budgets/${id}`, { method: "DELETE" }),
  history: (months = 6) => apiFetch<BudgetHistoryItem[]>(`/budgets/history?months=${months}`),
  goals: () => apiFetch<FinancialGoal[]>("/budgets/goals"),
  createGoal: (data: {
    title: string;
    target_amount: number;
    current_amount?: number;
    target_date?: string | null;
    category?: string;
  }) => apiFetch<FinancialGoal>("/budgets/goals", { method: "POST", body: JSON.stringify(data) }),
  updateGoal: (id: string, data: Record<string, unknown>) =>
    apiFetch<FinancialGoal>(`/budgets/goals/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deleteGoal: (id: string) => apiFetch<void>(`/budgets/goals/${id}`, { method: "DELETE" }),
};

export const analyticsApi = {
  summary: (month?: number, year?: number) => {
    const sp = new URLSearchParams();
    if (month) sp.set("month", String(month));
    if (year) sp.set("year", String(year));
    return apiFetch<SummaryMetrics>(`/analytics/summary?${sp.toString()}`);
  },
  trends: (months = 12) => apiFetch<MonthlyTrendPoint[]>(`/analytics/trends?months=${months}`),
  categories: (month?: number, year?: number, type = "expense") => {
    const sp = new URLSearchParams({ type });
    if (month) sp.set("month", String(month));
    if (year) sp.set("year", String(year));
    return apiFetch<CategoryBreakdownItem[]>(`/analytics/categories?${sp.toString()}`);
  },
  recurring: () => apiFetch<RecurringExpenseItem[]>("/analytics/recurring"),
  insights: (month?: number, year?: number) => {
    const sp = new URLSearchParams();
    if (month) sp.set("month", String(month));
    if (year) sp.set("year", String(year));
    return apiFetch<InsightsDashboard>(`/analytics/insights?${sp.toString()}`);
  },
  notifications: (unreadOnly = false) =>
    apiFetch<NotificationItem[]>(`/analytics/notifications?unread_only=${unreadOnly}`),
  markNotificationsRead: (notificationId?: string) => {
    const q = notificationId ? `?notification_id=${notificationId}` : "";
    return apiFetch<{ marked_read: number }>(`/analytics/notifications/mark-read${q}`, {
      method: "POST",
    });
  },
};

export const forecastsApi = {
  get: (horizonMonths = 3) =>
    apiFetch<ForecastResponse>(`/forecasts?horizon_months=${horizonMonths}`),
  generate: (horizonMonths = 3) =>
    apiFetch<ForecastResponse>("/forecasts/generate", {
      method: "POST",
      body: JSON.stringify({ horizon_months: horizonMonths, include_categories: true }),
    }),
  history: () => apiFetch<SavedForecast[]>("/forecasts/history"),
};

export const assistantApi = {
  chat: (message: string, sessionId?: string | null) =>
    apiFetch<ChatResponse>("/assistant/chat", {
      method: "POST",
      body: JSON.stringify({ message, session_id: sessionId || null }),
    }),
  sessions: () => apiFetch<ConversationSession[]>("/assistant/sessions"),
  messages: (sessionId: string) =>
    apiFetch<ChatMessage[]>(`/assistant/sessions/${sessionId}/messages`),
  deleteSession: (sessionId: string) =>
    apiFetch<void>(`/assistant/sessions/${sessionId}`, { method: "DELETE" }),
};

export const reportsApi = {
  get: (params: Record<string, string | number | undefined>) => {
    const sp = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "") sp.set(k, String(v));
    });
    return apiFetch<FinancialReport>(`/reports?${sp.toString()}`);
  },
  downloadCsv: (params: Record<string, string | number | undefined>) => {
    const sp = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "") sp.set(k, String(v));
    });
    return apiDownload(`/reports/export/csv?${sp.toString()}`, `fintrack_${params.report_type || "monthly"}_report.csv`);
  },
  downloadPdf: (params: Record<string, string | number | undefined>) => {
    const sp = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "") sp.set(k, String(v));
    });
    return apiDownload(`/reports/export/pdf?${sp.toString()}`, `fintrack_${params.report_type || "monthly"}_report.pdf`);
  },
};
