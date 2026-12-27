import asyncio
import math
from typing import Annotated

from fastapi import APIRouter, File, Form, UploadFile, status

from app.configs.settings import get_settings
from app.custom_types.companion import CompanionTextRequest, RequestId, TranscribeResponse
from app.custom_types.tools import CompanionResponse
from app.errors.exceptions import BadAudioError
from app.middlewares.auth import CurrentUser, DbSession
from app.services.companion import orchestrator, sessions
from app.services.sarvam import client as sarvam
from app.services.sarvam import usage

router = APIRouter()

MAX_SEGMENTS = 16
MAX_SEGMENT_BYTES = 2_000_000  # well over 30 s of browser opus, Sarvam's REST limit
BYTES_PER_SECOND = 16_000  # 128 kbit/s: the least time a recording of this size can be
QUOTA = "You've used today's voice time. You can still type, and voice is back tomorrow."


@router.post("/companion/text")
async def companion_text(
    data: CompanionTextRequest, db: DbSession, user: CurrentUser
) -> CompanionResponse:
    user_id = user.id
    usage.start()
    response = await orchestrator.run_text(
        db, user, request_id=data.request_id, text=data.text, session_id=data.session_id
    )
    await usage.save(db, user_id)
    return response


async def _transcribe(clips: list[tuple[bytes, str]], seconds: int) -> str:
    """Each clip on its own, a few at a time, joined in the order spoken."""
    total = sum(len(data) for data, _ in clips)
    gate = asyncio.Semaphore(3)

    async def one(data: bytes, mime: str) -> str:
        async with gate:
            share = max(1, round(seconds * len(data) / total))
            return (await sarvam.transcribe(data, mime, seconds=share)).text.strip()

    return " ".join(filter(None, await asyncio.gather(*(one(*clip) for clip in clips))))


@router.post("/companion/transcribe")
async def companion_transcribe(
    audio: Annotated[list[UploadFile], File()],
    request_id: Annotated[RequestId, Form()],
    db: DbSession,
    user: CurrentUser,
    seconds: Annotated[float, Form(ge=0, le=600)] = 0,
) -> TranscribeResponse:
    """Speech to text only, so the words can be shown before they are acted on. The client sends
    them on to `/companion/text`. The audio is never stored."""
    if len(audio) > MAX_SEGMENTS:
        raise BadAudioError()
    clips = []
    for part in audio:
        mime = (part.content_type or "").split(";")[0]
        data = await part.read(MAX_SEGMENT_BYTES + 1)
        if not mime.startswith("audio/") or not data or len(data) > MAX_SEGMENT_BYTES:
            raise BadAudioError()
        clips.append((data, mime))

    def stop(
        message: str, outcome: str = "failed", transcript: str | None = None
    ) -> TranscribeResponse:
        reply = {"request_id": request_id, "outcome": outcome, "reply_text": message}
        return TranscribeResponse(
            reply=CompanionResponse.model_validate({**reply, "transcript": transcript})
        )

    # The browser says how long it recorded; the size sets a floor it can't go under.
    seconds_used = max(
        math.ceil(seconds), math.ceil(sum(len(d) for d, _ in clips) / BYTES_PER_SECOND)
    )
    used = await usage.voice_seconds_today(db, user)
    if used + seconds_used > get_settings().voice_seconds_per_day:
        return stop(QUOTA, "quota_exceeded")

    user_id = user.id
    usage.start()
    try:
        transcript = await _transcribe(clips, seconds_used)
    except sarvam.SarvamError:
        response = stop(orchestrator.UNAVAILABLE)
    else:
        if not transcript:
            response = stop(orchestrator.NOT_UNDERSTOOD)
        elif len(transcript) > orchestrator.MAX_TEXT:
            response = stop(orchestrator.TOO_LONG, transcript=transcript)
        else:
            response = TranscribeResponse(transcript=transcript)
    await usage.save(db, user_id)
    return response


@router.post("/companion/sessions/{session_id}/end", status_code=status.HTTP_204_NO_CONTENT)
async def end_session(session_id: RequestId, db: DbSession, user: CurrentUser) -> None:
    await sessions.end(db, user, session_id)
