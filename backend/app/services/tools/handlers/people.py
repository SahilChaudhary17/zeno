"""People, the chore rota and plants."""

from datetime import date as Date
from typing import Annotated, Literal

from pydantic import Field, model_validator
from sqlalchemy import func, select

from app.custom_types.tools import HandlerResult, Ref, Rejection, ToolArgs, text
from app.orm.models import Chore, ChoreLog, Person, Plant
from app.services.tools import undo
from app.services.tools.context import ToolContext
from app.services.tools.handlers._common import create, soft_delete, update

MAX_PEOPLE = 40
GARDEN_BEDS = 8
CallEvery = Annotated[int, Field(ge=1, le=365)]


class PersonAddArgs(ToolArgs):
    name: text(60)  # type: ignore[valid-type]
    relation: text(40) | None = None  # type: ignore[valid-type]
    birthday: Date | None = None
    call_every_days: CallEvery | None = None


class PersonUpdateArgs(ToolArgs):
    person_ref: Ref
    name: text(60) | None = None  # type: ignore[valid-type]
    relation: text(40) | None = None  # type: ignore[valid-type]
    birthday: Date | None = None
    call_every_days: CallEvery | None = None

    @model_validator(mode="after")
    def _something(self) -> "PersonUpdateArgs":
        if not self.model_dump(exclude={"person_ref"}, exclude_none=True):
            raise ValueError("give at least one field to change")
        return self


class PersonRefArgs(ToolArgs):
    person_ref: Ref


class ChoreAddArgs(ToolArgs):
    title: text(80)  # type: ignore[valid-type]
    person_refs: Annotated[list[Ref], Field(min_length=1, max_length=10)]


class ChoreRefArgs(ToolArgs):
    chore_ref: Ref


class PlantAddArgs(ToolArgs):
    name: text(60)  # type: ignore[valid-type]
    every_days: Annotated[int, Field(ge=1, le=60)]
    kind: Literal["house", "bed"] = "house"
    bed_no: Annotated[int, Field(ge=1, le=GARDEN_BEDS)] | None = None
    harvest_days: Annotated[int, Field(ge=10, le=365)] | None = None

    @model_validator(mode="after")
    def _bed(self) -> "PlantAddArgs":
        if self.kind == "bed" and (self.bed_no is None or self.harvest_days is None):
            raise ValueError("a garden bed needs bed_no and harvest_days")
        return self


class PlantRefArgs(ToolArgs):
    plant_ref: Ref


async def person_add(ctx: ToolContext, args: PersonAddArgs) -> HandlerResult:
    count = await ctx.db.scalar(
        select(func.count()).where(Person.user_id == ctx.uid, Person.deleted_at.is_(None))
    )
    if (count or 0) >= MAX_PEOPLE:
        raise Rejection("rule_violation:people_limit", f"You can keep up to {MAX_PEOPLE} people")
    row = Person(user_id=ctx.uid, **args.model_dump())
    return await create(ctx, row, "people", {"name": args.name})


async def person_update(ctx: ToolContext, args: PersonUpdateArgs) -> HandlerResult:
    row = await ctx.owned(Person, args.person_ref)
    changes = args.model_dump(exclude={"person_ref"}, exclude_none=True)
    name = changes.get("name", row.name)
    return await update(ctx, row, "people", {"name": name}, **changes)


async def person_called(ctx: ToolContext, args: PersonRefArgs) -> HandlerResult:
    row = await ctx.owned(Person, args.person_ref)
    if row.last_called == ctx.today:
        raise Rejection("rule_violation:already_logged", "Already marked as called today")
    return await update(ctx, row, "people", {"name": row.name}, last_called=ctx.today)


async def person_delete(ctx: ToolContext, args: PersonRefArgs) -> HandlerResult:
    row = await ctx.owned(Person, args.person_ref)
    return await soft_delete(ctx, row, "people", {"name": row.name})


async def chore_add(ctx: ToolContext, args: ChoreAddArgs) -> HandlerResult:
    members = [(await ctx.owned(Person, ref)).id for ref in args.person_refs]
    row = Chore(user_id=ctx.uid, title=args.title, member_ids=list(dict.fromkeys(members)), turn=0)
    return await create(ctx, row, "chores", {"title": args.title})


async def chore_pass(ctx: ToolContext, args: ChoreRefArgs) -> HandlerResult:
    """Whoever's turn it was gets the job counted; the turn moves on."""
    chore = await ctx.owned(Chore, args.chore_ref)
    person_id = chore.member_ids[chore.turn % len(chore.member_ids)]
    log = ChoreLog(user_id=ctx.uid, chore_id=chore.id, person_id=person_id, date=ctx.today)
    ctx.db.add(log)
    await ctx.db.flush()
    turn = (chore.turn + 1) % len(chore.member_ids)
    made = await update(ctx, chore, "chores", {"title": chore.title}, turn=turn)
    made.inverse.insert(0, undo.delete_op("chore_logs", log.id))
    return made


async def chore_delete(ctx: ToolContext, args: ChoreRefArgs) -> HandlerResult:
    row = await ctx.owned(Chore, args.chore_ref)
    return await soft_delete(ctx, row, "chores", {"title": row.title})


async def plant_add(ctx: ToolContext, args: PlantAddArgs) -> HandlerResult:
    bed = args.kind == "bed"
    if bed and await ctx.db.scalar(
        select(Plant.id).where(
            Plant.user_id == ctx.uid, Plant.bed_no == args.bed_no, Plant.deleted_at.is_(None)
        )
    ):
        raise Rejection("rule_violation:bed_taken", "That bed already has a crop")
    row = Plant(
        user_id=ctx.uid,
        kind=args.kind,
        name=args.name,
        every_days=args.every_days,
        last_watered=ctx.today,
        planted_on=ctx.today if bed else None,
        harvest_days=args.harvest_days if bed else None,
        bed_no=args.bed_no if bed else None,
    )
    return await create(ctx, row, "plants", {"name": args.name})


async def plant_water(ctx: ToolContext, args: PlantRefArgs) -> HandlerResult:
    row = await ctx.owned(Plant, args.plant_ref)
    if row.last_watered == ctx.today:
        raise Rejection("rule_violation:already_watered", "Already watered today")
    return await update(ctx, row, "plants", {"name": row.name}, last_watered=ctx.today)


async def plant_delete(ctx: ToolContext, args: PlantRefArgs) -> HandlerResult:
    row = await ctx.owned(Plant, args.plant_ref)
    return await soft_delete(ctx, row, "plants", {"name": row.name})
