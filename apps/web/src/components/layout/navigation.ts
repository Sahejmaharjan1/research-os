import {
  FileStack,
  FlaskConical,
  LayoutDashboard,
  Library,
  ScrollText,
  type LucideIcon,
} from "lucide-react";

export type NavAvailability = "available" | "planned";

export type NavItem = {
  id: string;
  label: string;
  href: string;
  icon: LucideIcon;
  availability: NavAvailability;
};

export type NavSection = {
  id: string;
  label: string | null;
  items: NavItem[];
};

export const navigationSections: NavSection[] = [
  {
    id: "overview",
    label: null,
    items: [
      {
        id: "overview",
        label: "Overview",
        href: "/",
        icon: LayoutDashboard,
        availability: "available",
      },
    ],
  },
  {
    id: "workspace",
    label: "Workspace",
    items: [
      {
        id: "documents",
        label: "Sources",
        href: "/sources",
        icon: FileStack,
        availability: "planned",
      },
      {
        id: "research",
        label: "Research",
        href: "/research",
        icon: FlaskConical,
        availability: "planned",
      },
      {
        id: "reports",
        label: "Reports",
        href: "/reports",
        icon: ScrollText,
        availability: "planned",
      },
      {
        id: "memory",
        label: "Memory",
        href: "/memory",
        icon: Library,
        availability: "planned",
      },
    ],
  },
];
