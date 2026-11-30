import { afterEach, describe, expect, it, vi } from "vitest";

import { getPublicApiBaseUrl, getServerApiBaseUrl, parseBaseUrl } from "@/lib/config";

describe("parseBaseUrl", () => {
  it("falls back to the local API when the value is missing or blank", () => {
    expect(parseBaseUrl(undefined, "X")).toBe("http://localhost:8000");
    expect(parseBaseUrl("   ", "X")).toBe("http://localhost:8000");
  });

  it("removes trailing slashes", () => {
    expect(parseBaseUrl("https://api.example.test///", "X")).toBe("https://api.example.test");
  });

  it("keeps a path prefix", () => {
    expect(parseBaseUrl("https://example.test/api", "X")).toBe("https://example.test/api");
  });

  it("rejects values that are not absolute URLs", () => {
    expect(() => parseBaseUrl("localhost:8000/api", "X")).toThrow("X must use http or https");
    expect(() => parseBaseUrl("not a url", "X")).toThrow("X must be an absolute http(s) URL");
  });

  it("rejects non-http schemes", () => {
    expect(() => parseBaseUrl("javascript:alert(1)", "X")).toThrow("X must use http or https");
    expect(() => parseBaseUrl("file:///etc/passwd", "X")).toThrow("X must use http or https");
  });

  it("rejects embedded credentials", () => {
    expect(() => parseBaseUrl("https://user:pw@example.test", "X")).toThrow(
      "X must not contain credentials",
    );
  });
});

describe("environment-backed base URLs", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it("uses the public URL in the browser", () => {
    vi.stubEnv("NEXT_PUBLIC_API_BASE_URL", "https://public.example.test");

    expect(getPublicApiBaseUrl()).toBe("https://public.example.test");
  });

  it("prefers the internal URL on the server", () => {
    vi.stubEnv("NEXT_PUBLIC_API_BASE_URL", "https://public.example.test");
    vi.stubEnv("API_INTERNAL_BASE_URL", "http://api:8000");

    expect(getServerApiBaseUrl()).toBe("http://api:8000");
  });

  it("falls back to the public URL when no internal URL is set", () => {
    vi.stubEnv("NEXT_PUBLIC_API_BASE_URL", "https://public.example.test");
    vi.stubEnv("API_INTERNAL_BASE_URL", "");

    expect(getServerApiBaseUrl()).toBe("https://public.example.test");
  });

  it("names the offending variable when the internal URL is invalid", () => {
    vi.stubEnv("API_INTERNAL_BASE_URL", "ftp://api");

    expect(() => getServerApiBaseUrl()).toThrow("API_INTERNAL_BASE_URL must use http or https");
  });
});
