"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { Badge } from "@/components/ui/badge";
import { navigationSections, type NavItem } from "@/components/layout/navigation";
import { cn } from "@/lib/utils";

const itemClasses =
  "flex items-center gap-2.5 rounded-md px-2.5 py-2 text-sm font-medium outline-none transition-colors";

function AvailableItem({ item, active }: { item: NavItem; active: boolean }) {
  const Icon = item.icon;
  return (
    <Link
      href={item.href}
      aria-current={active ? "page" : undefined}
      className={cn(
        itemClasses,
        "focus-visible:ring-2 focus-visible:ring-sidebar-ring",
        active
          ? "bg-sidebar-accent text-sidebar-accent-foreground"
          : "text-sidebar-foreground hover:bg-sidebar-accent/60 hover:text-sidebar-accent-foreground",
      )}
    >
      <Icon aria-hidden="true" className="size-4" />
      {item.label}
    </Link>
  );
}

function PlannedItem({ item }: { item: NavItem }) {
  const Icon = item.icon;
  return (
    <span
      aria-disabled="true"
      className={cn(itemClasses, "cursor-not-allowed text-sidebar-foreground/45")}
    >
      <Icon aria-hidden="true" className="size-4" />
      <span className="flex-1">{item.label}</span>
      <Badge
        variant="outline"
        className="border-sidebar-border text-[0.65rem] text-sidebar-foreground/60"
      >
        Planned
      </Badge>
    </span>
  );
}

export function SidebarNav() {
  const pathname = usePathname();

  return (
    <nav aria-label="Primary" className="flex flex-col gap-6">
      {navigationSections.map((section) => (
        <div key={section.id} className="flex flex-col gap-1">
          {section.label ? (
            <p className="px-2.5 pb-1 text-[0.7rem] font-semibold tracking-wider text-sidebar-foreground/50 uppercase">
              {section.label}
            </p>
          ) : null}
          <ul className="flex flex-col gap-0.5">
            {section.items.map((item) => (
              <li key={item.id}>
                {item.availability === "available" ? (
                  <AvailableItem item={item} active={pathname === item.href} />
                ) : (
                  <PlannedItem item={item} />
                )}
              </li>
            ))}
          </ul>
        </div>
      ))}
    </nav>
  );
}
