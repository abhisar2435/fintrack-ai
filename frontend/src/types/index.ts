export interface User {
  id: string;
  email: string;
  full_name: string;
  currency: string;
  monthly_income_goal?: number | null;
  savings_goal_pct?: number | null;
  is_demo: boolean;
  created_at: string;
}

export interface UserSession {
  id: string;
  user_agent?: string | null;
  ip_address?: string | null;
  created_at: string;
  expires_at: string;
  is_current: boolean;
}

export interface Category {
  id: string;
  name: string;
  slug: string;
  type: "income" | "expense" | "both";
  icon: string;
  color: string;
  is_default: boolean;
}

export interface Transaction {
  id: string;
  user_id: string;
  category_id?: string | null;
  category?: Category | null;
  type: "income" | "expense";
  amount: number;
  description: string;
  merchant?: string | null;
  transaction_date: string;
  is_recurring: boolean;
  recurring_interval?: "weekly" | "monthly" | "yearly" | null;
  notes?: string | null;
  created_at: string;
  updated_at: string;
}

export interface PaginatedTransactions {
  items: Transaction[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface CSVImportResult {
  imported_count: number;
  skipped_count: number;
  errors: string[];
  import_batch_id: string;
}

export interface Budget {
  id: string;
  category_id?: string | null;
  category?: Category | null;
  month: number;
  year: number;
  amount_limit: number;
  alert_threshold_pct: number;
  spent_amount: number;
  remaining_amount: number;
  utilization_pct: number;
  status: "on_track" | "approaching_limit" | "exceeded";
  created_at: string;
  updated_at: string;
}

export interface BudgetSummary {
  month: number;
  year: number;
  total_budgeted: number;
  total_spent: number;
  overall_utilization_pct: number;
  budgets: Budget[];
}

export interface BudgetHistoryItem {
  month: number;
  year: number;
  label: string;
  planned: number;
  actual: number;
  utilization_pct: number;
}

export interface FinancialGoal {
  id: string;
  title: string;
  target_amount: number;
  current_amount: number;
  target_date?: string | null;
  category: string;
  status: "active" | "completed" | "paused";
  progress_pct: number;
  created_at: string;
}

export interface SummaryMetrics {
  total_balance: number;
  total_income: number;
  total_expenses: number;
  monthly_income: number;
  monthly_expenses: number;
  monthly_savings: number;
  savings_percentage: number;
  monthly_budget_limit: number;
  monthly_budget_utilization_pct: number;
  income_change_pct?: number | null;
  expense_change_pct?: number | null;
}

export interface MonthlyTrendPoint {
  year: number;
  month: number;
  label: string;
  income: number;
  expenses: number;
  savings: number;
  cumulative_savings: number;
}

export interface CategoryBreakdownItem {
  category_id?: string | null;
  category_name: string;
  color: string;
  amount: number;
  percentage: number;
  transaction_count: number;
}

export interface RecurringExpenseItem {
  id: string;
  description: string;
  merchant?: string | null;
  category_name: string;
  amount: number;
  interval: string;
  last_date: string;
  next_expected_date: string;
  source: string;
}

export interface UnusualSpendingAlert {
  transaction_id: string;
  description: string;
  merchant?: string | null;
  category_name: string;
  amount: number;
  category_average: number;
  z_score: number;
  transaction_date: string;
  explanation: string;
}

export interface FinancialInsightItem {
  id: string;
  type: string;
  severity: "info" | "warning" | "critical" | "success";
  title: string;
  summary: string;
  explanation: string;
  potential_monthly_savings?: number | null;
  category_name?: string | null;
}

export interface InsightsDashboard {
  unusual_spending: UnusualSpendingAlert[];
  recurring_expenses: RecurringExpenseItem[];
  insights: FinancialInsightItem[];
  category_comparisons: Array<{
    category_name: string;
    current_month: number;
    previous_month: number;
    difference: number;
    change_pct: number;
  }>;
  monthly_summary_text: string;
}

export interface NotificationItem {
  id: string;
  type: string;
  title: string;
  message: string;
  severity: "info" | "warning" | "critical";
  is_read: boolean;
  created_at: string;
}

export interface ModelMetric {
  model_name: string;
  mae?: number | null;
  rmse?: number | null;
  mape?: number | null;
  is_selected: boolean;
  notes: string;
}

export interface ForecastPoint {
  year: number;
  month: number;
  label: string;
  actual_amount?: number | null;
  predicted_amount?: number | null;
  confidence_low?: number | null;
  confidence_high?: number | null;
  is_forecast: boolean;
}

export interface CategoryForecastItem {
  category_id?: string | null;
  category_name: string;
  color: string;
  last_month_actual: number;
  predicted_next_month: number;
  confidence_low: number;
  confidence_high: number;
  trend_direction: "up" | "down" | "stable";
  model_used: string;
}

export interface ForecastResponse {
  selected_model: string;
  historical_months_count: number;
  sufficient_data: boolean;
  data_limitation_note: string;
  model_disclaimer: string;
  models_comparison: ModelMetric[];
  timeline: ForecastPoint[];
  category_forecasts: CategoryForecastItem[];
}

export interface SavedForecast {
  id: string;
  category_name?: string | null;
  target_month: number;
  target_year: number;
  model_name: string;
  predicted_amount: number;
  confidence_low?: number | null;
  confidence_high?: number | null;
  actual_amount?: number | null;
  mae?: number | null;
  rmse?: number | null;
  mape?: number | null;
  created_at: string;
}

export interface ToolExecutionTrace {
  tool_name: string;
  arguments: Record<string, unknown>;
  status: "success" | "error" | "blocked";
  summary: string;
  duration_ms: number;
}

export interface ChatMessage {
  id: string;
  session_id: string;
  role: "user" | "assistant" | "tool";
  content: string;
  tool_calls_json?: ToolExecutionTrace[] | null;
  structured_data_json?: Record<string, unknown> | null;
  suggested_questions_json?: string[] | null;
  created_at: string;
}

export interface ChatResponse {
  session_id: string;
  message: ChatMessage;
  tool_executions: ToolExecutionTrace[];
  structured_data?: Record<string, unknown> | null;
  suggested_questions: string[];
  provider_mode: string;
  limitations?: string | null;
}

export interface ConversationSession {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  message_count: number;
}

export interface FinancialReport {
  report_type: string;
  start_date: string;
  end_date: string;
  period_label: string;
  currency: string;
  total_income: number;
  total_expenses: number;
  net_savings: number;
  savings_rate_pct: number;
  transaction_count: number;
  category_breakdown: CategoryBreakdownItem[];
  monthly_breakdown: MonthlyTrendPoint[];
  top_expenses: Transaction[];
}
