import { describe, expect, it, vi } from "vitest";

import { createApiClient } from "@/lib/api/client";
import { fetchReadiness } from "@/lib/api/readiness";

const BASE_URL = "http://api.test";

function clientReturning(response: Response | Error) {
  const fetchStub = vi.fn<typeof fetch>(async () => {
    if (response instanceof Error) {
      throw response;
    }
    return response;
  });
  return { client: createApiClient(BASE_URL, fetchStub), fetchStub };
}

function json(body: unknown, status: number, contentType = "application/json"): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": contentType },
  });
}

describe("fetchReadiness", () => {
  it("reports ready when every dependency is up", async () => {
    const report = { status: "ready", checks: { database: "ok", redis: "ok" } };
    const { client, fetchStub } = clientReturning(json(report, 200));

    const result = await fetchReadiness(client);

    expect(result).toEqual({ kind: "ready", report });
    const request = fetchStub.mock.calls[0]?.[0] as Request;
    expect(new URL(request.url).pathname).toBe("/readyz");
    expect(request.method).toBe("GET");
  });

  it("reports not_ready with per-dependency detail from a 503 response", async () => {
    const report = { status: "not_ready", checks: { database: "ok", redis: "unavailable" } };
    const { client } = clientReturning(json(report, 503));

    const result = await fetchReadiness(client);

    expect(result).toEqual({ kind: "not_ready", report });
  });

  it("surfaces problem details from an API error", async () => {
    const problem = {
      type: "urn:researchos:problem:internal_error",
      title: "Internal Server Error",
      status: 500,
      code: "internal_error",
      request_id: "req-1234567890",
    };
    const { client } = clientReturning(json(problem, 500, "application/problem+json"));

    const result = await fetchReadiness(client);

    expect(result).toEqual({ kind: "api_error", httpStatus: 500, problem });
  });

  it("reports an api_error without problem details when the body is not JSON", async () => {
    const { client } = clientReturning(new Response("<html>Bad gateway</html>", { status: 502 }));

    const result = await fetchReadiness(client);

    expect(result).toEqual({ kind: "api_error", httpStatus: 502, problem: null });
  });

  it("treats a successful response with an unexpected shape as an api_error", async () => {
    const { client } = clientReturning(json({ hello: "world" }, 200));

    const result = await fetchReadiness(client);

    expect(result).toEqual({ kind: "api_error", httpStatus: 200, problem: null });
  });

  it("reports unreachable when the network request fails", async () => {
    const { client } = clientReturning(new TypeError("fetch failed"));

    const result = await fetchReadiness(client);

    expect(result).toEqual({ kind: "unreachable" });
  });
});
