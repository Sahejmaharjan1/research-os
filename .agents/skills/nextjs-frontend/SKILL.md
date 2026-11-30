---
name: nextjs-frontend
description: Next.js, TypeScript, Tailwind and shadcn/ui conventions for the ResearchOS web app, including typed API access, SSE run streaming, safe rendering and citation UI. Use when building pages, components or client data flow.
---

# Next.js frontend

## Purpose and scope

Defines how `apps/web` is built: routing, data fetching, streaming research runs, source viewing, and safe rendering of untrusted text. The frontend is a client of the API and holds no business rules beyond presentation.

## Engineering guidelines

- Next.js App Router, TypeScript with `strict`, `noUncheckedIndexedAccess`. Tailwind for styling. shadcn/ui components copied into `components/ui` and treated as owned code.
- Suggested layout: `app/` routes, `features/<domain>/` (workspaces, documents, research, reports, memory), `components/` shared UI, `lib/api` typed client, `lib/sse` stream client, `lib/markdown` safe renderer.
- The browser never talks to anything but the API (and signed storage URLs for upload and download that the API issues).
- Types come from `packages/shared-types` (generated from OpenAPI). Never hand-copy a schema.
- Authentication: the web app obtains a session via the chosen identity provider (open decision) and sends a bearer token to the API. The API is the authority on authorization; the UI hides actions the user's role cannot perform but never relies on that for security.
- Environment: `NEXT_PUBLIC_API_BASE_URL` and similar only. No secrets in `NEXT_PUBLIC_*`.
- Workspace is part of the URL: `/w/[workspaceId]/...`. Switching workspace clears client caches keyed by workspace.

## Recommended implementation patterns

- **Reads**: server components fetch initial data with the user's token; client components handle mutations and live updates.
- **Mutations**: call the API, then revalidate the relevant path or query. Optimistic updates only for trivially reversible actions.
- **Run streaming**: `lib/sse` wraps `fetch` streaming (needed for auth headers; `EventSource` cannot set them). It stores the last event id and reconnects with `Last-Event-ID`. The run view reduces events into a typed timeline: plan, retrieval, web fetches, claims, verification, report sections.
- **Uploads**: request an upload URL from the API, `PUT` directly to storage with progress, call the finalize endpoint, then watch the document's ingestion status.
- **Safe markdown**: a single `SafeMarkdown` component built on a markdown renderer with raw HTML disabled, remote images disabled, link schemes allowlisted (`https`, `mailto`), and `rel="noopener noreferrer"` on links. All model-authored and document-derived text goes through it or renders as plain text.
- **Citation UI**: API returns reports as structured blocks with claim ids and evidence objects (`document_id`, `chunk_id`, `quote`, page, offsets, verification status). A `Citation` component renders a numbered marker from that data. Clicking opens a source viewer that highlights the quote span in the document text or PDF page. Unsupported or unverified claims render with a distinct, visible state.
- **States**: each async view implements loading, empty, error and forbidden states. Use route-level `error.tsx` and `loading.tsx`.

## Common mistakes to avoid

- Rendering report text with `dangerouslySetInnerHTML` or a markdown renderer with HTML enabled.
- Extracting citation markers from model text on the client to construct links.
- Using `EventSource` and then discovering it cannot send the Authorization header.
- Storing tokens in `localStorage` without a deliberate decision. Prefer the identity provider's recommended secure session approach.
- Importing server-only code or secrets into client components.
- Duplicating API types by hand.
- Polling the run status every few hundred milliseconds instead of using the event stream.
- Treating UI role checks as authorization.

## Testing requirements

- Component tests (Vitest and Testing Library) for loading, empty, error, forbidden states.
- Citation component tests: renders from structured evidence, shows unverified state, never renders unsanitized HTML from a hostile fixture.
- SSE client tests: reconnect with `Last-Event-ID`, dedupe on replay, handle stream abort.
- Playwright end-to-end for the critical paths: sign in, create workspace, upload document, run research, open citation source. Run against the API with the fake LLM provider.
- Type check (`tsc --noEmit`) and lint in CI. Generated types drift check in CI.

## Definition of done

- Types strict-clean, lint clean, no hand-written API schema duplicates.
- All four async states handled.
- Untrusted text rendered only through safe paths; a hostile-content test exists for new rendering surfaces.
- Accessibility basics verified (keyboard, labels, focus).
- Tests added at component level and, for critical flows, end-to-end.
