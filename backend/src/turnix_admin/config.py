"""Settings for the administration service."""

from dataclasses import dataclass, field
from os import environ, getenv
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import URL


def secret(key: str) -> str | None:
    """Read a secret value or its mounted file."""
    value, filename = getenv(key), getenv(key + "_FILE")
    if not filename:
        return value or None
    if value:
        raise ValueError(f"Set only one of {key} or {key}_FILE.")
    try:
        value = Path(filename).read_text(encoding="utf-8").rstrip("\r\n")
    except (OSError, UnicodeError) as error:
        raise ValueError(f"Cannot read {key}_FILE.") from error
    if not value:
        raise ValueError(f"{key}_FILE is empty.")
    return value


@dataclass(frozen=True, slots=True)
class Settings:
    """Backend configuration loaded from environment variables."""

    username: str
    password: str = field(repr=False)
    database_url: URL = field(repr=False)
    host: str = "127.0.0.1"
    port: int = 8010
    secure_cookie: bool = False

    @classmethod
    def load(cls, env_file: Path | None) -> Settings:
        """Read the chosen environment file, giving exported variables priority."""
        if env_file is not None:
            if not env_file.is_file():
                raise ValueError("The environment file could not be found.")
            load_dotenv(env_file, interpolate=False)

        def required(key: str) -> str:
            name = f"TURNIX_ADMIN_{key}"
            value = secret(name) if key in {"PASSWORD", "DB_PASSWORD"} else environ.get(name)
            if not value or not value.strip():
                raise ValueError(f"Set TURNIX_ADMIN_{key}.")
            return value

        def port(key: str, default: int) -> int:
            value = environ.get(f"TURNIX_ADMIN_{key}", str(default))
            if not value.isascii() or not value.isdecimal() or not 1 <= int(value) <= 65535:
                raise ValueError(f"Set TURNIX_ADMIN_{key} to a valid port.")
            return int(value)

        secure_cookie = environ.get("TURNIX_ADMIN_SECURE_COOKIE", "false").lower()
        if secure_cookie not in {"true", "false"}:
            raise ValueError("Set TURNIX_ADMIN_SECURE_COOKIE to true or false.")
        host = environ.get("TURNIX_ADMIN_HOST", "127.0.0.1")
        if host not in {"localhost", "127.0.0.1", "::1"} and secure_cookie != "true":
            raise ValueError("A non-loopback listener requires secure cookies and HTTPS.")
        return cls(
            username=required("USERNAME"),
            password=required("PASSWORD"),
            database_url=URL.create(
                "mysql+pymysql",
                username=required("DB_USER"),
                password=required("DB_PASSWORD"),
                host=required("DB_HOST"),
                port=port("DB_PORT", 3306),
                database=required("DB_NAME"),
                query={"charset": "utf8mb4"},
            ),
            host=host,
            port=port("PORT", 8010),
            secure_cookie=secure_cookie == "true",
        )
