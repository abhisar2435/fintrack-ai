"use client";

import React, { useEffect, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { toast } from "sonner";
import { UserCheck } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Input,
  Label,
  Select,
} from "@/components/ui/primitives";
import { useAuth } from "@/providers/AppProviders";
import { authApi } from "@/services/api";

export default function ProfilePage() {
  const { user, setUser } = useAuth();
  const [fullName, setFullName] = useState("");
  const [currency, setCurrency] = useState("USD");
  const [incomeGoal, setIncomeGoal] = useState("");
  const [savingsGoalPct, setSavingsGoalPct] = useState("20");

  useEffect(() => {
    if (user) {
      setFullName(user.full_name);
      setCurrency(user.currency);
      setIncomeGoal(user.monthly_income_goal ? String(user.monthly_income_goal) : "");
      setSavingsGoalPct(user.savings_goal_pct ? String(user.savings_goal_pct) : "20");
    }
  }, [user]);

  const mutation = useMutation({
    mutationFn: () =>
      authApi.updateProfile({
        full_name: fullName,
        currency,
        monthly_income_goal: incomeGoal ? Number(incomeGoal) : null,
        savings_goal_pct: savingsGoalPct ? Number(savingsGoalPct) : null,
      }),
    onSuccess: (updated) => {
      setUser(updated);
      toast.success("Profile updated");
    },
    onError: (err: Error) => toast.error(err.message),
  });

  return (
    <AppShell>
      <div className="max-w-2xl space-y-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">User Profile</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Manage your personal details, primary currency, and financial targets
          </p>
        </div>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle className="flex items-center gap-2">
                <UserCheck className="h-4 w-4 text-emerald-500" /> Account Information
              </CardTitle>
              <CardDescription>{user?.email}</CardDescription>
            </div>
            {user?.is_demo ? (
              <Badge variant="warning">Demo Account</Badge>
            ) : (
              <Badge variant="success">Private Account</Badge>
            )}
          </CardHeader>
          <CardContent>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                mutation.mutate();
              }}
              className="space-y-4"
            >
              <div>
                <Label>Full Name</Label>
                <Input
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  required
                  minLength={2}
                />
              </div>

              <div>
                <Label>Preferred Currency</Label>
                <Select value={currency} onChange={(e) => setCurrency(e.target.value)}>
                  <option value="USD">USD — US Dollar</option>
                  <option value="EUR">EUR — Euro</option>
                  <option value="GBP">GBP — British Pound</option>
                  <option value="INR">INR — Indian Rupee</option>
                  <option value="CAD">CAD — Canadian Dollar</option>
                </Select>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <Label>Monthly Income Goal</Label>
                  <Input
                    type="number"
                    step="0.01"
                    value={incomeGoal}
                    onChange={(e) => setIncomeGoal(e.target.value)}
                    placeholder="e.g., 7500"
                  />
                </div>
                <div>
                  <Label>Target Savings Rate (%)</Label>
                  <Input
                    type="number"
                    min={0}
                    max={100}
                    value={savingsGoalPct}
                    onChange={(e) => setSavingsGoalPct(e.target.value)}
                  />
                </div>
              </div>

              <Button type="submit" disabled={mutation.isPending}>
                {mutation.isPending ? "Saving..." : "Save Profile"}
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </AppShell>
  );
}
