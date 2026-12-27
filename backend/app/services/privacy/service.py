"""Settings, data export and account deletion. Content writes still go through the executor."""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.custom_types.account import SettingsUpdate
from app.errors.exceptions import BadRangeError, WrongPasswordError
from app.orm import auth_queries, models
from app.orm.base import Base
from app.orm.models import User
from app.services.auth.passwords import hash_password, verify_password
from app.services.pages.common import out

_USER_FIELDS = ("display_name", "timezone", "telemetry_consent")
_TIME_FIELDS = ("close_day_time", "quiet_start", "quiet_end")
_CLEARABLE = ("daily_budget_minor", "monthly_budget_minor", "books_per_year")


def _content_tables() -> list[type[Any]]:
    """Every user-owned content table, children before parents."""
    by_table = {m.class_.__tablename__: m.class_ for m in Base.registry.mappers}
    skip = {"users", "sessions", "login_attempts", "settings", "sarvam_usage"}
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
            setattr(user, name, value)
        elif name in _TIME_FIELDS:
            setattr(row, name, value)
        elif name in ("day_start", "day_end"):
            targets[name] = value.strftime("%H:%M")
        else:
            targets[name] = value
    if targets.get("day_start", "08:00") >= targets.get("day_end", "21:00"):
        raise BadRangeError
    row.targets_json = targets
    await db.commit()


async def change_password(db: AsyncSession, user: User, current: str, new: str) -> None:
    if not await verify_password(current, user.password_hash):
        raise WrongPasswordError
    user.password_hash = await hash_password(new)
    await db.commit()


async def export(db: AsyncSession, user: User) -> dict[str, Any]:
    data: dict[str, Any] = {}
    for model in _content_tables():
        rows = await db.scalars(select(model).where(model.user_id == user.id))
        data[model.__tablename__] = [out(r) for r in rows]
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
    if not await verify_password(password, user.password_hash):
        raise WrongPasswordError
    for model in _content_tables():
        await db.execute(delete(model).where(model.user_id == user.id))
    await db.execute(
        update(models.SarvamUsage).where(models.SarvamUsage.user_id == user.id).values(user_id=None)
    )
    await auth_queries.delete_login_attempts(db, user.email)
    await db.execute(delete(models.UserSettings).where(models.UserSettings.user_id == user.id))
    await db.execute(delete(models.UserSession).where(models.UserSession.user_id == user.id))
    await db.execute(delete(models.User).where(models.User.id == user.id))
    await db.commit()
