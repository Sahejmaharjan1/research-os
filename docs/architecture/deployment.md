# Deployment

Status: proposed, implemented in milestone M10 (local environment in M1). Nothing is deployed during the foundation phase. Diagram: [diagrams.md](diagrams.md) section 10.

## Environments

| Environment | Purpose | Infrastructure |
|---|---|---|
| `local` | Development | Docker Compose: PostgreSQL with pgvector, Redis, MinIO, optional Langfuse and OTel collector; `web`, `api`, `worker` run on the host or in containers |
| `staging` | Integration and evaluation | Same topology as production, smaller sizing, separate project |
| `production` | Users | Google Cloud, separate project, deletion protection on data services |

## Google Cloud topology

| Component | Service | Notes |
|---|---|---|
| `web` | Cloud Run | Public through the load balancer |
| `api` | Cloud Run | Public; authentication in the app; request timeout set for SSE (see below) |
| `worker` | Cloud Run (see worker options) | Not publicly reachable |
| PostgreSQL | Cloud SQL for PostgreSQL | pgvector extension enabled; private IP; automated backups and point-in-time recovery; HA in production |
| Redis | Memorystore for Redis | Needs VPC connectivity from Cloud Run (Direct VPC egress or connector) |
| Object storage | Cloud Storage | Uniform bucket-level access, no public access, lifecycle rules for orphan uploads, CORS limited to the web origin for signed uploads |
| Secrets | Secret Manager | Mounted as environment variables; no secrets in images |
| Images | Artifact Registry | Immutable tags by commit SHA |
| Edge | External HTTPS load balancer with Cloud Armor | WAF rules and rate limiting, TLS |
| Telemetry | Cloud Logging, Cloud Trace or OTLP collector, Langfuse | See [observability.md](observability.md) |

## The worker on Cloud Run: the main deployment risk

Celery workers consume from a broker and do not serve HTTP requests. Cloud Run services are designed around requests and may throttle CPU outside requests and scale to zero. Options:

| Option | Pros | Cons |
|---|---|---|
| Cloud Run worker pools (non-request workloads) | Designed for pull-based workers | Newer capability; verify availability, features and pricing at implementation time |
| Cloud Run service with instance-based billing (CPU always allocated), minimum instances at 1 or more | Works with Celery today; same platform | Pays for idle; autoscaling is request-oriented, so scaling on queue depth needs external tooling |
| Cloud Run jobs triggered per unit of work | Scale to zero, natural isolation | Poor fit for low-latency or frequent tasks; startup overhead per run |
| Cloud Tasks or Pub/Sub push to an HTTP task endpoint, replacing Celery for dispatch | Fits Cloud Run's request model, native retries, autoscaling | Departs from Celery; different retry and ordering semantics; changes the stated stack |
| GKE Autopilot for workers only | Mature for long-running consumers | Adds a second compute platform and operational burden |

Decision status: **open** (see ADR-0009). Recommended spike in M1 to avoid late surprises: run the Celery worker as an always-allocated-CPU Cloud Run service in staging and measure cost and scaling behavior. Whatever is chosen, the code keeps tasks thin and idempotent, so the dispatch mechanism stays replaceable.

## SSE on Cloud Run

Cloud Run request timeouts apply to long-lived streams (configurable up to 60 minutes). Clients must reconnect with `Last-Event-ID`, which the design already supports. Set the API's request timeout accordingly and send periodic keepalive events.

## Request size limits

Cloud Run limits request sizes, so file uploads use signed Cloud Storage URLs (see [ingestion.md](ingestion.md)).

## Networking and security

- Cloud SQL and Memorystore on private IPs. Cloud Run reaches them through VPC egress.
- Each service has its own service account with least privilege: `web` has none to data services; `api` can read and write the application bucket objects, issue signed URLs, and access the database; `worker` similarly with additional parse and fetch capabilities.
- Worker egress to the internet for fetching web pages and calling providers goes through a controlled NAT with firewall rules denying RFC1918, link-local and metadata ranges for the fetch path.
- Signed URL generation without service account keys uses IAM signing (`signBlob`) permissions on the service account.
- GCS and the S3 abstraction: the `ObjectStore` port has an S3-compatible adapter (MinIO locally). In production either a GCS-native adapter or GCS S3 interoperability with HMAC keys is used. Prefer a native adapter to avoid long-lived HMAC keys (open decision).

## Build and release

- One repository, three images: `web`, `api`, `worker` (the latter two share a base image and differ by command).
- CI: lint, types, tests, security scans, generated-type drift check, build images, push to Artifact Registry with commit SHA tags.
- CD: deploy to staging automatically from the main branch, run smoke tests and a small evaluation, then promote the same image digest to production on approval.
- Authentication from CI to Google Cloud via Workload Identity Federation, not stored keys.
- Database migrations run as a Cloud Run job before deploying a new API revision; migrations are backward compatible with the previous revision (expand then contract).
- Rollback: redeploy the previous image digest; migrations are forward-compatible by rule.
- Infrastructure as code: Terraform is the proposed tool (open decision, tracked in the roadmap).

## Configuration

Typed settings from environment variables as listed in `.env.example`. Non-secret configuration is in service definitions; secrets from Secret Manager. Differences between environments are configuration, never code branches.

## Scaling and capacity notes

- `api`: scales on concurrency; keep CPU headroom for SSE connections.
- `worker`: scale by queue depth and age; parsing on a separate queue with lower concurrency and higher memory.
- PostgreSQL: size for HNSW index memory; monitor index build time and recall as data grows.
- Provider rate limits: global concurrency limiter and backoff in the `llm` module; per-provider budgets.

## Backup and recovery

Cloud SQL automated backups plus PITR, periodic restore drills, Cloud Storage object versioning for originals, documented RPO and RTO targets to be set before launch.

## Cost controls

Per-run budgets, per-workspace quotas, provider spend alerts, minimum instances only where required, lifecycle rules for stale objects, retention windows for events and checkpoints.

## Open decisions

- Worker execution model (ADR-0009).
- Terraform versus alternatives.
- Region selection and data residency requirements.
- Langfuse hosting.
- GCS adapter approach.
