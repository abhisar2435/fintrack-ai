"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AlertOctagon, CalendarClock, Lightbulb, Sparkles } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import {
  Badge,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  EmptyState,
  Skeleton,
} from "@/components/ui/primitives";
import { useAuth } from "@/providers/AppProviders";
import { analyticsApi } from "@/services/api";
import { formatCurrency, formatDate } from "@/lib/utils";

export default function InsightsPage() {
  const { user } = useAuth();
  const currency = user?.currency || "USD";

  const { data, isLoading } = useQuery({
    queryKey: ["analytics", "insights"],
    queryFn: () => analyticsApi.insights(),
  });

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">AI-Powered Financial Insights</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Statistical anomaly detection, recurring expense discovery, and personalized savings recommendations
          </p>
        </div>

        {isLoading || !data ? (
          <div className="space-y-4">
            <Skeleton className="h-24" />
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Skeleton className="h-48" />
              <Skeleton className="h-48" />
            </div>
          </div>
        ) : (
          <>
            {/* Monthly Summary */}
            <Card className="border-emerald-500/30 bg-emerald-500/5 p-5">
              <div className="flex items-start gap-3">
                <Sparkles className="h-5 w-5 text-emerald-500 shrink-0 mt-0.5" />
                <div>
                  <h2 className="font-semibold text-sm">Monthly Executive Summary</h2>
                  <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">
                    {data.monthly_summary_text}
                  </p>
                </div>
              </div>
            </Card>

            {/* Personalized Insights Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {data.insights.length === 0 ? (
                <div className="md:col-span-2">
                  <EmptyState
                    icon={<Lightbulb className="h-5 w-5" />}
                    title="No insights generated yet"
                    description="Record transactions across categories to unlock spending analysis and savings opportunities."
                  />
                </div>
              ) : (
                data.insights.map((item) => (
                  <Card key={item.id} className="p-5 space-y-2">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-sm">{item.title}</span>
                      <Badge
                        variant={
                          item.severity === "critical"
                            ? "danger"
                            : item.severity === "warning"
                            ? "warning"
                            : item.severity === "success"
                            ? "success"
                            : "info"
                        }
                      >
                        {item.type.replace("_", " ")}
                      </Badge>
                    </div>
                    <p className="text-sm font-medium text-slate-800 dark:text-slate-200">
                      {item.summary}
                    </p>
                    <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
                      {item.explanation}
                    </p>
                    {item.potential_monthly_savings && (
                      <p className="text-xs font-semibold text-emerald-500 pt-1">
                        Estimated savings impact:{" "}
                        {formatCurrency(item.potential_monthly_savings, currency)}/mo
                      </p>
                    )}
                  </Card>
                ))
              )}
            </div>

            {/* Category MoM Comparison Chart */}
            {data.category_comparisons.length > 0 && (
              <Card>
                <CardHeader>
                  <CardTitle>Category-Wise Month-over-Month Comparison</CardTitle>
                  <CardDescription>Current month vs previous month expenditure</CardDescription>
                </CardHeader>
                <CardContent className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={data.category_comparisons}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.15)" />
                      <XAxis dataKey="category_name" tick={{ fontSize: 11 }} stroke="#94a3b8" />
                      <YAxis tick={{ fontSize: 11 }} stroke="#94a3b8" />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#0f172a",
                          borderColor: "#1e293b",
                          borderRadius: "12px",
                          color: "#f8fafc",
                        }}
                      />
                      <Legend />
                      <Bar dataKey="previous_month" name="Previous Month" fill="#64748b" radius={[6, 6, 0, 0]} />
                      <Bar dataKey="current_month" name="Current Month" fill="#10b981" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>
            )}

            {/* Unusual Spending & Recurring Expenses */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <AlertOctagon className="h-4 w-4 text-amber-500" /> Unusual Spending Detection
                  </CardTitle>
                  <CardDescription>Statistical Z-score outlier alerts</CardDescription>
                </CardHeader>
                <CardContent className="space-y-3">
                  {data.unusual_spending.length === 0 ? (
                    <p className="text-xs text-slate-500">
                      No statistically unusual transactions detected for this period.
                    </p>
                  ) : (
                    data.unusual_spending.map((u) => (
                      <div
                        key={u.transaction_id}
                        className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-3.5 text-xs space-y-1"
                      >
                        <div className="flex items-center justify-between font-semibold">
                          <span>
                            {u.description} ({u.category_name})
                          </span>
                          <span className="text-amber-500">
                            {formatCurrency(u.amount, currency)}
                          </span>
                        </div>
                        <p className="text-slate-500 dark:text-slate-400">{u.explanation}</p>
                        <p className="text-[11px] text-slate-400">
                          Date: {formatDate(u.transaction_date)} · Historical Avg:{" "}
                          {formatCurrency(u.category_average, currency)}
                        </p>
                      </div>
                    ))
                  )}
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <CalendarClock className="h-4 w-4 text-teal-500" /> Identified Recurring Expenses
                  </CardTitle>
                  <CardDescription>Subscriptions & repeating commitments</CardDescription>
                </CardHeader>
                <CardContent className="space-y-2.5">
                  {data.recurring_expenses.length === 0 ? (
                    <p className="text-xs text-slate-500">No recurring patterns identified yet.</p>
                  ) : (
                    data.recurring_expenses.map((r) => (
                      <div
                        key={r.id}
                        className="flex items-center justify-between rounded-xl border border-slate-200 dark:border-slate-800 px-3.5 py-2.5 text-xs"
                      >
                        <div>
                          <p className="font-semibold">{r.description}</p>
                          <p className="text-slate-500">
                            {r.category_name} · {r.interval} · Next: {formatDate(r.next_expected_date)}
                          </p>
                        </div>
                        <div className="text-right">
                          <p className="font-bold">{formatCurrency(r.amount, currency)}</p>
                          <Badge variant="info">{r.source.replace("_", " ")}</Badge>
                        </div>
                      </div>
                    ))
                  )}
                </CardContent>
              </Card>
            </div>
          </>
        )}
      </div>
    </AppShell>
  );
}
