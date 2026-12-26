"""Builds the user-facing reply from what the backend actually did (AGENTS.md §8.3.3 step 12).

Model text is never used to describe executed work.
"""

from app.custom_types.tools import ExecutedItem, RejectedItem


def compose_reply(executed: list[ExecutedItem], rejected: list[RejectedItem]) -> str:
    parts: list[str] = []
    if executed:
        parts.append("Done: " + "; ".join(item.summary for item in executed) + ".")
    if rejected:
        parts.append("Couldn't: " + "; ".join(item.reason for item in rejected) + ".")
    if not parts:
        return "Nothing was changed."
    return " ".join(parts)
