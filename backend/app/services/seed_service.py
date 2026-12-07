from datetime import date, timedelta
from decimal import Decimal
import random
from typing import Dict

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.budget import Budget
from app.models.category import Category
from app.models.goal import FinancialGoal
from app.models.notification import Notification
from app.models.transaction import Transaction
from app.models.user import User

DEFAULT_CATEGORIES = [
    {"name": "Food", "slug": "food", "type": "expense", "icon": "utensils", "color": "#10b981"},
    {"name": "Transportation", "slug": "transportation", "type": "expense", "icon": "car", "color": "#3b82f6"},
    {"name": "Shopping", "slug": "shopping", "type": "expense", "icon": "shopping-bag", "color": "#8b5cf6"},
    {"name": "Education", "slug": "education", "type": "expense", "icon": "graduation-cap", "color": "#f59e0b"},
    {"name": "Healthcare", "slug": "healthcare", "type": "expense", "icon": "heart-pulse", "color": "#ef4444"},
    {"name": "Entertainment", "slug": "entertainment", "type": "expense", "icon": "film", "color": "#ec4899"},
    {"name": "Housing", "slug": "housing", "type": "expense", "icon": "home", "color": "#0ea5e9"},
    {"name": "Utilities", "slug": "utilities", "type": "expense", "icon": "zap", "color": "#14b8a6"},
    {"name": "Investments", "slug": "investments", "type": "both", "icon": "trending-up", "color": "#22c55e"},
    {"name": "Other", "slug": "other", "type": "both", "icon": "tag", "color": "#64748b"},
    {"name": "Salary", "slug": "salary", "type": "income", "icon": "briefcase", "color": "#059669"},
    {"name": "Freelance", "slug": "freelance", "type": "income", "icon": "laptop", "color": "#0d9488"},
]


def ensure_default_categories(db: Session) -> Dict[str, Category]:
    existing = db.query(Category).filter(Category.user_id.is_(None)).all()
    by_slug = {c.slug: c for c in existing}
    created = False
    for cat in DEFAULT_CATEGORIES:
        if cat["slug"] not in by_slug:
            obj = Category(
                user_id=None,
                name=cat["name"],
                slug=cat["slug"],
                type=cat["type"],
                icon=cat["icon"],
                color=cat["color"],
                is_default=True,
            )
            db.add(obj)
            by_slug[cat["slug"]] = obj
            created = True
    if created:
        db.commit()
        for obj in by_slug.values():
            db.refresh(obj)
    return by_slug


def _shift_month(ref: date, months_back: int) -> tuple[int, int]:
    total_months = ref.year * 12 + (ref.month - 1) - months_back
    year = total_months // 12
    month = (total_months % 12) + 1
    return year, month


