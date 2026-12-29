"""Records usage without content (§12). Product events need the account's consent; visit and
signup counts are anonymous and dated to the day."""

import hashlib
import hmac
import re
import uuid
from dataclasses import asdict
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.configs.settings import get_settings
from app.custom_types.telemetry import ErrorReport, EventBatch, TouchIn, parse_event
from app.orm.models import AttributionTouch, ClientError, TelemetryEvent, User, utcnow
from app.orm.upsert import insert_if_missing
from app.services.limits import service as limits
from app.services.telemetry.channels import Touch, classify

KEEP = timedelta(days=396)  # 13 months


def _hmac(value: str) -> str:
    settings = get_settings()
    # Without its own salt the database address, a secret too, stands in.
    key = settings.telemetry_salt or settings.database_url
    return hmac.new(key.encode(), value.encode(), hashlib.sha256).hexdigest()


def actor_id(user_id: int) -> str:
    return _hmac(f"actor:{user_id}")


def tracked(user: User) -> bool:
    return user.telemetry_consent and not user.demo and user.role == "user"


def _today() -> datetime:
    return utcnow().replace(hour=0, minute=0, second=0, microsecond=0)


def _row(touch: Touch, kind: str, **who: Any) -> AttributionTouch:
    return AttributionTouch(kind=kind, **asdict(touch), **who)


async def record_visit(db: AsyncSession, raw: TouchIn, ip: str, agent: str) -> None:
    """One row per visitor, source and day. The IP and user agent are hashed, never stored."""
    if not await limits.take_telemetry(db, 1):
        return
    day, touch = _today(), classify(raw)
    visitor = _hmac(f"visit:{day.date()}:{ip}:{agent}")
    seen = await db.scalar(
        select(AttributionTouch.id).where(
            AttributionTouch.kind == "visit",
            AttributionTouch.created_at == day,
            AttributionTouch.visitor_id == visitor,
            AttributionTouch.channel == touch.channel,
        )
    )
    if seen is None:
        db.add(_row(touch, "visit", visitor_id=visitor, created_at=day))
        await db.commit()


async def record_signup(db: AsyncSession, user: User, raw: TouchIn | None) -> None:
    """An anonymous conversion, not linked to the account. The caller has made the account."""
    db.add(_row(classify(raw or TouchIn()), "signup", created_at=_today()))
    await db.commit()
    await emit(db, user, "signup_completed")


async def emit(
    db: AsyncSession, user: User, name: str, props: dict[str, Any] | None = None
) -> None:
    """A server-side event, if this account agreed to analytics. Commits."""
    if not tracked(user):
        return
    db.add(
        TelemetryEvent(
            client_event_id=str(uuid.uuid4()),
            actor_id=actor_id(user.id),
            name=name,
            props_json=props or {},
            locale=user.locale,
        )
    )
    await db.commit()


async def _record_touches(db: AsyncSession, actor: str, first: Touch, last: Touch) -> None:
    rows = await db.scalars(select(AttributionTouch).where(AttributionTouch.actor_id == actor))
    held = {row.kind: row for row in rows}
    if "first" not in held:
        db.add(_row(first, "first", actor_id=actor))
    previous = held.get("last")
    # A direct return doesn't take the credit from a campaign.
    if previous is None:
        db.add(_row(last, "last", actor_id=actor))
    elif last.channel != "Direct":
        for name, value in asdict(last).items():
            setattr(previous, name, value)


async def record_batch(db: AsyncSession, user: User, batch: EventBatch) -> None:
    """Store what is on the allow-list and drop the rest."""
    if not tracked(user):
        return
    actor, locale, user_id = actor_id(user.id), user.locale, user.id
    events = [e for raw in batch.events if (e := parse_event(raw))]
    if not await limits.take_telemetry(db, len(events) + 1):
        return
    for item in events:
        await insert_if_missing(
            db,
            TelemetryEvent,
            client_event_id=item.id,
            actor_id=actor,
            session_id=batch.session_id,
            name=item.name,
            props_json=item.props.model_dump(),
            platform=batch.platform,
            app_version=batch.app_version,
            locale=locale,
            created_at=utcnow(),
        )
    if batch.touches and user_id:
        await _record_touches(
            db, actor, classify(batch.touches.first), classify(batch.touches.last)
        )
    await db.commit()


_PRIVATE = re.compile(r"""(["'`]).*?\1|\S+@\S+|\d{3,}""")


async def record_error(db: AsyncSession, report: ErrorReport) -> None:
    """Quoted text, addresses and long numbers are blanked: they could be the user's own."""
    if not await limits.take_telemetry(db, 1):
        return
    db.add(
        ClientError(
            message=_PRIVATE.sub("…", report.message)[:200],
            route=report.route,
            app_version=report.app_version,
        )
    )
    await db.commit()


async def forget(db: AsyncSession, user_id: int) -> None:
    """Drop everything tied to this account. The caller commits."""
    actor = actor_id(user_id)
    await db.execute(delete(TelemetryEvent).where(TelemetryEvent.actor_id == actor))
    await db.execute(delete(AttributionTouch).where(AttributionTouch.actor_id == actor))


async def expire(db: AsyncSession) -> None:
    before = utcnow() - KEEP
    for model in (TelemetryEvent, AttributionTouch, ClientError):
        await db.execute(delete(model).where(model.created_at < before))
    await db.commit()


async def exported(db: AsyncSession, user_id: int) -> dict[str, list[dict[str, Any]]]:
    actor = actor_id(user_id)
    events = await db.scalars(select(TelemetryEvent).where(TelemetryEvent.actor_id == actor))
    touches = await db.scalars(select(AttributionTouch).where(AttributionTouch.actor_id == actor))
    return {
        "usage_events": [
            {"name": e.name, "props": e.props_json, "at": e.created_at.isoformat()} for e in events
        ],
        "attribution": [
            {
                "kind": t.kind,
                "channel": t.channel,
                "source": t.source,
                "medium": t.medium,
                "campaign": t.campaign,
            }
            for t in touches
        ],
    }
