"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { toast } from "sonner";
import { Lock, Mail, TrendingUp, Zap } from "lucide-react";
import { authApi } from "@/services/api";
import { useAuth } from "@/providers/AppProviders";
import { Button, Card, CardContent, Input, Label, Modal } from "@/components/ui/primitives";

const loginSchema = z.object({
  email: z.string().email("Enter a valid email address"),
  password: z.string().min(1, "Password is required"),
});

type LoginForm = z.infer<typeof loginSchema>;

export default function LoginPage() {
  const router = useRouter();
  const { setUser } = useAuth();
  const [demoLoading, setDemoLoading] = useState(false);
  const [resetOpen, setResetOpen] = useState(false);
  const [resetEmail, setResetEmail] = useState("");
  const [resetToken, setResetToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [resetStep, setResetStep] = useState<"request" | "confirm">("request");

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginForm>({
    resolver: zodResolver(loginSchema),
  });

  const onSubmit = async (values: LoginForm) => {
    try {
      const user = await authApi.login(values);
      setUser(user);
      toast.success(`Welcome back, ${user.full_name}`);
      router.push("/dashboard");
    } catch (err: unknown) {
      toast.error(err instanceof Error ? err.message : "Login failed");
    }
  };

  const handleDemo = async () => {
    setDemoLoading(true);
    try {
      const user = await authApi.loginDemo();
      setUser(user);
      toast.success("Demo Mode activated");
      router.push("/dashboard");
    } catch (err: unknown) {
      toast.error(err instanceof Error ? err.message : "Demo login failed");
    } finally {
      setDemoLoading(false);
    }
  };

  const handleRequestReset = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await authApi.requestPasswordReset(resetEmail);
      toast.success(res.message);
      if (res.dev_reset_token) {
        setResetToken(res.dev_reset_token);
      }
      setResetStep("confirm");
    } catch (err: unknown) {
      toast.error(err instanceof Error ? err.message : "Reset request failed");
    }
  };

  const handleConfirmReset = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await authApi.confirmPasswordReset(resetToken, newPassword);
      toast.success(res.message);
      setResetOpen(false);
      setResetStep("request");
    } catch (err: unknown) {
      toast.error(err instanceof Error ? err.message : "Reset failed");
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-[#070d1a] px-4 py-12">
      <div className="w-full max-w-md space-y-6">
        <div className="text-center">
          <Link href="/" className="inline-flex items-center gap-2.5">
            <div className="h-10 w-10 rounded-xl bg-gradient-to-br from-emerald-500 to-teal-600 flex items-center justify-center text-white shadow-md">
              <TrendingUp className="h-5 w-5" />
            </div>
            <span className="font-bold text-xl">
              FinTrack <span className="text-emerald-500">AI</span>
            </span>
          </Link>
          <h1 className="mt-4 text-2xl font-bold tracking-tight">Sign in to your account</h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Access your private financial analytics, budgets, and AI assistant
          </p>
        </div>

        <Card>
          <CardContent className="pt-6 space-y-5">
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div>
                <Label>Email Address</Label>
                <div className="relative">
                  <Mail className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
                  <Input
                    type="email"
                    placeholder="you@example.com"
                    className="pl-10"
                    {...register("email")}
                  />
                </div>
                {errors.email && (
                  <p className="text-xs text-rose-500 mt-1">{errors.email.message}</p>
                )}
              </div>

              <div>
                <div className="flex items-center justify-between mb-1.5">
                  <Label className="mb-0">Password</Label>
                  <button
                    type="button"
                    onClick={() => setResetOpen(true)}
                    className="text-xs text-emerald-500 hover:underline"
                  >
                    Forgot password?
                  </button>
                </div>
                <div className="relative">
                  <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
                  <Input
                    type="password"
                    placeholder="••••••••"
                    className="pl-10"
                    {...register("password")}
                  />
                </div>
                {errors.password && (
                  <p className="text-xs text-rose-500 mt-1">{errors.password.message}</p>
                )}
              </div>

              <Button type="submit" className="w-full" disabled={isSubmitting}>
                {isSubmitting ? "Signing in..." : "Sign In"}
              </Button>
            </form>

            <div className="relative">
              <div className="absolute inset-0 flex items-center">
                <div className="w-full border-t border-slate-200 dark:border-slate-800" />
              </div>
              <div className="relative flex justify-center text-xs uppercase">
                <span className="bg-white dark:bg-slate-900 px-2 text-slate-400">or</span>
              </div>
            </div>

            <Button
              type="button"
              variant="outline"
              className="w-full"
              onClick={handleDemo}
              disabled={demoLoading}
            >
              <Zap className="h-4 w-4 text-emerald-500" />
              {demoLoading ? "Starting Demo..." : "Explore Live Demo Mode"}
            </Button>

            <p className="text-center text-xs text-slate-500 dark:text-slate-400">
              Don&apos;t have an account?{" "}
              <Link href="/register" className="font-semibold text-emerald-500 hover:underline">
                Create one free
              </Link>
            </p>
          </CardContent>
        </Card>
      </div>

      <Modal
        open={resetOpen}
        onClose={() => {
          setResetOpen(false);
          setResetStep("request");
        }}
        title="Reset Password"
        description="Request a password reset token and choose a new password."
      >
        {resetStep === "request" ? (
          <form onSubmit={handleRequestReset} className="space-y-4">
            <div>
              <Label>Account Email</Label>
              <Input
                type="email"
                required
                value={resetEmail}
                onChange={(e) => setResetEmail(e.target.value)}
                placeholder="you@example.com"
              />
            </div>
            <Button type="submit" className="w-full">
              Request Reset Token
            </Button>
          </form>
        ) : (
          <form onSubmit={handleConfirmReset} className="space-y-4">
            <div>
              <Label>Reset Token</Label>
              <Input
                required
                value={resetToken}
                onChange={(e) => setResetToken(e.target.value)}
                placeholder="Paste reset token"
              />
            </div>
            <div>
              <Label>New Password (min 8 chars)</Label>
              <Input
                type="password"
                required
                minLength={8}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="••••••••"
              />
            </div>
            <Button type="submit" className="w-full">
              Update Password
            </Button>
          </form>
        )}
      </Modal>
    </div>
  );
}
