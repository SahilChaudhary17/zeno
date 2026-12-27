from datetime import date as Date
from typing import Annotated, Literal

from pydantic import Field, model_validator
from sqlalchemy import select

from app.custom_types.tools import MAX_COUNT, HandlerResult, Ref, Rejection, ToolArgs, text
from app.orm.models import Book, ReadingLog
from app.services.tools import undo
from app.services.tools.context import ToolContext
from app.services.tools.handlers._common import create, soft_delete, update

Status = Literal["reading", "want", "read"]


class BookSetCurrentArgs(ToolArgs):
    title: text(120)  # type: ignore[valid-type]
    total_pages: Annotated[int, Field(ge=1, le=MAX_COUNT)]
    current_page: Annotated[int, Field(ge=0)] | None = None


class ReadingLogArgs(ToolArgs):
    book_ref: Ref
    pages: Annotated[int, Field(ge=1, le=MAX_COUNT)]
    date: Date


async def book_set_current(ctx: ToolContext, args: BookSetCurrentArgs) -> HandlerResult:
    if args.current_page is not None and args.current_page > args.total_pages:
        raise Rejection("rule_violation:past_end", "The current page is beyond the last page")
    live = select(Book).where(Book.user_id == ctx.uid, Book.deleted_at.is_(None))
    books = list(await ctx.db.scalars(live))
    inverse: list[undo.Op] = []
    target = next((b for b in books if b.title.casefold() == args.title.casefold()), None)
    for book in books:
        if book.is_current and book is not target:
            book.is_current = False
            inverse.append(
                undo.update_op("books", book.id, {"is_current": True}, {"is_current": False})
            )
    if target is None:
        page = args.current_page or 0
        target = Book(
            user_id=ctx.uid,
            title=args.title,
            total_pages=args.total_pages,
            current_page=page,
            is_current=True,
            status="reading",
        )
        ctx.db.add(target)
        await ctx.db.flush()
        inverse.append(undo.delete_op("books", target.id))
    else:
        before = {
            "is_current": target.is_current,
            "total_pages": target.total_pages,
            "current_page": target.current_page,
            "status": target.status,
        }
        target.status = "reading"
        target.is_current = True
        target.total_pages = args.total_pages
        if args.current_page is not None:
            target.current_page = args.current_page
        elif target.current_page > args.total_pages:
            raise Rejection("rule_violation:past_end", "You're already past that page count")
        await ctx.db.flush()
        after = {
            "is_current": True,
            "total_pages": target.total_pages,
            "current_page": target.current_page,
            "status": "reading",
        }
        inverse.append(undo.update_op("books", target.id, before, after))
    await ctx.db.flush()
    return HandlerResult({"title": args.title}, inverse[::-1])


async def reading_log_pages(ctx: ToolContext, args: ReadingLogArgs) -> HandlerResult:
    book = await ctx.owned(Book, args.book_ref)
    ctx.check_date(args.date)
    if book.current_page + args.pages > book.total_pages:
        raise Rejection("rule_violation:past_end", "That goes past the last page")
    before = book.current_page
    book.current_page = before + args.pages
    log = ReadingLog(user_id=ctx.uid, book_id=book.id, date=args.date, pages=args.pages)
    ctx.db.add(log)
    await ctx.db.flush()
    inverse = [
        undo.delete_op("reading_logs", log.id),
        undo.update_op(
            "books", book.id, {"current_page": before}, {"current_page": book.current_page}
        ),
    ]
    if book.current_page == book.total_pages:
        finished = {"status": "read", "finished_on": args.date, "is_current": False}
        inverse += (await update(ctx, book, "books", {}, **finished)).inverse
        inverse.reverse()  # undo the status before the page count
    return HandlerResult({"pages": args.pages, "title": book.title}, inverse)


class BookAddArgs(ToolArgs):
    title: text(120)  # type: ignore[valid-type]
    total_pages: Annotated[int, Field(ge=1, le=MAX_COUNT)]
    status: Status = "want"


class BookUpdateArgs(ToolArgs):
    book_ref: Ref
    status: Status | None = None
    current_page: Annotated[int, Field(ge=0, le=MAX_COUNT)] | None = None
    rating: Annotated[int, Field(ge=1, le=5)] | None = None
    notes: text(1000) | None = None  # type: ignore[valid-type]

    @model_validator(mode="after")
    def _something(self) -> "BookUpdateArgs":
        if all(v is None for v in (self.status, self.current_page, self.rating, self.notes)):
            raise ValueError("give at least one field to change")
        return self


class BookRefArgs(ToolArgs):
    book_ref: Ref


class BookMoveArgs(ToolArgs):
    book_ref: Ref
    direction: Literal["up", "down"]


async def _queue(ctx: ToolContext) -> list[Book]:
    rows = await ctx.db.scalars(
        select(Book)
        .where(Book.user_id == ctx.uid, Book.status == "want", Book.deleted_at.is_(None))
        .order_by(Book.queue_position, Book.id)
    )
    return list(rows)


async def book_add(ctx: ToolContext, args: BookAddArgs) -> HandlerResult:
    if args.status == "reading":
        current = await ctx.db.scalar(
            select(Book.id).where(
                Book.user_id == ctx.uid, Book.is_current.is_(True), Book.deleted_at.is_(None)
            )
        )
    else:
        current = 1  # only a book being read can become the current one
    row = Book(
        user_id=ctx.uid,
        title=args.title,
        total_pages=args.total_pages,
        current_page=args.total_pages if args.status == "read" else 0,
        is_current=current is None,
        status=args.status,
        queue_position=len(await _queue(ctx)) + 1 if args.status == "want" else 0,
        finished_on=ctx.today if args.status == "read" else None,
    )
    return await create(ctx, row, "books", {"title": args.title})


async def book_update(ctx: ToolContext, args: BookUpdateArgs) -> HandlerResult:
    book = await ctx.owned(Book, args.book_ref)
    changes = args.model_dump(exclude={"book_ref"}, exclude_none=True)
    if changes.get("current_page", 0) > book.total_pages:
        raise Rejection("rule_violation:past_end", "That goes past the last page")
    if args.status == "read":
        changes |= {"current_page": book.total_pages, "is_current": False, "finished_on": ctx.today}
    elif args.status is not None:
        changes["finished_on"] = None
        if args.status == "want":
            changes["is_current"] = False
            changes["queue_position"] = len(await _queue(ctx)) + 1
    return await update(ctx, book, "books", {"title": book.title}, **changes)


async def book_delete(ctx: ToolContext, args: BookRefArgs) -> HandlerResult:
    book = await ctx.owned(Book, args.book_ref)
    return await soft_delete(ctx, book, "books", {"title": book.title})


async def book_move(ctx: ToolContext, args: BookMoveArgs) -> HandlerResult:
    book = await ctx.owned(Book, args.book_ref)
    queue = await _queue(ctx)
    if book not in queue:
        raise Rejection("rule_violation:not_queued", "That book isn't in the queue")
    at = queue.index(book)
    to = at - 1 if args.direction == "up" else at + 1
    if not 0 <= to < len(queue):
        raise Rejection("rule_violation:no_change", "It's already at that end of the queue")
    queue[at], queue[to] = queue[to], queue[at]
    inverse = []
    for position, row in enumerate(queue, 1):
        if row.queue_position != position:
            inverse += (await update(ctx, row, "books", {}, queue_position=position)).inverse
    return HandlerResult({"title": book.title}, inverse)
