import type { ReactNode } from "react";
import { CircleAlert } from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import type { ReadinessResult } from "@/lib/api/readiness";
import {
  deriveOverallState,
  deriveServiceRows,
  unavailableServiceLabels,
  type OverallState,
  type ServiceState,
} from "@/features/system/service-states";
import { cn } from "@/lib/utils";

const OVERALL_PRESENTATION: Record<
  OverallState,
  { label: string; variant: "success" | "warning" | "destructive" }
> = {
  operational: { label: "All systems operational", variant: "success" },
  degraded: { label: "Degraded", variant: "warning" },
  api_error: { label: "API error", variant: "destructive" },
  unreachable: { label: "API unreachable", variant: "destructive" },
};

const SERVICE_PRESENTATION: Record<ServiceState, { label: string; dot: string; text: string }> = {
  operational: { label: "Operational", dot: "bg-success", text: "text-foreground" },
  unavailable: { label: "Unavailable", dot: "bg-destructive", text: "text-destructive" },
  unknown: { label: "Unknown", dot: "bg-muted-foreground/40", text: "text-muted-foreground" },
};

function ProblemNotice({ result }: { result: ReadinessResult }) {
  if (result.kind === "ready") {
    return null;
  }

  if (result.kind === "not_ready") {
    const rows = deriveServiceRows(result);
    const unavailable = unavailableServiceLabels(rows).join(" and ");
    return (
      <Alert>
        <CircleAlert aria-hidden="true" />
        <AlertTitle>Some services are unavailable</AlertTitle>
        <AlertDescription>
          The API is running but cannot reach {unavailable}. Check container health with docker
          compose ps.
        </AlertDescription>
      </Alert>
    );
  }

  if (result.kind === "api_error") {
    const code = result.problem?.code;
    const reference = result.problem?.request_id;
    return (
      <Alert variant="destructive">
        <CircleAlert aria-hidden="true" />
        <AlertTitle>The API returned an unexpected response</AlertTitle>
        <AlertDescription>
          HTTP {result.httpStatus}
          {code ? ` (${code})` : ""}.{reference ? ` Reference: ${reference}.` : ""}
        </AlertDescription>
      </Alert>
    );
  }

  return (
    <Alert variant="destructive">
      <CircleAlert aria-hidden="true" />
      <AlertTitle>Cannot reach the API</AlertTitle>
      <AlertDescription>
        Start the API and confirm that API_INTERNAL_BASE_URL (or NEXT_PUBLIC_API_BASE_URL) points to
        it.
      </AlertDescription>
    </Alert>
  );
}

type SystemStatusViewProps = {
  result: ReadinessResult;
  action?: ReactNode;
};

export function SystemStatusView({ result, action }: SystemStatusViewProps) {
  const overall = OVERALL_PRESENTATION[deriveOverallState(result)];
  const rows = deriveServiceRows(result);

  return (
    <Card role="region" aria-labelledby="system-status-title">
      <CardHeader>
        <CardTitle id="system-status-title" className="font-heading text-lg">
          System status
        </CardTitle>
        <CardDescription>Readiness of the API and its backing services.</CardDescription>
        <CardAction>
          <Badge variant={overall.variant}>{overall.label}</Badge>
        </CardAction>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <ul className="divide-y rounded-lg border">
          {rows.map((row) => {
            const presentation = SERVICE_PRESENTATION[row.state];
            return (
              <li
                key={row.id}
                data-service={row.id}
                className="flex items-center justify-between px-3 py-2.5 text-sm"
              >
                <span className="font-medium">{row.label}</span>
                <span className={cn("flex items-center gap-2", presentation.text)}>
                  <span
                    aria-hidden="true"
                    className={cn("size-2 rounded-full", presentation.dot)}
                  />
                  {presentation.label}
                </span>
              </li>
            );
          })}
        </ul>
        <ProblemNotice result={result} />
      </CardContent>
      {action ? <CardFooter className="justify-end border-t">{action}</CardFooter> : null}
    </Card>
  );
}
