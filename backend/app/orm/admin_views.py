"""The only things admin pages may read (§9): views over counts and account metadata.

On Postgres each admin request runs as `ROLE`, which may select from these views and nothing
else. The migration creates them; tests create them after the tables. The views leave out the
shared demo account, admins and deleted accounts.
"""

from typing import Any

from sqlalchemy import JSON, Column, Date, DateTime, Integer, MetaData, String, Table, event, text

from app.configs.demo import DEMO_EMAIL
from app.orm.base import Base

ROLE = "app_admin_ro"

_PEOPLE = f"u.role = 'user' AND u.deleted_at IS NULL AND u.email <> '{DEMO_EMAIL}'"


def view_sql(dialect: str) -> dict[str, str]:
    """`{name: SELECT}` for every view."""
    return {
        "admin_users_v": f"""
            SELECT u.id AS user_ref, u.country, u.created_at, u.onboarded_at
            FROM users u WHERE {_PEOPLE}""",
        "admin_activity_v": f"""
            SELECT a.user_id AS user_ref, a.date, a.actions_count
            FROM daily_activity a JOIN users u ON u.id = a.user_id
            WHERE {_PEOPLE} AND a.actions_count > 0""",
        "admin_usage_v": """
            SELECT product, model, operation, units, unit_type, latency_ms, status,
                   created_at
            FROM sarvam_usage""",
        # How the companion did: the kind of result, never what was said or changed. The demo
        # account is left out, as its history is made up.
        "admin_turns_v": f"""
            SELECT t.source, t.intent, t.outcome, t.created_at
            FROM companion_turns t JOIN users u ON u.id = t.user_id
            WHERE u.email <> '{DEMO_EMAIL}'""",
        # Reports people chose to send, without who sent them.
        "admin_feedback_v": """
            SELECT kind, message, created_at FROM feedback""",
        "admin_actions_v": f"""
            SELECT x.tool, x.source, x.status, x.rejection_code, x.created_at
            FROM tool_executions x JOIN users u ON u.id = x.user_id
            WHERE u.email <> '{DEMO_EMAIL}'""",
        "admin_telemetry_v": """
            SELECT actor_id, name, props_json, created_at FROM telemetry_events""",
        "admin_acquisition_v": """
            SELECT kind, visitor_id, actor_id, channel, source, medium, campaign, created_at
            FROM attribution_touches""",
        "admin_errors_v": """
            SELECT message, route, app_version, created_at FROM client_errors""",
    }


# Query shapes for the views, on their own metadata so they are never created as tables.
_views = MetaData()


def _view(table_name: str, /, **columns: Any) -> Table:
    return Table(table_name, _views, *(Column(key, kind) for key, kind in columns.items()))


users = _view(
    "admin_users_v", user_ref=Integer, country=String, created_at=DateTime, onboarded_at=DateTime
)
activity = _view("admin_activity_v", user_ref=Integer, date=Date, actions_count=Integer)
usage = _view(
    "admin_usage_v",
    product=String,
    model=String,
    operation=String,
    units=Integer,
    unit_type=String,
    latency_ms=Integer,
    status=String,
    created_at=DateTime,
)
turns = _view("admin_turns_v", source=String, intent=String, outcome=String, created_at=DateTime)
actions = _view(
    "admin_actions_v",
    tool=String,
    source=String,
    status=String,
    rejection_code=String,
    created_at=DateTime,
)
reports = _view("admin_feedback_v", kind=String, message=String, created_at=DateTime)
telemetry = _view(
    "admin_telemetry_v", actor_id=String, name=String, props_json=JSON, created_at=DateTime
)
acquisition = _view(
    "admin_acquisition_v",
    kind=String,
    visitor_id=String,
    actor_id=String,
    channel=String,
    source=String,
    medium=String,
    campaign=String,
    created_at=DateTime,
)
errors = _view(
    "admin_errors_v", message=String, route=String, app_version=String, created_at=DateTime
)


@event.listens_for(Base.metadata, "after_create")
def _create_views(_: MetaData, connection: Any, **__: Any) -> None:
    for name, query in view_sql(connection.dialect.name).items():
        connection.execute(text(f"DROP VIEW IF EXISTS {name}"))
        connection.execute(text(f"CREATE VIEW {name} AS {query}"))


@event.listens_for(Base.metadata, "before_drop")
def _drop_views(_: MetaData, connection: Any, **__: Any) -> None:
    for name in view_sql(connection.dialect.name):
        connection.execute(text(f"DROP VIEW IF EXISTS {name}"))
