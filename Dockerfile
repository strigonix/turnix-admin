FROM node:24.14.0-bookworm-slim AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build && test -s dist/index.html && test -s dist/index.html.br && test -s dist/index.html.gz

FROM ghcr.io/astral-sh/uv:0.13.7 AS uv
FROM python:3.15.2-slim AS build
COPY --from=uv /uv /bin/uv
WORKDIR /app
ENV UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY backend/src ./src
RUN uv sync --locked --no-dev --no-editable

FROM python:3.15.2-slim
LABEL org.opencontainers.image.title="Turnix Admin"
WORKDIR /app
RUN useradd --system --no-create-home --uid 10001 turnix-admin
COPY --from=build /app/.venv /app/.venv
COPY LICENSE /app/LICENSE
COPY --from=frontend /frontend/dist /app/frontend/dist
USER turnix-admin
EXPOSE 8010
ENTRYPOINT ["/app/.venv/bin/turnix-admin"]
CMD ["--static-dir", "/app/frontend/dist"]
