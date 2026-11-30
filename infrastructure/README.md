# infrastructure

Local development and cloud deployment definitions. Empty during the foundation phase.

Planned contents:

- `compose/`: Docker Compose for PostgreSQL with pgvector, Redis, MinIO (S3-compatible), optional Langfuse and an OpenTelemetry collector. Milestone M1.
- `docker/`: Dockerfiles for `web`, and for `api` and `worker` (same image, different command). Milestone M1.
- `terraform/`: Cloud Run services, Cloud SQL, Cloud Storage, Secret Manager, Artifact Registry, IAM, networking. Milestone M10. IaC tool choice is tracked in the roadmap's open decisions.

Design reference: `docs/architecture/deployment.md`. Nothing here is deployed without explicit instruction.
