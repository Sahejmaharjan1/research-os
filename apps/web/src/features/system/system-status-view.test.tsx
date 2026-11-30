import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { SystemStatusView } from "@/features/system/system-status-view";
import type { ReadinessResult } from "@/lib/api/readiness";

function serviceRow(id: string): HTMLElement {
  const row = document.querySelector<HTMLElement>(`[data-service="${id}"]`);
  if (!row) {
    throw new Error(`missing service row ${id}`);
  }
  return row;
}

describe("SystemStatusView", () => {
  it("shows every service as operational when ready", () => {
    const result: ReadinessResult = {
      kind: "ready",
      report: { status: "ready", checks: { database: "ok", redis: "ok" } },
    };

    render(<SystemStatusView result={result} />);

    expect(screen.getByText("All systems operational")).toBeInTheDocument();
    expect(within(serviceRow("database")).getByText("Operational")).toBeInTheDocument();
    expect(within(serviceRow("redis")).getByText("Operational")).toBeInTheDocument();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("names the unavailable dependency in a degraded state", () => {
    const result: ReadinessResult = {
      kind: "not_ready",
      report: { status: "not_ready", checks: { database: "ok", redis: "unavailable" } },
    };

    render(<SystemStatusView result={result} />);

    expect(screen.getByText("Degraded")).toBeInTheDocument();
    expect(within(serviceRow("redis")).getByText("Unavailable")).toBeInTheDocument();
    expect(within(serviceRow("database")).getByText("Operational")).toBeInTheDocument();
    expect(screen.getByRole("alert")).toHaveTextContent("cannot reach Redis");
  });

  it("explains how to recover when the API is unreachable", () => {
    render(<SystemStatusView result={{ kind: "unreachable" }} />);

    expect(screen.getByText("API unreachable")).toBeInTheDocument();
    expect(screen.getByRole("alert")).toHaveTextContent("Cannot reach the API");
    expect(within(serviceRow("database")).getByText("Unknown")).toBeInTheDocument();
  });

  it("shows the problem code and request reference for API errors", () => {
    const result: ReadinessResult = {
      kind: "api_error",
      httpStatus: 500,
      problem: {
        type: "urn:researchos:problem:internal_error",
        title: "Internal Server Error",
        status: 500,
        code: "internal_error",
        request_id: "req-1234567890",
      },
    };

    render(<SystemStatusView result={result} />);

    const alert = screen.getByRole("alert");
    expect(alert).toHaveTextContent("HTTP 500 (internal_error)");
    expect(alert).toHaveTextContent("req-1234567890");
  });

  it("renders the provided action", () => {
    render(
      <SystemStatusView result={{ kind: "unreachable" }} action={<button>Check again</button>} />,
    );

    expect(screen.getByRole("button", { name: "Check again" })).toBeInTheDocument();
  });

  it("does not rely on color alone to convey state", () => {
    const result: ReadinessResult = {
      kind: "not_ready",
      report: { status: "not_ready", checks: { database: "unavailable", redis: "ok" } },
    };

    render(<SystemStatusView result={result} />);

    for (const row of document.querySelectorAll("[data-service]")) {
      expect(row.textContent).toMatch(/Operational|Unavailable|Unknown/);
    }
  });
});
