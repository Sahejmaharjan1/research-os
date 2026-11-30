# Observability

Status: proposed. Tools: OpenTelemetry for system telemetry, Langfuse for LLM telemetry.

## Goals

- Diagnose a failed or low-quality run from its trace alone.
- Attribute latency and cost per node, model, and workspace.
- Detect retrieval and verification regressions in production.
- Never leak document content or secrets into telemetry.

## Signals

| Signal | Tool | Content |
|---|---|---|
| Traces | OpenTelemetry (OTLP to a collector) | HTTP requests, DB queries, Celery tasks, retrieval stages, graph nodes, fetches |
| Metrics | OpenTelemetry | Request rates and latency, queue depth and age, ingestion duration per stage, run duration and outcome, token and cost counters, retrieval stage latencies, verification outcomes |
| Logs | Structured JSON to stdout, collected by the platform | Events with ids; no content |
| LLM traces | Langfuse | Prompts, outputs, token usage, cost, latency, scores, grouped by session |

## Correlation

- `request_id` generated or accepted at the edge, propagated in logs and spans.
- `trace_id` from OpenTelemetry propagated into Celery message headers so worker spans join the API trace.
- Every run has `run_id`; it is the Langfuse session id and a span attribute on all graph work. `research_runs.langfuse_trace_id` stores the link.
- Standard attributes on spans and logs: `workspace_id`, `user_id` (hashed in external telemetry if required), `run_id`, `node`, `prompt_version`, `provider`, `model`, `embedding_model_id`.

## Implemented in the application foundation

- API logs are JSON lines on stdout built with the standard library. Each line carries `timestamp`, `level`, `logger`, `event`, `service`, `environment`, the bound context (`request_id`, later `workspace_id` and `run_id`) and event-specific ids.
- A request-context middleware accepts `X-Request-ID` only when it matches `[A-Za-z0-9._-]{8,64}`, otherwise generates one, returns it in the response header and in problem details, and logs one `request.completed` line per request with method, path without query string, status and duration.
- Extra log fields whose names contain `password`, `secret`, `token`, `authorization`, `api_key`, `cookie` or `signature` are redacted.
- Readiness failures log the dependency name and the exception class, never the exception message.
- OpenTelemetry, Langfuse and Celery propagation are not implemented yet.

## Instrumentation points

- FastAPI, SQLAlchemy, Redis and Celery through OpenTelemetry instrumentation libraries, kept to what is needed.
- `LLMProvider` adapter wrapper records every call (role, provider, model, tokens, latency, cost, retries, error class). It is the single place LLM telemetry is emitted, which also feeds `run_steps` and Langfuse.
- Retrieval records per-stage latency, candidate counts and the top score of each stage.
- Verification records counts by verdict and short-circuit reasons.
- Fetcher records host, status, bytes, duration and policy rejections (no URL query strings in metrics labels).

## Content capture policy

- Default: Langfuse stores metadata (ids, token counts, timings, prompt version) but **not** prompt or completion content (`LANGFUSE_CAPTURE_CONTENT=false`).
- A workspace-level or environment-level opt-in enables content capture for debugging. It must be disabled by default in production and documented in the privacy notice.
- Redaction layer removes API keys, bearer tokens, signed URL query strings and email addresses from any captured text.
- Logs never contain document text, prompts, completions or tokens.

## Dashboards and alerts (planned)

| Dashboard | Highlights |
|---|---|
| API | p50 and p95 latency, error rate, rate-limit hits |
| Ingestion | Queue depth and age, stage durations, failure codes |
| Research runs | Duration, outcome distribution, cost per run, budget exhaustion rate |
| Retrieval | Stage latency, empty-result rate, reranker fallback rate |
| Verification | Verdict distribution, unsupported rate, verifier error rate |
| Cost | Tokens and USD per provider, model, workspace |

Alerts: error rate and latency SLO burn, queue age beyond threshold, ingestion failure spike, provider error rate, cost per hour anomaly, authorization-denial spikes (possible probing).

## Sampling and retention

Head sampling at 100 percent in development, a configurable ratio in production with tail-based sampling for errors if the collector supports it. Retain traces for a bounded period; align with the `run_events` retention policy.

## Evaluation link

Production traces help build evaluation datasets: failed or low-rated runs can be exported (with consent and redaction) into `evaluation/datasets`.

## Open decisions

- Langfuse hosting (managed versus self-hosted on GCP) and its data residency implications.
- Collector deployment (sidecar versus Cloud Run service versus managed Google Cloud Trace exporter).
- Whether user ids are pseudonymized in external telemetry.
