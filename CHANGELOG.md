# Changelog

## 0.7.1 — 2026-12-02

### Changed

- Publish the Turnix Admin changes from 0.7.0 after its release workflow stalled.

## 0.7.0 — 2026-12-02

### Added

- Added internal liveness and readiness endpoints, a schema compatibility
  check and support for passwords supplied through mounted secret files.
- Added an authenticated, read-only view of the shared operation ledger via
  the private API. The CLI reports the required schema level without
  connecting to MariaDB.
- Added resolution timestamps and optional notes for BOE failures. The default view shows pending failures, with filters for resolved records and the full history.
- Added CodeQL and an 80% line coverage gate for both backend and frontend,
  with MariaDB tests under restricted grants, Playwright flows and a container
  smoke check before release.
- Added a one-command local E2E runner that builds the frontend, starts Admin
  with a seeded disposable MariaDB and temporary credentials, and cleans up
  after Playwright exits. Both READMEs document the command and how to pass
  Playwright options.
- Added automatic HTML reports with a screenshot of the final state for each
  passing test and of the failure state for each failing test. GitHub Actions
  attaches the report to PR and release runs, and GitHub Pages links to the
  report generated for the published release.
- Added an E2E test for switching between Light, Dark and System, preserving
  the selection across reloads, and following the operating system preference.
- Added signed release promotion through the GitHub App, UTC changelog dating,
  code owner approval for the current PR head, and release branch cleanup
  after merging from GitHub.
- Added a standalone Docker image and a publication workflow for `main`
  that verifies the image, creates a version tag and publishes the image to
  GHCR. The shared deployment is documented in Turnix Compose.
- Added a GitHub Pages site with Sphinx and TypeDoc references, persistent
  System, Light and Dark themes, and a footer that stays visible while
  scrolling. Links open in a new tab.
- Added a Spanish README and a cross-platform Python script to generate the
  documentation locally.

### Changed

- Allow promotion of the initial `0.7.0` draft already on `main` when its
  release tag is absent. Promotion dates the existing notes and validates the
  full development snapshot before opening the release pull request.
- Compose waits for the Turnix migration to finish successfully before
  starting Admin. The Spanish README includes the database grants.
- Documented native and container settings in the Admin environment
  template. Compose loads its own copy, separate from Turnix and MariaDB.
- Made the checkout self-contained by bundling the updated TURnix brand assets.
  Adopted CC BY-NC-SA 4.0 International for original project material.
- Updated both READMEs with native and Docker instructions and badges for the
  latest Git tag, CI, license, GHCR image and public website.
- Docker builds the production frontend from source. Vite minifies JavaScript
  and CSS and generates Brotli and gzip variants for compressible files. The
  server negotiates the encoding, caches resources with hashed filenames and
  revalidates the HTML entry point.
- Read the backend and Sphinx version from the installed Python package
  metadata. Excluded local settings, virtual environments and generated files
  from the Docker context.

## 0.5.0

- Added local administrator sign-in and support for restricted MariaDB credentials.
- Added token listing, issuance with a one-time secret, and revocation.
- Added BOE failure inspection with combined filters, stable sorting, and server-side pagination.
