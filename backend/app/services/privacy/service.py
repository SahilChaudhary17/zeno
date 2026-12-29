"""Settings, data export and account deletion. Content writes still go through the executor."""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.custom_types.account import SettingsUpdate
from app.errors.exceptions import BadRangeError, DemoAccountError, WrongPasswordError
from app.orm import auth_queries
from app.orm.base import Base
from app.orm.models import User, utcnow
from app.services.auth import service as auth_service
from app.services.auth.passwords import hash_password, verify_password
from app.services.companion import sessions as companion_sessions
from app.services.pages.common import out, plain
from app.services.telemetry import service as telemetry

_USER_FIELDS = ("display_name", "nickname", "timezone", "telemetry_consent")
_ROW_FIELDS = ("close_day_time", "quiet_start", "quiet_end", "wake_word_enabled")
_CLEARABLE = ("daily_budget_minor", "monthly_budget_minor", "books_per_year")


def _content_tables() -> list[type[Any]]:
    """Every user-owned content table, children before parents."""
    by_table = {m.class_.__tablename__: m.class_ for m in Base.registry.mappers}
    skip = {
        "users",
        "sessions",
        "login_attempts",
        "settings",
        "sarvam_usage",
        "rate_limits",
        "global_limits",
        # No `user_id`: exported through the telemetry service.
        "telemetry_events",
        "attribution_touches",
        "client_errors",
        "admin_audit_log",
    }
    return [
        by_table[t.name]
        for t in reversed(Base.metadata.sorted_tables)
        if t.name in by_table and t.name not in skip
    ]


async def update_settings(db: AsyncSession, user: User, data: SettingsUpdate) -> None:
    changes = data.model_dump(exclude_unset=True)
    row = await auth_queries.get_settings_row(db, user.id)
    targets = dict(row.targets_json)
    for name, value in changes.items():
        if value is None and name not in _CLEARABLE:
            continue
        if name in _USER_FIELDS:
            setattr(user, name, None if name == "nickname" and not value else value)
        elif name == "notification_prefs":
            row.notification_prefs_json = {**row.notification_prefs_json, **value}
        elif name in _ROW_FIELDS:
            setattr(row, name, value)
        elif name in ("day_start", "day_end"):
            targets[name] = value.strftime("%H:%M")
        else:
            targets[name] = value
    if targets.get("day_start", "08:00") >= targets.get("day_end", "21:00"):
        raise BadRangeError
    row.targets_json = targets
    if changes.get("telemetry_consent") is False:  # withdrawing drops what was kept
        await telemetry.forget(db, user.id)
    await db.commit()


async def change_password(db: AsyncSession, user: User, current: str, new: str, token: str) -> None:
    if user.demo:
        raise DemoAccountError
    if not await verify_password(current, user.password_hash):
        raise WrongPasswordError
    user.password_hash = await hash_password(new)
    await auth_service.revoke_other_sessions(db, user, token)
    await db.commit()


def _exported(row: Base) -> dict[str, Any]:
    """Deleted rows are still held, so they are included, and marked as deleted."""
    if not hasattr(row, "deleted_at"):
        return out(row)
    return out(row, deleted_at=plain(row.deleted_at))


async def export(db: AsyncSession, user: User) -> dict[str, Any]:
    data: dict[str, Any] = {}
    for model in _content_tables():
        rows = await db.scalars(select(model).where(model.user_id == user.id))
        data[model.__tablename__] = [_exported(r) for r in rows]
    data.update(await telemetry.exported(db, user.id))
    settings = await auth_queries.get_settings_row(db, user.id)
    account = out(user)
    account.pop("password_hash")
    return {
        "app": "zeno",
        "saved": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "account": account,
        "settings": out(settings),
        "data": data,
    }


async def delete_account(db: AsyncSession, user: User, password: str) -> None:
    """Soft delete: the account is closed and signed out everywhere; its data stays."""
    if user.demo:
        raise DemoAccountError
    if not await verify_password(password, user.password_hash):
        raise WrongPasswordError
    user.deleted_at = utcnow()
    await companion_sessions.end_all(db, user.id)
    await auth_queries.revoke_user_sessions(db, user.id, user.deleted_at)
    await db.commit()
