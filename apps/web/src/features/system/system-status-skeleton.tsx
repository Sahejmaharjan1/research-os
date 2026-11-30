import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

export function SystemStatusSkeleton() {
  return (
    <Card role="status" aria-busy="true" aria-label="Checking system status">
      <CardHeader>
        <Skeleton className="h-5 w-32" />
        <Skeleton className="h-4 w-56" />
      </CardHeader>
      <CardContent>
        <div className="divide-y rounded-lg border">
          {[0, 1, 2].map((index) => (
            <div key={index} className="flex items-center justify-between px-3 py-3">
              <Skeleton className="h-4 w-28" />
              <Skeleton className="h-4 w-20" />
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
