"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  Download,
  Edit2,
  Plus,
  Search,
  Trash2,
  Upload,
  Wallet,
} from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { TransactionModal } from "@/components/transactions/TransactionModal";
import {
  Badge,
  Button,
  Card,
  CardContent,
  EmptyState,
  Input,
  Label,
  Modal,
  Select,
  Skeleton,
} from "@/components/ui/primitives";
import { useAuth } from "@/providers/AppProviders";
import { reportsApi, transactionsApi } from "@/services/api";
import type { CSVImportResult, Transaction } from "@/types";
import { formatCurrency, formatDate } from "@/lib/utils";

function TransactionsContent() {
  const { user } = useAuth();
  const currency = user?.currency || "USD";
  const searchParams = useSearchParams();
  const queryClient = useQueryClient();

  const [search, setSearch] = useState(searchParams.get("search") || "");
  const [categoryId, setCategoryId] = useState("");
  const [txType, setTxType] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [sortBy, setSortBy] = useState("transaction_date");
  const [sortOrder, setSortOrder] = useState("desc");
  const [page, setPage] = useState(1);

  const [modalOpen, setModalOpen] = useState(false);
  const [editingTx, setEditingTx] = useState<Transaction | null>(null);
  const [csvModalOpen, setCsvModalOpen] = useState(false);
  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [importResult, setImportResult] = useState<CSVImportResult | null>(null);

  useEffect(() => {
    const q = searchParams.get("search");
    if (q !== null) setSearch(q);
  }, [searchParams]);

  const { data: categories = [] } = useQuery({
    queryKey: ["categories"],
    queryFn: transactionsApi.categories,
  });

  const { data, isLoading } = useQuery({
    queryKey: [
      "transactions",
      { search, categoryId, txType, startDate, endDate, sortBy, sortOrder, page },
    ],
    queryFn: () =>
      transactionsApi.list({
        search: search || undefined,
        category_id: categoryId || undefined,
        type: txType || undefined,
        start_date: startDate || undefined,
        end_date: endDate || undefined,
        sort_by: sortBy,
        sort_order: sortOrder,
        page,
        page_size: 12,
      }),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => transactionsApi.remove(id),
    onSuccess: () => {
      toast.success("Transaction deleted");
      queryClient.invalidateQueries({ queryKey: ["transactions"] });
      queryClient.invalidateQueries({ queryKey: ["analytics"] });
      queryClient.invalidateQueries({ queryKey: ["budgets"] });
    },
    onError: (err: Error) => toast.error(err.message),
  });

  const importMutation = useMutation({
    mutationFn: (file: File) => transactionsApi.importCsv(file),
    onSuccess: (res) => {
      setImportResult(res);
      toast.success(`Imported ${res.imported_count} transaction(s)`);
      queryClient.invalidateQueries({ queryKey: ["transactions"] });
      queryClient.invalidateQueries({ queryKey: ["analytics"] });
      queryClient.invalidateQueries({ queryKey: ["budgets"] });
    },
    onError: (err: Error) => toast.error(err.message),
  });

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold tracking-tight">Transactions</h1>
            <p className="text-sm text-slate-500 dark:text-slate-400">
              Search, filter, categorize, and import your income & expenses
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            <Button
              variant="outline"
              onClick={() =>
                reportsApi.downloadCsv({ report_type: "annual", year: new Date().getFullYear() })
              }
            >
              <Download className="h-4 w-4" /> Export CSV
            </Button>
            <Button
              variant="outline"
              onClick={() => {
                setImportResult(null);
                setCsvFile(null);
                setCsvModalOpen(true);
              }}
            >
              <Upload className="h-4 w-4" /> Import CSV
            </Button>
            <Button
              onClick={() => {
                setEditingTx(null);
                setModalOpen(true);
              }}
            >
              <Plus className="h-4 w-4" /> Add Transaction
            </Button>
          </div>
        </div>

        {/* Filters */}
        <Card className="p-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3">
            <div className="lg:col-span-2 relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
              <Input
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setPage(1);
                }}
                placeholder="Search description or merchant..."
                className="pl-9"
              />
            </div>

            <Select
              value={txType}
              onChange={(e) => {
                setTxType(e.target.value);
                setPage(1);
              }}
            >
              <option value="">All Types</option>
              <option value="expense">Expense</option>
              <option value="income">Income</option>
            </Select>

            <Select
              value={categoryId}
              onChange={(e) => {
                setCategoryId(e.target.value);
                setPage(1);
              }}
            >
              <option value="">All Categories</option>
              {categories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </Select>

            <Input
              type="date"
              value={startDate}
              onChange={(e) => {
                setStartDate(e.target.value);
                setPage(1);
              }}
              title="Start date"
            />

            <Input
              type="date"
              value={endDate}
              onChange={(e) => {
                setEndDate(e.target.value);
                setPage(1);
              }}
              title="End date"
            />
          </div>

          <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
            <span>{data ? `${data.total} total matching transaction(s)` : "Loading..."}</span>
            <div className="flex items-center gap-2">
              <span>Sort by:</span>
              <Select
                className="w-36 py-1 text-xs"
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value)}
              >
                <option value="transaction_date">Date</option>
                <option value="amount">Amount</option>
                <option value="description">Description</option>
              </Select>
              <Select
                className="w-28 py-1 text-xs"
                value={sortOrder}
                onChange={(e) => setSortOrder(e.target.value)}
              >
                <option value="desc">Desc</option>
                <option value="asc">Asc</option>
              </Select>
            </div>
          </div>
        </Card>

        {/* Transactions Table */}
        <Card>
          <CardContent className="p-0">
            {isLoading ? (
              <div className="p-6 space-y-3">
                {Array.from({ length: 6 }).map((_, i) => (
                  <Skeleton key={i} className="h-12" />
                ))}
              </div>
            ) : !data || data.items.length === 0 ? (
              <div className="p-6">
                <EmptyState
                  icon={<Wallet className="h-5 w-5" />}
                  title="No transactions match your filters"
                  description="Try clearing filters, adding a new transaction, or importing a CSV bank statement."
                  action={
                    <Button
                      onClick={() => {
                        setEditingTx(null);
                        setModalOpen(true);
                      }}
                    >
                      <Plus className="h-4 w-4" /> Add Transaction
                    </Button>
                  }
                />
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead className="border-b border-slate-200 dark:border-slate-800 text-xs uppercase text-slate-500 dark:text-slate-400">
                    <tr>
                      <th className="px-6 py-3.5">Date</th>
                      <th className="px-6 py-3.5">Description</th>
                      <th className="px-6 py-3.5">Category</th>
                      <th className="px-6 py-3.5">Type</th>
                      <th className="px-6 py-3.5 text-right">Amount</th>
                      <th className="px-6 py-3.5 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200 dark:divide-slate-800/80">
                    {data.items.map((tx) => (
                      <tr
                        key={tx.id}
                        className="hover:bg-slate-50 dark:hover:bg-slate-800/30 transition"
                      >
                        <td className="px-6 py-3.5 whitespace-nowrap text-slate-600 dark:text-slate-300">
                          {formatDate(tx.transaction_date)}
                        </td>
                        <td className="px-6 py-3.5">
                          <div className="font-medium">{tx.description}</div>
                          {(tx.merchant || tx.is_recurring) && (
                            <div className="text-xs text-slate-500 flex items-center gap-2 mt-0.5">
                              {tx.merchant && <span>{tx.merchant}</span>}
                              {tx.is_recurring && (
                                <Badge variant="info">Recurring ({tx.recurring_interval})</Badge>
                              )}
                            </div>
                          )}
                        </td>
                        <td className="px-6 py-3.5">
                          <span className="inline-flex items-center gap-1.5 text-xs font-medium">
                            <span
                              className="h-2 w-2 rounded-full"
                              style={{ backgroundColor: tx.category?.color || "#64748b" }}
                            />
                            {tx.category?.name || "Other"}
                          </span>
                        </td>
                        <td className="px-6 py-3.5">
                          <Badge variant={tx.type === "income" ? "success" : "default"}>
                            {tx.type}
                          </Badge>
                        </td>
                        <td
                          className={`px-6 py-3.5 text-right font-semibold whitespace-nowrap ${
                            tx.type === "income" ? "text-emerald-500" : ""
                          }`}
                        >
                          {tx.type === "income" ? "+" : "-"}
                          {formatCurrency(tx.amount, currency)}
                        </td>
                        <td className="px-6 py-3.5 text-right whitespace-nowrap">
                          <button
                            onClick={() => {
                              setEditingTx(tx);
                              setModalOpen(true);
                            }}
                            className="p-1.5 rounded-lg text-slate-400 hover:text-emerald-500 hover:bg-slate-100 dark:hover:bg-slate-800"
                            title="Edit"
                          >
                            <Edit2 className="h-4 w-4" />
                          </button>
                          <button
                            onClick={() => deleteMutation.mutate(tx.id)}
                            className="p-1.5 rounded-lg text-slate-400 hover:text-rose-500 hover:bg-slate-100 dark:hover:bg-slate-800 ml-1"
                            title="Delete"
                          >
                            <Trash2 className="h-4 w-4" />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {/* Pagination */}
            {data && data.total_pages > 1 && (
              <div className="flex items-center justify-between px-6 py-4 border-t border-slate-200 dark:border-slate-800 text-xs">
                <span className="text-slate-500">
                  Page {data.page} of {data.total_pages}
                </span>
                <div className="flex gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    disabled={page <= 1}
                    onClick={() => setPage((p) => p - 1)}
                  >
                    Previous
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    disabled={page >= data.total_pages}
                    onClick={() => setPage((p) => p + 1)}
                  >
                    Next
                  </Button>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      <TransactionModal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        initialTransaction={editingTx}
      />

      {/* CSV Import Modal */}
      <Modal
        open={csvModalOpen}
        onClose={() => setCsvModalOpen(false)}
        title="Import Transactions from CSV"
        description="Upload a CSV with columns: date, type (income/expense), category, description, merchant, amount."
      >
        <div className="space-y-4">
          <div className="rounded-xl bg-slate-100 dark:bg-slate-950 p-3 text-xs font-mono text-slate-600 dark:text-slate-400 overflow-x-auto">
            date,type,category,description,merchant,amount
            <br />
            2026-12-01,expense,Food,Grocery Run,Whole Foods,142.50
            <br />
            2026-12-01,income,Salary,Monthly Payroll,Acme Corp,6200.00
          </div>

          <div>
            <Label>Select CSV File</Label>
            <Input
              type="file"
              accept=".csv,text/csv"
              onChange={(e) => setCsvFile(e.target.files?.[0] || null)}
            />
          </div>

          {importResult && (
            <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs space-y-1">
              <p className="font-semibold text-emerald-500">
                Imported {importResult.imported_count} row(s), Skipped {importResult.skipped_count}
              </p>
              {importResult.errors.map((err, i) => (
                <p key={i} className="text-rose-400">{err}</p>
              ))}
            </div>
          )}

          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setCsvModalOpen(false)}>
              Close
            </Button>
            <Button
              disabled={!csvFile || importMutation.isPending}
              onClick={() => csvFile && importMutation.mutate(csvFile)}
            >
              {importMutation.isPending ? "Importing..." : "Upload & Import"}
            </Button>
          </div>
        </div>
      </Modal>
    </AppShell>
  );
}

export default function TransactionsPage() {
  return (
    <Suspense fallback={<div className="p-8 text-sm text-slate-400">Loading transactions...</div>}>
      <TransactionsContent />
    </Suspense>
  );
}
