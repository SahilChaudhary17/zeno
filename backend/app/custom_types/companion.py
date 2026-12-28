"""Model output contract and companion requests."""

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, TypeAdapter

from app.custom_types.tools import CompanionResponse

RequestId = Annotated[str, StringConstraints(min_length=8, max_length=36)]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ProposedCall(_Strict):
    tool: str
    args: dict[str, Any] = {}


class ToolCallsTurn(_Strict):
    type: Literal["tool_calls"]
    tool_calls: Annotated[list[ProposedCall], Field(min_length=1, max_length=40)]
    follow_up: str | None = Field(default=None, max_length=200)  # still open beside the actions


class ClarifyTurn(_Strict):
    type: Literal["clarify"]
    question: Annotated[str, StringConstraints(min_length=1, max_length=200)]


class AnswerTurn(_Strict):
    type: Literal["answer"]
    answer: Annotated[str, StringConstraints(min_length=1, max_length=400)]


class UnsupportedTurn(_Strict):
    type: Literal["unsupported"]


ModelTurn = Annotated[
    ToolCallsTurn | ClarifyTurn | AnswerTurn | UnsupportedTurn, Field(discriminator="type")
]
model_turn: TypeAdapter[ModelTurn] = TypeAdapter(ModelTurn)


class CompanionTextRequest(_Strict):
    request_id: RequestId
    session_id: RequestId | None = None
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=12_000)]


class TranscribeResponse(BaseModel):
    """What was heard. `reply` is set instead when the turn stops here."""

    transcript: str | None = None
    language: str | None = None  # of the speech, so replies can be spoken in it
    reply: CompanionResponse | None = None


class WakeKeyword(BaseModel):
    label: str
    sounds: list[str]  # phonemes, space separated


class VoiceConfig(BaseModel):
    wake_word_enabled: bool
    keywords: list[WakeKeyword]
    pause_ms: int


class SpeechRequest(BaseModel):
    """What to say: the reply to an earlier request, or a fixed line. Never free text."""

    model_config = ConfigDict(extra="forbid")

    request_id: RequestId | None = None
    line: Literal["goodbye"] | None = None
    language: Annotated[str, StringConstraints(max_length=10)] = "en-IN"


class SpeechResponse(BaseModel):
    text: str
    audio: str  # base64
    mime: str
    asks_more: bool
