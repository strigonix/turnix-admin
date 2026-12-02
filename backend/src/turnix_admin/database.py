"""Queries against the existing Turnix MariaDB schema."""

import hashlib
import secrets
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    Column,
    Date,
    DateTime,
    Integer,
    LargeBinary,
    MetaData,
    String,
    Table,
    Text,
    create_engine,
    func,
    insert,
    select,
    text,
    update,
)
from sqlalchemy.engine import URL, RowMapping
from sqlalchemy.sql import ColumnElement

from turnix_admin.models import (
    Failure,
    FailurePage,
    FailureQuery,
    NewToken,
    Operation,
    Token,
    as_utc,
)
from turnix_admin.schema_compatibility import schema_compatible

metadata = MetaData()
tokens = Table(
    "api_tokens",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("label", String(100)),
    Column("role", String(8)),
    Column("token_sha256", LargeBinary(32)),
    Column("created_at_utc", DateTime),
    Column("revoked_at_utc", DateTime),
    Column("latest_request_utc", DateTime),
)
failures = Table(
    "boe_update_failures",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("occurred_at_utc", DateTime),
    Column("publication_day", Date),
    Column("phase", String(32)),
    Column("boe_id", String(30)),
    Column("reason", Text),
    Column("resolved_at_utc", DateTime),
    Column("resolution_note", String(1000)),
)
token_fields = [tokens.c[name] for name in Token.model_fields]


def utc_now() -> datetime:
    """Return UTC in the format used by Turnix DATETIME fields."""
    return datetime.now(UTC).replace(tzinfo=None, microsecond=0)


def utc_fields(row: RowMapping, *names: str) -> dict[str, Any]:
    """Convert selected UTC database fields to offset-aware datetimes."""
    return dict(row) | {name: as_utc(row[name]) for name in names if row[name] is not None}


class Database:
    """Direct access to existing token and failure records."""

    def __init__(self, url: URL) -> None:
        self.engine = create_engine(
            url,
            pool_pre_ping=True,
            hide_parameters=True,
            connect_args={"connect_timeout": 5, "read_timeout": 15, "write_timeout": 15},
        )

    def close(self) -> None:
        """Close idle database connections."""
        self.engine.dispose()

    def schema_ready(self) -> bool:
        """Check compatibility using the administration account."""
        with self.engine.connect() as connection:
            return schema_compatible(connection)

    def operations(self) -> list[Operation]:
        """Return recent operations, prioritizing unfinished work."""
        with self.engine.connect() as connection:
            rows = connection.execute(
                text("""
                SELECT operation_id, kind, state, owner, requested_at_utc, started_at_utc,
                       finished_at_utc, heartbeat_at_utc, outcome
                  FROM turnix_operations
                 ORDER BY state IN ('queued', 'running', 'recovery_required') DESC,
                          requested_at_utc DESC, operation_id DESC
                 LIMIT 50
                """)
            ).mappings()
            return [
                Operation.model_validate(
                    utc_fields(
                        row,
                        "requested_at_utc",
                        "started_at_utc",
                        "finished_at_utc",
                        "heartbeat_at_utc",
                    )
                )
                for row in rows
            ]

    def list_tokens(self) -> list[Token]:
        """Return token metadata without reading the stored digest."""
        statement = select(*token_fields).order_by(
            tokens.c.created_at_utc.desc(), tokens.c.id.desc()
        )
        with self.engine.connect() as conn:
            return [
                Token.model_validate(
                    utc_fields(row, "created_at_utc", "revoked_at_utc", "latest_request_utc")
                )
                for row in conn.execute(statement).mappings()
            ]

    def issue(self, request: NewToken) -> str:
        """Issue a token compatible with the public API's SHA-256 authentication."""
        secret = secrets.token_urlsafe(32)
        with self.engine.begin() as conn:
            conn.execute(
                insert(tokens).values(
                    label=request.label,
                    role=request.role,
                    created_at_utc=utc_now(),
                    token_sha256=hashlib.sha256(secret.encode()).digest(),
                )
            )
        return secret

    def revoke(self, token_id: int) -> bool:
        """Revoke the token idempotently and preserve its original revocation date."""
        with self.engine.begin() as conn:
            existing = conn.execute(
                select(tokens.c.revoked_at_utc).where(tokens.c.id == token_id).with_for_update()
            ).one_or_none()
            if existing is None:
                return False
            if existing[0] is None:
                conn.execute(
                    update(tokens).where(tokens.c.id == token_id).values(revoked_at_utc=utc_now())
                )
            return True

    def list_failures(self, query: FailureQuery) -> FailurePage:
        """Filter, count and page failure records using a stable secondary key."""
        conditions: list[ColumnElement[bool]] = []
        if query.status == "pending":
            conditions.append(failures.c.resolved_at_utc.is_(None))
        elif query.status == "resolved":
            conditions.append(failures.c.resolved_at_utc.is_not(None))
        if query.occurred_from is not None:
            lower = query.occurred_from.astimezone(UTC).replace(tzinfo=None)
            conditions.append(failures.c.occurred_at_utc >= lower)
        if query.occurred_to is not None:
            upper = query.occurred_to.astimezone(UTC).replace(tzinfo=None)
            conditions.append(failures.c.occurred_at_utc <= upper)
        for field in ("publication_day", "phase", "boe_id"):
            if (value := getattr(query, field)) is not None:
                conditions.append(failures.c[field] == value)
        if query.reason is not None:
            conditions.append(
                func.lower(failures.c.reason).contains(query.reason.lower(), autoescape=True)
            )

        order = failures.c["occurred_at_utc" if query.sort == "occurred_at" else "publication_day"]
        tie_breaker = failures.c.id
        ordering = (
            (order.asc(), tie_breaker.asc())
            if query.direction == "asc"
            else (order.desc(), tie_breaker.desc())
        )
        with self.engine.connect().execution_options(isolation_level="REPEATABLE READ") as conn:
            total = conn.scalar(select(func.count()).select_from(failures).where(*conditions)) or 0
            page = min(query.page, max(1, (total + query.page_size - 1) // query.page_size))
            statement = (
                select(failures)
                .where(*conditions)
                .order_by(*ordering)
                .limit(query.page_size)
                .offset((page - 1) * query.page_size)
            )
            return FailurePage(
                items=[
                    Failure.model_validate(utc_fields(row, "occurred_at_utc", "resolved_at_utc"))
                    for row in conn.execute(statement).mappings()
                ],
                total=total,
                page=page,
                page_size=query.page_size,
            )

    def resolve_failure(self, failure_id: int, note: str | None) -> bool:
        """Record the first resolution and preserve it on repeated requests."""
        with self.engine.begin() as conn:
            result = conn.execute(
                update(failures)
                .where(failures.c.id == failure_id, failures.c.resolved_at_utc.is_(None))
                .values(resolved_at_utc=utc_now(), resolution_note=note or None)
            )
            return (
                bool(result.rowcount)
                or conn.scalar(select(failures.c.id).where(failures.c.id == failure_id)) is not None
            )

    def list_phases(self) -> list[str]:
        """Return the distinct phases currently present in the failure history."""
        statement = select(failures.c.phase).distinct().order_by(failures.c.phase)
        with self.engine.connect() as conn:
            return [str(phase) for phase in conn.scalars(statement)]
