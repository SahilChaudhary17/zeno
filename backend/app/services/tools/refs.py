"""Short handles (`t2`, `b1`) the model sees instead of row ids, valid for one turn."""

from typing import Any

from app.orm.models import (
    Bill,
    Block,
    Book,
    Card,
    Chore,
    Event,
    Expense,
    Goal,
    Habit,
    Jar,
    ListItem,
    Meal,
    Milestone,
    Person,
    Plant,
    Reminder,
    Stop,
    Subject,
    Task,
    WorkoutSet,
)

PREFIXES: dict[type, str] = {
    Block: "b",
    Task: "t",
    Habit: "h",
    Book: "k",
    Bill: "bl",
    Event: "e",
    Expense: "x",
    Jar: "j",
    Goal: "g",
    Milestone: "m",
    ListItem: "i",
    Person: "p",
    Chore: "c",
    Plant: "pl",
    Card: "cd",
    WorkoutSet: "w",
    Meal: "ml",
    Subject: "s",
    Stop: "st",
    Reminder: "r",
}


class RefMap:
    def __init__(self) -> None:
        self.ids: dict[str, int] = {}
        self._handles: dict[tuple[str, int], str] = {}
        self._counts: dict[str, int] = {}

    def add(self, model: type, row_id: int) -> str:
        prefix = PREFIXES[model]
        if (handle := self._handles.get((prefix, row_id))) is None:
            self._counts[prefix] = self._counts.get(prefix, 0) + 1
            handle = f"{prefix}{self._counts[prefix]}"
            self._handles[(prefix, row_id)] = handle
            self.ids[handle] = row_id
        return handle

    def lookup(self, prefix: str, row_id: int) -> str | None:
        """The handle this turn already gave a row, if it is in the snapshot."""
        return self._handles.get((prefix, row_id))

    def as_json(self) -> dict[str, Any]:
        return dict(self.ids)
