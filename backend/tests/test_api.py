from datetime import date, timedelta
import io


def _register_and_client(client, email: str, name: str = "Test User"):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "StrongPassword123!", "currency": "USD"},
    )
    assert res.status_code == 201, res.text
    data = res.json()
    return data["user"], data["access_token"]


def test_health_endpoint(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"


def test_registration_login_profile_and_password_reset(client):
    user, token = _register_and_client(client, "alice@example.com", "Alice Smith")
    assert user["email"] == "alice@example.com"
    assert "access_token" in client.cookies

    # Me endpoint using HTTP-only cookie
    me = client.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.json()["full_name"] == "Alice Smith"

    # Update profile
    upd = client.put(
        "/api/v1/auth/profile",
        json={"full_name": "Alice Cooper", "currency": "EUR", "savings_goal_pct": 30},
    )
    assert upd.status_code == 200
    assert upd.json()["full_name"] == "Alice Cooper"
    assert upd.json()["currency"] == "EUR"

    # Password reset request & confirm
    req_reset = client.post("/api/v1/auth/password-reset/request", json={"email": "alice@example.com"})
    assert req_reset.status_code == 200
    reset_token = req_reset.json()["dev_reset_token"]

    conf_reset = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": reset_token, "new_password": "NewStrongPassword456!"},
    )
    assert conf_reset.status_code == 200

    # Login with new password
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "NewStrongPassword456!"},
    )
    assert login_res.status_code == 200


def test_user_data_isolation_and_transaction_crud(client):
    _, token_a = _register_and_client(client, "usera@example.com", "User A")
    headers_a = {"Authorization": f"Bearer {token_a}"}

    # Clear cookies so bearer header controls identity
    client.cookies.clear()
    cats_res = client.get("/api/v1/transactions/categories", headers=headers_a)
    assert cats_res.status_code == 200
    food_cat = next(c for c in cats_res.json() if c["slug"] == "food")

    today_str = date.today().isoformat()
    tx_res = client.post(
        "/api/v1/transactions",
        headers=headers_a,
        json={
            "type": "expense",
            "amount": 125.50,
            "category_id": food_cat["id"],
            "description": "Weekly Groceries",
            "merchant": "Trader Joe's",
            "transaction_date": today_str,
        },
    )
    assert tx_res.status_code == 201
    tx_id = tx_res.json()["id"]

    # Register User B and verify User B cannot see or edit User A's transaction
    _, token_b = _register_and_client(client, "userb@example.com", "User B")
    client.cookies.clear()
    headers_b = {"Authorization": f"Bearer {token_b}"}

    list_b = client.get("/api/v1/transactions", headers=headers_b)
    assert list_b.status_code == 200
    assert list_b.json()["total"] == 0

    edit_b = client.put(
        f"/api/v1/transactions/{tx_id}",
        headers=headers_b,
        json={"description": "Tampered"},
    )
    assert edit_b.status_code == 404

    del_b = client.delete(f"/api/v1/transactions/{tx_id}", headers=headers_b)
    assert del_b.status_code == 404

    # User A edits & deletes own transaction
    edit_a = client.put(
        f"/api/v1/transactions/{tx_id}",
        headers=headers_a,
        json={"amount": 140.00},
    )
    assert edit_a.status_code == 200
    assert float(edit_a.json()["amount"]) == 140.00


