# External Web Research

Status: proposed, scheduled for milestone M7. Skills: `document-ingestion`, `security`.

## Two entry points

1. **User import**: the user provides a URL; the API enqueues an import.
2. **Agent web research**: the `web_researcher` agent proposes URLs to fill evidence gaps during a run. Allowed only when the workspace has enabled web research, with per-run fetch budgets; otherwise the run interrupts for user approval of candidate URLs.

Both paths end the same way: the page is fetched by the `Fetcher`, extracted, stored as a snapshot, and ingested as a `document` of type `web`. From then on it is an ordinary workspace document, retrievable and citable like an upload, with `web_fetches` provenance.

## Discovery of URLs

The initial design does not include a general web search provider. Candidate URLs come from (a) the user, (b) links found in already imported documents, and (c) an optional search API adapter added later behind a `SearchProvider` port. Adding (c) is an open decision because it introduces a vendor, cost and a new untrusted-content channel.

## The Fetcher

The only component allowed to make outbound requests for user- or model-supplied URLs.

| Control | Requirement |
|---|---|
| Scheme | `http` and `https` only |
| Address validation | Resolve DNS; reject loopback, private, link-local, multicast, unspecified, and cloud metadata addresses for IPv4 and IPv6; validate again at connection time on the resolved IP to defeat DNS rebinding |
| Redirects | Maximum 3; every hop re-validated |
| Ports | Allowlist 80 and 443 by default |
| Size | Streamed with a hard byte cap; abort when exceeded |
| Time | Connect and total timeouts |
| Content types | Allowlist (`text/html`, `text/plain`, `application/pdf`); decide by content sniffing as well as header |
| Decompression | Cap decompressed size |
| Credentials | None forwarded; no cookies persisted |
| Identity | Fixed, honest user agent |
| Egress | Runs from the worker with network egress policy denying internal ranges at the network layer as a second control |
| Politeness | Respect `robots.txt` policy decision (open decision), per-host rate limits |
| JavaScript | Not executed. Pages requiring JavaScript rendering fail with a clear code; headless browsing is out of scope initially. |

## Extraction

- HTML: main-content extraction, remove scripts, styles, navigation and boilerplate, preserve headings, lists, tables and links as text. Output is plain text with structural markers, then follows the standard normalize and chunk pipeline.
- PDF: standard PDF parser path.
- Metadata stored: requested URL, final URL, HTTP status, content type, fetch time, content hash, extraction method and title.
- The raw response is stored as the snapshot (original bytes), immutable. Raw HTML is never rendered in the application.

## Handling of untrusted content

- Web text is untrusted. It goes into prompts only as labeled data.
- The agent that decides whether to fetch more URLs sees only titles, URLs and short bounded extracts, and cannot read or act on full-page instructions.
- URLs proposed by a model pass the same policy checks as user URLs plus domain policy (workspace allowlist or denylist) and fetch budgets.
- Links inside a fetched page are candidates, never auto-followed beyond configured depth (default: no auto-follow).
- Imported web content is cited via its snapshot, not the live URL.

## Re-fetching

Pages change. Re-fetch is an explicit user action creating a new `document_version` with a new fetch record. Evidence stays tied to the version it quoted.

## Legal and ethical notes

Respect site terms and `robots.txt` according to the chosen policy; avoid storing pages the user is not entitled to keep; allow deletion of snapshots. These policies are open decisions to settle before M7.

## Abuse controls

Per-user and per-workspace import rate limits, per-run fetch budgets, per-host concurrency limits, audit log entries for every import with actor and URL.

## Open decisions

- `robots.txt` stance and per-host politeness defaults.
- Whether to add a search provider adapter.
- Whether to support JavaScript-rendered pages through a sandboxed headless browser (large attack surface; deferred).
- Domain allowlist and denylist defaults.
