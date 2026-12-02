from pathlib import Path

import pytest

from turnix_admin.config import Settings


def test_loads_database_credentials_without_url_escaping(tmp_path: Path, monkeypatch):
    for name in (
        "USERNAME",
        "PASSWORD",
        "DB_USER",
        "DB_PASSWORD",
        "DB_HOST",
        "DB_NAME",
        "DB_PORT",
        "HOST",
        "PORT",
        "SECURE_COOKIE",
    ):
        monkeypatch.delenv(f"TURNIX_ADMIN_{name}", raising=False)
    env_file = tmp_path / ".env"
    password = "a@/#${NO_SUBSTITUTION}"
    env_file.write_text(
        "TURNIX_ADMIN_USERNAME=admin\n"
        "TURNIX_ADMIN_PASSWORD=admin-password\n"
        "TURNIX_ADMIN_DB_USER=turnix\n"
        f"TURNIX_ADMIN_DB_PASSWORD='{password}'\n"
        "TURNIX_ADMIN_DB_HOST=127.0.0.1\n"
        "TURNIX_ADMIN_DB_NAME=turnix\n"
        "TURNIX_ADMIN_DB_PORT=3307\n"
    )
    settings = Settings.load(env_file)
    assert settings.database_url.password == password
    assert settings.database_url.port == 3307
    assert "admin-password" not in repr(settings)
    assert password not in repr(settings)

    monkeypatch.setenv("TURNIX_ADMIN_HOST", "0.0.0.0")
    with pytest.raises(ValueError, match="requires secure cookies"):
        Settings.load(env_file)
