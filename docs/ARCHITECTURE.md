# FinTrack AI — System Architecture

## 1. High-Level Architecture

FinTrack AI separates presentation, REST transport, business/analytics services, ML pipelines, agentic AI orchestration, and relational persistence.

```mermaid
flowchart TB
    subgraph Client [Next.js 15 Frontend]
        Pages[App Router Pages]
        RQ[TanStack Query Cache]
        RHF[React Hook Form + Zod]
        Charts[Recharts Visualizations]
    end

    subgraph Backend [FastAPI Backend]
        Routes[REST API Routes /api/v1]
        Deps[JWT Cookie / Session Auth & Rate Limiter]
        Services[Domain Services: Auth, Tx, Budgets, Analytics, Reports]
        ML[ML Pipeline: Preprocessing, Training, Evaluation, Forecasting]
        Agent[LangGraph Agentic Orchestrator]
    end

    subgraph Data [Persistence & External]
        PG[(PostgreSQL 16)]
        LLM[Optional OpenAI-Compatible LLM]
    end

    Pages --> RQ --> Routes
    Routes --> Deps --> Services
    Services --> PG
    Routes --> ML --> PG
    Routes --> Agent
    Agent --> Services
    Agent --> ML
    Agent -.->|Optional API Key| LLM
```

## 2. Database Entity-Relationship Design

```mermaid
erDiagram
    users ||--o{ user_sessions : has
    users ||--o{ transactions : owns
    users ||--o{ budgets : configures
    users ||--o{ financial_goals : tracks
    users ||--o{ conversation_sessions : starts
    users ||--o{ forecast_results : receives
    users ||--o{ notifications : receives
    categories ||--o{ transactions : classifies
    categories ||--o{ budgets : scopes
    conversation_sessions ||--o{ conversation_messages : contains
```

## 3. LangGraph Agentic AI Workflow

1. **Guardrail Node**: Validates input against read-only financial policies; rejects money transfers, trade execution, DB mutations, or cross-user queries.
2. **Execution Node**:
   - **Live LLM Mode** (when `LLM_API_KEY` is set): Binds all 10 `StructuredTool` definitions to `ChatOpenAI` and runs a bounded tool-calling loop.
   - **Deterministic Fallback Mode** (when no API key is configured): Routes user intent to the exact backend tools, retrieves real figures from PostgreSQL & ML models, and generates grounded explanations with zero invented numbers.
3. **Persistence & Traceability**: Saves user & assistant messages along with `tool_calls_json` traces and suggested follow-ups.

## 4. ML Forecasting Pipeline

1. **Preprocessing (`app/ml/preprocessing.py`)**: Aggregates user expenses into a continuous monthly calendar grid and engineers `time_idx`, cyclical `month_sin`/`month_cos`, `lag_1`, `lag_2`, and `rolling_3` features.
2. **Training & Walk-Forward Evaluation (`app/ml/training.py`)**: Evaluates `LinearRegression` (baseline), `RandomForestRegressor`, and `XGBRegressor` using expanding-window holdout validation, computing **MAE**, **RMSE**, and **MAPE**.
3. **Insufficient Data Handling**: When fewer than 5 monthly points exist, transparently falls back to a historical mean baseline with explicit limitation notes.
4. **Persistence**: Stores predictions with empirical 90% confidence intervals in `forecast_results` and backfills `actual_amount` once new months complete.
