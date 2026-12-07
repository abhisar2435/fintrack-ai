from datetime import date
import json
import re
from typing import Any, Dict, List, Optional, TypedDict
import uuid

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.graph import END, START, StateGraph
from sqlalchemy.orm import Session

from app.ai.guardrails import validate_user_query
from app.ai.prompts import SYSTEM_PROMPT
from app.ai.tools import FinancialToolRegistry
from app.core.config import settings
from app.models.conversation import ConversationMessage, ConversationSession
from app.schemas.assistant import ToolExecutionTrace


class AgentState(TypedDict):
    query: str
    history: List[Dict[str, str]]
    blocked: bool
    refusal_message: Optional[str]
    planned_tools: List[Dict[str, Any]]
    answer: str
    structured_data: Dict[str, Any]
    suggested_questions: List[str]
    provider_mode: str
    limitations: Optional[str]


class FinancialAgentOrchestrator:
    """
    LangGraph-orchestrated financial AI agent.
    Supports live OpenAI-compatible tool-calling LLMs and a deterministic
    tool-executing LangGraph fallback when no external LLM API key is configured.
    """

    def __init__(self, db: Session, user_id: uuid.UUID, currency: str = "USD") -> None:
        self.db = db
        self.user_id = user_id
        self.currency = currency
        self.registry = FinancialToolRegistry(db=db, user_id=user_id, currency=currency)

    def _build_graph(self):
        graph = StateGraph(AgentState)
        graph.add_node("guardrails", self._node_guardrails)
        graph.add_node("execute_agent", self._node_execute_agent)

        graph.add_edge(START, "guardrails")
        graph.add_conditional_edges(
            "guardrails",
            lambda s: "end" if s["blocked"] else "execute",
            {"end": END, "execute": "execute_agent"},
        )
        graph.add_edge("execute_agent", END)
        return graph.compile()

    def _node_guardrails(self, state: AgentState) -> Dict[str, Any]:
        allowed, refusal = validate_user_query(state["query"])
        if not allowed:
            return {
                "blocked": True,
                "refusal_message": refusal,
                "answer": refusal or "Request blocked by read-only financial guardrails.",
                "structured_data": {"guardrail_triggered": True},
                "suggested_questions": [
                    "Where did most of my money go this month?",
                    "Which categories are exceeding my budget?",
                    "What is my projected expenditure next month?",
                ],
                "provider_mode": "guardrail_policy",
                "limitations": "Read-only assistant permissions enforced.",
            }
        return {"blocked": False, "refusal_message": None}

    def _node_execute_agent(self, state: AgentState) -> Dict[str, Any]:
        if settings.has_llm_api_key:
            try:
                return self._run_llm_tool_loop(state["query"], state["history"])
            except Exception as exc:
                # Transparent fallback if external LLM provider fails/times out
                res = self._run_deterministic_agent(state["query"])
                res["limitations"] = (
                    f"External LLM unavailable ({type(exc).__name__}); answered using local deterministic tool orchestration."
                )
                return res
        return self._run_deterministic_agent(state["query"])

    def _run_llm_tool_loop(self, query: str, history: List[Dict[str, str]]) -> Dict[str, Any]:
        from langchain_openai import ChatOpenAI

        llm = ChatOpenAI(
            model=settings.LLM_MODEL,
            api_key=settings.LLM_API_KEY,
            base_url=settings.LLM_BASE_URL,
            temperature=0.1,
        )
        lc_tools = self.registry.as_langchain_tools()
        tool_map = {t.name: t for t in lc_tools}
        llm_with_tools = llm.bind_tools(lc_tools)

        messages: List[BaseMessage] = [SystemMessage(content=SYSTEM_PROMPT)]
        for h in history[-6:]:
            if h["role"] == "user":
                messages.append(HumanMessage(content=h["content"]))
            elif h["role"] == "assistant":
                messages.append(AIMessage(content=h["content"]))
        messages.append(HumanMessage(content=query))

        for _ in range(5):
            ai_msg = llm_with_tools.invoke(messages)
            messages.append(ai_msg)
            tool_calls = getattr(ai_msg, "tool_calls", None) or []
            if not tool_calls:
                break
            for tc in tool_calls:
                t_name = tc["name"]
                t_args = tc.get("args", {})
                if t_name in tool_map:
                    output = tool_map[t_name].invoke(t_args)
                else:
                    output = {"error": f"Unknown tool {t_name}"}
                messages.append(
                    ToolMessage(
                        content=json.dumps(output, default=str),
                        tool_call_id=tc["id"],
                    )
                )

        final_text = str(messages[-1].content) if messages else "Unable to generate response."
        return {
            "answer": final_text,
            "structured_data": self.registry.collected_data,
            "suggested_questions": self._suggest_followups(query),
            "provider_mode": f"llm:{settings.LLM_MODEL}",
            "limitations": None,
        }

    def _run_deterministic_agent(self, query: str) -> Dict[str, Any]:
        """
        Deterministic NLU + LangGraph tool-calling fallback.
        Every figure is retrieved directly from FinancialToolRegistry (PostgreSQL + ML engine).
        """
        q = query.lower()
        today = date.today()
        target_month, target_year = self._extract_period(q, today)

        lines: List[str] = []
        limitations: Optional[str] = (
            "Running in local deterministic agent mode (no external LLM API key configured). "
            "All figures below are computed directly from your database records and ML models."
        )

        # Route intent to tools
        called_any = False

        if any(k in q for k in ("balance", "net worth", "how much money do i have")):
            bal = self.registry.get_total_balance()
            called_any = True
            lines.append(
                f"**Total Net Balance:** ${bal['total_balance']:,.2f} "
                f"(All-time Income: ${bal['total_income']:,.2f} minus Expenses: ${bal['total_expenses']:,.2f})."
            )

        if any(k in q for k in ("income", "earn", "salary", "made this month")):
            inc = self.registry.get_monthly_income(month=target_month, year=target_year)
            called_any = True
            if inc["monthly_income"] == 0:
                lines.append(f"No income transactions were recorded for **{inc['period']}**.")
            else:
                lines.append(
                    f"**Income for {inc['period']}:** ${inc['monthly_income']:,.2f}, "
                    f"with net savings of ${inc['monthly_savings']:,.2f} ({inc['savings_percentage']:.1f}% savings rate)."
                )

        if any(k in q for k in ("saving enough", "savings", "save more", "reduce", "cut", "unnecessary", "insight")):
            ins = self.registry.generate_saving_insights()
            exp = self.registry.get_monthly_expenses(month=target_month, year=target_year)
            called_any = True
            lines.append(ins["monthly_summary"])
            if ins["insights"]:
                lines.append("\n**Key Insights & Savings Opportunities:**")
                for item in ins["insights"][:4]:
                    sav_note = (
                        f" (Potential savings: ${item['potential_monthly_savings']:,.2f}/mo)"
                        if item.get("potential_monthly_savings")
                        else ""
                    )
                    lines.append(f"- **{item['title']}**: {item['summary']}{sav_note}")

        if any(k in q for k in ("where did most", "biggest", "category", "categories", "food", "transportation", "shopping", "housing", "utilities", "entertainment", "healthcare", "education")):
            cats = self.registry.get_expenses_by_category(month=target_month, year=target_year)
            called_any = True
            matched_cat = self._match_specific_category(q, cats["categories"])
            if matched_cat:
                lines.append(
                    f"**{matched_cat['category']} Spending ({cats['period']}):** "
                    f"${matched_cat['amount']:,.2f} across {matched_cat['transactions']} transaction(s) "
                    f"({matched_cat['percentage']:.1f}% of monthly expenses)."
                )
            elif not cats["categories"]:
                lines.append(f"No expense transactions were found for **{cats['period']}**.")
            else:
                lines.append(
                    f"**Top Spending Categories ({cats['period']}, Total ${cats['total_spent']:,.2f}):**"
                )
                for c in cats["categories"][:5]:
                    lines.append(
                        f"- **{c['category']}**: ${c['amount']:,.2f} ({c['percentage']:.1f}%, {c['transactions']} tx)"
                    )

        if any(k in q for k in ("compare", "last month", "previous month", "trend", "month over month")):
            comp = self.registry.compare_monthly_spending(months=3)
            called_any = True
            lines.append(f"**Monthly Spending Comparison:** {comp['latest_comparison']}")
            for m in comp["months"]:
                lines.append(
                    f"- **{m['period']}**: Income ${m['income']:,.2f} | Expenses ${m['expenses']:,.2f} | Savings ${m['savings']:,.2f}"
                )

        if any(k in q for k in ("budget", "limit", "exceed", "overspend")):
            bud = self.registry.get_budget_status(month=target_month, year=target_year)
            called_any = True
            if not bud["budgets"]:
                lines.append(f"No budgets have been configured for **{bud['period']}** yet.")
            else:
                lines.append(
                    f"**Budget Status ({bud['period']}):** Spent ${bud['total_spent']:,.2f} of "
                    f"${bud['total_budgeted']:,.2f} ({bud['overall_utilization_pct']:.1f}% overall)."
                )
                if bud["exceeded_categories"]:
                    lines.append(f"**Exceeded Categories:** {', '.join(bud['exceeded_categories'])}.")
                for b in bud["budgets"][:6]:
                    lines.append(
                        f"- **{b['category']}**: ${b['spent']:,.2f} / ${b['limit']:,.2f} ({b['utilization_pct']:.1f}% - {b['status'].replace('_', ' ')})"
                    )

        if any(k in q for k in ("forecast", "projected", "predict", "next month", "future")):
            fc = self.registry.get_expense_forecast(horizon_months=3)
            called_any = True
            if not fc["forecasts"]:
                lines.append(fc["limitation_note"])
            else:
                lines.append(f"**Expense Forecast (Model: {fc['selected_model']}):**")
                for f in fc["forecasts"]:
                    lines.append(
                        f"- **{f['period']}**: Projected **${f['predicted_amount']:,.2f}** "
                        f"(Range: ${f['confidence_low']:,.2f} – ${f['confidence_high']:,.2f})"
                    )
                lines.append(f"\n*Note:* {fc['limitation_note']} {fc['disclaimer']}")

        if any(k in q for k in ("unusual", "anomal", "spike", "weird", "suspicious")):
            anom = self.registry.detect_unusual_spending()
            called_any = True
            if anom["alert_count"] == 0:
                lines.append("No statistically unusual spending spikes were detected for the current period.")
            else:
                lines.append(f"**Detected {anom['alert_count']} Unusual Spending Item(s):**")
                for a in anom["alerts"]:
                    lines.append(f"- **{a['date']} ({a['category']})**: {a['explanation']}")

        if any(k in q for k in ("transaction", "recent", "history", "purchases")):
            hist = self.registry.get_transaction_history(limit=5)
            called_any = True
            if not hist["transactions"]:
                lines.append("No transactions recorded yet.")
            else:
                lines.append("**Recent Transactions:**")
                for t in hist["transactions"]:
                    sign = "+" if t["type"] == "income" else "-"
                    lines.append(
                        f"- {t['date']} | **{t['description']}** ({t['category']}): {sign}${t['amount']:,.2f}"
                    )

        # Default comprehensive overview if query was broad or conversational
        if not called_any:
            exp = self.registry.get_monthly_expenses(month=target_month, year=target_year)
            cats = self.registry.get_expenses_by_category(month=target_month, year=target_year)
            bud = self.registry.get_budget_status(month=target_month, year=target_year)
            lines.append(
                f"Here is your financial snapshot for **{exp['period']}**:\n"
                f"- **Income:** ${exp['monthly_income']:,.2f}\n"
                f"- **Expenses:** ${exp['monthly_expenses']:,.2f}\n"
                f"- **Net Savings:** ${exp['monthly_savings']:,.2f} ({exp['savings_percentage']:.1f}%)\n"
                f"- **Budget Utilization:** {bud['overall_utilization_pct']:.1f}%"
            )
            if cats["categories"]:
                top = cats["categories"][0]
                lines.append(
                    f"- **Top Expense Category:** {top['category']} (${top['amount']:,.2f}, {top['percentage']:.1f}%)"
                )

        return {
            "answer": "\n".join(lines),
            "structured_data": self.registry.collected_data,
            "suggested_questions": self._suggest_followups(query),
            "provider_mode": "local_deterministic_fallback",
            "limitations": limitations,
        }

    def _extract_period(self, lowered_query: str, today: date) -> tuple[int, int]:
        if "last month" in lowered_query and "compare" not in lowered_query:
            mo = today.month - 1
            yr = today.year
            if mo == 0:
                mo = 12
                yr -= 1
            return mo, yr
        return today.month, today.year

    def _match_specific_category(self, lowered_query: str, categories: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        for c in categories:
            if c["category"].lower() in lowered_query:
                return c
        return None

    def _suggest_followups(self, query: str) -> List[str]:
        q = query.lower()
        candidates = [
            "Where did most of my money go this month?",
            "Which categories are exceeding my budget?",
            "Compare my spending this month with last month.",
            "What is my projected expenditure next month?",
            "How can I reduce unnecessary expenses?",
            "Did I have any unusual spending recently?",
        ]
        filtered = [c for c in candidates if c.lower() not in q]
        return filtered[:3]

    def run(self, query: str, history: List[Dict[str, str]]) -> Dict[str, Any]:
        app = self._build_graph()
        initial_state: AgentState = {
            "query": query,
            "history": history,
            "blocked": False,
            "refusal_message": None,
            "planned_tools": [],
            "answer": "",
            "structured_data": {},
            "suggested_questions": [],
            "provider_mode": "local_deterministic_fallback",
            "limitations": None,
        }
        final_state = app.invoke(initial_state)
        return {
            "answer": final_state["answer"],
            "tool_executions": self.registry.traces,
            "structured_data": final_state["structured_data"],
            "suggested_questions": final_state["suggested_questions"],
            "provider_mode": final_state["provider_mode"],
            "limitations": final_state.get("limitations"),
        }


def process_chat_message(
    db: Session,
    user_id: uuid.UUID,
    currency: str,
    message_text: str,
    session_id: Optional[uuid.UUID] = None,
) -> tuple[ConversationSession, ConversationMessage, List[ToolExecutionTrace], Dict[str, Any], List[str], str, Optional[str]]:
    if session_id:
        session = (
            db.query(ConversationSession)
            .filter(ConversationSession.id == session_id, ConversationSession.user_id == user_id)
            .first()
        )
        if not session:
            session = None
    else:
        session = None

    if not session:
        title = message_text.strip()[:60] + ("..." if len(message_text.strip()) > 60 else "")
        session = ConversationSession(user_id=user_id, title=title or "Financial Chat")
        db.add(session)
        db.commit()
        db.refresh(session)

    # Load prior conversation context
    prior = (
        db.query(ConversationMessage)
        .filter(ConversationMessage.session_id == session.id, ConversationMessage.user_id == user_id)
        .order_by(ConversationMessage.created_at.asc())
        .all()
    )
    history = [{"role": m.role, "content": m.content} for m in prior if m.role in ("user", "assistant")]

    # Persist user message
    user_msg = ConversationMessage(
        session_id=session.id,
        user_id=user_id,
        role="user",
        content=message_text.strip(),
    )
    db.add(user_msg)
    db.commit()

    # Run LangGraph financial agent
    orchestrator = FinancialAgentOrchestrator(db=db, user_id=user_id, currency=currency)
    result = orchestrator.run(query=message_text, history=history)

    traces_dicts = [t.model_dump() for t in result["tool_executions"]]
    assistant_msg = ConversationMessage(
        session_id=session.id,
        user_id=user_id,
        role="assistant",
        content=result["answer"],
        tool_calls_json=traces_dicts,
        structured_data_json=result["structured_data"],
        suggested_questions_json=result["suggested_questions"],
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    return (
        session,
        assistant_msg,
        result["tool_executions"],
        result["structured_data"],
        result["suggested_questions"],
        result["provider_mode"],
        result["limitations"],
    )
