"""Turns a Postgres connection string, as Neon hands it out, into engine arguments."""

import ssl
from typing import Any
from uuid import uuid4

from sqlalchemy.engine import URL, make_url

_NO_TLS = {None, "disable", "allow", "prefer"}


def engine_args(url: str) -> tuple[URL, dict[str, Any]]:
    """`(url, connect_args)` for `create_async_engine`."""
    parsed = make_url(url)
    backend = parsed.get_backend_name()
    if backend == "sqlite":  # tests
        return parsed, {}
    if backend not in ("postgresql", "postgres"):
        raise RuntimeError("Zeno needs Postgres: set DATABASE_URL to a postgresql:// URL")

    query = dict(parsed.query)
    sslmode = query.pop("sslmode", None)
    query.pop("channel_binding", None)  # libpq only
    # A pooler in transaction mode hands each transaction to any server connection, so no
    # prepared statement may be cached or reuse a name.
    connect_args: dict[str, Any] = {
        "statement_cache_size": 0,
        "prepared_statement_cache_size": 0,
        "prepared_statement_name_func": lambda: f"__asyncpg_{uuid4()}__",
    }
    if sslmode not in _NO_TLS:
        connect_args["ssl"] = ssl.create_default_context()  # checks the certificate and host
    return parsed.set(drivername="postgresql+asyncpg", query=query), connect_args
