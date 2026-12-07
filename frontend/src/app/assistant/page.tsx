"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  Bot,
  CheckCircle2,
  Cpu,
  MessageSquarePlus,
  Send,
  ShieldAlert,
  Sparkles,
  Trash2,
  Wrench,
} from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { Badge, Button, Card, Input } from "@/components/ui/primitives";
import { assistantApi } from "@/services/api";
import type { ChatMessage, ToolExecutionTrace } from "@/types";
import { cn } from "@/lib/utils";

const STARTER_PROMPTS = [
  "Where did most of my money go this month?",
  "How much did I spend on food?",
  "Compare my spending this month with last month.",
  "Which categories are exceeding my budget?",
  "What is my projected expenditure next month?",
  "Am I saving enough and how can I reduce unnecessary expenses?",
];

export default function AssistantPage() {
  const queryClient = useQueryClient();
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [inputText, setInputText] = useState("");
  const [optimisticUserMsg, setOptimisticUserMsg] = useState<string | null>(null);
  const [lastProviderMode, setLastProviderMode] = useState<string | null>(null);
  const [lastLimitations, setLastLimitations] = useState<string | null>(null);

  const { data: sessions = [] } = useQuery({
    queryKey: ["assistant", "sessions"],
    queryFn: assistantApi.sessions,
  });

  const { data: messages = [] } = useQuery({
    queryKey: ["assistant", "messages", activeSessionId],
    queryFn: () => assistantApi.messages(activeSessionId!),
    enabled: !!activeSessionId,
  });

  const chatMutation = useMutation({
    mutationFn: (text: string) => assistantApi.chat(text, activeSessionId),
    onMutate: (text) => {
      setOptimisticUserMsg(text);
    },
    onSuccess: (res) => {
      setOptimisticUserMsg(null);
      setActiveSessionId(res.session_id);
      setLastProviderMode(res.provider_mode);
      setLastLimitations(res.limitations || null);
      queryClient.invalidateQueries({ queryKey: ["assistant", "sessions"] });
      queryClient.invalidateQueries({ queryKey: ["assistant", "messages", res.session_id] });
    },
    onError: (err: Error) => {
      setOptimisticUserMsg(null);
      toast.error(err.message);
    },
  });

  const deleteSessionMutation = useMutation({
    mutationFn: (id: string) => assistantApi.deleteSession(id),
    onSuccess: (_, id) => {
      if (activeSessionId === id) setActiveSessionId(null);
      queryClient.invalidateQueries({ queryKey: ["assistant", "sessions"] });
      toast.success("Conversation deleted");
    },
  });

  const handleSend = (text?: string) => {
    const q = (text ?? inputText).trim();
    if (!q || chatMutation.isPending) return;
    if (!text) setInputText("");
    chatMutation.mutate(q);
  };

  const lastAssistantMsg: ChatMessage | undefined = [...messages]
    .reverse()
    .find((m) => m.role === "assistant");
  const followups = lastAssistantMsg?.suggested_questions_json || [];

  return (
    <AppShell>
      <div className="flex flex-col lg:flex-row gap-6 h-[calc(100vh-8.5rem)] min-h-[600px]">
        {/* Sessions Sidebar */}
        <Card className="w-full lg:w-72 shrink-0 flex flex-col overflow-hidden">
          <div className="p-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
            <span className="font-semibold text-sm">Conversations</span>
            <Button
              size="sm"
              variant="outline"
              onClick={() => {
                setActiveSessionId(null);
                setLastLimitations(null);
              }}
            >
              <MessageSquarePlus className="h-3.5 w-3.5" /> New
            </Button>
          </div>
          <div className="flex-1 overflow-y-auto p-2 space-y-1">
            {sessions.length === 0 ? (
              <p className="text-xs text-slate-500 p-3 text-center">
                Start a conversation to view history here.
              </p>
            ) : (
              sessions.map((s) => (
                <div
                  key={s.id}
                  onClick={() => setActiveSessionId(s.id)}
                  className={cn(
                    "group flex items-center justify-between gap-2 rounded-xl px-3 py-2.5 text-xs cursor-pointer transition",
                    activeSessionId === s.id
                      ? "bg-emerald-500/15 text-emerald-500 font-medium"
                      : "hover:bg-slate-100 dark:hover:bg-slate-800/60 text-slate-600 dark:text-slate-300"
                  )}
                >
                  <span className="truncate">{s.title}</span>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      deleteSessionMutation.mutate(s.id);
                    }}
                    className="opacity-0 group-hover:opacity-100 text-slate-400 hover:text-rose-500"
                    title="Delete session"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))
            )}
          </div>
          <div className="p-3 border-t border-slate-200 dark:border-slate-800 text-[11px] text-slate-500 flex items-center gap-2">
            <ShieldAlert className="h-3.5 w-3.5 text-emerald-500 shrink-0" />
            <span>Read-only permissions. Zero fabricated figures.</span>
          </div>
        </Card>

        {/* Chat Area */}
        <Card className="flex-1 flex flex-col overflow-hidden">
          <div className="px-6 py-4 border-b border-slate-200 dark:border-slate-800 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2.5">
              <div className="h-9 w-9 rounded-xl bg-emerald-500/15 text-emerald-500 flex items-center justify-center">
                <Bot className="h-5 w-5" />
              </div>
              <div>
                <h1 className="text-base font-semibold">FinTrack AI Financial Agent</h1>
                <p className="text-xs text-slate-500">
                  LangGraph tool-calling assistant grounded in your live database & ML forecasts
                </p>
              </div>
            </div>
            {lastProviderMode && (
              <Badge variant="info">
                <Cpu className="h-3 w-3" /> {lastProviderMode}
              </Badge>
            )}
          </div>

          {lastLimitations && (
            <div className="px-6 py-2 bg-slate-100 dark:bg-slate-900/90 border-b border-slate-200 dark:border-slate-800 text-xs text-slate-500">
              {lastLimitations}
            </div>
          )}

          {/* Messages Stream */}
          <div className="flex-1 overflow-y-auto p-6 space-y-5">
            {messages.length === 0 && !optimisticUserMsg ? (
              <div className="max-w-2xl mx-auto py-8 text-center space-y-6">
                <div className="inline-flex h-14 w-14 rounded-2xl bg-emerald-500/15 text-emerald-500 items-center justify-center">
                  <Sparkles className="h-7 w-7" />
                </div>
                <div>
                  <h2 className="text-xl font-bold">Ask anything about your finances</h2>
                  <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
                    Every answer invokes real read-only tools against your transactions, budgets, and ML models.
                  </p>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-left">
                  {STARTER_PROMPTS.map((p) => (
                    <button
                      key={p}
                      onClick={() => handleSend(p)}
                      className="rounded-xl border border-slate-200 dark:border-slate-800 p-3 text-xs font-medium hover:border-emerald-500/50 hover:bg-emerald-500/5 transition cursor-pointer"
                    >
                      {p}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <>
                {messages.map((msg) => (
                  <div
                    key={msg.id}
                    className={cn(
                      "flex flex-col gap-2 max-w-3xl",
                      msg.role === "user" ? "ml-auto items-end" : "mr-auto items-start"
                    )}
                  >
                    {msg.role === "assistant" &&
                      Array.isArray(msg.tool_calls_json) &&
                      msg.tool_calls_json.length > 0 && (
                        <div className="flex flex-wrap gap-1.5">
                          {(msg.tool_calls_json as ToolExecutionTrace[]).map((tc, i) => (
                            <span
                              key={i}
                              className="inline-flex items-center gap-1 rounded-lg border border-emerald-500/25 bg-emerald-500/10 px-2 py-0.5 text-[11px] text-emerald-500"
                              title={tc.summary}
                            >
                              <Wrench className="h-3 w-3" />
                              {tc.tool_name}() · {tc.duration_ms}ms
                              <CheckCircle2 className="h-3 w-3" />
                            </span>
                          ))}
                        </div>
                      )}

                    <div
                      className={cn(
                        "rounded-2xl px-4 py-3 text-sm whitespace-pre-wrap leading-relaxed",
                        msg.role === "user"
                          ? "bg-emerald-600 text-white"
                          : "border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/90 text-slate-900 dark:text-slate-100"
                      )}
                    >
                      {msg.content}
                    </div>
                  </div>
                ))}

                {optimisticUserMsg && (
                  <div className="flex flex-col gap-2 max-w-3xl ml-auto items-end">
                    <div className="rounded-2xl px-4 py-3 text-sm bg-emerald-600 text-white">
                      {optimisticUserMsg}
                    </div>
                  </div>
                )}

                {chatMutation.isPending && (
                  <div className="flex items-center gap-2 text-xs text-slate-400">
                    <div className="h-2 w-2 rounded-full bg-emerald-500 animate-ping" />
                    <span>Running financial agent tools and analyzing results...</span>
                  </div>
                )}
              </>
            )}
          </div>

          {/* Suggested Follow-Ups */}
          {followups.length > 0 && !chatMutation.isPending && (
            <div className="px-6 pb-2 flex flex-wrap gap-2">
              {followups.map((q) => (
                <button
                  key={q}
                  onClick={() => handleSend(q)}
                  className="rounded-full border border-slate-200 dark:border-slate-800 px-3 py-1 text-xs text-slate-500 hover:text-emerald-500 hover:border-emerald-500/40 transition cursor-pointer"
                >
                  {q}
                </button>
              ))}
            </div>
          )}

          {/* Input Bar */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSend();
            }}
            className="p-4 border-t border-slate-200 dark:border-slate-800 flex items-center gap-2.5"
          >
            <Input
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              placeholder="Ask about spending, budgets, forecasts, or savings..."
              disabled={chatMutation.isPending}
            />
            <Button type="submit" disabled={!inputText.trim() || chatMutation.isPending}>
              <Send className="h-4 w-4" /> Send
            </Button>
          </form>
        </Card>
      </div>
    </AppShell>
  );
}
