"""Command line entry point for the local service."""

import argparse
from pathlib import Path

import uvicorn

from turnix_admin.app import create_app
from turnix_admin.config import Settings
from turnix_admin.schema_compatibility import RUNTIME_LEVEL


def main() -> None:
    """Load configuration and run the single-process web server."""
    parser = argparse.ArgumentParser(description="Run the Turnix administration server.")
    parser.add_argument("--env-file", type=Path, help="Path to the backend environment file.")
    parser.add_argument("--static-dir", type=Path, help="Path to the built frontend.")
    parser.add_argument("--schema-level", action="version", version=str(RUNTIME_LEVEL))
    args = parser.parse_args()
    try:
        settings = Settings.load(args.env_file)
        if args.static_dir is not None and not (args.static_dir / "index.html").is_file():
            raise ValueError("The static directory must contain the built frontend.")
    except ValueError as error:
        parser.error(str(error))
    uvicorn.run(
        create_app(settings, args.static_dir),
        host=settings.host,
        port=settings.port,
        workers=1,
        access_log=False,
    )
