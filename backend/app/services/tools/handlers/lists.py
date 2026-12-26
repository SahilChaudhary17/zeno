"""Checklists and flip cards, shared by several pages."""

from typing import Literal

from pydantic import model_validator
from sqlalchemy import func, select

from app.custom_types.tools import HandlerResult, Ref, Rejection, ToolArgs, text
from app.orm.models import Card, Event, ListItem, Person, Subject
from app.services.tools.context import ToolContext
from app.services.tools.handlers._common import create, soft_delete, update

ListName = Literal["chores", "groceries", "packing", "gift", "booking", "homework"]
Deck = Literal["language", "study", "phrase"]
MAX_OPEN_ITEMS = 100


class ListAddArgs(ToolArgs):
    list: ListName
    text: text(120)  # type: ignore[valid-type]
    person_ref: Ref | None = None
    event_ref: Ref | None = None
    subject_ref: Ref | None = None

    @model_validator(mode="after")
    def _parent(self) -> "ListAddArgs":
        if self.list == "gift" and self.person_ref is None:
            raise ValueError("a gift idea needs person_ref")
        if self.list in ("packing", "booking") and self.event_ref is None:
            raise ValueError("packing and bookings need a trip event_ref")
        return self


class ItemDoneArgs(ToolArgs):
    item_ref: Ref
    done: bool


class ItemRefArgs(ToolArgs):
    item_ref: Ref


class CardAddArgs(ToolArgs):
    deck: Deck
    front: text(200)  # type: ignore[valid-type]
    back: text(300)  # type: ignore[valid-type]
    subject_ref: Ref | None = None

    @model_validator(mode="after")
    def _parent(self) -> "CardAddArgs":
        if self.deck == "study" and self.subject_ref is None:
            raise ValueError("a study card needs subject_ref")
        return self


class CardReviewArgs(ToolArgs):
    card_ref: Ref
    knew: bool


class CardRefArgs(ToolArgs):
    card_ref: Ref


async def list_add(ctx: ToolContext, args: ListAddArgs) -> HandlerResult:
    open_items = await ctx.db.scalar(
        select(func.count()).where(
            ListItem.user_id == ctx.uid,
            ListItem.list_name == args.list,
            ListItem.done.is_(False),
            ListItem.deleted_at.is_(None),
        )
    )
    if (open_items or 0) >= MAX_OPEN_ITEMS:
        raise Rejection("rule_violation:list_full", "That list is full")
    row = ListItem(user_id=ctx.uid, list_name=args.list, text=args.text)
    if args.person_ref is not None:
        row.person_id = (await ctx.owned(Person, args.person_ref)).id
    if args.event_ref is not None:
        row.event_id = (await ctx.owned(Event, args.event_ref)).id
    if args.subject_ref is not None:
        row.subject_id = (await ctx.owned(Subject, args.subject_ref)).id
    return await create(ctx, row, "list_items", {"text": args.text, "list": args.list})


async def list_set_done(ctx: ToolContext, args: ItemDoneArgs) -> HandlerResult:
    row = await ctx.owned(ListItem, args.item_ref)
    if row.done == args.done:
        raise Rejection("rule_violation:no_change", "That item is already like that")
    summary = {"text": row.text, "state": "done" if args.done else "open"}
    return await update(ctx, row, "list_items", summary, done=args.done)


async def list_delete(ctx: ToolContext, args: ItemRefArgs) -> HandlerResult:
    row = await ctx.owned(ListItem, args.item_ref)
    return await soft_delete(ctx, row, "list_items", {"text": row.text})


async def card_add(ctx: ToolContext, args: CardAddArgs) -> HandlerResult:
    row = Card(user_id=ctx.uid, deck=args.deck, front=args.front, back=args.back)
    if args.subject_ref is not None:
        row.subject_id = (await ctx.owned(Subject, args.subject_ref)).id
    return await create(ctx, row, "cards", {"front": args.front})


async def card_review(ctx: ToolContext, args: CardReviewArgs) -> HandlerResult:
    row = await ctx.owned(Card, args.card_ref)
    level = min(row.level + 1, 3) if args.knew else max(row.level - 1, 0)
    xp = row.xp + (10 if args.knew else 2)
    return await update(ctx, row, "cards", {"front": row.front}, level=level, xp=xp)


async def card_delete(ctx: ToolContext, args: CardRefArgs) -> HandlerResult:
    row = await ctx.owned(Card, args.card_ref)
    return await soft_delete(ctx, row, "cards", {"front": row.front})
