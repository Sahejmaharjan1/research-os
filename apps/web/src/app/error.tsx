"use client";

import { RotateCw } from "lucide-react";

import { ErrorState } from "@/components/feedback/error-state";
import { Button } from "@/components/ui/button";

type RouteErrorProps = {
  error: unknown;
  retry: () => void;
};

function digestOf(error: unknown): string | undefined {
  if (error instanceof Error && "digest" in error && typeof error.digest === "string") {
    return error.digest;
  }
  return undefined;
}

export default function RouteError({ error, retry }: RouteErrorProps) {
  return (
    <ErrorState
      title="This page could not be loaded"
      description="Something went wrong while rendering this view. Your data is unaffected. Try again, and if the problem persists, share the reference below."
      reference={digestOf(error)}
      action={
        <Button onClick={() => retry()}>
          <RotateCw aria-hidden="true" />
          Try again
        </Button>
      }
    />
  );
}
