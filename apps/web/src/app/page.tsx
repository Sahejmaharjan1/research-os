import { Suspense } from "react";

import { PageHeader } from "@/components/layout/page-header";
import { CapabilityList } from "@/features/overview/capability-list";
import { Principles } from "@/features/overview/principles";
import { ProvenanceChain } from "@/features/overview/provenance-chain";
import { SystemStatus } from "@/features/system/system-status";
import { SystemStatusSkeleton } from "@/features/system/system-status-skeleton";

export default function OverviewPage() {
  return (
    <div className="flex flex-col gap-12">
      <PageHeader
        eyebrow="Research workspace"
        title="Research you can verify, not just read"
        description="Bring your own sources, ask hard questions, and get reports where every claim points back to the exact passage that supports it."
      />
      <ProvenanceChain />
      <Principles />
      <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_minmax(0,22rem)] lg:items-start">
        <CapabilityList />
        <Suspense fallback={<SystemStatusSkeleton />}>
          <SystemStatus />
        </Suspense>
      </div>
    </div>
  );
}
