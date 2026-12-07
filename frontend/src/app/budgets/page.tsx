"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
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
import { PieChart, Plus, Target, Trash2 } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  EmptyState,
  Input,
  Label,
  Modal,
  Select,
} from "@/components/ui/primitives";
import { useAuth } from "@/providers/AppProviders";
import { budgetsApi, transactionsApi } from "@/services/api";
import { formatCurrency } from "@/lib/utils";

export default function BudgetsPage() {
  const { user } = useAuth();
  const currency = user?.currency || "USD";
  const queryClient = useQueryClient();

  const now = new Date();
  const [month, setMonth] = useState(now.getMonth() + 1);
  const [year, setYear] = useState(now.getFullYear());

  const [budgetModal, setBudgetModal] = useState(false);
  const [categoryId, setCategoryId] = useState("");
  const [amountLimit, setAmountLimit] = useState("500");
  const [thresholdPct, setThresholdPct] = useState("80");

  const [goalModal, setGoalModal] = useState(false);
  const [goalTitle, setGoalTitle] = useState("");
  const [goalTarget, setGoalTarget] = useState("5000");
  const [goalCurrent, setGoalCurrent] = useState("0");

  const { data: categories = [] } = useQuery({
    queryKey: ["categories"],
    queryFn: transactionsApi.categories,
  });

  const { data: summary } = useQuery({
    queryKey: ["budgets", month, year],
    queryFn: () => budgetsApi.summary(month, year),
  });

  const { data: history = [] } = useQuery({
    queryKey: ["budgets", "history"],
    queryFn: () => budgetsApi.history(6),
  });

  const { data: goals = [] } = useQuery({
    queryKey: ["budgets", "goals"],
    queryFn: budgetsApi.goals,
  });

  const saveBudgetMutation = useMutation({
    mutationFn: () =>
      budgetsApi.upsert({
        category_id: categoryId || null,
        month,
        year,
        amount_limit: Number(amountLimit),
        alert_threshold_pct: Number(thresholdPct),
      }),
    onSuccess: () => {
      toast.success("Budget saved");
      queryClient.invalidateQueries({ queryKey: ["budgets"] });
      queryClient.invalidateQueries({ queryKey: ["notifications"] });
      setBudgetModal(false);
    },
    onError: (err: Error) => toast.error(err.message),
  });

  const deleteBudgetMutation = useMutation({
    mutationFn: (id: string) => budgetsApi.remove(id),
    onSuccess: () => {
      toast.success("Budget removed");
      queryClient.invalidateQueries({ queryKey: ["budgets"] });
    },
  });

  const createGoalMutation = useMutation({
    mutationFn: () =>
      budgetsApi.createGoal({
        title: goalTitle,
        target_amount: Number(goalTarget),
        current_amount: Number(goalCurrent),
      }),
    onSuccess: () => {
      toast.success("Financial goal created");
      queryClient.invalidateQueries({ queryKey: ["budgets", "goals"] });
      setGoalModal(false);
      setGoalTitle("");
    },
    onError: (err: Error) => toast.error(err.message),
  });

  const deleteGoalMutation = useMutation({
    mutationFn: (id: string) => budgetsApi.deleteGoal(id),
    onSuccess: () => {
      toast.success("Goal removed");
      queryClient.invalidateQueries({ queryKey: ["budgets", "goals"] });
    },
  });

  const expenseCategories = categories.filter((c) => c.type !== "income");

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold tracking-tight">Smart Budgets & Goals</h1>
            <p className="text-sm text-slate-500 dark:text-slate-400">
              Monitor category limits, receive overspending alerts, and track savings goals
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            <Select
              className="w-32"
              value={month}
              onChange={(e) => setMonth(Number(e.target.value))}
            >
              {Array.from({ length: 12 }).map((_, idx) => (
                <option key={idx + 1} value={idx + 1}>
                  {new Date(2026, idx, 1).toLocaleString("en-US", { month: "long" })}
                </option>
              ))}
            </Select>
            <Input
              type="number"
              className="w-24"
              value={year}
              onChange={(e) => setYear(Number(e.target.value))}
            />
            <Button onClick={() => setBudgetModal(true)}>
              <Plus className="h-4 w-4" /> Set Budget
            </Button>
          </div>
        </div>

        {/* Summary Banner */}
        {summary && (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Card className="p-5">
              <p className="text-xs text-slate-500">Total Planned Budget</p>
              <p className="text-2xl font-bold mt-1">
                {formatCurrency(summary.total_budgeted, currency)}
              </p>
            </Card>
            <Card className="p-5">
              <p className="text-xs text-slate-500">Actual Spending</p>
              <p className="text-2xl font-bold mt-1">
                {formatCurrency(summary.total_spent, currency)}
              </p>
            </Card>
            <Card className="p-5">
              <p className="text-xs text-slate-500">Overall Utilization</p>
              <p className="text-2xl font-bold mt-1 text-emerald-500">
                {summary.overall_utilization_pct.toFixed(1)}%
              </p>
            </Card>
          </div>
        )}

        {/* Budgets List */}
        <Card>
          <CardHeader>
            <CardTitle>Active Budgets ({year}-{String(month).padStart(2, "0")})</CardTitle>
            <CardDescription>Visual progress against planned limits</CardDescription>
          </CardHeader>
          <CardContent>
            {!summary || summary.budgets.length === 0 ? (
              <EmptyState
                icon={<PieChart className="h-5 w-5" />}
                title="No budgets for this month"
                description="Create an overall monthly budget or category-specific spending caps."
                action={
                  <Button onClick={() => setBudgetModal(true)}>
                    <Plus className="h-4 w-4" /> Create First Budget
                  </Button>
                }
              />
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {summary.budgets.map((b) => {
                  const pct = Math.min(100, b.utilization_pct);
                  const barColor =
                    b.status === "exceeded"
                      ? "bg-rose-500"
                      : b.status === "approaching_limit"
                      ? "bg-amber-500"
                      : "bg-emerald-500";
                  return (
                    <div
                      key={b.id}
                      className="rounded-2xl border border-slate-200 dark:border-slate-800 p-4 space-y-3"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <div className="flex items-center gap-2">
                            <span className="font-semibold text-sm">
                              {b.category ? b.category.name : "Overall Monthly Budget"}
                            </span>
                            <Badge
                              variant={
                                b.status === "exceeded"
                                  ? "danger"
                                  : b.status === "approaching_limit"
                                  ? "warning"
                                  : "success"
                              }
                            >
                              {b.status.replace("_", " ")}
                            </Badge>
                          </div>
                          <p className="text-xs text-slate-500 mt-1">
                            Spent {formatCurrency(b.spent_amount, currency)} of{" "}
                            {formatCurrency(b.amount_limit, currency)}
                          </p>
                        </div>
                        <button
                          onClick={() => deleteBudgetMutation.mutate(b.id)}
                          className="p-1.5 rounded-lg text-slate-400 hover:text-rose-500"
                          title="Delete budget"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>

                      <div className="h-2.5 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
                        <div className={`h-full rounded-full ${barColor}`} style={{ width: `${pct}%` }} />
                      </div>

                      <div className="flex items-center justify-between text-xs text-slate-500">
                        <span>{b.utilization_pct.toFixed(1)}% used</span>
                        <span>Remaining: {formatCurrency(b.remaining_amount, currency)}</span>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Planned vs Actual History + Financial Goals */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card>
            <CardHeader>
              <CardTitle>Budget History (Planned vs Actual)</CardTitle>
              <CardDescription>6-month budget adherence comparison</CardDescription>
            </CardHeader>
            <CardContent className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={history}>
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
                  <Bar dataKey="planned" name="Planned" fill="#3b82f6" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="actual" name="Actual" fill="#10b981" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle className="flex items-center gap-2">
                  <Target className="h-4 w-4 text-emerald-500" /> Financial Goals
                </CardTitle>
                <CardDescription>Long-term savings & investment targets</CardDescription>
              </div>
              <Button size="sm" variant="outline" onClick={() => setGoalModal(true)}>
                <Plus className="h-3.5 w-3.5" /> Add Goal
              </Button>
            </CardHeader>
            <CardContent className="space-y-3">
              {goals.length === 0 ? (
                <p className="text-xs text-slate-500 py-8 text-center">
                  No financial goals created yet.
                </p>
              ) : (
                goals.map((g) => (
                  <div
                    key={g.id}
                    className="rounded-xl border border-slate-200 dark:border-slate-800 p-3.5 space-y-2"
                  >
                    <div className="flex items-center justify-between">
                      <div>
                        <span className="font-semibold text-sm">{g.title}</span>
                        <Badge variant="success" className="ml-2">
                          {g.progress_pct.toFixed(0)}%
                        </Badge>
                      </div>
                      <button
                        onClick={() => deleteGoalMutation.mutate(g.id)}
                        className="text-slate-400 hover:text-rose-500"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                    <div className="h-2 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
                      <div
                        className="h-full bg-emerald-500 rounded-full"
                        style={{ width: `${Math.min(100, g.progress_pct)}%` }}
                      />
                    </div>
                    <div className="flex justify-between text-xs text-slate-500">
                      <span>{formatCurrency(g.current_amount, currency)} saved</span>
                      <span>Target: {formatCurrency(g.target_amount, currency)}</span>
                    </div>
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Budget Modal */}
      <Modal
        open={budgetModal}
        onClose={() => setBudgetModal(false)}
        title="Create or Update Budget"
        description={`Set spending limit for ${year}-${String(month).padStart(2, "0")}`}
      >
        <div className="space-y-4">
          <div>
            <Label>Scope / Category</Label>
            <Select value={categoryId} onChange={(e) => setCategoryId(e.target.value)}>
              <option value="">Overall Monthly Budget</option>
              {expenseCategories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </Select>
          </div>
          <div>
            <Label>Monthly Spending Limit</Label>
            <Input
              type="number"
              step="0.01"
              value={amountLimit}
              onChange={(e) => setAmountLimit(e.target.value)}
            />
          </div>
          <div>
            <Label>Warning Alert Threshold (%)</Label>
            <Input
              type="number"
              min={10}
              max={100}
              value={thresholdPct}
              onChange={(e) => setThresholdPct(e.target.value)}
            />
          </div>
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setBudgetModal(false)}>
              Cancel
            </Button>
            <Button
              disabled={saveBudgetMutation.isPending}
              onClick={() => saveBudgetMutation.mutate()}
            >
              {saveBudgetMutation.isPending ? "Saving..." : "Save Budget"}
            </Button>
          </div>
        </div>
      </Modal>

      {/* Goal Modal */}
      <Modal
        open={goalModal}
        onClose={() => setGoalModal(false)}
        title="Add Financial Goal"
      >
        <div className="space-y-4">
          <div>
            <Label>Goal Title</Label>
            <Input
              value={goalTitle}
              onChange={(e) => setGoalTitle(e.target.value)}
              placeholder="e.g., Emergency Fund"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label>Target Amount</Label>
              <Input
                type="number"
                value={goalTarget}
                onChange={(e) => setGoalTarget(e.target.value)}
              />
            </div>
            <div>
              <Label>Current Saved</Label>
              <Input
                type="number"
                value={goalCurrent}
                onChange={(e) => setGoalCurrent(e.target.value)}
              />
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setGoalModal(false)}>
              Cancel
            </Button>
            <Button
              disabled={!goalTitle.trim() || createGoalMutation.isPending}
              onClick={() => createGoalMutation.mutate()}
            >
              Create Goal
            </Button>
          </div>
        </div>
      </Modal>
    </AppShell>
  );
}
