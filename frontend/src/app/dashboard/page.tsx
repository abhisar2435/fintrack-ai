"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  CalendarClock,
  Lightbulb,
  PiggyBank,
  Plus,
  TrendingUp,
  Wallet,
} from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { TransactionModal } from "@/components/transactions/TransactionModal";
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  EmptyState,
  Skeleton,
} from "@/components/ui/primitives";
import { useAuth } from "@/providers/AppProviders";
import { analyticsApi, budgetsApi, transactionsApi } from "@/services/api";
import { formatCompactCurrency, formatCurrency, formatDate } from "@/lib/utils";

export default function DashboardPage() {
  const { user } = useAuth();
  const currency = user?.currency || "USD";
  const [modalOpen, setModalOpen] = useState(false);
  const [modalType, setModalType] = useState<"income" | "expense">("expense");

  const { data: summary, isLoading: sumLoading } = useQuery({
    queryKey: ["analytics", "summary"],
    queryFn: () => analyticsApi.summary(),
  });

  const { data: trends = [] } = useQuery({
    queryKey: ["analytics", "trends"],
    queryFn: () => analyticsApi.trends(12),
  });

  const { data: categories = [] } = useQuery({
    queryKey: ["analytics", "categories"],
    queryFn: () => analyticsApi.categories(),
  });

  const { data: budgetSummary } = useQuery({
    queryKey: ["budgets", "summary"],
    queryFn: () => budgetsApi.summary(),
  });

  const { data: recentTx } = useQuery({
    queryKey: ["transactions", "recent"],
    queryFn: () => transactionsApi.list({ page: 1, page_size: 6 }),
  });

  const { data: recurring = [] } = useQuery({
    queryKey: ["analytics", "recurring"],
    queryFn: () => analyticsApi.recurring(),
  });

  const { data: insightsData } = useQuery({
    queryKey: ["analytics", "insights"],
    queryFn: () => analyticsApi.insights(),
  });

  const openQuickAdd = (type: "income" | "expense") => {
    setModalType(type);
    setModalOpen(true);
  };

  return (
    <AppShell>
      <div className="space-y-6">
        {/* Header + Quick Actions */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold tracking-tight">Financial Overview</h1>
            <p className="text-sm text-slate-500 dark:text-slate-400">
              Real-time cash flow, budgets, and AI-detected patterns
            </p>
          </div>
          <div className="flex items-center gap-2.5">
            <Button variant="outline" onClick={() => openQuickAdd("income")}>
              <Plus className="h-4 w-4 text-emerald-500" /> Add Income
            </Button>
            <Button onClick={() => openQuickAdd("expense")}>
              <Plus className="h-4 w-4" /> Add Expense
            </Button>
          </div>
        </div>

        {/* 6 Financial Summary Cards */}
        {sumLoading || !summary ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
            {Array.from({ length: 6 }).map((_, i) => (
              <Skeleton key={i} className="h-28" />
            ))}
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
            <Card className="p-4">
              <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
                <span>Total Balance</span>
                <Wallet className="h-4 w-4 text-emerald-500" />
              </div>
              <p className="mt-2 text-xl font-bold">{formatCurrency(summary.total_balance, currency)}</p>
              <p className="mt-1 text-[11px] text-slate-500">All-time net position</p>
            </Card>

            <Card className="p-4">
              <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
                <span>Total Income</span>
                <ArrowUpRight className="h-4 w-4 text-emerald-500" />
              </div>
              <p className="mt-2 text-xl font-bold text-emerald-500">
                {formatCurrency(summary.monthly_income, currency)}
              </p>
              <p className="mt-1 text-[11px] text-slate-500">
                {summary.income_change_pct !== null && summary.income_change_pct !== undefined
                  ? `${summary.income_change_pct >= 0 ? "+" : ""}${summary.income_change_pct}% vs last mo`
                  : `All-time: ${formatCompactCurrency(summary.total_income, currency)}`}
              </p>
            </Card>

            <Card className="p-4">
              <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
                <span>Total Expenses</span>
                <ArrowDownRight className="h-4 w-4 text-rose-500" />
              </div>
              <p className="mt-2 text-xl font-bold">
                {formatCurrency(summary.monthly_expenses, currency)}
              </p>
              <p className="mt-1 text-[11px] text-slate-500">
                {summary.expense_change_pct !== null && summary.expense_change_pct !== undefined
                  ? `${summary.expense_change_pct >= 0 ? "+" : ""}${summary.expense_change_pct}% vs last mo`
                  : `All-time: ${formatCompactCurrency(summary.total_expenses, currency)}`}
              </p>
            </Card>

            <Card className="p-4">
              <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
                <span>Monthly Savings</span>
                <PiggyBank className="h-4 w-4 text-teal-500" />
              </div>
              <p className="mt-2 text-xl font-bold text-teal-500">
                {formatCurrency(summary.monthly_savings, currency)}
              </p>
              <p className="mt-1 text-[11px] text-slate-500">Current month net</p>
            </Card>

            <Card className="p-4">
              <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
                <span>Savings Rate</span>
                <TrendingUp className="h-4 w-4 text-emerald-500" />
              </div>
              <p className="mt-2 text-xl font-bold">{summary.savings_percentage.toFixed(1)}%</p>
              <p className="mt-1 text-[11px] text-slate-500">Target benchmark: 20%</p>
            </Card>

            <Card className="p-4">
              <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
                <span>Budget Used</span>
                <AlertTriangle
                  className={`h-4 w-4 ${
                    summary.monthly_budget_utilization_pct >= 100
                      ? "text-rose-500"
                      : summary.monthly_budget_utilization_pct >= 80
                      ? "text-amber-500"
                      : "text-emerald-500"
                  }`}
                />
              </div>
              <p className="mt-2 text-xl font-bold">
                {summary.monthly_budget_utilization_pct.toFixed(1)}%
              </p>
              <p className="mt-1 text-[11px] text-slate-500">
                Limit: {formatCompactCurrency(summary.monthly_budget_limit, currency)}
              </p>
            </Card>
          </div>
        )}

        {/* Primary Charts Row: Income vs Expenses & Expense Trend */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card>
            <CardHeader>
              <CardTitle>Income vs Expenses (12 Months)</CardTitle>
              <CardDescription>Monthly cash inflows compared with outflows</CardDescription>
            </CardHeader>
            <CardContent className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={trends}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.15)" />
                  <XAxis dataKey="label" tick={{ fontSize: 11 }} stroke="#94a3b8" />
                  <YAxis tick={{ fontSize: 11 }} stroke="#94a3b8" />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#0f172a",
                      borderColor: "#1e293b",
                      borderRadius: "12px",
                      color: "#f8fafc",
                    }}
                  />
                  <Bar dataKey="income" name="Income" fill="#10b981" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="expenses" name="Expenses" fill="#f43f5e" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Savings Growth Over Time</CardTitle>
              <CardDescription>Cumulative net savings trajectory</CardDescription>
            </CardHeader>
            <CardContent className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={trends}>
                  <defs>
                    <linearGradient id="savingsGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#14b8a6" stopOpacity={0.35} />
                      <stop offset="95%" stopColor="#14b8a6" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.15)" />
                  <XAxis dataKey="label" tick={{ fontSize: 11 }} stroke="#94a3b8" />
                  <YAxis tick={{ fontSize: 11 }} stroke="#94a3b8" />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#0f172a",
                      borderColor: "#1e293b",
                      borderRadius: "12px",
                      color: "#f8fafc",
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="cumulative_savings"
                    name="Cumulative Savings"
                    stroke="#14b8a6"
                    strokeWidth={2.5}
                    fill="url(#savingsGrad)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </div>

        {/* Category Breakdown & Budget Utilization */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card>
            <CardHeader>
              <CardTitle>Category-Wise Expense Breakdown</CardTitle>
              <CardDescription>Spending distribution for the current month</CardDescription>
            </CardHeader>
            <CardContent>
              {categories.length === 0 ? (
                <EmptyState
                  icon={<Wallet className="h-5 w-5" />}
                  title="No expenses this month"
                  description="Add an expense or import CSV transactions to visualize your spending breakdown."
                />
              ) : (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 items-center">
                  <div className="h-56">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={categories}
                          dataKey="amount"
                          nameKey="category_name"
                          innerRadius={52}
                          outerRadius={82}
                          paddingAngle={3}
                        >
                          {categories.map((entry, idx) => (
                            <Cell key={idx} fill={entry.color || "#10b981"} />
                          ))}
                        </Pie>
                        <Tooltip
                          formatter={(val) => formatCurrency(Number(val), currency)}
                          contentStyle={{
                            backgroundColor: "#0f172a",
                            borderColor: "#1e293b",
                            borderRadius: "12px",
                            color: "#f8fafc",
                          }}
                        />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                  <div className="space-y-2.5 max-h-56 overflow-y-auto pr-1">
                    {categories.map((c) => (
                      <div key={c.category_name} className="flex items-center justify-between text-xs">
                        <div className="flex items-center gap-2 min-w-0">
                          <span
                            className="h-2.5 w-2.5 rounded-full shrink-0"
                            style={{ backgroundColor: c.color }}
                          />
                          <span className="truncate font-medium">{c.category_name}</span>
                        </div>
                        <div className="text-right shrink-0 ml-2">
                          <span className="font-semibold">
                            {formatCurrency(c.amount, currency)}
                          </span>
                          <span className="text-slate-400 ml-1.5">({c.percentage.toFixed(0)}%)</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle>Monthly Budget Utilization</CardTitle>
                <CardDescription>Planned vs actual limits by category</CardDescription>
              </div>
              <Link href="/budgets">
                <Button variant="ghost" size="sm">Manage</Button>
              </Link>
            </CardHeader>
            <CardContent>
              {!budgetSummary || budgetSummary.budgets.length === 0 ? (
                <EmptyState
                  icon={<TrendingUp className="h-5 w-5" />}
                  title="No budgets configured"
                  description="Set category or overall monthly spending limits in the Budgets page."
                  action={
                    <Link href="/budgets">
                      <Button size="sm">Configure Budgets</Button>
                    </Link>
                  }
                />
              ) : (
                <div className="space-y-3.5 max-h-60 overflow-y-auto pr-1">
                  {budgetSummary.budgets.slice(0, 6).map((b) => {
                    const pct = Math.min(100, b.utilization_pct);
                    const barColor =
                      b.status === "exceeded"
                        ? "bg-rose-500"
                        : b.status === "approaching_limit"
                        ? "bg-amber-500"
                        : "bg-emerald-500";
                    return (
                      <div key={b.id} className="space-y-1">
                        <div className="flex items-center justify-between text-xs">
                          <span className="font-medium">
                            {b.category ? b.category.name : "Overall Monthly"}
                          </span>
                          <span className="text-slate-500 dark:text-slate-400">
                            {formatCurrency(b.spent_amount, currency)} /{" "}
                            {formatCurrency(b.amount_limit, currency)} ({b.utilization_pct.toFixed(0)}%)
                          </span>
                        </div>
                        <div className="h-2 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
                          <div className={`h-full rounded-full ${barColor}`} style={{ width: `${pct}%` }} />
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Bottom Grid: Recent Transactions, Recurring, AI Insights */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <Card className="lg:col-span-2">
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle>Recent Transactions</CardTitle>
                <CardDescription>Latest recorded income and expenses</CardDescription>
              </div>
              <Link href="/transactions">
                <Button variant="ghost" size="sm">View all</Button>
              </Link>
            </CardHeader>
            <CardContent>
              {!recentTx || recentTx.items.length === 0 ? (
                <EmptyState
                  icon={<Wallet className="h-5 w-5" />}
                  title="No transactions yet"
                  description="Click Add Income or Add Expense above to record your first entry."
                />
              ) : (
                <div className="divide-y divide-slate-200 dark:divide-slate-800">
                  {recentTx.items.map((tx) => (
                    <div key={tx.id} className="py-3 flex items-center justify-between gap-3">
                      <div className="min-w-0">
                        <p className="text-sm font-medium truncate">{tx.description}</p>
                        <p className="text-xs text-slate-500 dark:text-slate-400">
                          {formatDate(tx.transaction_date)} · {tx.category?.name || "Other"}
                          {tx.merchant ? ` · ${tx.merchant}` : ""}
                        </p>
                      </div>
                      <span
                        className={`text-sm font-semibold shrink-0 ${
                          tx.type === "income" ? "text-emerald-500" : "text-slate-900 dark:text-slate-100"
                        }`}
                      >
                        {tx.type === "income" ? "+" : "-"}
                        {formatCurrency(tx.amount, currency)}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          <div className="space-y-6">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <CardTitle className="flex items-center gap-2">
                  <Lightbulb className="h-4 w-4 text-emerald-500" /> AI Insights & Alerts
                </CardTitle>
                <Link href="/insights">
                  <Button variant="ghost" size="sm">Explore</Button>
                </Link>
              </CardHeader>
              <CardContent className="space-y-2.5">
                {!insightsData || insightsData.insights.length === 0 ? (
                  <p className="text-xs text-slate-500">Add transactions to generate AI insights.</p>
                ) : (
                  insightsData.insights.slice(0, 3).map((ins) => (
                    <div
                      key={ins.id}
                      className="rounded-xl border border-slate-200 dark:border-slate-800 p-3 text-xs space-y-1"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold">{ins.title}</span>
                        <Badge
                          variant={
                            ins.severity === "critical"
                              ? "danger"
                              : ins.severity === "warning"
                              ? "warning"
                              : ins.severity === "success"
                              ? "success"
                              : "info"
                          }
                        >
                          {ins.severity}
                        </Badge>
                      </div>
                      <p className="text-slate-500 dark:text-slate-400">{ins.summary}</p>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <CalendarClock className="h-4 w-4 text-teal-500" /> Upcoming Recurring
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-2.5">
                {recurring.length === 0 ? (
                  <p className="text-xs text-slate-500">No recurring expenses detected yet.</p>
                ) : (
                  recurring.slice(0, 4).map((r) => (
                    <div key={r.id} className="flex items-center justify-between text-xs">
                      <div className="min-w-0">
                        <p className="font-medium truncate">{r.description}</p>
                        <p className="text-slate-500">Next: {formatDate(r.next_expected_date)}</p>
                      </div>
                      <span className="font-semibold shrink-0 ml-2">
                        {formatCurrency(r.amount, currency)}
                      </span>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
          </div>
        </div>
      </div>

      <TransactionModal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        defaultType={modalType}
      />
    </AppShell>
  );
}
