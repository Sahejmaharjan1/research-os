FROM python:3.12-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:0.9.24 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

COPY apps/api/pyproject.toml apps/api/uv.lock apps/api/README.md ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project

COPY apps/api/src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-editable


FROM python:3.12-slim AS runtime

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN groupadd --system --gid 10001 researchos \
    && useradd --system --uid 10001 --gid researchos --no-create-home researchos

WORKDIR /app

COPY --from=builder --chown=researchos:researchos /app/.venv ./.venv
COPY --chown=researchos:researchos apps/api/alembic.ini ./alembic.ini
COPY --chown=researchos:researchos apps/api/alembic ./alembic

USER researchos

EXPOSE 8000

CMD ["uvicorn", "researchos.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
