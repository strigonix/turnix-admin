import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
from sqlalchemy.engine import URL

from turnix_admin import cli
from turnix_admin.config import Settings


def test_cli_checks_the_frontend_and_serves_the_admin(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    env_file = tmp_path / "admin.env"
    static_dir = tmp_path / "spa"
    load = Mock(return_value=Settings("admin", "test-password", URL.create("mysql+pymysql")))
    run = Mock()
    monkeypatch.setattr(cli.Settings, "load", load)
    monkeypatch.setattr(cli.uvicorn, "run", run)
    monkeypatch.setattr(
        sys, "argv", ["turnix-admin", "--env-file", str(env_file), "--static-dir", str(static_dir)]
    )

    with pytest.raises(SystemExit) as failure:
        cli.main()
    assert failure.value.code == 2
    assert "must contain the built frontend" in capsys.readouterr().err
    run.assert_not_called()

    static_dir.mkdir()
    (static_dir / "index.html").write_text("<p>Test SPA</p>")
    app = Mock()
    create_app = Mock(return_value=app)
    monkeypatch.setattr(cli, "create_app", create_app)
    cli.main()

    load.assert_called_with(env_file)
    settings = load.return_value
    create_app.assert_called_once_with(settings, static_dir)
    run.assert_called_once_with(
        app, host=settings.host, port=settings.port, workers=1, access_log=False
    )
