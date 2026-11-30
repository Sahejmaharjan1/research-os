# packages/shared-types

TypeScript types generated from the API's OpenAPI document and the JSON Schemas for run events. Not yet scaffolded; scheduled for milestone M1.

Rules:

- Generated output is committed so contract changes are visible in review.
- Never hand-edit generated files. Change Pydantic schemas in `apps/api`, regenerate, commit.
- CI fails if committed output differs from a fresh generation.
- The generator choice is an open decision recorded in the roadmap.

Consumers: `apps/web`. Source of truth: `apps/api` Pydantic schemas.
