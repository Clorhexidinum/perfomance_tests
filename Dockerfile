# syntax=docker/dockerfile:1.7
FROM python:3.12-slim-bookworm

# Pinned uv binary; keep in sync with the uv version that produced uv.lock.
COPY --from=ghcr.io/astral-sh/uv:0.8.4 /uv /uvx /bin/

ENV PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0 \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# Dependencies first: this layer stays cached until pyproject.toml or uv.lock change.
# --locked fails the build if the lock file is out of date instead of silently re-resolving.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-install-project --no-dev

# Application code, filtered by .dockerignore (no host .venv, no .env, no caches).
# Protobuf stubs are committed, so the image needs no code generation step.
RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --no-create-home app
COPY --chown=app:app . /app
RUN mkdir -p /app/reports && chown app:app /app/reports

USER app
EXPOSE 8089 5557

# Commands are supplied by docker-compose / CI, e.g.
#   locust -f scenarios/http/smoke/scenario.py --config profiles/smoke.conf --headless
#   uvicorn mock_service.http_app:app --host 0.0.0.0 --port 8000
#   python -m mock_service.grpc_server
CMD ["locust", "--help"]