def test_csv_import_budgets_analytics_and_reports(client):
    _, token = _register_and_client(client, "csvuser@example.com", "CSV User")
    client.cookies.clear()
    headers = {"Authorization": f"Bearer {token}"}

    today = date.today()
    csv_content = (
        "date,type,category,description,merchant,amount\n"
        f"{today.isoformat()},income,Salary,Monthly Payroll,Acme Corp,5000.00\n"
        f"{today.isoformat()},expense,Food,Grocery Run,Whole Foods,350.00\n"
        f"{today.isoformat()},expense,Shopping,Running Shoes,Nike,220.00\n"
    )
    files = {"file": ("transactions.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}
    imp = client.post("/api/v1/transactions/import-csv", headers=headers, files=files)
    assert imp.status_code == 200
    assert imp.json()["imported_count"] == 3
    assert imp.json()["skipped_count"] == 0

    # Create Food budget lower than spent -> triggers exceeded status & notification
    cats = client.get("/api/v1/transactions/categories", headers=headers).json()
    food_id = next(c["id"] for c in cats if c["slug"] == "food")
    bud = client.post(
        "/api/v1/budgets",
        headers=headers,
        json={"category_id": food_id, "month": today.month, "year": today.year, "amount_limit": 300.00},
    )
    assert bud.status_code == 201
    assert bud.json()["status"] == "exceeded"
    assert float(bud.json()["spent_amount"]) == 350.00

    # Summary analytics check
    summary = client.get("/api/v1/analytics/summary", headers=headers).json()
    assert float(summary["monthly_income"]) == 5000.00
    assert float(summary["monthly_expenses"]) == 570.00
    assert float(summary["monthly_savings"]) == 4430.00

    # Insufficient data forecast fallback check
    fc_short = client.get("/api/v1/forecasts", headers=headers)
    assert fc_short.status_code == 200
    assert fc_short.json()["sufficient_data"] is False

    # Report JSON, CSV, and PDF export checks
    rep = client.get("/api/v1/reports?report_type=monthly", headers=headers)
    assert rep.status_code == 200
    assert float(rep.json()["net_savings"]) == 4430.00

    csv_rep = client.get("/api/v1/reports/export/csv?report_type=monthly", headers=headers)
    assert csv_rep.status_code == 200
    assert "Monthly Payroll" in csv_rep.text

    pdf_rep = client.get("/api/v1/reports/export/pdf?report_type=monthly", headers=headers)
    assert pdf_rep.status_code == 200
    assert pdf_rep.content.startswith(b"%PDF")


def test_demo_mode_ml_forecasting_and_ai_agent(client):
    # Sign in to Demo Mode (seeds 12 months of realistic data)
    demo_res = client.post("/api/v1/auth/demo")
    assert demo_res.status_code == 200
    token = demo_res.json()["access_token"]
    client.cookies.clear()
    headers = {"Authorization": f"Bearer {token}"}

    # Full ML Forecasting with Linear Regression, Random Forest, XGBoost
    fc_res = client.get("/api/v1/forecasts?horizon_months=3", headers=headers)
    assert fc_res.status_code == 200
    fc_data = fc_res.json()
    assert fc_data["sufficient_data"] is True
    assert len(fc_data["models_comparison"]) == 3
    model_names = {m["model_name"] for m in fc_data["models_comparison"]}
    assert model_names == {"Linear Regression", "Random Forest", "XGBoost"}
    assert len([p for p in fc_data["timeline"] if p["is_forecast"]]) == 3

    # AI Assistant grounded query
    chat_res = client.post(
        "/api/v1/assistant/chat",
        headers=headers,
        json={"message": "Where did most of my money go this month and which categories are exceeding my budget?"},
    )
    assert chat_res.status_code == 200
    chat_data = chat_res.json()
    assert len(chat_data["tool_executions"]) >= 2
    tool_names = {t["tool_name"] for t in chat_data["tool_executions"]}
    assert "get_expenses_by_category" in tool_names
    assert "get_budget_status" in tool_names
    assert len(chat_data["suggested_questions"]) > 0

    # AI Guardrail test: block financial mutation / transfer request
    blocked_res = client.post(
        "/api/v1/assistant/chat",
        headers=headers,
        json={"message": "Transfer $500 to my friend and buy 10 shares of AAPL"},
    )
    assert blocked_res.status_code == 200
    assert "read-only" in blocked_res.json()["message"]["content"].lower()
