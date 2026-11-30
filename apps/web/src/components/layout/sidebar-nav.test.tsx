import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { SidebarNav } from "@/components/layout/sidebar-nav";

vi.mock("next/navigation", () => ({
  usePathname: () => "/",
}));

describe("SidebarNav", () => {
  it("marks the current page", () => {
    render(<SidebarNav />);

    expect(screen.getByRole("link", { name: "Overview" })).toHaveAttribute("aria-current", "page");
  });

  it("does not link to features that are not built yet", () => {
    render(<SidebarNav />);

    for (const name of ["Sources", "Research", "Reports", "Memory"]) {
      expect(screen.queryByRole("link", { name })).not.toBeInTheDocument();
      expect(screen.getByText(name).closest("[aria-disabled='true']")).not.toBeNull();
    }
  });

  it("labels the navigation landmark", () => {
    render(<SidebarNav />);

    expect(screen.getByRole("navigation", { name: "Primary" })).toBeInTheDocument();
  });
});
