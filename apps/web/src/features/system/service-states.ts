import type { ReadinessResult } from "@/lib/api/readiness";

export type ServiceId = "api" | "database" | "redis";
export type ServiceState = "operational" | "unavailable" | "unknown";
export type OverallState = "operational" | "degraded" | "api_error" | "unreachable";

export type ServiceRow = {
  id: ServiceId;
  label: string;
  state: ServiceState;
};

const SERVICE_LABELS: Record<ServiceId, string> = {
  api: "ResearchOS API",
  database: "PostgreSQL",
  redis: "Redis",
};

function toServiceState(status: string): ServiceState {
  return status === "ok" ? "operational" : "unavailable";
}

export function deriveOverallState(result: ReadinessResult): OverallState {
  switch (result.kind) {
    case "ready":
      return "operational";
    case "not_ready":
      return "degraded";
    case "api_error":
      return "api_error";
    case "unreachable":
      return "unreachable";
  }
}

export function deriveServiceRows(result: ReadinessResult): ServiceRow[] {
  const states: Record<ServiceId, ServiceState> = (() => {
    switch (result.kind) {
      case "ready":
      case "not_ready":
        return {
          api: "operational",
          database: toServiceState(result.report.checks.database),
          redis: toServiceState(result.report.checks.redis),
        };
      case "api_error":
      case "unreachable":
        return { api: "unavailable", database: "unknown", redis: "unknown" };
    }
  })();

  return (Object.keys(SERVICE_LABELS) as ServiceId[]).map((id) => ({
    id,
    label: SERVICE_LABELS[id],
    state: states[id],
  }));
}

export function unavailableServiceLabels(rows: ServiceRow[]): string[] {
  return rows.filter((row) => row.state === "unavailable").map((row) => row.label);
}
