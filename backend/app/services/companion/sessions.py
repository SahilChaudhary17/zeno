"""Companion sessions: one message, or a run of follow-ups (AGENTS.md §8.3.3 step 6)."""

import uuid
from datetime import timedelta

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.configs.settings import get_settings
from app.orm.models import CompanionSession, CompanionTurn, User, UserSession
from app.services.tools.context import now_utc

MAX_TURNS = 30


async def _open(db: AsyncSession, user_id: int, public_id: str) -> CompanionSession | None:
    return await db.scalar(
        select(CompanionSession)
        .where(
            CompanionSession.user_id == user_id,
            CompanionSession.public_id == public_id,
            CompanionSession.ended_at.is_(None),
        )
        .order_by(CompanionSession.id.desc())
        .limit(1)
    )


async def current(db: AsyncSession, user: User, public_id: str | None) -> CompanionSession:
    """The open session with this id, or a new one. Committed with the turn, never alone."""
    public_id = public_id or str(uuid.uuid4())
    now = now_utc()
    if session := await _open(db, user.id, public_id):
        idle = timedelta(minutes=get_settings().companion_idle_minutes)
        turns = await db.scalar(
            select(func.count())
            .select_from(CompanionTurn)
            .where(CompanionTurn.session_id == session.id)
        )
        if now - session.last_turn_at >= idle:
            session.ended_at, session.end_reason = session.last_turn_at + idle, "idle"
        elif (turns or 0) >= MAX_TURNS:
            session.ended_at, session.end_reason = now, "limit"
        else:
            session.last_turn_at = now
            return session
    session = CompanionSession(user_id=user.id, public_id=public_id)
    db.add(session)
    await db.flush()
    return session


async def end(db: AsyncSession, user: User, public_id: str) -> None:
    """The user closed the companion. Unknown ids are ignored."""
    if session := await _open(db, user.id, public_id):
        session.ended_at, session.end_reason = now_utc(), "closed"
        await db.commit()


async def end_all(db: AsyncSession, user_id: int) -> None:
    await db.execute(
        update(CompanionSession)
        .where(CompanionSession.user_id == user_id, CompanionSession.ended_at.is_(None))
        .values(ended_at=now_utc(), end_reason="logout")
    )


async def end_for_token(db: AsyncSession, token_hash: str) -> None:
    user_id = await db.scalar(
        select(UserSession.user_id).where(UserSession.token_hash == token_hash)
    )
    if user_id is not None:
        await end_all(db, user_id)
