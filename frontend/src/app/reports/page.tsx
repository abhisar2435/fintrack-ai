"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Download, FileSpreadsheet, FileText } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import {
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Input,
  Select,
  Skeleton,
} from "@/components/ui/primitives";
import { useAuth } from "@/providers/AppProviders";
import { reportsApi } from "@/services/api";
import { formatCurrency, formatDate } from "@/lib/utils";

export default function ReportsPage() {
  const { user } = useAuth();
  const currency = user?.currency || "USD";
  const now = new Date();

  const [reportType, setReportType] = useState<"monthly" | "annual" | "custom">("monthly");
  const [month, setMonth] = useState(now.getMonth() + 1);
  const [year, setYear] = useState(now.getFullYear());
  const [startDate, setStartDate] = useState(`${now.getFullYear()}-01-01`);
  const [endDate, setEndDate] = useState(now.toISOString().slice(0, 10));

  const queryParams =
    reportType === "monthly"
      ? { report_type: reportType, month, year }
      : reportType === "annual"
      ? { report_type: reportType, year }
      : { report_type: reportType, start_date: startDate, end_date: endDate };

  const { data: report, isLoading } = useQuery({
    queryKey: ["reports", queryParams],
    queryFn: () => reportsApi.get(queryParams),
  });

  const handleDownload = async (format: "csv" | "pdf") => {
    try {
      if (format === "csv") {
        await reportsApi.downloadCsv(queryParams);
      } else {
        await reportsApi.downloadPdf(queryParams);
      }
      toast.success(`Downloaded ${format.toUpperCase()} report`);
    } catch (err: unknown) {
      toast.error(err instanceof Error ? err.message : "Download failed");
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold tracking-tight">Financial Reports</h1>
            <p className="text-sm text-slate-500 dark:text-slate-400">
              Generate monthly, annual, or custom date-range statements with PDF and CSV exports
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            <Button variant="outline" onClick={() => handleDownload("csv")}>
              <FileSpreadsheet className="h-4 w-4 text-emerald-500" /> Export CSV
            </Button>
            <Button onClick={() => handleDownload("pdf")}>
              <FileText className="h-4 w-4" /> Export PDF
            </Button>
          </div>
        </div>

        {/* Report Controls */}
        <Card className="p-4">
          <div className="flex flex-wrap items-center gap-3">
            <Select
              className="w-40"
              value={reportType}
              onChange={(e) => setReportType(e.target.value as "monthly" | "annual" | "custom")}
            >
              <option value="monthly">Monthly Report</option>
              <option value="annual">Annual Report</option>
              <option value="custom">Custom Range</option>
            </Select>

            {reportType === "monthly" && (
              <>
                <Select
                  className="w-36"
                  value={month}
                  onChange={(e) => setMonth(Number(e.target.value))}
                >
                  {Array.from({ length: 12 }).map((_, i) => (
                    <option key={i + 1} value={i + 1}>
                      {new Date(2026, i, 1).toLocaleString("en-US", { month: "long" })}
                    </option>
                  ))}
                </Select>
                <Input
                  type="number"
                  className="w-24"
                  value={year}
                  onChange={(e) => setYear(Number(e.target.value))}
                />
              </>
            )}

            {reportType === "annual" && (
              <Input
                type="number"
                className="w-28"
                value={year}
                onChange={(e) => setYear(Number(e.target.value))}
              />
            )}

            {reportType === "custom" && (
              <>
                <Input
                  type="date"
                  className="w-40"
                  value={startDate}
                  onChange={(e) => setStartDate(e.target.value)}
                />
                <span className="text-xs text-slate-400">to</span>
                <Input
                  type="date"
                  className="w-40"
                  value={endDate}
                  onChange={(e) => setEndDate(e.target.value)}
                />
              </>
            )}
          </div>
        </Card>

        {isLoading || !report ? (
          <Skeleton className="h-96" />
        ) : (
          <>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <Card className="p-5">
                <p className="text-xs text-slate-500">Total Income</p>
                <p className="text-2xl font-bold text-emerald-500 mt-1">
                  {formatCurrency(report.total_income, currency)}
                </p>
              </Card>
              <Card className="p-5">
                <p className="text-xs text-slate-500">Total Expenses</p>
                <p className="text-2xl font-bold mt-1">
                  {formatCurrency(report.total_expenses, currency)}
                </p>
              </Card>
              <Card className="p-5">
                <p className="text-xs text-slate-500">Net Savings</p>
                <p className="text-2xl font-bold text-teal-500 mt-1">
                  {formatCurrency(report.net_savings, currency)}
                </p>
              </Card>
              <Card className="p-5">
                <p className="text-xs text-slate-500">Savings Rate</p>
                <p className="text-2xl font-bold mt-1">{report.savings_rate_pct.toFixed(1)}%</p>
              </Card>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <Card>
                <CardHeader>
                  <CardTitle>Income vs Expenses ({report.period_label})</CardTitle>
                  <CardDescription>Period cash-flow breakdown</CardDescription>
                </CardHeader>
                <CardContent className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={report.monthly_breakdown}>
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
                      <Legend />
                      <Bar dataKey="income" name="Income" fill="#10b981" radius={[6, 6, 0, 0]} />
                      <Bar dataKey="expenses" name="Expenses" fill="#f43f5e" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Category Spending Distribution</CardTitle>
                  <CardDescription>Share of expenses across categories</CardDescription>
                </CardHeader>
                <CardContent className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={report.category_breakdown}
                        dataKey="amount"
                        nameKey="category_name"
                        innerRadius={55}
                        outerRadius={90}
                        paddingAngle={3}
                      >
                        {report.category_breakdown.map((entry, idx) => (
                          <Cell key={idx} fill={entry.color} />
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
                </CardContent>
              </Card>
            </div>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <div>
                  <CardTitle>Top Expenses in Period</CardTitle>
                  <CardDescription>{report.transaction_count} total transactions</CardDescription>
                </div>
                <Button variant="ghost" size="sm" onClick={() => handleDownload("pdf")}>
                  <Download className="h-4 w-4" /> PDF
                </Button>
              </CardHeader>
              <CardContent>
                {report.top_expenses.length === 0 ? (
                  <p className="text-xs text-slate-500">No expenses in this period.</p>
                ) : (
                  <div className="divide-y divide-slate-200 dark:divide-slate-800">
                    {report.top_expenses.map((t) => (
                      <div key={t.id} className="py-2.5 flex items-center justify-between text-sm">
                        <div>
                          <p className="font-medium">{t.description}</p>
                          <p className="text-xs text-slate-500">
                            {formatDate(t.transaction_date)} · {t.category?.name || "Other"}
                          </p>
                        </div>
                        <span className="font-semibold">
                          {formatCurrency(t.amount, currency)}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </>
        )}
      </div>
    </AppShell>
  );
}
