import Link from "next/link";
import { BookOpenCheck } from "lucide-react";

import { cn } from "@/lib/utils";

type BrandProps = {
  className?: string;
  tone?: "light" | "dark";
};

export function Brand({ className, tone = "dark" }: BrandProps) {
  return (
    <Link
      href="/"
      className={cn(
        "flex items-center gap-2.5 rounded-md outline-none focus-visible:ring-2 focus-visible:ring-ring",
        tone === "dark" ? "text-sidebar-accent-foreground" : "text-foreground",
        className,
      )}
    >
      <span
        aria-hidden="true"
        className="flex size-8 items-center justify-center rounded-md bg-sidebar-primary text-sidebar-primary-foreground"
      >
        <BookOpenCheck className="size-4.5" />
      </span>
      <span className="font-heading text-lg font-semibold tracking-tight">ResearchOS</span>
    </Link>
  );
}
