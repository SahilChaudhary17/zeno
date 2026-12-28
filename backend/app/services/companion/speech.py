"""What Zeno says aloud: only replies the backend composed, or one of a few fixed lines."""

import re
from datetime import date

from app.custom_types.tools import CompanionResponse
from app.services.sarvam import client as sarvam

ENGLISH = "en-IN"
# The languages Bulbul speaks.
LANGUAGES = frozenset(f"{code}-IN" for code in "bn en gu hi kn ml mr od pa ta te".split())
ASK_MORE = "Anything else?"
LINES = {"goodbye": "Okay. I'm here when you need me."}
MAX_CHARS = 1000
_DATE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")


def _said(match: re.Match[str]) -> str:
    """ "2026-12-29" as "29 December", so it isn't read out digit by digit."""
    try:
        day = date.fromisoformat(match[1])
    except ValueError:
        return match[1]
    return f"{day.day} {day:%B}"


def spoken(response: CompanionResponse) -> tuple[str, bool]:
    """The reply as it is said, and whether it ends by asking for more."""
    text = response.reply_text.replace("(es)", "es").replace("(s)", "s")
    text = _DATE.sub(_said, text)[:MAX_CHARS]
    asks_more = (
        response.outcome != "clarify" and response.flow is None and not text.rstrip().endswith("?")
    )
    return (f"{text} {ASK_MORE}" if asks_more else text), asks_more


def _numbers(text: str) -> list[str]:
    return sorted(n.replace(",", "") for n in re.findall(r"\d[\d,.]*\d|\d", text))


async def in_language(text: str, language: str) -> tuple[str, str]:
    """`text` in the user's language. English is kept if translating fails or changes a number."""
    if language == ENGLISH or language not in LANGUAGES:
        return text, ENGLISH
    try:
        translated = await sarvam.translate(text, language)
    except sarvam.SarvamError:
        return text, ENGLISH
    if _numbers(translated) != _numbers(text):
        return text, ENGLISH
    return translated, language
