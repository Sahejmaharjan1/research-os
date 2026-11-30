# Architecture Diagrams

All diagrams are Mermaid and render on GitHub. They describe the proposed design; components are not yet implemented.

## 1. System context

```mermaid
flowchart LR
    User["Researcher"]
    IdP["Identity provider"]
    Web["Web app (Next.js)"]
    Api["API (FastAPI)"]
    Worker["Worker (Celery)"]
    LLM["LLM providers: OpenAI, Anthropic, Gemini"]
    Internet["External web pages"]
    Langfuse["Langfuse"]
    Otel["OpenTelemetry collector"]

    User --> Web
    Web --> IdP
    Web --> Api
    Api --> Worker
    Worker --> LLM
    Worker --> Internet
    Api --> Langfuse
    Worker --> Langfuse
    Api --> Otel
    Worker --> Otel
```

## 2. Containers and data stores

```mermaid
flowchart TB
    subgraph Client
        Browser["Browser"]
    end
    subgraph CloudRun["Cloud Run"]
        Web["web: Next.js"]
        Api["api: FastAPI"]
        Worker["worker: Celery"]
    end
    subgraph Data["Data services"]
        Pg[("PostgreSQL + pgvector")]
        Redis[("Redis")]
        Store[("Object storage")]
    end

    Browser --> Web
    Browser -->|"HTTPS, bearer token"| Api
    Browser -->|"signed URLs"| Store
    Web --> Api
    Api --> Pg
    Api --> Redis
    Api -->|"issue signed URLs"| Store
    Worker --> Pg
    Worker --> Redis
    Worker --> Store
```

## 3. Backend modules and allowed dependencies

```mermaid
flowchart TB
    Research["research"]
    Agents["agents"]
    Retrieval["retrieval"]
    Citations["citations"]
    Reports["reports"]
    Memory["memory"]
    Web["web"]
    Ingestion["ingestion"]
    Documents["documents"]
    Workspaces["workspaces"]
    Identity["identity"]
    LLM["llm"]
    Core["core"]

    Research --> Agents
    Research --> Reports
    Agents --> Retrieval
    Agents --> Citations
    Agents --> Memory
    Agents --> Web
    Agents --> LLM
    Reports --> Citations
    Retrieval --> LLM
    Ingestion --> Documents
    Ingestion --> LLM
    Web --> Documents
    Web --> Ingestion
    Documents --> Workspaces
    Workspaces --> Identity
    Citations --> LLM
    Memory --> LLM
    Research --> Core
    Documents --> Core
    Identity --> Core
```

## 4. Document ingestion sequence

```mermaid
sequenceDiagram
    participant C as Client
    participant A as API
    participant S as Object storage
    participant Q as Redis queue
    participant W as Worker
    participant P as PostgreSQL

    C->>A: Create document (workspace scoped)
    A->>P: Insert document, status awaiting_upload
    A-->>C: Signed upload URL
    C->>S: PUT file
    C->>A: Complete upload
    A->>S: Verify object exists
    A->>P: Status queued
    A->>Q: Enqueue ingest(document_id, workspace_id)
    Q->>W: Deliver task
    W->>P: Verify document and workspace
    W->>S: Read original bytes
    W->>W: Validate type, extract, normalize, chunk
    W->>W: Embed chunks
    W->>P: Store chunks, tsvector, embeddings
    W->>P: Status ready
```

## 5. Research workflow graph

```mermaid
flowchart TB
    Start(["Run created"]) --> Plan["Planner: decompose question"]
    Plan --> Approve{"Plan approval required?"}
    Approve -->|"yes"| Wait["Interrupt: user approves plan"]
    Approve -->|"no"| Fan["Fan out per sub-question"]
    Wait --> Fan
    Fan --> Retrieve["Retriever: hybrid search in workspace"]
    Retrieve --> Gap{"Evidence sufficient?"}
    Gap -->|"no and web allowed"| Web["Web researcher: fetch and import pages"]
    Web --> Retrieve
    Gap -->|"yes or web not allowed"| Extract["Extractor: draft claims with evidence handles"]
    Extract --> Synth["Synthesizer: merge and reconcile claims"]
    Synth --> Verify["Verifier: deterministic checks then entailment"]
    Verify --> Unverified{"Unverified claims and rounds remaining?"}
    Unverified -->|"yes"| Retrieve
    Unverified -->|"no"| Write["Writer: compose blocks from verified claims"]
    Write --> FinalCheck["Verifier: report-level pass"]
    FinalCheck --> Memory["Memory curator: propose items from verified claims"]
    Memory --> Done(["Run completed or partial"])
```

