"""The only module that talks to Sarvam (AGENTS.md §10). Never logs keys, audio or text."""

import logging
from dataclasses import dataclass
from functools import lru_cache

from sarvamai import AsyncSarvamAI

from app.configs.settings import get_settings
from app.services.sarvam.mock import model as mock

log = logging.getLogger("zeno.sarvam")

CHAT_MODEL = "sarvam-105b"
STT_MODEL = "saaras:v4"
TRIAGE_MODEL = "sarvam-prism"
_OPTIONS = {"max_retries": 2, "timeout_in_seconds": 30}

INTENT_QUESTIONS = {
    "plan": "Does the message ask to add, move, remove or schedule tasks, time blocks, events, "
    "bills, reminders or habits?",
    "log": "Does the message report something done or measured (water, steps, pages, money "
    "spent, a habit or task finished, mood)?",
    "note": "Does the message ask to write down a note or something the speaker is grateful for?",
    "question": "Does the message ask a question about the speaker's own day?",
    "chitchat": "Is the message only a greeting or small talk?",
    "unsupported": "Does the message ask for something a personal day planner cannot do?",
}


class SarvamError(Exception):
    """A Sarvam call failed. The turn is abandoned; nothing is written."""


@dataclass(frozen=True)
class Transcript:
    text: str
    language_code: str | None = None


def is_mock() -> bool:
    return get_settings().sarvam_mock


@lru_cache
def _client() -> AsyncSarvamAI:
    key = get_settings().sarvam_api_key
    if not key:
        raise SarvamError("SARVAM_API_KEY is not set")
    return AsyncSarvamAI(api_subscription_key=key)


async def transcribe(audio: bytes, mime: str) -> Transcript:
    if is_mock():
        return Transcript(mock.TRANSCRIPT, "en-IN")
    try:
        result = await _client().speech_to_text.transcribe(
            file=("speech", audio, mime),
            model=STT_MODEL,
            mode="transcribe",
            language_code="unknown",
            request_options=_OPTIONS,
        )
    except SarvamError:
        raise
    except Exception as error:
        log.warning("stt failed: %s", type(error).__name__)
        raise SarvamError("speech to text failed") from error
    return Transcript(result.transcript, result.language_code)


async def triage(text: str) -> dict[str, float]:
    """Probability for each intent. Independent questions, so one sentence can plan and log."""
    if is_mock():
        return mock.triage(text)
    try:
        result = await _client().decisions.create(
            model=TRIAGE_MODEL,
            state=text,
            questions={k: {"type": "noul", "instructions": q} for k, q in INTENT_QUESTIONS.items()},
            request_options=_OPTIONS,
        )
        return {key: float(result.answers[key].noul) for key in INTENT_QUESTIONS}
    except SarvamError:
        raise
    except Exception as error:
        log.warning("triage failed: %s", type(error).__name__)
        raise SarvamError("intent triage failed") from error


async def complete(system: str, user: str) -> str:
    """One JSON reply from the chat model. `user` is the JSON turn context."""
    if is_mock():
        return mock.complete(user)
    try:
        result = await _client().chat.completions_v2(
            model=CHAT_MODEL,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            reasoning_effort="low",
            temperature=0,
            max_tokens=2048,
            response_format={"type": "json_object"},
            request_options=_OPTIONS,
        )
    except SarvamError:
        raise
    except Exception as error:
        log.warning("chat failed: %s", type(error).__name__)
        raise SarvamError("chat failed") from error
    if usage := result.usage:
        log.info("chat tokens in=%s out=%s", usage.prompt_tokens, usage.completion_tokens)
    return result.choices[0].message.content or ""
