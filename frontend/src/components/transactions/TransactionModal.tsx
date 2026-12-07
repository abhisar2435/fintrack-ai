"use client";

import React, { useEffect } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { transactionsApi } from "@/services/api";
import type { Transaction } from "@/types";
import { Button, Input, Label, Modal, Select } from "@/components/ui/primitives";

const schema = z.object({
  type: z.enum(["income", "expense"]),
  amount: z.coerce.number().positive("Amount must be positive"),
  category_id: z.string().optional(),
  description: z.string().min(1, "Description is required").max(255),
  merchant: z.string().max(120).optional(),
  transaction_date: z.string().min(1, "Date is required"),
  is_recurring: z.boolean().default(false),
  recurring_interval: z.enum(["weekly", "monthly", "yearly"]).optional().nullable(),
  notes: z.string().max(1000).optional(),
});

type FormValues = z.infer<typeof schema>;

export function TransactionModal({
  open,
  onClose,
  initialTransaction,
  defaultType = "expense",
}: {
  open: boolean;
  onClose: () => void;
  initialTransaction?: Transaction | null;
  defaultType?: "income" | "expense";
}) {
  const queryClient = useQueryClient();
  const { data: categories = [] } = useQuery({
    queryKey: ["categories"],
    queryFn: transactionsApi.categories,
    enabled: open,
  });

  const {
    register,
    handleSubmit,
    watch,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({
    resolver: zodResolver(schema) as never,
    defaultValues: {
      type: defaultType,
      amount: 0,
      description: "",
      merchant: "",
      transaction_date: new Date().toISOString().slice(0, 10),
      is_recurring: false,
      recurring_interval: "monthly",
      notes: "",
    },
  });

  useEffect(() => {
    if (open) {
      if (initialTransaction) {
        reset({
          type: initialTransaction.type,
          amount: Number(initialTransaction.amount),
          category_id: initialTransaction.category_id || "",
          description: initialTransaction.description,
          merchant: initialTransaction.merchant || "",
          transaction_date: initialTransaction.transaction_date,
          is_recurring: initialTransaction.is_recurring,
          recurring_interval: initialTransaction.recurring_interval || "monthly",
          notes: initialTransaction.notes || "",
        });
      } else {
        reset({
          type: defaultType,
          amount: undefined as unknown as number,
          category_id: "",
          description: "",
          merchant: "",
          transaction_date: new Date().toISOString().slice(0, 10),
          is_recurring: false,
          recurring_interval: "monthly",
          notes: "",
        });
      }
    }
  }, [open, initialTransaction, defaultType, reset]);

  const txType = watch("type");
  const isRecurring = watch("is_recurring");

  const filteredCategories = categories.filter(
    (c) => c.type === "both" || c.type === txType
  );

  const mutation = useMutation({
    mutationFn: async (values: FormValues) => {
      const payload = {
        ...values,
        category_id: values.category_id || null,
        merchant: values.merchant || null,
        recurring_interval: values.is_recurring ? values.recurring_interval || "monthly" : null,
        notes: values.notes || null,
      };
      if (initialTransaction) {
        return transactionsApi.update(initialTransaction.id, payload);
      }
      return transactionsApi.create(payload);
    },
    onSuccess: () => {
      toast.success(initialTransaction ? "Transaction updated" : "Transaction added");
      queryClient.invalidateQueries({ queryKey: ["transactions"] });
      queryClient.invalidateQueries({ queryKey: ["analytics"] });
      queryClient.invalidateQueries({ queryKey: ["budgets"] });
      queryClient.invalidateQueries({ queryKey: ["notifications"] });
      onClose();
    },
    onError: (err: Error) => toast.error(err.message),
  });

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={initialTransaction ? "Edit Transaction" : "Add Transaction"}
      description="Record an income or expense entry to update your analytics and budgets."
    >
      <form onSubmit={handleSubmit((v) => mutation.mutate(v))} className="space-y-4">
        <div className="grid grid-cols-2 gap-3">
          <div>
            <Label>Type</Label>
            <Select {...register("type")}>
              <option value="expense">Expense</option>
              <option value="income">Income</option>
            </Select>
          </div>
          <div>
            <Label>Amount</Label>
            <Input type="number" step="0.01" placeholder="0.00" {...register("amount")} />
            {errors.amount && (
              <p className="text-xs text-rose-500 mt-1">{errors.amount.message}</p>
            )}
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <Label>Category</Label>
            <Select {...register("category_id")}>
              <option value="">Auto / Default</option>
              {filteredCategories.map((cat) => (
                <option key={cat.id} value={cat.id}>
                  {cat.name}
                </option>
              ))}
            </Select>
          </div>
          <div>
            <Label>Date</Label>
            <Input type="date" {...register("transaction_date")} />
            {errors.transaction_date && (
              <p className="text-xs text-rose-500 mt-1">{errors.transaction_date.message}</p>
            )}
          </div>
        </div>

        <div>
          <Label>Description</Label>
          <Input placeholder="e.g., Whole Foods Groceries" {...register("description")} />
          {errors.description && (
            <p className="text-xs text-rose-500 mt-1">{errors.description.message}</p>
          )}
        </div>

        <div>
          <Label>Merchant (Optional)</Label>
          <Input placeholder="e.g., Whole Foods Market" {...register("merchant")} />
        </div>

        <div className="flex items-center justify-between rounded-xl border border-slate-200 dark:border-slate-800 px-3.5 py-2.5">
          <label className="flex items-center gap-2 text-sm cursor-pointer">
            <input type="checkbox" className="rounded accent-emerald-500" {...register("is_recurring")} />
            <span>Recurring transaction</span>
          </label>
          {isRecurring && (
            <Select className="w-36" {...register("recurring_interval")}>
              <option value="weekly">Weekly</option>
              <option value="monthly">Monthly</option>
              <option value="yearly">Yearly</option>
            </Select>
          )}
        </div>

        <div>
          <Label>Notes (Optional)</Label>
          <Input placeholder="Additional context..." {...register("notes")} />
        </div>

        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={isSubmitting || mutation.isPending}>
            {mutation.isPending ? "Saving..." : initialTransaction ? "Save Changes" : "Add Transaction"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
