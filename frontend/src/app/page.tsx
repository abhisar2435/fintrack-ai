"use client";

import React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import {
  ArrowRight,
  Bot,
  CheckCircle2,
  FileBarChart2,
  Lock,
  PieChart,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  Zap,
} from "lucide-react";
import { authApi } from "@/services/api";
import { useAuth } from "@/providers/AppProviders";
import { Button } from "@/components/ui/primitives";

export default function LandingPage() {
  const router = useRouter();
  const { setUser } = useAuth();
  const [demoLoading, setDemoLoading] = React.useState(false);

  const handleLaunchDemo = async () => {
    setDemoLoading(true);
    try {
      const demoUser = await authApi.loginDemo();
      setUser(demoUser);
      toast.success("Entered Demo Mode with 12 months of sample financial data");
      router.push("/dashboard");
    } catch (err: unknown) {
      toast.error(err instanceof Error ? err.message : "Failed to start demo");
    } finally {
      setDemoLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#070d1a] text-slate-100 flex flex-col">
      {/* Navbar */}
      <header className="sticky top-0 z-40 border-b border-slate-800/80 bg-[#070d1a]/85 backdrop-blur-md">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <Link href="/" className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-emerald-500 to-teal-600 flex items-center justify-center text-white shadow-lg shadow-emerald-500/20">
              <TrendingUp className="h-5 w-5" />
            </div>
            <span className="font-bold text-lg tracking-tight">
              FinTrack <span className="text-emerald-400">AI</span>
            </span>
          </Link>

          <nav className="hidden md:flex items-center gap-8 text-sm text-slate-300">
            <a href="#features" className="hover:text-emerald-400 transition">Features</a>
            <a href="#assistant" className="hover:text-emerald-400 transition">AI Agent</a>
            <a href="#forecasting" className="hover:text-emerald-400 transition">ML Forecasting</a>
            <a href="#how-it-works" className="hover:text-emerald-400 transition">How It Works</a>
          </nav>

          <div className="flex items-center gap-3">
            <Link href="/login">
              <Button variant="ghost" size="sm" className="text-slate-200 hover:bg-slate-800">
                Sign In
              </Button>
            </Link>
            <Link href="/register">
              <Button size="sm">Get Started</Button>
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden pt-20 pb-24 px-4 sm:px-6 lg:px-8">
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-emerald-500/15 via-slate-950/0 to-transparent pointer-events-none" />
        <div className="max-w-7xl mx-auto relative">
          <div className="max-w-3xl mx-auto text-center">
            <div className="inline-flex items-center gap-2 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3.5 py-1 text-xs font-medium text-emerald-300 mb-6">
              <Sparkles className="h-3.5 w-3.5" />
              Powered by LangGraph Agentic AI & Scikit-Learn / XGBoost
            </div>
            <h1 className="text-4xl sm:text-6xl font-bold tracking-tight text-white leading-[1.1]">
              Clarity over every dollar.{" "}
              <span className="text-emerald-400">Intelligence</span> behind every decision.
            </h1>
            <p className="mt-6 text-lg text-slate-400 leading-relaxed">
              FinTrack AI unifies real-time expense tracking, smart category budgets, statistical
              anomaly detection, ML expense forecasting, and a read-only tool-calling AI financial
              assistant — all grounded strictly in your verified financial data.
            </p>
            <div className="mt-9 flex flex-wrap items-center justify-center gap-4">
              <Link href="/register">
                <Button size="lg" className="px-6 py-3 text-base">
                  Create Free Account <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Button
                size="lg"
                variant="outline"
                onClick={handleLaunchDemo}
                disabled={demoLoading}
                className="px-6 py-3 text-base border-slate-700 text-slate-100 hover:bg-slate-800"
              >
                <Zap className="h-4 w-4 text-emerald-400" />
                {demoLoading ? "Preparing Demo..." : "Launch Interactive Demo"}
              </Button>
            </div>
          </div>

          {/* Product Overview Dashboard Preview Card */}
          <div className="mt-16 rounded-3xl border border-slate-800 bg-slate-900/70 p-6 sm:p-8 shadow-2xl">
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
              {[
                { label: "Total Net Balance", val: "$39,840.20", sub: "All-time verified", tone: "text-white" },
                { label: "Monthly Income", val: "$7,350.00", sub: "+4.2% vs last month", tone: "text-emerald-400" },
                { label: "Monthly Expenses", val: "$4,120.50", sub: "91.5% of $4,500 budget", tone: "text-slate-100" },
                { label: "Savings Rate", val: "43.9%", sub: "$3,229.50 saved", tone: "text-teal-400" },
              ].map((kpi) => (
                <div key={kpi.label} className="rounded-2xl border border-slate-800 bg-slate-950/70 p-4">
                  <p className="text-xs text-slate-400">{kpi.label}</p>
                  <p className={`text-2xl font-bold mt-1 ${kpi.tone}`}>{kpi.val}</p>
                  <p className="text-xs text-slate-500 mt-1">{kpi.sub}</p>
                </div>
              ))}
            </div>
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="rounded-2xl border border-slate-800 bg-slate-950/60 p-5">
                <div className="flex items-center justify-between mb-3">
                  <span className="text-sm font-semibold text-white flex items-center gap-2">
                    <Bot className="h-4 w-4 text-emerald-400" /> Agentic Financial Assistant
                  </span>
                  <span className="text-[11px] rounded-full bg-emerald-500/15 text-emerald-400 px-2.5 py-0.5">
                    Tool-Grounded
                  </span>
                </div>
                <div className="space-y-3 text-xs">
                  <div className="rounded-xl bg-slate-900 p-3 text-slate-300 border border-slate-800">
                    &ldquo;Where did most of my money go this month and what is my projected spending next month?&rdquo;
                  </div>
                  <div className="rounded-xl bg-emerald-950/40 border border-emerald-500/20 p-3 text-slate-200 space-y-2">
                    <div className="flex flex-wrap gap-1.5">
                      <span className="rounded-md bg-slate-900 px-2 py-0.5 text-[10px] text-emerald-400 border border-emerald-500/30">
                        get_expenses_by_category()
                      </span>
                      <span className="rounded-md bg-slate-900 px-2 py-0.5 text-[10px] text-emerald-400 border border-emerald-500/30">
                        get_expense_forecast()
                      </span>
                    </div>
                    <p className="leading-relaxed">
                      Your top category is <strong>Housing ($1,850.00, 44.9%)</strong> followed by{" "}
                      <strong>Shopping ($1,240.00)</strong>. Using XGBoost evaluated on 12 months of
                      history, next month&apos;s projected expenses are <strong>$4,085.40</strong>{" "}
                      (90% CI: $3,690 – $4,480).
                    </p>
                  </div>
                </div>
              </div>

              <div className="rounded-2xl border border-slate-800 bg-slate-950/60 p-5">
                <div className="flex items-center justify-between mb-3">
                  <span className="text-sm font-semibold text-white flex items-center gap-2">
                    <TrendingUp className="h-4 w-4 text-teal-400" /> ML Model Comparison & Alerts
                  </span>
                  <span className="text-[11px] text-slate-400">Walk-Forward CV</span>
                </div>
                <div className="space-y-2.5 text-xs">
                  {[
                    { name: "XGBoost Regressor", rmse: "$142.30", mae: "$118.40", selected: true },
                    { name: "Random Forest", rmse: "$168.10", mae: "$135.20", selected: false },
                    { name: "Linear Regression (Baseline)", rmse: "$204.50", mae: "$171.90", selected: false },
                  ].map((m) => (
                    <div
                      key={m.name}
                      className={`flex items-center justify-between rounded-xl px-3.5 py-2.5 border ${
                        m.selected
                          ? "border-emerald-500/40 bg-emerald-500/10"
                          : "border-slate-800 bg-slate-900/60"
                      }`}
                    >
                      <span className="font-medium text-slate-200">{m.name}</span>
                      <div className="flex items-center gap-4 text-slate-400">
                        <span>MAE {m.mae}</span>
                        <span>RMSE {m.rmse}</span>
                        {m.selected && (
                          <span className="text-emerald-400 font-semibold">Selected</span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Feature Highlights */}
      <section id="features" className="py-20 px-4 sm:px-6 lg:px-8 border-t border-slate-800/80 bg-[#091122]">
        <div className="max-w-7xl mx-auto">
          <div className="text-center max-w-2xl mx-auto mb-14">
            <h2 className="text-3xl font-bold text-white">Complete Personal Finance Intelligence</h2>
            <p className="mt-3 text-slate-400">
              Built with production-grade architecture, user-level data isolation, and transparent ML/AI pipelines.
            </p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[
              {
                icon: PieChart,
                title: "Smart Budgets & Alerts",
                desc: "Set monthly and category spending limits with 80% warning alerts, overspending detection, and planned-vs-actual history.",
              },
              {
                icon: Bot,
                title: "LangGraph AI Assistant",
                desc: "Ask natural-language questions backed by 10 read-only backend tools. Zero fabricated figures and strict guardrails.",
              },
              {
                icon: TrendingUp,
                title: "ML Expense Forecasting",
                desc: "Compares Linear Regression, Random Forest, and XGBoost with MAE, RMSE, MAPE metrics and confidence intervals.",
              },
              {
                icon: Sparkles,
                title: "Anomaly & Recurring Detection",
                desc: "Statistical Z-score outlier detection flags unusual charges and identifies recurring subscriptions automatically.",
              },
              {
                icon: FileBarChart2,
                title: "PDF & CSV Reports",
                desc: "Generate monthly, annual, or custom date-range financial summaries and export formatted PDF or CSV statements.",
              },
              {
                icon: ShieldCheck,
                title: "Isolated & Secure by Design",
                desc: "Bcrypt password hashing, HTTP-only JWT sessions, rate limiting, and strict per-user PostgreSQL row scoping.",
              },
            ].map((f) => {
              const Icon = f.icon;
              return (
                <div
                  key={f.title}
                  className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 hover:border-emerald-500/40 transition"
                >
                  <div className="h-10 w-10 rounded-xl bg-emerald-500/15 text-emerald-400 flex items-center justify-center mb-4">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="text-lg font-semibold text-white">{f.title}</h3>
                  <p className="mt-2 text-sm text-slate-400 leading-relaxed">{f.desc}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="py-20 px-4 sm:px-6 lg:px-8 border-t border-slate-800/80">
        <div className="max-w-5xl mx-auto">
          <h2 className="text-3xl font-bold text-center text-white mb-12">How FinTrack AI Works</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {[
              {
                step: "01",
                title: "Track or Import Transactions",
                desc: "Log income and expenses manually or bulk-import bank CSV statements with automatic category mapping.",
              },
              {
                step: "02",
                title: "Set Budgets & Run ML Forecasts",
                desc: "Configure monthly spending caps and let Scikit-learn & XGBoost model your upcoming expenditure.",
              },
              {
                step: "03",
                title: "Ask Your AI Financial Agent",
                desc: "Query spending patterns, budget overruns, and savings strategies with full tool-execution transparency.",
              },
            ].map((item) => (
              <div key={item.step} className="rounded-2xl border border-slate-800 bg-slate-900/50 p-6">
                <span className="text-xs font-mono font-bold text-emerald-400">STEP {item.step}</span>
                <h3 className="text-lg font-semibold text-white mt-2">{item.title}</h3>
                <p className="text-sm text-slate-400 mt-2">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section id="assistant" className="py-16 px-4 sm:px-6 lg:px-8 border-t border-slate-800/80 bg-gradient-to-b from-[#091122] to-[#070d1a]">
        <div className="max-w-4xl mx-auto rounded-3xl border border-emerald-500/25 bg-emerald-500/5 p-8 sm:p-12 text-center">
          <div className="inline-flex items-center gap-2 text-xs font-medium text-emerald-400 mb-3">
            <Lock className="h-3.5 w-3.5" /> Read-Only AI Permissions & Private Accounts
          </div>
          <h2 className="text-2xl sm:text-3xl font-bold text-white">
            Ready to take control of your personal finances?
          </h2>
          <p className="mt-3 text-slate-400 max-w-xl mx-auto text-sm">
            Start a private account in seconds or explore the interactive Demo Mode pre-loaded with 12 months of realistic financial activity.
          </p>
          <div className="mt-7 flex flex-wrap justify-center gap-4">
            <Link href="/register">
              <Button size="lg">Create Account</Button>
            </Link>
            <Button size="lg" variant="outline" onClick={handleLaunchDemo} disabled={demoLoading}>
              Try Demo Mode
            </Button>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer id="forecasting" className="border-t border-slate-800/80 py-8 px-4 sm:px-6 lg:px-8 text-xs text-slate-500">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4 text-emerald-500" />
            <span>FinTrack AI — Full-Stack Personal Finance, ML Forecasting & Agentic AI Platform</span>
          </div>
          <div className="flex items-center gap-5">
            <Link href="/login" className="hover:text-slate-300">Sign In</Link>
            <Link href="/register" className="hover:text-slate-300">Register</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
