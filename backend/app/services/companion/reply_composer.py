"""Builds the user-facing reply from what the backend actually did.

Model text is never used to describe executed work.
"""

from app.custom_types.tools import ExecutedItem, RejectedItem


def compose_reply(executed: list[ExecutedItem], rejected: list[RejectedItem]) -> str:
    parts = [f"{item.summary}." for item in executed]
    if rejected:
        reasons = [
            "I need a bit more detail for that" if item.code == "invalid_args" else item.reason
            for item in rejected
        ]
        parts.append("Not done: " + "; ".join(dict.fromkeys(reasons)) + ".")
    return " ".join(parts) or "Nothing was changed."
