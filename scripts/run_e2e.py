"""Run Playwright against an isolated Turnix Admin instance."""

import os
import shutil
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from secrets import token_hex
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.error import URLError
from urllib.request import urlopen

import pymysql
import uvicorn
from pymysql.constants import CLIENT
from sqlalchemy.engine import URL
from turnix_admin.app import create_app
from turnix_admin.config import Settings

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"
FIXTURES = ROOT / "backend" / "tests"
DATABASE = "turnix_admin_test"
USERNAME = "e2e-admin"
HOST = "127.0.0.1"


def executable(name: str) -> str:
    if path := shutil.which(name):
        return path
    raise RuntimeError(f"Install {name} and add it to PATH to run the E2E tests.")


def open_root(process: subprocess.Popen[bytes], **options):
    deadline = time.monotonic() + 30
    while process.poll() is None:
        try:
            return pymysql.connect(
                user="root",
                autocommit=True,
                client_flag=CLIENT.MULTI_STATEMENTS,
                connect_timeout=1,
                **options,
            )
        except pymysql.OperationalError as error:
            if time.monotonic() >= deadline:
                raise RuntimeError("The temporary MariaDB did not become ready.") from error
            time.sleep(0.2)
    raise RuntimeError("The temporary MariaDB stopped during startup.")


def seed_database(connection, password: str) -> None:
    with connection.cursor() as cursor:
        cursor.execute(f"CREATE DATABASE {DATABASE}")
        cursor.execute("CREATE USER 'ci_app'@%s IDENTIFIED BY %s", ("%", password))
        cursor.execute(f"USE {DATABASE}")
        for filename in ("schema.sql", "seed.sql", "grants.sql"):
            cursor.execute((FIXTURES / filename).read_text(encoding="utf-8"))
            while cursor.nextset():
                pass


@contextmanager
def temporary_database(directory: Path):
    data = directory / "data"
    init = executable("mariadb-install-db")
    server = executable("mariadbd")
    password = token_hex(24)
    if os.name == "nt":
        with socket.socket() as listener:
            listener.bind((HOST, 0))
            port = listener.getsockname()[1]
        root_password = token_hex(24)
        initialize = [init, f"--datadir={data}", f"--password={root_password}"]
        bind = [f"--bind-address={HOST}", f"--port={port}"]
        root_options = {"host": HOST, "port": port, "password": root_password}
        url = URL.create("mysql+pymysql", "ci_app", password, HOST, port, DATABASE)
    else:
        db_socket = str(directory / "db.sock")
        initialize = [
            init,
            "--no-defaults",
            f"--datadir={data}",
            "--auth-root-authentication-method=normal",
            "--skip-test-db",
        ]
        bind = ["--skip-networking", f"--socket={db_socket}"]
        root_options = {"unix_socket": db_socket}
        url = URL.create(
            "mysql+pymysql",
            "ci_app",
            password,
            database=DATABASE,
            query={"unix_socket": db_socket},
        )
    result = subprocess.run(initialize, capture_output=True, check=False)
    if result.returncode:
        raise RuntimeError("Could not initialize the temporary MariaDB.")
    log = directory / "mariadb.log"
    command = [server, "--no-defaults", f"--datadir={data}", f"--log-error={log}", *bind]
    with subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as process:
        try:
            with open_root(process, **root_options) as connection:
                seed_database(connection, password)
            yield url
        finally:
            if process.poll() is None:
                try:
                    with (
                        open_root(process, **root_options) as connection,
                        connection.cursor() as cursor,
                    ):
                        cursor.execute("SHUTDOWN")
                except pymysql.MySQLError, RuntimeError:
                    process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


@contextmanager
def temporary_admin(url: URL):
    password = token_hex(24)
    settings = Settings(USERNAME, password, url)
    app = create_app(settings, FRONTEND / "dist")
    server = uvicorn.Server(uvicorn.Config(app, access_log=False, log_level="warning"))
    with socket.socket() as listener:
        listener.bind((HOST, 0))
        endpoint = f"http://{HOST}:{listener.getsockname()[1]}"
        thread = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 15
            while thread.is_alive() and not server.started and time.monotonic() < deadline:
                time.sleep(0.05)
            try:
                with urlopen(f"{endpoint}/health/ready", timeout=2):
                    pass
            except (URLError, TimeoutError) as error:
                raise RuntimeError(
                    f"The temporary Turnix Admin did not become ready: {error}"
                ) from error
            yield {
                **os.environ,
                "TURNIX_ADMIN_E2E_URL": endpoint,
                "TURNIX_ADMIN_E2E_USERNAME": USERNAME,
                "TURNIX_ADMIN_E2E_PASSWORD": password,
            }
        finally:
            server.should_exit = True
            thread.join(timeout=10)


def main() -> int:
    node = executable("node")
    npm = executable("npm.cmd" if os.name == "nt" else "npm")
    playwright = [node, str(FRONTEND / "node_modules" / "@playwright" / "test" / "cli.js")]
    subprocess.run([*playwright, "install", "chromium"], cwd=FRONTEND, check=True)
    subprocess.run([npm, "run", "build"], cwd=FRONTEND, check=True)
    with (
        TemporaryDirectory(prefix="turnix-e2e-") as workdir,
        temporary_database(Path(workdir)) as url,
        temporary_admin(url) as env,
    ):
        return subprocess.run(
            [*playwright, "test", *sys.argv[1:]],
            cwd=FRONTEND,
            env=env,
            check=False,
        ).returncode


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130) from None
    except subprocess.CalledProcessError as error:
        raise SystemExit(error.returncode) from None
    except RuntimeError as error:
        raise SystemExit(str(error)) from None
