import { connection } from "next/server";

import { fetchReadiness } from "@/lib/api/readiness";
import { RefreshButton } from "@/features/system/refresh-button";
import { SystemStatusView } from "@/features/system/system-status-view";

export async function SystemStatus() {
  await connection();
  const result = await fetchReadiness();
  return <SystemStatusView result={result} action={<RefreshButton />} />;
}
