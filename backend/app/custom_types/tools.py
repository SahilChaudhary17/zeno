"""Tool-calling types."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import date, time
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints

Source = Literal["llm", "ui"]
Outcome = Literal["executed", "clarify", "answer", "unsupported", "failed", "quota_exceeded"]
Intent = Literal["plan", "log", "note", "question"]

# A model-visible handle ("t2") or, for UI writes, a real row id.
Ref = int | str


def text(max_length: int) -> type[str]:
    """Trimmed, non-empty, length-capped text arg."""
    return Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=max_length)
    ]  # type: ignore[return-value]


class ToolArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")


# Not product limits: they stop a number outgrowing its database column or the browser.
MAX_MONEY = 10**13  # minor units
MAX_COUNT = 1_000_000


class Rejection(Exception):  # noqa: N818 - reads better at raise sites
    """A call that breaks a rule. Reported to the user, never fixed up."""

    def __init__(self, code: str, reason: str) -> None:
        self.code = code
        self.reason = reason
        super().__init__(f"{code}: {reason}")


@dataclass
class HandlerResult:
    """What a handler did: the summary values and the ops that revert it."""

    summary: dict[str, Any]
    inverse: list[dict[str, Any]] = field(default_factory=list)


@dataclass(frozen=True)
class ToolSpec:
    name: str
    version: int
    description: str
    args_model: type[ToolArgs]
    tier: Literal[1, 2, 3]
    handler: Callable[[Any, Any], Awaitable[HandlerResult]]
    summary_template: str
    topic: str
    intents: frozenset[Intent]
    sources: frozenset[Source]
    max_per_turn: int
    # Tier 2 deletes store a snapshot in `inverse`; others produce it in the handler.
    has_inverse: bool = True


class ToolRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    request_id: Annotated[str, StringConstraints(min_length=8, max_length=36)]
    tool: str
    args: dict[str, Any] = {}


@dataclass
class TurnMeta:
    """What a companion turn knew, stored on `companion_turns` for audit and follow-ups."""

    transcript: str | None = None
    intent: str | None = None
    confidence: float | None = None
    prompt_version: str | None = None
    model_output: dict[str, Any] | None = None
    ref_map: dict[str, Any] | None = None
    session_id: int | None = None

    def columns(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "transcript": self.transcript,
            "intent": self.intent,
            "confidence": self.confidence,
            "prompt_version": self.prompt_version,
            "model_output_json": self.model_output,
            "ref_map_json": self.ref_map,
        }

    def intent_out(self) -> dict[str, Any] | None:
        if self.intent is None:
            return None
        return {"label": self.intent, "confidence": self.confidence}


class ExecutedItem(BaseModel):
    execution_id: str
    tool: str
    summary: str


class RejectedItem(BaseModel):
    tool: str
    code: str
    reason: str


class CompanionResponse(BaseModel):
    request_id: str
    outcome: Outcome
    transcript: str | None = None
    intent: dict[str, Any] | None = None
    reply_text: str
    reply_audio_url: str | None = None
    executed: list[ExecutedItem] = []
    rejected: list[RejectedItem] = []
    batch_id: str | None = None
    follow_up: str | None = None  # a question or caveat beside what was done; also in reply_text
    # "close_day:<step>": the client runs that step of the close-the-day flow next.
    flow: str | None = None


class UndoRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    request_id: Annotated[str, StringConstraints(min_length=8, max_length=36)]
    batch_id: str | None = None
    execution_ids: list[str] | None = None


class ToolInfo(BaseModel):
    name: str
    version: int
    description: str
    tier: int
    args_schema: dict[str, Any]


# Shared arg types.
Hhmm = time
Day = date


class ActivityItem(BaseModel):
    execution_id: str
    batch_id: str
    tool: str
    summary: str
    status: Literal["executed", "undone"]
    source: Source
    created_at: str
