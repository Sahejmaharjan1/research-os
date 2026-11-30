# apps/web

Next.js 16 frontend (App Router, TypeScript strict, Tailwind CSS 4, shadcn/ui).

Responsibilities: workspace and document management UI, research run timeline (SSE), report and citation viewer, source viewer. At present it ships the application shell and the overview page.

Boundaries: talks only to `apps/api` over HTTP using types generated into `packages/shared-types`. It never connects to PostgreSQL, Redis or LLM providers.

## What exists

- `src/app`: root layout with skip link and shell, overview page, `loading.tsx`, `error.tsx`, `global-error.tsx`, `not-found.tsx`, and `api/health` (container liveness).
- `src/components/layout`: sidebar, brand, page header. Features that are not built are shown as disabled and labelled "Planned", never as links.
- `src/components/ui`: shadcn/ui components (owned code).
- `src/components/feedback`: reusable error state.
- `src/features/overview`: product principles, provenance chain and build status content.
- `src/features/system`: live system status. A server component calls `/readyz` at request time inside `Suspense`, so the shell renders immediately and the panel streams in. It handles ready, degraded, API error and unreachable states.
- `src/lib/api`: typed client (`openapi-fetch` over generated `paths`), problem details guards, and the readiness fetcher.
- `src/lib/config.ts`: validated API base URLs.

## Configuration

| Variable                   | Scope                                     | Purpose                                                                                                                                      |
| -------------------------- | ----------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| `NEXT_PUBLIC_API_BASE_URL` | Browser and server, inlined at build time | Public API URL. Never put secrets in `NEXT_PUBLIC_*`.                                                                                        |
| `API_INTERNAL_BASE_URL`    | Server only                               | API URL used by server components when it differs from the public one (Docker Compose sets `http://api:8000`). Falls back to the public URL. |

Both must be absolute `http(s)` URLs without credentials. Defaults to `http://localhost:8000`.

## Commands

From the repository root:

```bash
pnpm install
pnpm web:dev
pnpm web:lint
pnpm web:typecheck
pnpm web:test
pnpm web:build
```

This Next.js version has Cache Components enabled, so uncached reads must sit inside `Suspense` and request-time work calls `connection()`. The bundled documentation is in `node_modules/next/dist/docs`; read it before using Next.js APIs from memory (see `AGENTS.md` in this directory).

Rules: `.cursor/rules/frontend.mdc`. Skill: `.agents/skills/nextjs-frontend/SKILL.md`. Decision record: [ADR-0014](../../docs/decisions/ADR-0014-application-foundation-toolchain.md).
