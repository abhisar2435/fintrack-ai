# FinTrack AI

**Intelligent AI-Powered Personal Finance Management Web Application**

FinTrack AI is a full-stack personal finance platform combining real-time transaction tracking, smart category budgets, statistical anomaly detection, machine-learning expense forecasting, PDF/CSV financial reporting, and a LangGraph-orchestrated read-only AI financial assistant.

---

## Architecture Overview

```mermaid
flowchart LR
    U[User Browser] --> FE[Next.js 15 App Router + React + Tailwind]
    FE -->|REST + HTTP-only JWT Cookies| API[FastAPI Backend]
    API --> AUTH[Auth & Session Service]
    API --> TX[Transaction & Budget Services]
    API --> AN[Analytics & Anomaly Engine]
    API --> ML[ML Forecasting: Linear / RF / XGBoost]
    API --> AI[LangGraph Agentic Orchestrator]
    AI -->|10 Read-Only Tools| TX
    AI -->|10 Read-Only Tools| AN
    AI -->|10 Read-Only Tools| ML
    AI -->|Optional Live LLM| LLM[OpenAI-Compatible LLM API]
    AUTH --> DB[(PostgreSQL 16)]
    TX --> DB
    AN --> DB
    ML --> DB
    AI --> DB
```

---

## Key Features

- **Authentication & Security**: User registration, login/logout, bcrypt hashing, HTTP-only JWT + refresh cookies, active session tracking & revocation, password reset flow, rate limiting, and strict per-user data isolation.
- **Interactive Financial Dashboard**: 6 real-time KPI summary cards, Income vs Expenses bar chart, Cumulative Savings area chart, Category Expense donut breakdown, Budget Utilization progress bars, Recent Transactions, Upcoming Recurring Expenses, AI Insights, and Quick Add Income/Expense actions.
- **Transaction Management**: Full CRUD, search, multi-filter (type, category, date range), sorting, pagination, and bulk CSV import with row-level validation.
- **Smart Budgets & Financial Goals**: Overall monthly and category-specific budgets, 80% approaching-limit and 100% overspending notifications, 6-month planned-vs-actual history, and financial goals tracker.
- **Agentic AI Financial Assistant**: LangGraph workflow (`guardrails` -> `execute_agent`) equipped with 10 read-only tools (`get_total_balance`, `get_monthly_income`, `get_monthly_expenses`, `get_expenses_by_category`, `get_transaction_history`, `compare_monthly_spending`, `get_budget_status`, `get_expense_forecast`, `generate_saving_insights`, `detect_unusual_spending`), tool execution tracing, conversation history, and strict read-only guardrails. Works with a live OpenAI-compatible `LLM_API_KEY` or via a grounded deterministic tool-calling fallback when no API key is configured.
- **ML Expense Forecasting**: Walk-forward evaluation comparing **Linear Regression** (baseline), **Random Forest Regressor**, and **XGBoost**, reporting MAE, RMSE, MAPE, 90% empirical confidence intervals, category-wise predictions, and honest handling of insufficient historical data (<5 months).
- **AI Financial Insights**: Z-score unusual spending detection, recurring expense pattern recognition, month-over-month category comparisons, and personalized savings recommendations.
- **Financial Reports**: Monthly, Annual, and Custom date-range interactive reports with CSV and ReportLab PDF export.
- **Demo Mode**: One-click demo login (`POST /api/v1/auth/demo`) seeding 12 months of realistic personal finance data clearly labeled as Demo Mode.

---

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS v4, Lucide Icons, Recharts, TanStack Query, React Hook Form, Zod, Sonner, Vitest |
| **Backend** | Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, PyJWT, Bcrypt, ReportLab, Pytest |
| **AI / ML** | LangGraph, LangChain Core/OpenAI, Pandas, NumPy, Scikit-learn, XGBoost |
| **Database & Infra** | PostgreSQL 16 (with SQLite local dev/test compatibility), Docker & Docker Compose |

---

## Project Structure

```text
finagent/
├── backend/
│   ├── app/
│   │   ├── ai/                 # LangGraph agent, 10 read-only tools, prompts, guardrails
│   │   ├── api/routes/         # FastAPI REST routers (auth, transactions, budgets, analytics, forecasts, assistant, reports)
│   │   ├── core/               # Config, security, auth dependencies, rate limiter
│   │   ├── database/           # SQLAlchemy engine & Alembic migrations
│   │   ├── ml/                 # Preprocessing, training, evaluation (MAE/RMSE/MAPE), forecasting
│   │   ├── models/             # Relational ORM models (9 core tables + user_sessions)
│   │   ├── schemas/            # Pydantic request/response contracts
│   │   └── services/           # Business logic & PDF/CSV reporting
│   ├── tests/                  # Pytest integration & API tests
│   ├── alembic.ini
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/                # Landing, Login, Register, Dashboard, Transactions, Budgets, Assistant, Insights, Forecasting, Reports, Profile, Settings
│   │   ├── components/         # AppShell, TransactionModal, UI primitives
│   │   ├── lib/                # API client & formatters
│   │   ├── providers/          # Auth, Theme, React Query providers
│   │   ├── services/           # Typed API clients
│   │   ├── test/               # Vitest unit & component tests
│   │   └── types/              # TypeScript interfaces
│   ├── Dockerfile
│   └── vitest.config.ts
├── docs/
│   ├── API.md
│   └── ARCHITECTURE.md
├── docker-compose.yml
└── .env.example
```

---

## Getting Started

### Option 1: Docker Compose (Recommended for PostgreSQL Production Stack)

1. Copy `.env.example` to `.env` and update `SECRET_KEY` (and optionally `LLM_API_KEY`):
   ```bash
   cp .env.example .env
   ```
2. Build and start PostgreSQL, FastAPI backend (runs `alembic upgrade head` automatically), and Next.js frontend:
   ```bash
   docker compose up --build
   ```
3. Access the application:
   - Frontend: `http://localhost:3000`
   - Backend Swagger OpenAPI Docs: `http://localhost:8000/docs`

### Option 2: Local Development Setup

#### Backend (Python 3.11)
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

#### Frontend (Node.js 20+)
```bash
cd frontend
npm install
npm run dev
```

---

## Testing

### Backend Tests (Pytest)
```bash
cd backend
python -m pytest -v
```

### Frontend Tests & Build (Vitest + Next.js)
```bash
cd frontend
npm test
npm run build
```

---

## Documentation

- [System Architecture & Diagrams](docs/ARCHITECTURE.md)
- [REST API Reference](docs/API.md)
- Interactive OpenAPI Docs: `http://localhost:8000/docs` when backend is running.

live link:
frontend- https://fintrack-ai-rqb2.vercel.app/
backend -https://fintrack-ai-n2kj.onrender.com/
