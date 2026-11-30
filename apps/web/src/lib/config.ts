const DEFAULT_API_BASE_URL = "http://localhost:8000";

export function parseBaseUrl(raw: string | undefined, variableName: string): string {
  const candidate = raw && raw.trim() !== "" ? raw.trim() : DEFAULT_API_BASE_URL;

  let parsed: URL;
  try {
    parsed = new URL(candidate);
  } catch {
    throw new Error(`${variableName} must be an absolute http(s) URL`);
  }

  if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
    throw new Error(`${variableName} must use http or https`);
  }
  if (parsed.username !== "" || parsed.password !== "") {
    throw new Error(`${variableName} must not contain credentials`);
  }

  return candidate.replace(/\/+$/, "");
}

export function getPublicApiBaseUrl(): string {
  return parseBaseUrl(process.env.NEXT_PUBLIC_API_BASE_URL, "NEXT_PUBLIC_API_BASE_URL");
}

export function getServerApiBaseUrl(): string {
  const internal = process.env.API_INTERNAL_BASE_URL;
  if (internal && internal.trim() !== "") {
    return parseBaseUrl(internal, "API_INTERNAL_BASE_URL");
  }
  return getPublicApiBaseUrl();
}
