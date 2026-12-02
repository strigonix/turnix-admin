# Turnix Admin

<p align="center">
  <a href="https://github.com/strigonix/turnix-admin/tags"><img src="https://img.shields.io/github/v/tag/strigonix/turnix-admin?sort=date&amp;label=version&amp;logo=github" alt="Version"></a>
  <a href="https://github.com/strigonix/turnix-admin/actions/workflows/ci.yaml"><img src="https://github.com/strigonix/turnix-admin/actions/workflows/ci.yaml/badge.svg?event=pull_request" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-CC%20BY--NC--SA%204.0-176349" alt="License: CC BY-NC-SA 4.0"></a>
  <a href="https://github.com/orgs/strigonix/packages/container/package/turnix-admin"><img src="https://img.shields.io/badge/Docker-GHCR-2496ED?logo=docker&amp;logoColor=white" alt="Docker: ghcr.io/strigonix/turnix-admin"></a>
  <a href="https://turnix.codigojose.com"><img src="https://img.shields.io/badge/website-Turnix-176349" alt="Turnix website"></a>
</p>

[Leer en castellano](README.es.md)

Turnix Admin is a local console for managing Turnix API tokens and inspecting BOE ingestion failures. FastAPI serves the private API and can serve the built Svelte frontend from the same origin. The interface uses components from the [Flowbite Svelte Admin Dashboard](https://github.com/themesberg/flowbite-svelte-admin-dashboard).

## Quick start

Prerequisites are Python 3.15.2 or a later 3.15 patch, [uv](https://docs.astral.sh/uv/), Node.js 24, npm, and a Turnix MariaDB schema at revision `0007_production` or later. For native installations, run `turnix --env-file .env.migrate migrate` from the Turnix checkout before starting Admin. Docker Compose applies pending migrations automatically. This works with an existing schema and preserves previous failure records.

From `turnix-admin/`, copy the example and fill in the administrator password and database connection settings.

```sh
cp .env.example .env
chmod 600 .env
(cd frontend && npm ci && npm run build)
cd backend
uv sync --locked --python 3.15
uv run --locked turnix-admin --env-file ../.env --static-dir ../frontend/dist
```

Open [Turnix Admin on localhost](http://127.0.0.1:8010/) and sign in with the username and password from `.env`. Choose **Tokens de API** to list, issue, or revoke tokens. Copy the new secret before closing its dialog. Revocation takes effect in the public API as soon as the change is committed. The latest activity column reflects what Turnix records. Owner tokens can have no recorded activity.

Choose **Fallos del BOE** to filter the stored failures and open a full record. The results use Europe/Madrid. The failure interval uses the browser's time zone and includes both boundary minutes. The publication day is the official BOE calendar date. Phase and BOE ID use exact matching, and the reason is a case-insensitive substring. The server combines filters, computes the total, and orders ties by record ID. Page sizes are 25, 50, and 100.

## Configuration

The backend takes these settings from the file passed to `--env-file`. Exported variables take precedence. Keep environment files private. Single quote dotenv values that contain punctuation or leading or trailing spaces.

| Variable | Meaning |
| --- | --- |
| `TURNIX_ADMIN_USERNAME`, `TURNIX_ADMIN_PASSWORD` | Credentials for the single administrator account. |
| `TURNIX_ADMIN_DB_HOST`, `TURNIX_ADMIN_DB_PORT` | MariaDB address and port. The default port is 3306. |
| `TURNIX_ADMIN_DB_NAME` | Existing Turnix schema. |
| `TURNIX_ADMIN_DB_USER`, `TURNIX_ADMIN_DB_PASSWORD` | MariaDB credentials for the administration backend. |
| `TURNIX_ADMIN_HOST`, `TURNIX_ADMIN_PORT` | HTTP bind address and port. Defaults are 127.0.0.1 and 8010. |
| `TURNIX_ADMIN_SECURE_COOKIE` | Set to `true` when clients connect through a private HTTPS reverse proxy. The default is `false` for local HTTP. |

Keep the backend on loopback when using a reverse proxy on the same host. Use a single backend process. Sign-in creates an opaque HTTP-only session cookie, valid for up to eight hours and invalidated by sign-out or a server restart. Use a dedicated administrator password.

### MariaDB privileges

For production, create a dedicated account in MariaDB and grant the following privileges. Adjust the schema and the account host to match the deployment. Use `127.0.0.1` for the account host when the backend reaches MariaDB over TCP on that address.

```sql
GRANT SELECT (id, label, role, created_at_utc, revoked_at_utc, latest_request_utc),
      INSERT (label, role, created_at_utc, token_sha256),
      UPDATE (revoked_at_utc)
ON turnix.api_tokens TO 'turnix_admin'@'127.0.0.1';

GRANT SELECT, UPDATE (resolved_at_utc, resolution_note)
ON turnix.boe_update_failures TO 'turnix_admin'@'127.0.0.1';

GRANT SELECT ON turnix.turnix_schema TO 'turnix_admin'@'127.0.0.1';
GRANT SELECT ON turnix.turnix_operations TO 'turnix_admin'@'127.0.0.1';
```

Use `TURNIX_ADMIN_PASSWORD_FILE` and `TURNIX_ADMIN_DB_PASSWORD_FILE` to
load passwords from mounted secrets. Supply either the value or its file
for each password. `/health/live` indicates that the process is responding
and `/health/ready` checks the database schema. Expose both only inside the
deployment network.

## BOE failure resolution

The failure list defaults to pending records. Select Resolved or All to inspect the history. Open a pending record and mark it as resolved with an optional note of up to 1,000 characters. The backend records the UTC time and preserves the original failure and the first resolution. The UI displays timestamps in Europe/Madrid.

## Docker and deployment

Build the image from this checkout with `docker build -t turnix-admin:local .`.
Use [turnix-compose](https://github.com/strigonix/turnix-compose) to deploy the
published image `ghcr.io/strigonix/turnix-admin:<version>` with MariaDB and
Turnix. Compose loads a populated copy of `.env.example` named
`.env.turnix-admin`. Set the container values described in the template and
access Admin through a private HTTPS reverse proxy.

The Docker build runs Vite and copies its `dist` into `/app/frontend/dist`.
Vite minifies JavaScript and CSS and generates Brotli and gzip variants for
compressible assets. The app selects the HTTP representation from
`Accept-Encoding`, keeps fingerprinted files in the browser cache and
revalidates the HTML entry point.

## Development

The [generated reference](https://strigonix.github.io/turnix-admin/) contains
the backend Sphinx and frontend TypeDoc documentation.

Run the backend command without `--static-dir` to serve the API only. In a second terminal, run `npm run dev` from `frontend/`. The frontend includes its brand assets in `frontend/src/brand/`. Vite proxies `/api/` to the backend on port 8010. Set `TURNIX_ADMIN_DEV_API` before starting Vite if the backend uses another local port.

| Location | Command | Purpose |
| --- | --- | --- |
| `backend/` | `uv run --locked ruff check` and `uv run --locked ruff format --check` | Lint and format checks |
| `backend/` | `uv run --locked mypy src` | Python type checks |
| `backend/` | `uv run --locked pytest` | Unit and API tests, plus MariaDB tests when configured |
| `backend/` | `uv run --locked sphinx-build -W -b html docs docs/_build` | Generate backend reference |
| `frontend/` | `npm run lint` and `npm run check` | Frontend lint, formatting, and type checks |
| `frontend/` | `npm test` | Frontend unit tests |
| `frontend/` | `npm run docs` | Generate TypeScript reference |
| `frontend/` | `npm run build` | Build the frontend served by FastAPI |

### MariaDB and Playwright tests

Use a disposable schema named `turnix_admin_test`. Apply the Turnix migrations to it, then clear any preloaded failures in the disposable schema and run `backend/tests/seed.sql` once as the test database owner. Grant the restricted permissions above on that schema to a test account. Set `TURNIX_ADMIN_TEST_DB_URL` to its SQLAlchemy URL (`mysql+pymysql://…/turnix_admin_test`) and run `uv run --locked pytest` in `backend/`.

Run the frontend E2E suite from the repository root after installing the
frontend dependencies. MariaDB server binaries and `uv` must be on PATH.

```bash
npm --prefix frontend run test:e2e
```

The command installs Chromium if needed, builds the frontend, starts Admin
with a fresh MariaDB and temporary credentials, and removes that setup on
exit. Pass Playwright options after `--`, for example
`npm --prefix frontend run test:e2e -- --headed --grep "resolves a failure"`.

Open `frontend/playwright-report/index.html` to review the latest run.
GitHub Actions attaches the report as the `playwright-report` artifact. The
report from the published release is also linked from GitHub Pages.

## Architecture

Svelte sends same-origin requests to FastAPI. The backend owns authentication, request validation, and MariaDB transactions. The `turnix_admin.database` module reads failure records, writes resolution metadata and manages token metadata and SHA-256 digests. It uses parameterized queries and receives UTC timestamps from MariaDB. Time zone conversion for display happens in the frontend. The public Turnix application owns schema migrations and writes BOE failure records.

| Private endpoint | Purpose |
| --- | --- |
| `POST`, `GET`, `DELETE /api/session` | Start, check, and end the administrator session |
| `GET`, `POST /api/tokens` | List token metadata and issue a token |
| `POST /api/tokens/{id}/revoke` | Revoke a token |
| `GET /api/operations` | Read progress from the shared operation ledger |
| `GET /api/failures` | Filter, sort, and paginate stored failures |
| `GET /api/failure-phases` | List recorded phases for the filter selector |
| `POST /api/failures/{id}/resolve` | Mark a failure as resolved with an optional note |

To preview the exact GitHub Pages layout after installing both sets of
dependencies, run `python3 scripts/build_docs.py build/pages` from the repository
root. On Windows, use `py -3.15 scripts/build_docs.py build/pages`. Open
`build/pages/index.html` to choose between the backend and frontend
references.


## Branches and pull requests

- Open `feature/**` pull requests against `development` and merge with squash.
- For a release, run **Prepare release promotion** on `main`. The GitHub App
  dates the changelog in UTC and opens a `release/<version>` pull request
  against `main`. Merge it with a merge commit. The publishing workflow
  creates the tag and publishes the image and documentation. The App deletes
  the merged release branch.
- Open critical `hotfix/**` pull requests from this repository against `main`
  and merge with squash. If needed, bring the fix to `development` through a
  `feature/**` pull request.
- CI requires CodeQL and at least 80% line coverage separately for the backend
  and frontend. The code owner approves the current head of pull requests
  opened by other contributors. The owner's own pull requests pass that check
  automatically. Merge from GitHub after the required checks pass.

## License

Original project material is licensed under [CC BY-NC-SA 4.0 International](LICENSE).
Third-party dependencies retain their respective licenses.
