"use client";

import React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { toast } from "sonner";
import { Lock, Mail, TrendingUp, User } from "lucide-react";
import { authApi } from "@/services/api";
import { useAuth } from "@/providers/AppProviders";
import { Button, Card, CardContent, Input, Label, Select } from "@/components/ui/primitives";

const registerSchema = z
  .object({
    full_name: z.string().min(2, "Full name must be at least 2 characters").max(120),
    email: z.string().email("Enter a valid email address"),
    currency: z.string().min(3).max(10),
    password: z.string().min(8, "Password must be at least 8 characters"),
    confirm_password: z.string().min(8, "Confirm your password"),
  })
  .refine((d) => d.password === d.confirm_password, {
    message: "Passwords do not match",
    path: ["confirm_password"],
  });

type RegisterForm = z.infer<typeof registerSchema>;

export default function RegisterPage() {
  const router = useRouter();
  const { setUser } = useAuth();

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterForm>({
    resolver: zodResolver(registerSchema),
    defaultValues: { currency: "USD" },
  });

  const onSubmit = async (values: RegisterForm) => {
    try {
      const user = await authApi.register({
        email: values.email,
        full_name: values.full_name,
        password: values.password,
        currency: values.currency,
      });
      setUser(user);
      toast.success("Account created! Welcome to FinTrack AI.");
      router.push("/dashboard");
    } catch (err: unknown) {
      toast.error(err instanceof Error ? err.message : "Registration failed");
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
          <h1 className="mt-4 text-2xl font-bold tracking-tight">Create your FinTrack AI account</h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Start tracking expenses, setting smart budgets, and forecasting with ML
          </p>
        </div>

        <Card>
          <CardContent className="pt-6 space-y-5">
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div>
                <Label>Full Name</Label>
                <div className="relative">
                  <User className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
                  <Input placeholder="Alex Morgan" className="pl-10" {...register("full_name")} />
                </div>
                {errors.full_name && (
                  <p className="text-xs text-rose-500 mt-1">{errors.full_name.message}</p>
                )}
              </div>

              <div>
                <Label>Email Address</Label>
                <div className="relative">
                  <Mail className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
                  <Input
                    type="email"
                    placeholder="alex@example.com"
                    className="pl-10"
                    {...register("email")}
                  />
                </div>
                {errors.email && (
                  <p className="text-xs text-rose-500 mt-1">{errors.email.message}</p>
                )}
              </div>

              <div>
                <Label>Primary Currency</Label>
                <Select {...register("currency")}>
                  <option value="USD">USD — US Dollar</option>
                  <option value="EUR">EUR — Euro</option>
                  <option value="GBP">GBP — British Pound</option>
                  <option value="INR">INR — Indian Rupee</option>
                  <option value="CAD">CAD — Canadian Dollar</option>
                </Select>
              </div>

              <div>
                <Label>Password</Label>
                <div className="relative">
                  <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
                  <Input
                    type="password"
                    placeholder="Minimum 8 characters"
                    className="pl-10"
                    {...register("password")}
                  />
                </div>
                {errors.password && (
                  <p className="text-xs text-rose-500 mt-1">{errors.password.message}</p>
                )}
              </div>

              <div>
                <Label>Confirm Password</Label>
                <div className="relative">
                  <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
                  <Input
                    type="password"
                    placeholder="Repeat password"
                    className="pl-10"
                    {...register("confirm_password")}
                  />
                </div>
                {errors.confirm_password && (
                  <p className="text-xs text-rose-500 mt-1">{errors.confirm_password.message}</p>
                )}
              </div>

              <Button type="submit" className="w-full" disabled={isSubmitting}>
                {isSubmitting ? "Creating Account..." : "Create Account"}
              </Button>
            </form>

            <p className="text-center text-xs text-slate-500 dark:text-slate-400">
              Already have an account?{" "}
              <Link href="/login" className="font-semibold text-emerald-500 hover:underline">
                Sign in
              </Link>
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
