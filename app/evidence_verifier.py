
from pathlib import Path
import hashlib

from app.rules_engine import POLICY_RULE

BASE_DIR = Path(__file__).resolve().parent.parent
POLICY_PATH = BASE_DIR / "documents" / "sales_policy.txt"


def verify_policy_evidence():

    if not POLICY_PATH.is_file():
        return {
            "verified": False,
            "reason": "Policy document not found."
        }

    try:
        raw = POLICY_PATH.read_bytes()
        text = raw.decode("utf-8-sig")
    except (OSError, UnicodeError):
        return {
            "verified": False,
            "reason": "Policy document could not be read."
        }

    expected_clause = (
        f'{POLICY_RULE["clause"]}. '
        f'{POLICY_RULE["text"]}'
    )

    lines = text.splitlines()

    for line_number, line in enumerate(lines, start=1):

        if line.strip() == expected_clause:

            return {
                "verified": True,
                "rule_id": POLICY_RULE["rule_id"],
                "source": POLICY_PATH.name,
                "clause": POLICY_RULE["clause"],
                "line_number": line_number,
                "exact_text": line.strip(),
                "document_hash": hashlib.sha256(
                    raw
                ).hexdigest()
            }

    return {
        "verified": False,
        "reason": (
            "Approved rule does not match "
            "the current policy document."
        )
    }
