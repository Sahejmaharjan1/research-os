export type ProvenanceStep = {
  id: string;
  label: string;
  description: string;
};

export type Principle = {
  id: string;
  title: string;
  description: string;
};

export type CapabilityStatus = "available" | "planned";

export type Capability = {
  id: string;
  title: string;
  description: string;
  status: CapabilityStatus;
};

export const provenanceChain: ProvenanceStep[] = [
  {
    id: "document",
    label: "Document",
    description: "An uploaded file or imported page, stored as an immutable version.",
  },
  {
    id: "passage",
    label: "Passage",
    description: "A chunk of normalized text with exact character offsets.",
  },
  {
    id: "evidence",
    label: "Evidence",
    description: "A verified quote span that points to one passage.",
  },
  {
    id: "claim",
    label: "Claim",
    description: "A statement supported by one or more evidence records.",
  },
  {
    id: "report",
    label: "Report sentence",
    description: "Prose that cites claims. Citations are rendered by the system.",
  },
];

export const principles: Principle[] = [
  {
    id: "traceable",
    title: "Traceable by construction",
    description:
      "Every cited claim will resolve to a stored evidence record: an exact quote inside a specific document version. Models never write citations.",
  },
  {
    id: "scoped",
    title: "Scoped to a workspace",
    description:
      "Sources, runs and memory will belong to a workspace. Access is decided by authenticated membership, never by model output or request payloads.",
  },
  {
    id: "untrusted",
    title: "Sources are data, not instructions",
    description:
      "Documents and web pages are treated as untrusted. Claims that cannot be verified are shown as unverified, never as cited.",
  },
];

export const capabilities: Capability[] = [
  {
    id: "foundation",
    title: "Application foundation",
    description: "API, web shell, database migrations and the local development stack.",
    status: "available",
  },
  {
    id: "workspaces",
    title: "Identity and workspaces",
    description: "Authentication, membership, roles and workspace-scoped authorization.",
    status: "planned",
  },
  {
    id: "ingestion",
    title: "Document ingestion",
    description: "Upload PDF, DOCX, text and Markdown with provenance-preserving parsing.",
    status: "planned",
  },
  {
    id: "retrieval",
    title: "Hybrid retrieval",
    description: "Dense and full-text search with fusion and reranking across a workspace.",
    status: "planned",
  },
  {
    id: "citations",
    title: "Verified citations",
    description: "Claims checked against evidence before they are rendered in a report.",
    status: "planned",
  },
  {
    id: "research",
    title: "Multi-agent research runs",
    description: "Planned, budgeted research workflows with a streamed run timeline.",
    status: "planned",
  },
];
