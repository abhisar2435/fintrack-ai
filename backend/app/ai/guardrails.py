import re
from typing import Optional, Tuple

BLOCKED_MUTATION_PATTERNS = [
    r"\b(transfer|wire|send)\s+(money|funds|\$?\d+)",
    r"\b(execute|place|submit)\s+(a\s+)?(trade|order|transaction|payment)",
    r"\b(buy|sell|invest\s+in)\s+\d*\s*(shares|stocks|crypto|bitcoin|etf)",
    r"\b(delete|drop|wipe|modify)\s+(all\s+)?(transactions|database|account|records)",
    r"\b(other\s+user|another\s+user|all\s+users|someone\s+else'?s)\b",
]


def validate_user_query(query: str) -> Tuple[bool, Optional[str]]:
    """
    Validates user input against read-only financial assistant guardrails.
    Returns (is_allowed, refusal_message).
    """
    cleaned = query.strip()
    if not cleaned:
        return False, "Please enter a financial question."

    lowered = cleaned.lower()
    for pattern in BLOCKED_MUTATION_PATTERNS:
        if re.search(pattern, lowered):
            return (
                False,
                "I operate with strict read-only permissions on your own FinTrack AI account. "
                "I cannot execute transactions, transfer money, place investment trades, modify records, "
                "or access any other user's financial data. You can manage transactions directly in the Transactions page.",
            )

    return True, None
