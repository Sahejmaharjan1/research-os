import { API_REQUEST_TIMEOUT_MS, getServerApiClient, type ApiClient } from "@/lib/api/client";
import {
  isProblemDetails,
  isReadinessReport,
  type ProblemDetails,
  type ReadinessReport,
} from "@/lib/api/problem";

export type ReadinessResult =
  | { kind: "ready"; report: ReadinessReport }
  | { kind: "not_ready"; report: ReadinessReport }
  | { kind: "api_error"; httpStatus: number; problem: ProblemDetails | null }
  | { kind: "unreachable" };

function requestReadiness(client: ApiClient) {
  return client.GET("/readyz", {
    cache: "no-store",
    signal: AbortSignal.timeout(API_REQUEST_TIMEOUT_MS),
  });
}

export async function fetchReadiness(
  client: ApiClient = getServerApiClient(),
): Promise<ReadinessResult> {
  let outcome: Awaited<ReturnType<typeof requestReadiness>>;
  try {
    outcome = await requestReadiness(client);
  } catch {
    return { kind: "unreachable" };
  }

  const { data, error, response } = outcome;

  if (response.ok && isReadinessReport(data)) {
    return { kind: data.status === "ready" ? "ready" : "not_ready", report: data };
  }
  if (response.status === 503 && isReadinessReport(error)) {
    return { kind: "not_ready", report: error };
  }
  return {
    kind: "api_error",
    httpStatus: response.status,
    problem: isProblemDetails(error) ? error : null,
  };
}