## 6. Hybrid retrieval pipeline

```mermaid
flowchart LR
    Q["Question or sub-question"] --> Rewrite["Optional query rewrite"]
    Rewrite --> Dense["Dense search: pgvector top-k"]
    Q --> Sparse["Sparse search: PostgreSQL full-text top-k"]
    Dense --> Fuse["Reciprocal rank fusion"]
    Sparse --> Fuse
    Fuse --> Rerank["Reranker: top 50 to top 10"]
    Rerank --> Dedupe["Dedupe and neighbor expansion"]
    Dedupe --> Assemble["Context assembly with evidence handles"]
```

## 7. Citation verification

```mermaid
flowchart TB
    Claims["Draft claims with evidence handles"] --> Resolve["Resolve handles to chunk records"]
    Resolve --> Scope{"Chunk exists and in workspace?"}
    Scope -->|"no"| Reject["Mark unsupported"]
    Scope -->|"yes"| Quote{"Quote is substring of chunk?"}
    Quote -->|"no"| Reject
    Quote -->|"yes"| Facts{"Numbers and entities present?"}
    Facts -->|"no"| Downgrade["Mark partially supported or unsupported"]
    Facts -->|"yes"| Judge["Verifier model judges entailment"]
    Judge --> Verdict{"Verdict"}
    Verdict -->|"supported"| Accept["Verified evidence record"]
    Verdict -->|"partial or not enough info"| Downgrade
    Verdict -->|"contradicted"| Contra["Record contradiction and surface"]
```

## 8. Run streaming

```mermaid
sequenceDiagram
    participant UI as Web UI
    participant A as API
    participant P as PostgreSQL
    participant W as Worker

    UI->>A: POST create run
    A->>P: Insert run queued
    A-->>UI: 202 run_id
    W->>P: Append run_events as nodes execute
    UI->>A: GET events (Authorization header)
    A->>P: Read events after Last-Event-ID
    A-->>UI: Stream events
    UI-xA: Connection drops
    UI->>A: GET events with Last-Event-ID
    A-->>UI: Missed events then live tail
```

## 9. Authorization flow

```mermaid
sequenceDiagram
    participant C as Client
    participant A as API
    participant P as PostgreSQL

    C->>A: Request with bearer token and workspace_id in path
    A->>A: Validate signature, issuer, audience, expiry
    A->>P: Load user and membership for workspace_id
    alt not a member
        A-->>C: 404 not found
    else member without required role
        A-->>C: 403 forbidden
    else allowed
        A->>A: Build WorkspaceContext
        A->>P: Queries scoped by workspace_id
        A-->>C: Response
    end
```

## 10. Deployment on Google Cloud

```mermaid
flowchart TB
    Internet["Internet"] --> LB["HTTPS load balancer and Cloud Armor"]
    LB --> Web["Cloud Run: web"]
    LB --> Api["Cloud Run: api"]
    Api --> Sql[("Cloud SQL for PostgreSQL")]
    Api --> Redis[("Memorystore for Redis")]
    Api --> Gcs[("Cloud Storage")]
    Worker["Cloud Run: worker"] --> Sql
    Worker --> Redis
    Worker --> Gcs
    Worker --> Providers["LLM providers over egress"]
    Api --> Secrets["Secret Manager"]
    Worker --> Secrets
    Ci["CI/CD"] --> Registry["Artifact Registry"]
    Registry --> Web
    Registry --> Api
    Registry --> Worker
```
