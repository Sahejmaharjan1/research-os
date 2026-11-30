# apps/web

Next.js frontend (App Router, TypeScript strict, Tailwind CSS, shadcn/ui). Not yet scaffolded; scheduled for milestone M1.

Responsibilities: workspace and document management UI, research run timeline (SSE), report and citation viewer, source viewer.

Boundaries: talks only to `apps/api` over HTTP using types from `packages/shared-types`. Never connects to PostgreSQL, Redis, or LLM providers.

Planned layout: `app/`, `features/<domain>/`, `components/ui/`, `lib/api/`, `lib/sse/`, `lib/markdown/`.

Rules: `.cursor/rules/frontend.mdc`. Skill: `.agents/skills/nextjs-frontend/SKILL.md`.
