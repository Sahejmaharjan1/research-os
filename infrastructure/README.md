# infrastructure

Local development definitions. Cloud deployment definitions are planned for milestone M10 and nothing here is deployed.

## Contents

- `compose/docker-compose.yml`: local stack.
- `docker/api.Dockerfile`: multi-stage API image (uv, non-root user). The same image runs the `migrate` job and the API; a worker will reuse it with another command.
- `docker/web.Dockerfile`: multi-stage web image using Next.js standalone output (pnpm workspace, non-root user).
- `terraform/`: planned (M10).

Build context for both Dockerfiles is the repository root; see `.dockerignore`.

## Compose services

| Service | Image | Health check | Notes |
|---|---|---|---|
| `postgres` | `pgvector/pgvector:pg16` | `pg_isready` | Volume `postgres_data`. Host port `POSTGRES_PORT` (default 5433) on `127.0.0.1`. |
| `redis` | `redis:7-alpine` | `redis-cli ping` | Volume `redis_data` (append-only). Host port `REDIS_PORT` on `127.0.0.1`. |
| `migrate` | `researchos-api:local` | exits 0 | Runs `alembic upgrade head` after PostgreSQL is healthy. |
| `api` | `researchos-api:local` | `GET /readyz` | Starts after `migrate` succeeds. |
| `web` | `researchos-web:local` | `GET /api/health` | Starts after the API is healthy. |

Configuration comes from the environment (`--env-file .env`). Credentials have no defaults in the compose file: it fails fast if `POSTGRES_USER`, `POSTGRES_PASSWORD` or `POSTGRES_DB` is missing. Container-to-container URLs (`postgres`, `redis`, `api`) are assembled in the compose file, so the `localhost` values in `.env` only apply to apps run on the host.

Commands are listed in the root `README.md`. Design reference: `docs/architecture/deployment.md`.
