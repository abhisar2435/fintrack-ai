"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AlertCircle, CheckCircle2, Info, TrendingUp } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import {
  Badge,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  EmptyState,
  Select,
  Skeleton,
} from "@/components/ui/primitives";
import { useAuth } from "@/providers/AppProviders";
import { forecastsApi } from "@/services/api";
import { formatCurrency } from "@/lib/utils";

export default function ForecastingPage() {
  const { user } = useAuth();
  const currency = user?.currency || "USD";
  const [horizon, setHorizon] = useState(3);

  const { data, isLoading } = useQuery({
    queryKey: ["forecasts", horizon],
    queryFn: () => forecastsApi.get(horizon),
  });

  const { data: savedHistory = [] } = useQuery({
    queryKey: ["forecasts", "history"],
    queryFn: forecastsApi.history,
  });

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold tracking-tight">ML Expense Forecasting</h1>
            <p className="text-sm text-slate-500 dark:text-slate-400">
              Time-series regression comparing Linear Regression, Random Forest, and XGBoost
            </p>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-xs text-slate-500">Horizon:</span>
            <Select
              className="w-36"
              value={horizon}
              onChange={(e) => setHorizon(Number(e.target.value))}
            >
              <option value={1}>1 Month</option>
              <option value={3}>3 Months</option>
              <option value={6}>6 Months</option>
            </Select>
          </div>
        </div>

        {isLoading || !data ? (
          <div className="space-y-4">
            <Skeleton className="h-24" />
            <Skeleton className="h-80" />
          </div>
        ) : (
          <>
            {/* Limitations & Data Sufficiency Notice */}
            <Card
              className={`p-4 border ${
                data.sufficient_data
                  ? "border-emerald-500/30 bg-emerald-500/5"
                  : "border-amber-500/30 bg-amber-500/5"
              }`}
            >
              <div className="flex items-start gap-3 text-xs">
                {data.sufficient_data ? (
                  <Info className="h-4 w-4 text-emerald-500 shrink-0 mt-0.5" />
                ) : (
                  <AlertCircle className="h-4 w-4 text-amber-500 shrink-0 mt-0.5" />
                )}
                <div className="space-y-1">
                  <p className="font-semibold">
                    Selected Model: {data.selected_model} ({data.historical_months_count} historical month(s))
                  </p>
                  <p className="text-slate-600 dark:text-slate-300">{data.data_limitation_note}</p>
                  <p className="text-slate-500 dark:text-slate-400 italic">{data.model_disclaimer}</p>
                </div>
              </div>
            </Card>

            {/* Forecast Timeline Chart */}
            <Card>
              <CardHeader>
                <CardTitle>Actual vs Predicted Monthly Expenses</CardTitle>
                <CardDescription>
                  Historical spend with ML fitted curve and future confidence intervals
                </CardDescription>
              </CardHeader>
              <CardContent className="h-80">
                {data.timeline.length === 0 ? (
                  <EmptyState
                    icon={<TrendingUp className="h-5 w-5" />}
                    title="No expense history available"
                    description="Add expense transactions to generate time-series forecasts."
                  />
                ) : (
                  <ResponsiveContainer width="100%" height="100%">
                    <ComposedChart data={data.timeline}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.15)" />
                      <XAxis dataKey="label" tick={{ fontSize: 11 }} stroke="#94a3b8" />
                      <YAxis tick={{ fontSize: 11 }} stroke="#94a3b8" />
                      <Tooltip
                        formatter={(val) => (val !== null ? formatCurrency(Number(val), currency) : "N/A")}
                        contentStyle={{
                          backgroundColor: "#0f172a",
                          borderColor: "#1e293b",
                          borderRadius: "12px",
                          color: "#f8fafc",
                        }}
                      />
                      <Legend />
                      <Area
                        type="monotone"
                        dataKey="confidence_high"
                        name="Upper Bound (90% CI)"
                        stroke="transparent"
                        fill="#10b981"
                        fillOpacity={0.14}
                      />
                      <Line
                        type="monotone"
                        dataKey="actual_amount"
                        name="Actual Expense"
                        stroke="#3b82f6"
                        strokeWidth={2.5}
                        dot={{ r: 3 }}
                      />
                      <Line
                        type="monotone"
                        dataKey="predicted_amount"
                        name="ML Predicted"
                        stroke="#10b981"
                        strokeWidth={2.5}
                        strokeDasharray="5 5"
                        dot={{ r: 3 }}
                      />
                    </ComposedChart>
                  </ResponsiveContainer>
                )}
              </CardContent>
            </Card>

            {/* Model Performance Comparison */}
            <Card>
              <CardHeader>
                <CardTitle>Model Evaluation & Comparison</CardTitle>
                <CardDescription>Walk-forward validation metrics (lower is better)</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm text-left">
                    <thead className="border-b border-slate-200 dark:border-slate-800 text-xs uppercase text-slate-500">
                      <tr>
                        <th className="py-3 pr-4">Model</th>
                        <th className="py-3 px-4">MAE</th>
                        <th className="py-3 px-4">RMSE</th>
                        <th className="py-3 px-4">MAPE</th>
                        <th className="py-3 px-4">Status</th>
                        <th className="py-3 pl-4">Methodology</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                      {data.models_comparison.map((m) => (
                        <tr key={m.model_name}>
                          <td className="py-3 pr-4 font-semibold">{m.model_name}</td>
                          <td className="py-3 px-4">
                            {m.mae !== null && m.mae !== undefined ? formatCurrency(m.mae, currency) : "N/A"}
                          </td>
                          <td className="py-3 px-4">
                            {m.rmse !== null && m.rmse !== undefined ? formatCurrency(m.rmse, currency) : "N/A"}
                          </td>
                          <td className="py-3 px-4">
                            {m.mape !== null && m.mape !== undefined ? `${m.mape.toFixed(1)}%` : "N/A"}
                          </td>
                          <td className="py-3 px-4">
                            {m.is_selected ? (
                              <Badge variant="success">
                                <CheckCircle2 className="h-3 w-3" /> Selected
                              </Badge>
                            ) : (
                              <Badge>Evaluated</Badge>
                            )}
                          </td>
                          <td className="py-3 pl-4 text-xs text-slate-500">{m.notes}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </CardContent>
            </Card>

            {/* Category-Wise Forecasts & Saved History */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <Card>
                <CardHeader>
                  <CardTitle>Category-Wise Next Month Predictions</CardTitle>
                  <CardDescription>Projected spend and confidence ranges by category</CardDescription>
                </CardHeader>
                <CardContent className="space-y-3">
                  {data.category_forecasts.length === 0 ? (
                    <p className="text-xs text-slate-500">No category expense data available.</p>
                  ) : (
                    data.category_forecasts.map((c) => (
                      <div
                        key={c.category_name}
                        className="flex items-center justify-between rounded-xl border border-slate-200 dark:border-slate-800 px-3.5 py-2.5 text-xs"
                      >
                        <div>
                          <div className="flex items-center gap-2">
                            <span
                              className="h-2.5 w-2.5 rounded-full"
                              style={{ backgroundColor: c.color }}
                            />
                            <span className="font-semibold">{c.category_name}</span>
                            <Badge
                              variant={
                                c.trend_direction === "up"
                                  ? "warning"
                                  : c.trend_direction === "down"
                                  ? "success"
                                  : "default"
                              }
                            >
                              {c.trend_direction}
                            </Badge>
                          </div>
                          <p className="text-slate-500 mt-0.5">
                            Last: {formatCurrency(c.last_month_actual, currency)} · Range:{" "}
                            {formatCurrency(c.confidence_low, currency)} –{" "}
                            {formatCurrency(c.confidence_high, currency)}
                          </p>
                        </div>
                        <span className="font-bold text-sm">
                          {formatCurrency(c.predicted_next_month, currency)}
                        </span>
                      </div>
                    ))
                  )}
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Saved Forecast Log</CardTitle>
                  <CardDescription>Persisted predictions for actual-vs-predicted tracking</CardDescription>
                </CardHeader>
                <CardContent className="space-y-2.5">
                  {savedHistory.length === 0 ? (
                    <p className="text-xs text-slate-500">No saved forecast entries yet.</p>
                  ) : (
                    savedHistory.slice(0, 8).map((s) => (
                      <div
                        key={s.id}
                        className="flex items-center justify-between rounded-xl border border-slate-200 dark:border-slate-800 px-3.5 py-2.5 text-xs"
                      >
                        <div>
                          <p className="font-semibold">
                            {s.target_year}-{String(s.target_month).padStart(2, "0")} · {s.model_name}
                          </p>
                          <p className="text-slate-500">
                            Actual:{" "}
                            {s.actual_amount !== null && s.actual_amount !== undefined
                              ? formatCurrency(s.actual_amount, currency)
                              : "Pending"}
                          </p>
                        </div>
                        <span className="font-bold">
                          {formatCurrency(s.predicted_amount, currency)}
                        </span>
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
