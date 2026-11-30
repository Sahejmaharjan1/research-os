import { describe, expect, it } from "vitest";

import type { ReadinessResult } from "@/lib/api/readiness";
import {
  deriveOverallState,
  deriveServiceRows,
  unavailableServiceLabels,
} from "@/features/system/service-states";

const ready: ReadinessResult = {
  kind: "ready",
  report: { status: "ready", checks: { database: "ok", redis: "ok" } },
};

const redisDown: ReadinessResult = {
  kind: "not_ready",
  report: { status: "not_ready", checks: { database: "ok", redis: "unavailable" } },
};

describe("deriveServiceRows", () => {
  it("marks every service operational when ready", () => {
    expect(deriveServiceRows(ready).map((row) => row.state)).toEqual([
      "operational",
      "operational",
      "operational",
    ]);
  });

  it("keeps the API operational and flags only the failing dependency", () => {
    const states = Object.fromEntries(deriveServiceRows(redisDown).map((r) => [r.id, r.state]));

    expect(states).toEqual({ api: "operational", database: "operational", redis: "unavailable" });
  });

  it("does not guess dependency state when the API cannot be reached", () => {
    const states = Object.fromEntries(
      deriveServiceRows({ kind: "unreachable" }).map((r) => [r.id, r.state]),
    );

    expect(states).toEqual({ api: "unavailable", database: "unknown", redis: "unknown" });
  });

  it("does not guess dependency state when the API returns an error", () => {
    const states = Object.fromEntries(
      deriveServiceRows({ kind: "api_error", httpStatus: 500, problem: null }).map((r) => [
        r.id,
        r.state,
      ]),
    );

    expect(states).toEqual({ api: "unavailable", database: "unknown", redis: "unknown" });
  });
});

describe("deriveOverallState", () => {
  it.each([
    [ready, "operational"],
    [redisDown, "degraded"],
    [{ kind: "api_error", httpStatus: 500, problem: null } satisfies ReadinessResult, "api_error"],
    [{ kind: "unreachable" } satisfies ReadinessResult, "unreachable"],
  ] as const)("maps %j to %s", (result, expected) => {
    expect(deriveOverallState(result)).toBe(expected);
  });
});

describe("unavailableServiceLabels", () => {
  it("lists only unavailable services", () => {
    expect(unavailableServiceLabels(deriveServiceRows(redisDown))).toEqual(["Redis"]);
  });
});
