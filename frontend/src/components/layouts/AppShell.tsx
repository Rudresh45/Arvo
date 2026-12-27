// AppShell.tsx - Renders the responsive desktop sidebar, top bar, and mobile bottom tab layout.
"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState, type ReactNode } from "react";
import { buildWorkspaceNav, type NavItem } from "@/config/navigation";
import { apiRequest, clearCsrfToken } from "@/lib/api/client";
import { Button } from "@/components/ui/Button";

interface AppShellProps {
  orgSlug: string;
  children: ReactNode;
}

const GROUPS: NavItem["group"][] = ["Core", "Operations", "Finance", "Masters", "Settings"];

export function AppShell({ orgSlug, children }: AppShellProps) {
  const pathname = usePathname();
  const router = useRouter();
  const navItems = buildWorkspaceNav(orgSlug);
  const mobileTabs = navItems.filter((item) => item.mobileTab);
  const [moreOpen, setMoreOpen] = useState(false);

  async function handleLogout() {
    try {
      await apiRequest("/auth/logout/", { method: "POST" });
    } finally {
      clearCsrfToken();
      router.push("/login");
    }
  }

  return (
    <div className="min-h-screen bg-canvas text-ink">
      <div className="hidden md:fixed md:inset-y-0 md:left-0 md:flex md:w-[240px] md:flex-col md:border-r md:border-line md:bg-canvas">
        <div className="flex h-[56px] items-center border-b border-line px-4">
          <Link href={`/workspace/${encodeURIComponent(orgSlug)}`} className="text-base font-semibold text-ink">
            Arvo ERP
          </Link>
        </div>
        <nav aria-label="Workspace navigation" className="flex-1 overflow-y-auto px-3 py-4">
          {GROUPS.map((group) => {
            const items = navItems.filter((item) => item.group === group);
            return (
              <div key={group} className="mb-4">
                <p className="mb-1 px-2 text-xs font-medium text-muted">{group}</p>
                <ul className="flex flex-col gap-0.5">
                  {items.map((item) => {
                    const active = pathname === item.href;
                    return (
                      <li key={item.href}>
                        <Link
                          href={item.href}
                          aria-current={active ? "page" : undefined}
                          className={`block rounded-[6px] px-2 py-1.5 text-sm ${
                            active
                              ? "bg-accent/10 font-medium text-accent"
                              : "text-ink hover:bg-surface"
                          }`}
                        >
                          {item.label}
                        </Link>
                      </li>
                    );
                  })}
                </ul>
              </div>
            );
          })}
        </nav>
      </div>

      <div className="md:pl-[240px]">
        <header className="sticky top-0 z-20 flex h-[56px] items-center justify-between border-b border-line bg-surface px-4">
          <div className="flex items-center gap-2 text-sm">
            <span className="font-semibold text-ink md:hidden">Arvo ERP</span>
            <span className="rounded-[6px] border border-line bg-canvas px-2 py-0.5 text-xs font-medium text-ink">
              {orgSlug}
            </span>
          </div>
          <div className="flex items-center gap-2">
            <Link
              href="/select-organization"
              className="text-xs font-medium text-accent hover:underline"
            >
              Switch org
            </Link>
            <Button variant="secondary" onClick={handleLogout}>
              Sign out
            </Button>
          </div>
        </header>

        <main className="mx-auto max-w-6xl px-4 py-6 pb-24 md:pb-8">{children}</main>
      </div>

      <nav
        aria-label="Mobile navigation"
        className="fixed inset-x-0 bottom-0 z-30 flex items-center justify-around border-t border-line bg-surface md:hidden"
      >
        {mobileTabs.map((item) => {
          const active = pathname === item.href;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`flex min-h-[48px] flex-1 items-center justify-center text-xs ${
                active ? "font-semibold text-accent" : "text-muted"
              }`}
            >
              {item.label}
            </Link>
          );
        })}
        <button
          type="button"
          onClick={() => setMoreOpen((open) => !open)}
          className="flex min-h-[48px] flex-1 items-center justify-center text-xs text-muted"
        >
          More
        </button>
      </nav>

      {moreOpen ? (
        <div className="fixed inset-0 z-40 flex flex-col justify-end bg-ink/40 md:hidden">
          <div className="max-h-[70vh] overflow-y-auto rounded-t-[6px] bg-surface p-4">
            <div className="mb-3 flex items-center justify-between">
              <span className="text-sm font-semibold text-ink">All screens</span>
              <Button variant="secondary" onClick={() => setMoreOpen(false)}>Close</Button>
            </div>
            <ul className="grid grid-cols-2 gap-2">
              {navItems.map((item) => (
                <li key={item.href}>
                  <Link
                    href={item.href}
                    onClick={() => setMoreOpen(false)}
                    className="block rounded-[6px] border border-line px-3 py-2 text-sm text-ink"
                  >
                    {item.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        </div>
      ) : null}
    </div>
  );
}
