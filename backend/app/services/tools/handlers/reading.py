from datetime import date as Date
from typing import Annotated

from pydantic import Field
from sqlalchemy import select

from app.custom_types.tools import HandlerResult, Ref, Rejection, ToolArgs, text
from app.orm.models import Book, ReadingLog
from app.services.tools import undo
from app.services.tools.context import ToolContext


class BookSetCurrentArgs(ToolArgs):
    title: text(120)  # type: ignore[valid-type]
    total_pages: Annotated[int, Field(ge=1, le=5000)]
    current_page: Annotated[int, Field(ge=0)] | None = None


class ReadingLogArgs(ToolArgs):
    book_ref: Ref
    pages: Annotated[int, Field(ge=1, le=500)]
    date: Date


async def book_set_current(ctx: ToolContext, args: BookSetCurrentArgs) -> HandlerResult:
    if args.current_page is not None and args.current_page > args.total_pages:
        raise Rejection("rule_violation:past_end", "The current page is beyond the last page")
    books = list(await ctx.db.scalars(select(Book).where(Book.user_id == ctx.uid)))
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
        )
        ctx.db.add(target)
        await ctx.db.flush()
        inverse.append(undo.delete_op("books", target.id))
    else:
        before = {
            "is_current": target.is_current,
            "total_pages": target.total_pages,
            "current_page": target.current_page,
        }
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
        }
        inverse.append(undo.update_op("books", target.id, before, after))
    await ctx.db.flush()
    return HandlerResult({"title": args.title}, inverse[::-1])


async def reading_log_pages(ctx: ToolContext, args: ReadingLogArgs) -> HandlerResult:
    book = await ctx.owned(Book, args.book_ref, soft_delete=False)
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
    return HandlerResult({"pages": args.pages, "title": book.title}, inverse)
