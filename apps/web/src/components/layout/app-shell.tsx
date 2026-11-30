import type { ReactNode } from "react";

import { Brand } from "@/components/layout/brand";
import { SidebarNav } from "@/components/layout/sidebar-nav";

export function AppShell({ children }: { children: ReactNode }) {
  return (
    <div className="flex min-h-svh">
      <aside className="sticky top-0 hidden h-svh w-64 shrink-0 flex-col justify-between border-r border-sidebar-border bg-sidebar px-4 py-5 text-sidebar-foreground lg:flex">
        <div className="flex flex-col gap-8">
          <Brand className="px-1" />
          <SidebarNav />
        </div>
        <p className="px-1 text-xs leading-relaxed text-sidebar-foreground/55">
          Foundation build. Workspaces, sources and research runs are planned.
        </p>
      </aside>
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center border-b border-sidebar-border bg-sidebar px-4 py-3 lg:hidden">
          <Brand />
        </header>
        <main
          id="main-content"
          className="mx-auto w-full max-w-6xl flex-1 px-5 py-8 sm:px-8 lg:py-12"
        >
          {children}
        </main>
      </div>
    </div>
  );
}
