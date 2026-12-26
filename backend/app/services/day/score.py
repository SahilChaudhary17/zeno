"""Day score, 0-100 (AGENTS.md §7.3). Each part is pro-rated and capped at its share."""

FOCUS_SESSIONS_FULL = 3  # sessions that earn all 15 points

WEIGHTS = {"top_three": 30, "habits": 25, "focus": 15, "water": 10, "steps": 10, "closed": 10}


def _share(done: float, full: float) -> float:
    return 0.0 if full <= 0 else min(done / full, 1.0)


def day_score(
    *,
    top_three_done: int,
    habits_done: int,
    habits_total: int,
    focus_sessions: int,
    water: tuple[int, int],
    steps: tuple[int, int],
    closed: bool,
) -> int:
    parts = {
        "top_three": _share(top_three_done, 3),
        "habits": _share(habits_done, habits_total),
        "focus": _share(focus_sessions, FOCUS_SESSIONS_FULL),
        "water": _share(*water),
        "steps": _share(*steps),
        "closed": 1.0 if closed else 0.0,
    }
    return round(sum(WEIGHTS[name] * share for name, share in parts.items()))
