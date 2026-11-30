import createClient from "openapi-fetch";
import type { paths } from "@researchos/shared-types";

import { getServerApiBaseUrl } from "@/lib/config";

export type ApiClient = ReturnType<typeof createApiClient>;

export const API_REQUEST_TIMEOUT_MS = 5_000;

export function createApiClient(baseUrl: string, fetchImplementation?: typeof fetch) {
  return createClient<paths>({
    baseUrl,
    ...(fetchImplementation ? { fetch: fetchImplementation } : {}),
  });
}

export function getServerApiClient(): ApiClient {
  return createApiClient(getServerApiBaseUrl());
}
