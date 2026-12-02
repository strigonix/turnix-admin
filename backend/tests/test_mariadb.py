import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError

from turnix_admin.app import create_app
from turnix_admin.config import Settings
from turnix_admin.database import Database

pytestmark = pytest.mark.mariadb
WRITE = {"X-Turnix-Admin": "1"}


@pytest.fixture
def settings() -> Settings:
    url = os.getenv("TURNIX_ADMIN_TEST_DB_URL")
    if url is None:
        pytest.skip("No preseeded disposable MariaDB configured.")
    db_url = make_url(url)
    assert db_url.database == "turnix_admin_test", "Use the disposable turnix_admin_test schema."
    return Settings("admin", "test-password", db_url)


def sign_in(client: TestClient) -> None:
    response = client.post(
        "/api/session", json={"username": "admin", "password": "test-password"}, headers=WRITE
    )
    assert response.status_code == 200


@pytest.mark.parametrize("role", ["user", "owner"])
def test_issue_list_and_revoke_with_restricted_grants(settings: Settings, role: str) -> None:
    db = Database(settings.database_url)
    label = f"admin-it-{uuid4()}"
    with TestClient(create_app(settings, database=db), base_url="http://localhost") as client:
        sign_in(client)
        issued = client.post("/api/tokens", json={"label": label, "role": role}, headers=WRITE)
        assert issued.status_code == 201
        secret = issued.json()["secret"]
        assert len(secret) == 43 and issued.headers["cache-control"] == "no-store"
        result = client.get("/api/tokens")
        token = next(row for row in result.json() if row["label"] == label)
        assert token["role"] == role and token["revoked_at_utc"] is None
        assert secret not in result.text and "token_sha256" not in result.text

        path = f"/api/tokens/{token['id']}/revoke"
        assert client.post(path, headers=WRITE).status_code == 204
        revoked = next(row for row in client.get("/api/tokens").json() if row["id"] == token["id"])
        assert revoked["revoked_at_utc"].endswith("Z")
        assert client.post(path, headers=WRITE).status_code == 204
        repeated = next(row for row in client.get("/api/tokens").json() if row["id"] == token["id"])
        assert repeated["revoked_at_utc"] == revoked["revoked_at_utc"]
        assert client.post("/api/tokens/2147483647/revoke", headers=WRITE).status_code == 404

        with db.engine.connect() as conn, pytest.raises(OperationalError):
            conn.exec_driver_sql("SELECT token_sha256 FROM api_tokens LIMIT 1")


def test_combined_filters_pagination_and_tied_sort(settings: Settings) -> None:
    with TestClient(create_app(settings), base_url="http://localhost") as client:
        sign_in(client)
        assert client.get("/api/failure-phases").json() == ["document", "summary"]
        filters = {
            "occurred_from": "2026-11-28T13:00:00+01:00",
            "occurred_to": "2026-11-28T13:00:00+01:00",
            "publication_day": "2026-11-27",
            "phase": "document",
            "boe_id": "BOE-A-2026-10001",
            "reason": "100%",
        }
        first = client.get("/api/failures", params=filters).json()
        second = client.get("/api/failures", params=filters | {"page": 2}).json()
        assert first["total"] == second["total"] == 52
        first_ids = [row["id"] for row in first["items"]]
        second_ids = [row["id"] for row in second["items"]]
        assert len(first_ids) == len(second_ids) == 25
        assert first_ids == sorted(first_ids, reverse=True) and min(first_ids) > max(second_ids)
        oldest = client.get(
            "/api/failures",
            params=filters | {"sort": "publication_day", "direction": "asc", "page_size": 100},
        ).json()
        assert len(oldest["items"]) == 52
        assert [row["id"] for row in oldest["items"]] == sorted(
            row["id"] for row in oldest["items"]
        )
        last = client.get("/api/failures", params=filters | {"page": 999}).json()
        assert last["page"] == 3 and len(last["items"]) == 2
        empty = client.get("/api/failures", params=filters | {"reason": "missing"}).json()
        assert empty["total"] == 0 and not empty["items"]


def test_resolve_failure_keeps_history_and_first_resolution(settings: Settings) -> None:
    with TestClient(create_app(settings), base_url="http://localhost") as client:
        sign_in(client)
        params = {"phase": "summary"}
        failure = client.get("/api/failures", params=params).json()["items"][0]
        path = f"/api/failures/{failure['id']}/resolve"
        assert failure["resolved_at_utc"] is None
        assert client.post(path, json={}).status_code == 403
        assert client.post(path, headers=WRITE, json={"note": "x" * 1001}).status_code == 422
        assert (
            client.post(path, headers=WRITE, json={"note": "  Verified archive.  "}).status_code
            == 204
        )
        assert client.get("/api/failures", params=params).json()["items"] == []
        resolved = client.get("/api/failures", params=params | {"status": "resolved"}).json()[
            "items"
        ][0]
        assert resolved["id"] == failure["id"]
        assert resolved["reason"] == failure["reason"]
        assert resolved["resolved_at_utc"].endswith("Z")
        assert resolved["resolution_note"] == "Verified archive."
        assert client.post(path, headers=WRITE, json={"note": "replacement"}).status_code == 204
        assert client.get("/api/failures", params=params | {"status": "all"}).json()["items"] == [
            resolved
        ]
        assert (
            client.post("/api/failures/2147483647/resolve", headers=WRITE, json={}).status_code
            == 404
        )


def test_admin_health_and_read_only_operation_access(settings: Settings) -> None:
    db = Database(settings.database_url)
    with TestClient(create_app(settings, database=db), base_url="http://localhost") as client:
        assert client.get("/health/live").json() == {"status": "ok"}
        assert client.get("/health/ready").json() == {"status": "ok"}
        assert client.get("/api/operations").status_code == 401
        sign_in(client)
        response = client.get("/api/operations")
        assert response.status_code == 200
        operation = response.json()[0]
        assert operation["operation_id"] == "integration-operation"
        assert operation["state"] == "running"
        assert operation["heartbeat_at_utc"] == "2026-11-28T12:02:00Z"
        with db.engine.begin() as connection, pytest.raises(OperationalError):
            connection.execute(text("UPDATE turnix_operations SET state = 'failed' WHERE 1 = 0"))
