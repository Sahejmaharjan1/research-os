import { ChevronRight } from "lucide-react";

import { provenanceChain } from "@/features/overview/content";

export function ProvenanceChain() {
  return (
    <section aria-labelledby="provenance-title" className="flex flex-col gap-4">
      <div>
        <h2 id="provenance-title" className="text-xl font-semibold">
          The provenance chain
        </h2>
        <p className="mt-1 text-sm text-muted-foreground">
          Every report sentence is designed to trace back to a location in a source document.
        </p>
      </div>
      <ol className="grid gap-3 lg:grid-cols-5">
        {provenanceChain.map((step, index) => (
          <li
            key={step.id}
            className="relative flex flex-col gap-1.5 rounded-lg border bg-card p-4"
          >
            <span className="font-mono text-xs text-primary">
              {String(index + 1).padStart(2, "0")}
            </span>
            <span className="font-heading text-base font-semibold">{step.label}</span>
            <span className="text-sm leading-relaxed text-muted-foreground">
              {step.description}
            </span>
            {index < provenanceChain.length - 1 ? (
              <ChevronRight
                aria-hidden="true"
                className="absolute top-1/2 -right-2.5 z-10 hidden size-5 -translate-y-1/2 rounded-full bg-background text-muted-foreground lg:block"
              />
            ) : null}
          </li>
        ))}
      </ol>
    </section>
  );
}
