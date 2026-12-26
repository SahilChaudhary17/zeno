from typing import Annotated

from fastapi import APIRouter, File, Form, UploadFile

from app.custom_types.companion import CompanionTextRequest, RequestId
from app.custom_types.tools import CompanionResponse
from app.errors.exceptions import BadAudioError
from app.middlewares.auth import CurrentUser, DbSession
from app.services.companion import orchestrator
from app.services.sarvam import client as sarvam
from app.services.tools import executor

router = APIRouter()

MAX_AUDIO_BYTES = 2_000_000  # well over 30 s of browser opus, Sarvam's REST limit


@router.post("/companion/text")
async def companion_text(
    data: CompanionTextRequest, db: DbSession, user: CurrentUser
) -> CompanionResponse:
    return await orchestrator.run_text(db, user, request_id=data.request_id, text=data.text)


@router.post("/companion/voice")
async def companion_voice(
    audio: Annotated[UploadFile, File()],
    request_id: Annotated[RequestId, Form()],
    db: DbSession,
    user: CurrentUser,
) -> CompanionResponse:
    """Speech to text, then the same turn as typed text. The audio is never stored."""
    if (stored := await executor.stored_response(db, user.id, request_id)) is not None:
        return stored
    mime = (audio.content_type or "").split(";")[0]
    data = await audio.read(MAX_AUDIO_BYTES + 1)
    if not mime.startswith("audio/") or not data or len(data) > MAX_AUDIO_BYTES:
        raise BadAudioError()
    try:
        transcript = (await sarvam.transcribe(data, mime)).text.strip()
    except sarvam.SarvamError:
        return CompanionResponse(
            request_id=request_id, outcome="failed", reply_text=orchestrator.UNAVAILABLE
        )
    if not transcript:
        return CompanionResponse(
            request_id=request_id, outcome="failed", reply_text=orchestrator.NOT_UNDERSTOOD
        )
    return await orchestrator.run_text(db, user, request_id=request_id, text=transcript[:1000])
