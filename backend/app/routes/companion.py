import asyncio
import math
from typing import Annotated

from fastapi import APIRouter, File, Form, UploadFile, status

from app.custom_types.companion import CompanionTextRequest, RequestId, TranscribeResponse
from app.custom_types.tools import CompanionResponse
from app.errors.exceptions import BadAudioError
from app.middlewares.auth import CurrentUser, DbSession
from app.services.audio import duration
from app.services.companion import orchestrator, sessions
from app.services.limits import service as limits
from app.services.sarvam import client as sarvam
from app.services.sarvam import usage

router = APIRouter()

MAX_SEGMENTS = 60  # ten minutes of speech, cut at pauses
MAX_SEGMENT_BYTES = 2_000_000  # well over 30 s of browser opus, Sarvam's REST limit
QUOTA = "You've used today's voice time. You can still type, and voice is back tomorrow."


@router.post("/companion/text")
async def companion_text(
    data: CompanionTextRequest, db: DbSession, user: CurrentUser
) -> CompanionResponse:
    user_id = user.id
    await limits.check_calls(db, user_id, "text")
    if not await limits.take_companion_call(db):
        return CompanionResponse(
            request_id=data.request_id,
            outcome="quota_exceeded",
            transcript=data.text,
            reply_text=orchestrator.BUSY,
        )
    usage.start()
    response = await orchestrator.run_text(
        db, user, request_id=data.request_id, text=data.text, session_id=data.session_id
    )
    await usage.save(db, user_id)
    return response


async def _transcribe(clips: list[tuple[bytes, str, int]]) -> str:
    """Each clip on its own, a few at a time, joined in the order spoken."""
    gate = asyncio.Semaphore(3)

    async def one(data: bytes, mime: str, seconds: int) -> str:
        async with gate:
            return (await sarvam.transcribe(data, mime, seconds=seconds)).text.strip()

    return " ".join(filter(None, await asyncio.gather(*(one(*clip) for clip in clips))))


@router.post("/companion/transcribe")
async def companion_transcribe(
    audio: Annotated[list[UploadFile], File()],
    request_id: Annotated[RequestId, Form()],
    db: DbSession,
    user: CurrentUser,
) -> TranscribeResponse:
    """Speech to text only, so the words can be shown before they are acted on. The client sends
    them on to `/companion/text`. The audio is never stored."""
    if len(audio) > MAX_SEGMENTS:
        raise BadAudioError()
    user_id = user.id
    await limits.check_calls(db, user_id, "transcribe")
    clips = []
    for part in audio:
        mime = (part.content_type or "").split(";")[0]
        data = await part.read(MAX_SEGMENT_BYTES + 1)
        if not mime.startswith("audio/") or not data or len(data) > MAX_SEGMENT_BYTES:
            raise BadAudioError()
        # Rounded up, as the provider bills. Decoding is CPU work, so it leaves the loop free.
        clips.append((data, mime, math.ceil(await asyncio.to_thread(duration.seconds_of, data))))

    def stop(
        message: str, outcome: str = "failed", transcript: str | None = None
    ) -> TranscribeResponse:
        reply = {"request_id": request_id, "outcome": outcome, "reply_text": message}
        return TranscribeResponse(
            reply=CompanionResponse.model_validate({**reply, "transcript": transcript})
        )

    seconds_used = sum(seconds for _, _, seconds in clips)
    charged = await limits.reserve_voice(db, user_id, seconds_used)
    if charged is None:
        return stop(QUOTA, "quota_exceeded")
    if not await limits.reserve_global_voice(db, charged, seconds_used):
        await limits.refund_voice(db, user_id, charged, seconds_used)
        return stop(orchestrator.BUSY, "quota_exceeded")

    usage.start()
    try:
        transcript = await _transcribe(clips)
    except sarvam.SarvamError as error:
        response = stop(orchestrator.BUSY if error.busy else orchestrator.UNAVAILABLE)
        if not usage.any_succeeded():  # nothing was transcribed, so nothing is owed
            await limits.refund_voice(db, user_id, charged, seconds_used)
            await limits.refund_global_voice(db, charged, seconds_used)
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
