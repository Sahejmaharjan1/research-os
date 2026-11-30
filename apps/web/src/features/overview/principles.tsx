import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { principles } from "@/features/overview/content";

export function Principles() {
  return (
    <section aria-labelledby="principles-title" className="flex flex-col gap-4">
      <h2 id="principles-title" className="text-xl font-semibold">
        Design principles
      </h2>
      <div className="grid gap-4 md:grid-cols-3">
        {principles.map((principle) => (
          <Card key={principle.id}>
            <CardHeader>
              <CardTitle className="font-heading text-base">{principle.title}</CardTitle>
              <CardDescription className="leading-relaxed">{principle.description}</CardDescription>
            </CardHeader>
          </Card>
        ))}
      </div>
    </section>
  );
}
