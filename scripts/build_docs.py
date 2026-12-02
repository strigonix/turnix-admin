"""Build the branded GitHub Pages site from the project checkout."""

import argparse
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
PAGES = ROOT / "docs" / "pages"
E2E_LINK = """<a class="card" href="e2e/index.html" target="_blank" rel="noopener noreferrer">
            <strong>End-to-end test report</strong>
            <span class="arrow" aria-hidden="true">↗</span>
            <span class="card-description">Playwright results for the published release.</span>
          </a>"""


def build(output: Path, e2e_report: Path | None = None) -> None:
    """Generate both references and copy the landing page and its brand assets."""
    if e2e_report is not None and not (e2e_report / "index.html").is_file():
        raise SystemExit("The Playwright report did not contain index.html.")
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as doctrees:
        subprocess.run(
            [
                "uv",
                "run",
                "--no-sync",
                "sphinx-build",
                "-W",
                "-b",
                "html",
                "-d",
                doctrees,
                "docs",
                str(output / "backend"),
            ],
            cwd=BACKEND,
            check=True,
        )
    subprocess.run(
        ["node", "node_modules/typedoc/bin/typedoc", "--out", str(output / "frontend")],
        cwd=FRONTEND,
        check=True,
    )
    shutil.copytree(PAGES, output, dirs_exist_ok=True)
    if e2e_report is not None:
        shutil.copytree(e2e_report, output / "e2e", dirs_exist_ok=True)
        landing = output / "index.html"
        contents = landing.read_text(encoding="utf-8")
        landing.write_text(contents.replace("<!-- e2e-report -->", E2E_LINK), encoding="utf-8")
    brand = output / "brand"
    brand.mkdir(exist_ok=True)
    for name in ("palette.css", "strigonix-icon.svg", "turnix-logo-sticker.svg"):
        shutil.copyfile(FRONTEND / "src" / "brand" / name, brand / name)

    for name in ("index.html", "backend/index.html", "frontend/index.html"):
        if not (output / name).is_file():
            raise SystemExit(f"Documentation build did not generate {name}.")


def main() -> None:
    """Read the output directory from the command line."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--e2e-report", type=Path, help="Include a generated Playwright report.")
    args = parser.parse_args()
    build(args.output.resolve(), args.e2e_report)


if __name__ == "__main__":
    main()
