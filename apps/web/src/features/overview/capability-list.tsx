import { Badge } from "@/components/ui/badge";
import { capabilities } from "@/features/overview/content";

export function CapabilityList() {
  return (
    <section aria-labelledby="capabilities-title" className="flex flex-col gap-4">
      <div>
        <h2 id="capabilities-title" className="text-xl font-semibold">
          Build status
        </h2>
        <p className="mt-1 text-sm text-muted-foreground">
          Only the foundation is implemented. Everything else follows the project roadmap.
        </p>
      </div>
      <ul className="divide-y rounded-xl border bg-card">
        {capabilities.map((capability) => (
          <li
            key={capability.id}
            className="flex flex-col gap-1 px-4 py-3.5 sm:flex-row sm:items-center sm:justify-between sm:gap-6"
          >
            <div>
              <p className="text-sm font-medium">{capability.title}</p>
              <p className="text-sm text-muted-foreground">{capability.description}</p>
            </div>
            <Badge
              variant={capability.status === "available" ? "success" : "secondary"}
              className="self-start sm:self-center"
            >
              {capability.status === "available" ? "Available" : "Planned"}
            </Badge>
          </li>
        ))}
      </ul>
    </section>
  );
}