def get_or_seed_demo_user(db: Session) -> User:
    cats = ensure_default_categories(db)
    demo_email = "demo@fintrack.ai"
    user = db.query(User).filter(User.email == demo_email).first()
    if user:
        # Ensure transactions exist if demo user was emptied
        tx_count = db.query(Transaction).filter(Transaction.user_id == user.id).count()
        if tx_count > 0:
            return user
    else:
        user = User(
            email=demo_email,
            full_name="Alex Morgan (Demo)",
            hashed_password=hash_password("DemoPass123!"),
            currency="USD",
            monthly_income_goal=Decimal("7500.00"),
            savings_goal_pct=Decimal("25.00"),
            is_active=True,
            is_demo=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    rng = random.Random(42)
    today = date.today()

    # Seed 12 months of realistic financial data
    monthly_templates = [
        ("Salary", "income", 6400.00, "Monthly Tech Salary", "Acme Corp Payroll", True, "monthly", 1),
        ("Freelance", "income", 950.00, "UI Consulting Retainer", "Stripe Payout", False, None, 14),
        ("Housing", "expense", 1850.00, "Monthly Apartment Rent", "Oakwood Properties", True, "monthly", 2),
        ("Utilities", "expense", 165.00, "Electricity & Fiber Internet", "City Power & Fiber", True, "monthly", 6),
        ("Food", "expense", 420.00, "Weekly Groceries & Produce", "Whole Foods Market", False, None, 8),
        ("Food", "expense", 195.00, "Restaurants & Coffee Shops", "Local Bistro & Cafe", False, None, 17),
        ("Transportation", "expense", 180.00, "Metro Pass & Rideshares", "Uber / City Transit", False, None, 11),
        ("Entertainment", "expense", 45.00, "Streaming & Music Bundle", "Netflix & Spotify", True, "monthly", 15),
        ("Healthcare", "expense", 110.00, "Pharmacy & Wellness Check", "CVS Health", False, None, 19),
        ("Shopping", "expense", 230.00, "Apparel & Home Essentials", "Amazon / Target", False, None, 21),
        ("Education", "expense", 89.00, "Cloud & AI Course Subscription", "Coursera Plus", True, "monthly", 12),
        ("Investments", "expense", 600.00, "Index Fund Monthly Contribution", "Vanguard ETF", True, "monthly", 5),
    ]

    for m_back in range(11, -1, -1):
        yr, mo = _shift_month(today, m_back)
        # Gradual slight inflation + realistic variance
        seasonal_factor = 1.0 + (0.06 if mo in (11, 12) else 0.0) + (11 - m_back) * 0.008
        for slug, tx_type, base_amt, desc, merchant, is_rec, rec_int, day_num in monthly_templates:
            if slug == "Freelance" and m_back % 2 == 1:
                continue  # Freelance every other month
            if slug == "Healthcare" and m_back % 3 == 1:
                continue
            safe_day = min(day_num, 28)
            tx_date = date(yr, mo, safe_day)
            if tx_date > today:
                tx_date = today

            if is_rec and slug in ("Salary", "Housing", "Entertainment", "Education", "Investments"):
                amt = Decimal(str(round(base_amt, 2)))
            else:
                jitter = rng.uniform(0.84, 1.18)
                amt = Decimal(str(round(base_amt * seasonal_factor * jitter, 2)))

            # Add one realistic anomaly spike in the current month for unusual spending detection
            if m_back == 0 and slug == "Shopping":
                amt = Decimal("1240.00")
                desc = "Laptop Monitor & Ergonomic Desk Upgrade"
                merchant = "Apple / Herman Miller"

            db.add(
                Transaction(
                    user_id=user.id,
                    category_id=cats[slug.lower()].id,
                    type=tx_type,
                    amount=amt,
                    description=desc,
                    merchant=merchant,
                    transaction_date=tx_date,
                    is_recurring=is_rec,
                    recurring_interval=rec_int,
                )
            )

    # Seed current and past 2 months of budgets
    budget_plan = [
        (None, Decimal("4500.00"), 80),  # Overall monthly budget
        ("food", Decimal("650.00"), 80),
        ("housing", Decimal("1900.00"), 90),
        ("transportation", Decimal("250.00"), 80),
        ("shopping", Decimal("400.00"), 80),
        ("utilities", Decimal("220.00"), 85),
        ("entertainment", Decimal("150.00"), 80),
        ("healthcare", Decimal("200.00"), 80),
        ("education", Decimal("150.00"), 80),
    ]
    for m_back in range(0, 3):
        yr, mo = _shift_month(today, m_back)
        for cat_slug, limit_amt, threshold in budget_plan:
            cat_id = cats[cat_slug].id if cat_slug else None
            db.add(
                Budget(
                    user_id=user.id,
                    category_id=cat_id,
                    month=mo,
                    year=yr,
                    amount_limit=limit_amt,
                    alert_threshold_pct=threshold,
                )
            )

    # Seed financial goals
    db.add_all(
        [
            FinancialGoal(
                user_id=user.id,
                title="6-Month Emergency Fund",
                target_amount=Decimal("20000.00"),
                current_amount=Decimal("14250.00"),
                target_date=today + timedelta(days=180),
                category="Safety Net",
                status="active",
            ),
            FinancialGoal(
                user_id=user.id,
                title="Index Portfolio Milestone",
                target_amount=Decimal("15000.00"),
                current_amount=Decimal("9600.00"),
                target_date=today + timedelta(days=270),
                category="Investments",
                status="active",
            ),
        ]
    )

    # Seed initial notifications
    db.add_all(
        [
            Notification(
                user_id=user.id,
                type="budget_exceeded",
                title="Shopping budget exceeded",
                message="Your Shopping spending this month has exceeded the $400.00 limit due to a recent equipment purchase.",
                severity="critical",
                is_read=False,
            ),
            Notification(
                user_id=user.id,
                type="unusual_spending",
                title="Unusual expense detected in Shopping",
                message="$1,240.00 at Apple / Herman Miller is significantly above your typical Shopping average.",
                severity="warning",
                is_read=False,
            ),
        ]
    )

    db.commit()
    return user
