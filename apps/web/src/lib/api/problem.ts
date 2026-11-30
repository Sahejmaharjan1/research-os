import type { components } from "@researchos/shared-types";

export type ProblemDetails = components["schemas"]["ProblemDetails"];
export type ReadinessReport = components["schemas"]["ReadinessResponse"];

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

export function isProblemDetails(value: unknown): value is ProblemDetails {
  return (
    isRecord(value) &&
    typeof value.code === "string" &&
    typeof value.status === "number" &&
    typeof value.title === "string"
  );
}

export function isReadinessReport(value: unknown): value is ReadinessReport {
  return (
    isRecord(value) &&
    typeof value.status === "string" &&
    isRecord(value.checks) &&
    typeof value.checks.database === "string" &&
    typeof value.checks.redis === "string"
  );
}
