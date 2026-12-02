"""Request and response models for the administration API."""

from datetime import UTC, date, datetime
from typing import Annotated, Literal, Self

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
    StringConstraints,
    model_validator,
)

type Role = Literal["user", "owner"]


class Credentials(BaseModel):
    """Credentials from the administrator sign-in form."""

    username: str = Field(min_length=1, max_length=256)
    password: SecretStr = Field(min_length=1, max_length=1024)


class NewToken(BaseModel):
    """A label and existing Turnix role for a new token."""

    label: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    role: Role


class Token(BaseModel):
    """Public administrative metadata for a stored token."""

    id: int
    label: str
    role: Role
    created_at_utc: AwareDatetime
    revoked_at_utc: AwareDatetime | None
    latest_request_utc: AwareDatetime | None


class IssuedToken(BaseModel):
    """The one-time response to successful token creation."""

    secret: str


class Failure(BaseModel):
    """Sanitized ingestion failure stored by Turnix."""

    id: int
    occurred_at_utc: AwareDatetime
    publication_day: date
    phase: str
    boe_id: str | None
    reason: str
    resolved_at_utc: AwareDatetime | None
    resolution_note: str | None


class FailureResolution(BaseModel):
    """Optional administrator note attached to the first resolution."""

    model_config = ConfigDict(extra="forbid")
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] | None = None


class FailureQuery(BaseModel):
    """Combinable filters and pagination parameters."""

    model_config = ConfigDict(extra="forbid")

    occurred_from: AwareDatetime | None = None
    occurred_to: AwareDatetime | None = None
    publication_day: date | None = None
    phase: str | None = Field(default=None, min_length=1, max_length=32)
    boe_id: str | None = Field(default=None, min_length=1, max_length=30)
    reason: str | None = Field(default=None, min_length=1, max_length=200)
    status: Literal["pending", "resolved", "all"] = "pending"
    sort: Literal["occurred_at", "publication_day"] = "occurred_at"
    direction: Literal["asc", "desc"] = "desc"
    page: int = Field(default=1, ge=1, le=2_147_483_647)
    page_size: int = Field(default=25)

    @model_validator(mode="after")
    def validate_range_and_size(self) -> Self:
        """Reject inverted intervals and unsupported page sizes."""
        if self.occurred_from and self.occurred_to and self.occurred_from > self.occurred_to:
            raise ValueError("The end of the failure interval must follow its start.")
        if self.page_size not in (25, 50, 100):
            raise ValueError("Choose 25, 50 or 100 rows per page.")
        return self


class FailurePage(BaseModel):
    """One page of failures and the total number matching the filters."""

    items: list[Failure]
    total: int
    page: int
    page_size: int


def as_utc(value: datetime) -> datetime:
    """Attach the UTC zone to a MariaDB UTC timestamp."""
    return value.replace(tzinfo=UTC)


class Operation(BaseModel):
    """Sanitized progress stored in the shared operation ledger."""

    operation_id: str
    kind: str
    state: str
    owner: str
    requested_at_utc: datetime
    started_at_utc: datetime | None
    finished_at_utc: datetime | None
    heartbeat_at_utc: datetime | None
    outcome: str | None
