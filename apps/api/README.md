# apps/api

FastAPI modular monolith plus Celery worker entrypoints and Alembic migrations. Not yet scaffolded; scheduled for milestone M1.

Planned layout:

```
src/researchos/
  core/            settings, db, errors, logging, telemetry, auth dependencies
  modules/
    identity/  workspaces/  documents/  ingestion/  retrieval/
    llm/  agents/  research/  citations/  reports/  memory/  web/
  workers/         Celery app and thin task definitions
alembic/
tests/{unit,integration,contract,agents,security}
```

Each module: `router.py`, `schemas.py`, `service.py`, `repository.py`, `models.py`. Modules interact through service interfaces only.

Rules: `.cursor/rules/backend.mdc`, `.cursor/rules/ai-agents.mdc`. Skills: `fastapi-backend`, `security`, `testing`, plus domain skills.
