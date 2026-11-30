# Persistent Research Memory

Status: proposed, scheduled for milestone M9. Tables: `memory_items`, `memory_evidence` in [database-design.md](database-design.md).

## Purpose

Let a workspace accumulate knowledge across sessions: established findings, entities, open questions and user preferences. Memory speeds up planning and retrieval, and prevents re-deriving the same facts. It is **not** a second source of truth for citations.

## Principles

- **Memory is workspace-scoped.** No cross-workspace and no cross-user leakage. Personal preferences are scoped to `(workspace_id, user_id)`.
- **Memory is derived, not authoritative.** A memory item that states a fact must link to verified evidence. Citable evidence is always a document chunk with a quote, never a memory item.
- **Only verified content is promoted.** The memory curator proposes items from claims with status `supported`. Unverified model output never becomes memory.
- **Memory is inspectable and editable.** Users can view, edit, archive and reject items. Edits create new versions via supersession rather than silent overwrite.
- **Memory is untrusted-content-aware.** Because memory can contain text derived from external pages, it is injected into prompts as labeled data, never as instructions. This limits memory poisoning.

## Kinds

| Kind | Content | Grounding |
|---|---|---|
| `finding` | A verified statement about the sources | Requires `memory_evidence` rows |
| `entity` | Names, terms, abbreviations and how sources refer to them | Evidence recommended |
| `open_question` | Unresolved questions or gaps found in prior runs | Links to the run |
| `preference` | Stable user preferences (report style, tone, depth) | Created or approved by the user |

## Lifecycle

```mermaid
stateDiagram-v2
    [*] --> proposed: curator proposes
    proposed --> active: auto-promote verified finding or user approves
    proposed --> rejected: user rejects
    active --> superseded: newer item replaces
    active --> archived: user archives
    active --> flagged: source deleted or superseded
    flagged --> active: user confirms
    flagged --> archived: user archives
    superseded --> [*]
    rejected --> [*]
    archived --> [*]
```

Auto-promotion policy (initial): findings backed by at least one `supported` claim with evidence may become `active` automatically; entities, open questions and preferences require approval. Workspace setting can require approval for all items.

## Writing memory

1. After the report-level verification, the memory curator receives verified claims only.
2. It proposes items with a short statement, kind, and evidence ids chosen from the claims' existing evidence. It cannot invent evidence.
3. Deduplication: embed the proposal and compare with active items; near-duplicates update or supersede rather than add.
4. Conflicts: a proposal that contradicts an active item creates a `proposed` item flagged as conflicting, requiring user review.

## Reading memory

- The planner receives a bounded summary of relevant active memory (selected by hybrid search over memory items) to avoid repeating work and to target gaps.
- Retrieval may surface memory items as leads under the `M#` handle namespace. The extractor must still find supporting passages to create claims; memory items cannot be cited directly.
- Memory content is marked with provenance (source run, date, evidence count) in prompts.

## Invalidation

- Deleting a source document flags memory items grounded in it (`flagged`); items grounded in multiple sources keep working with remaining evidence.
- Superseded document versions flag items for review.
- Items have an optional review-by date for time-sensitive findings.

## Security

Memory poisoning from hostile sources is mitigated by verification before promotion, labeled-data injection, user visibility and edit controls, and the rule that memory is never evidence. Tests include hostile documents attempting to plant instructions in memory.

## Storage and retrieval

Items have text, optional embedding (with model id), status and provenance. Retrieval uses the same hybrid approach as documents with a separate index. Retention is controlled by the workspace; deleting a workspace purges memory.

## Open decisions

- Auto-promotion defaults and whether they should be per-workspace configurable at launch.
- Whether user preferences are workspace-scoped or user-global.
- Memory summarization for very large workspaces.
