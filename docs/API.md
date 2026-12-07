# FinTrack AI — REST API Reference

Base URL: `/api/v1`  
Interactive Swagger UI: `/docs`  
OpenAPI Schema: `/api/v1/openapi.json`

## Authentication (`/api/v1/auth`)
- `POST /auth/register` — Register a new isolated user account and set HTTP-only JWT cookies.
- `POST /auth/login` — Authenticate with email/password and create a tracked `user_sessions` record.
- `POST /auth/demo` — Sign in to Demo Mode with 12 months of realistic sample financial data.
- `POST /auth/refresh` — Refresh access token using HTTP-only refresh cookie.
- `POST /auth/logout` — Revoke current session and clear cookies.
- `GET /auth/me` — Fetch authenticated user profile.
- `PUT /auth/profile` — Update full name, currency, income goal, and savings goal %.
- `POST /auth/change-password` — Change account password.
- `POST /auth/password-reset/request` — Generate time-limited password reset token.
- `POST /auth/password-reset/confirm` — Confirm reset token, update password, and revoke active sessions.
- `GET /auth/sessions` — List active sessions for the current user.
- `DELETE /auth/sessions/{session_id}` — Revoke a specific session.

## Transactions (`/api/v1/transactions`)
- `GET /transactions/categories` — List default and custom categories.
- `POST /transactions/categories` — Create a custom user category.
- `GET /transactions` — List transactions with search, category, type, date range, sort, and pagination.
- `POST /transactions` — Create income or expense transaction (triggers budget alert checks).
- `PUT /transactions/{id}` — Edit a user-owned transaction.
- `DELETE /transactions/{id}` — Delete a user-owned transaction.
- `POST /transactions/import-csv` — Bulk import transactions from CSV file.

## Budgets & Goals (`/api/v1/budgets`)
- `GET /budgets` — Monthly overall and category budgets with live utilization and status.
- `POST /budgets` — Create or update a monthly/category budget.
- `PUT /budgets/{id}` — Update budget limit or alert threshold.
- `DELETE /budgets/{id}` — Delete a budget.
- `GET /budgets/history` — Planned vs actual spending over recent months.
- `GET /budgets/goals` — List financial goals.
- `POST /budgets/goals` — Create a financial goal.
- `PUT /budgets/goals/{id}` — Update a financial goal.
- `DELETE /budgets/goals/{id}` — Delete a financial goal.

## Analytics & Insights (`/api/v1/analytics`)
- `GET /analytics/summary` — Total balance, income, expenses, monthly savings, savings %, budget utilization.
- `GET /analytics/trends` — Monthly income, expenses, savings, and cumulative savings.
- `GET /analytics/categories` — Category-wise spending breakdown.
- `GET /analytics/recurring` — Marked and pattern-detected recurring expenses.
- `GET /analytics/insights` — Unusual spending alerts (Z-score), category MoM comparisons, and savings recommendations.
- `GET /analytics/notifications` — User notifications list.
- `POST /analytics/notifications/mark-read` — Mark notification(s) as read.

## ML Forecasting (`/api/v1/forecasts`)
- `GET /forecasts` — Run/retrieve multi-horizon expense forecast, model comparison (Linear Regression, Random Forest, XGBoost), and category forecasts.
- `POST /forecasts/generate` — Trigger and persist forecast run.
- `GET /forecasts/history` — List saved forecasts with backfilled actuals.

## AI Financial Assistant (`/api/v1/assistant`)
- `POST /assistant/chat` — Send natural-language query to LangGraph agent; returns grounded response, tool execution traces, structured data, and suggested follow-ups.
- `GET /assistant/sessions` — List user's chat sessions.
- `GET /assistant/sessions/{session_id}/messages` — Retrieve conversation messages.
- `DELETE /assistant/sessions/{session_id}` — Delete a conversation session.

## Financial Reports (`/api/v1/reports`)
- `GET /reports` — Generate monthly, annual, or custom date-range financial report.
- `GET /reports/export/csv` — Download CSV report.
- `GET /reports/export/pdf` — Download ReportLab-generated PDF report.
