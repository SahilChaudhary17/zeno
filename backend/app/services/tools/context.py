"""Per-call context handed to tool handlers, plus helpers shared by all of them."""

import re
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from typing import Any, TypeVar
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.custom_types.tools import Ref, Rejection, Source
from app.orm.base import Base
from app.orm.models import User
from app.services.tools.refs import PREFIXES

M = TypeVar("M", bound=Base)

WINDOW_BEFORE = 7
WINDOW_AFTER = 30


def to_json(value: Any) -> Any:
    """Make a column value storable in an inverse op."""
    if isinstance(value, datetime):
        return value.isoformat()
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return value


def now_utc() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None, microsecond=0)


@dataclass
class ToolContext:
    db: AsyncSession
    user: User
    source: Source
    now: datetime = field(default_factory=now_utc)
    # Short handle -> row id for one model turn (LLM path). UI calls pass real ids.
    refs: dict[str, int] | None = None

    @property
    def uid(self) -> int:
        return self.user.id

    @property
    def today(self) -> date:
        return datetime.now(ZoneInfo(self.user.timezone)).date()

    def check_date(self, value: date, *, name: str = "date") -> date:
        low = self.today - timedelta(days=WINDOW_BEFORE)
        high = self.today + timedelta(days=WINDOW_AFTER)
        if not low <= value <= high:
            raise Rejection("date_out_of_window", f"{name} must be within 7 days back and 30 ahead")
        return value

    def check_currency(self, currency: str | None) -> str:
        if currency is not None and currency != self.user.currency:
            raise Rejection("currency_mismatch", f"Only {self.user.currency} is supported")
        return self.user.currency

    def ref_id(self, ref: Ref) -> int:
        if self.refs is not None:
            if not isinstance(ref, str) or ref not in self.refs:
                raise Rejection("unknown_ref", "That item isn't in today's snapshot")
            return self.refs[ref]
        if isinstance(ref, str):
            if not ref.isdigit():
                raise Rejection("unknown_ref", "That item doesn't exist")
            return int(ref)
        return ref

    async def owned(self, model: type[M], ref: Ref, *, soft_delete: bool = True) -> M:
        """The caller's own row, or a rejection. Foreign and deleted rows look the same."""
        # A handle only resolves for its own kind: a task handle must never reach a block.
        if self.refs is not None and not re.fullmatch(rf"{PREFIXES[model]}\d+", str(ref)):
            raise Rejection("unknown_ref", "That item isn't in today's snapshot")
        row_id = self.ref_id(ref)
        query = select(model).where(model.id == row_id, model.user_id == self.uid)  # type: ignore[attr-defined]
        row = await self.db.scalar(query)
        if row is None or (soft_delete and getattr(row, "deleted_at", None) is not None):
            raise Rejection("unknown_ref", "That item doesn't exist")
        return row
