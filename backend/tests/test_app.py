from gzip import compress, decompress
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy.engine import URL

from turnix_admin.app import create_app
from turnix_admin.config import Settings

WRITE = {"X-Turnix-Admin": "1"}


def test_api_requires_session_and_same_site_header():
    settings = Settings("admin", "test-password", URL.create("mysql+pymysql"))
    with TestClient(create_app(settings), base_url="http://127.0.0.1") as client:
        login = {"username": "admin", "password": "test-password"}
        for path in ("/api/session", "/api/tokens", "/api/failures", "/api/failure-phases"):
            assert client.get(path).status_code == 401
        assert client.post("/api/session", json=login).status_code == 403
        response = client.post("/api/session", headers=WRITE, json=login)
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-store"
        cookie = response.headers["set-cookie"]
        assert "HttpOnly" in cookie and "SameSite=strict" in cookie
        assert "test-password" not in response.text + cookie

        assert (
            client.post("/api/tokens", json={"label": "label", "role": "owner"}).status_code == 403
        )
        assert client.post("/api/tokens/1/revoke").status_code == 403
        assert client.delete("/api/session").status_code == 403

        response = client.post(
            "/api/session", headers=WRITE, json={"username": [], "password": "hidden-" * 200}
        )
        assert response.status_code == 422
        assert "hidden-" not in response.text
        response = client.post("/api/tokens", headers=WRITE, json={"label": " ", "role": "admin"})
        assert response.status_code == 422
        assert client.get("/api/failures", params={"page_size": 5000}).status_code == 422
        assert (
            client.get("/api/failures", params={"occurred_from": "2026-11-28"}).status_code == 422
        )
        assert client.get("/api/failures", params={"sort": "reason"}).status_code == 422
        assert (
            client.get(
                "/api/failures",
                params={
                    "occurred_from": "2026-11-28T00:00:00Z",
                    "occurred_to": "2026-11-27T00:00:00Z",
                },
            ).status_code
            == 422
        )

        assert client.delete("/api/session", headers=WRITE).status_code == 204
        assert client.get("/api/session").status_code == 401


def test_foreign_host_rejected_in_local_http_mode():
    settings = Settings("admin", "test-password", URL.create("mysql+pymysql"))
    with TestClient(create_app(settings), base_url="http://foreign.example") as client:
        assert client.get("/api/session").status_code == 400


def test_static_build_negotiates_precompressed_assets(tmp_path: Path) -> None:
    (tmp_path / "index.html").write_text("<html><title>Frontend</title></html>", encoding="utf-8")
    (tmp_path / "assets").mkdir()
    path = "/assets/main-aB3de56H.js"
    asset = tmp_path / path.lstrip("/")
    original = b"console.log('frontend');" * 100
    gzip = compress(original)
    asset.write_bytes(original)
    asset.with_suffix(".js.gz").write_bytes(gzip)
    asset.with_suffix(".js.br").write_bytes(b"brotli test representation")
    settings = Settings("admin", "test-password", URL.create("mysql+pymysql"))
    client = TestClient(create_app(settings, static_dir=tmp_path), base_url="http://127.0.0.1")

    with client.stream("GET", path, headers={"Accept-Encoding": "gzip, br;q=0"}) as response:
        assert response.status_code == 200
        assert response.headers["content-encoding"] == "gzip"
        assert "javascript" in response.headers["content-type"]
        assert response.headers["vary"] == "Accept-Encoding"
        assert response.headers["cache-control"] == "public, max-age=31536000, immutable"
        assert decompress(b"".join(response.iter_raw())) == original
        gzip_etag = response.headers["etag"]

    head = client.head(path, headers={"Accept-Encoding": "gzip, br"})
    assert head.headers["content-encoding"] == "br"
    assert head.headers["etag"] != gzip_etag
    assert head.content == b""

    identity = client.get(path, headers={"Accept-Encoding": "identity", "If-None-Match": gzip_etag})
    assert identity.status_code == 200
    assert identity.content == original
    assert identity.headers["vary"] == "Accept-Encoding"
    assert "content-encoding" not in identity.headers
    cached = client.get(path, headers={"Accept-Encoding": "gzip", "If-None-Match": gzip_etag})
    assert cached.status_code == 304
    assert cached.headers["vary"] == "Accept-Encoding"

    assert client.get(path + ".gz").status_code == 404
    assert client.get("/").headers["cache-control"] == "no-cache"
