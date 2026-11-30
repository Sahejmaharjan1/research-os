import type { ReactNode } from "react";
import { TriangleAlert } from "lucide-react";

type ErrorStateProps = {
  title: string;
  description: string;
  reference?: string;
  action?: ReactNode;
};

export function ErrorState({ title, description, reference, action }: ErrorStateProps) {
  return (
    <div
      role="alert"
      className="mx-auto flex max-w-md flex-col items-center gap-4 rounded-xl border bg-card px-6 py-10 text-center"
    >
      <span
        aria-hidden="true"
        className="flex size-11 items-center justify-center rounded-full bg-destructive/10 text-destructive"
      >
        <TriangleAlert className="size-5" />
      </span>
      <div className="flex flex-col gap-1.5">
        <h2 className="text-xl font-semibold">{title}</h2>
        <p className="text-sm leading-relaxed text-muted-foreground">{description}</p>
        {reference ? (
          <p className="font-mono text-xs text-muted-foreground">Reference: {reference}</p>
        ) : null}
      </div>
      {action}
    </div>
  );
}
