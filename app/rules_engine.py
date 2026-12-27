
from decimal import Decimal, InvalidOperation

REFUND_LIMIT = Decimal("10000")

POLICY_RULE = {
    "rule_id": "R003",
    "source": "sales_policy.txt",
    "clause": 3,
    "text": (
        "Refunds above Rs. 10,000 "
        "require manager approval."
    )
}


def check_refund_compliance(
    refund_id,
    amount,
    manager_approved
):
    result = {
        "refund_id": refund_id,
        "amount": amount,
        "manager_approved": manager_approved,
        "rule": POLICY_RULE.copy()
    }

    try:
        amount = Decimal(str(amount))

        if not amount.is_finite() or amount < 0:
            raise ValueError("Invalid amount")

    except (InvalidOperation, ValueError, TypeError):
        result["status"] = "INSUFFICIENT_EVIDENCE"
        result["reason"] = "Invalid or missing refund amount."
        return result

    if amount <= REFUND_LIMIT:
        result["status"] = "COMPLIANT"
        result["reason"] = (
            "Refund does not exceed the approval threshold."
        )

    elif manager_approved is True:
        result["status"] = "COMPLIANT"
        result["reason"] = (
            "Required manager approval is recorded."
        )

    elif manager_approved is False:
        result["status"] = "VIOLATION"
        result["reason"] = (
            "Refund exceeds Rs. 10,000 without manager approval."
        )

    else:
        result["status"] = "INSUFFICIENT_EVIDENCE"
        result["reason"] = (
            "Manager approval status is missing or invalid."
        )

    return result
