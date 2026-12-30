// AppShell.tsx - Renders collapsible enterprise sidebar, topbar switchers, mobile drawer, and session context.
"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { createContext, useCallback, useContext, useEffect, useState, type ComponentType, type ReactNode, type SVGProps } from "react";
import { buildWorkspaceNav, type NavIconKey, type NavItem } from "@/config/navigation";
import { apiRequest, clearCsrfToken, toApiError, type ApiError } from "@/lib/api/client";
import type {
  BranchRecord,
  ConfigurationVersionRecord,
  MeResponse,
  NotificationRecord,
  OrganizationOption,
  PaginatedResponse,
} from "@/lib/api/types";
import { ErrorBanner, LoadingSkeleton } from "@/components/feedback/Feedback";
import { useToast } from "@/components/feedback/Toast";
import { Button } from "@/components/ui/Button";
import { Dropdown } from "@/components/ui/Dropdown";
import {
  IconBarChart,
  IconBell,
  IconBox,
  IconBuilding,
  IconCheckSquare,
  IconChevronDown,
  IconClipboard,
  IconFileText,
  IconHome,
  IconLayers,
  IconLogOut,
  IconMenu,
  IconPackageCheck,
  IconPanelLeft,
  IconReceipt,
  IconRotateCcw,
  IconRuler,
  IconShield,
  IconShoppingCart,
  IconSliders,
  IconTag,
  IconTruck,
  IconUpload,
  IconUser,
  IconUsers,
  IconWallet,
  IconWarehouse,
  IconX,
} from "@/components/ui/Icons";

interface AppShellProps {
  orgSlug: string;
  children: ReactNode;
}

const GROUPS: NavItem["group"][] = ["Core", "Operations", "Finance", "Masters", "Settings"];

const ICON_MAP: Record<NavIconKey, ComponentType<SVGProps<SVGSVGElement>>> = {
  home: IconHome,
  approvals: IconCheckSquare,
  stock: IconBox,
  sales_orders: IconShoppingCart,
  quotations: IconFileText,
  returns: IconRotateCcw,
  deliveries: IconTruck,
  purchase_orders: IconClipboard,
  receipts: IconPackageCheck,
  invoices: IconReceipt,
  bills: IconFileText,
  payments: IconWallet,
  reports: IconBarChart,
  products: IconBox,
  categories: IconLayers,
  customers: IconUsers,
  suppliers: IconBuilding,
  units: IconRuler,
  warehouses: IconWarehouse,
  price_lists: IconTag,
  imports: IconUpload,
  organization: IconBuilding,
  access: IconShield,
  configuration: IconSliders,
  notifications: IconBell,
};

export interface WorkspaceContextValue {
  me: MeResponse | null;
  orgSlug: string;
  basePath: string;
  organizations: OrganizationOption[];
  branches: BranchRecord[];
  configurations: ConfigurationVersionRecord[];
  activeConfigId: string;
  activeBranchId: string;
  setActiveBranchId: (branchId: string) => void;
  refreshMetadata: () => Promise<void>;
}

const WorkspaceSessionContext = createContext<MeResponse | null>(null);
const WorkspaceContext = createContext<WorkspaceContextValue | null>(null);

export function useWorkspaceSession(): MeResponse | null {
  return useContext(WorkspaceSessionContext);
}

export function useWorkspace(): WorkspaceContextValue {
  const ctx = useContext(WorkspaceContext);
  if (!ctx) {
    throw new Error("useWorkspace must be used inside AppShell.");
  }
  return ctx;
}

export function AppShell({ orgSlug, children }: AppShellProps) {
  const pathname = usePathname();
  const router = useRouter();
  const { notify } = useToast();
  const navItems = buildWorkspaceNav(orgSlug);
  const mobileTabs = navItems.filter((item) => item.mobileTab);
  const basePath = `/workspace/${encodeURIComponent(orgSlug)}`;

  const [collapsed, setCollapsed] = useState(false);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [sessionMe, setSessionMe] = useState<MeResponse | null>(null);
  const [sessionError, setSessionError] = useState<ApiError | null>(null);
  const [organizations, setOrganizations] = useState<OrganizationOption[]>([]);
  const [branches, setBranches] = useState<BranchRecord[]>([]);
  const [configurations, setConfigurations] = useState<ConfigurationVersionRecord[]>([]);
  const [notifications, setNotifications] = useState<NotificationRecord[]>([]);
  const [activeBranchId, setActiveBranchId] = useState<string>("");

  const loadMetadata = useCallback(async (signal?: AbortSignal) => {
    const [orgsRes, branchesRes, cfgRes, notifRes] = await Promise.allSettled([
      apiRequest<{ results: OrganizationOption[] }>("/auth/organizations/", { signal }),
      apiRequest<PaginatedResponse<BranchRecord>>("/tenancy/branches/?limit=100", { signal }),
      apiRequest<PaginatedResponse<ConfigurationVersionRecord>>("/configuration/versions/?limit=50", { signal }),
      apiRequest<PaginatedResponse<NotificationRecord>>("/operations/notifications/?limit=10", { signal }),
    ]);
    if (orgsRes.status === "fulfilled") {
      setOrganizations(orgsRes.value.results);
    }
    if (branchesRes.status === "fulfilled") {
      setBranches(branchesRes.value.results);
    }
    if (cfgRes.status === "fulfilled") {
      setConfigurations(cfgRes.value.results);
    }
    if (notifRes.status === "fulfilled") {
      setNotifications(notifRes.value.results);
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    async function verifySession() {
      setSessionError(null);
      try {
        const me = await apiRequest<MeResponse>("/auth/me/", { signal: controller.signal });
        if (!me.active_organization_id || !me.active_organization_slug) {
          router.replace("/select-organization");
          return;
        }
        if (me.active_organization_slug !== orgSlug) {
          const suffix = pathname.replace(basePath, "");
          router.replace(`/workspace/${encodeURIComponent(me.active_organization_slug)}${suffix}`);
          return;
        }
        setSessionMe(me);
        await loadMetadata(controller.signal);
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") {
          return;
        }
        const apiErr = toApiError(err, "Could not verify active session.");
        if (apiErr.status === 401 || apiErr.status === 403) {
          clearCsrfToken();
          router.replace("/login");
          return;
        }
        setSessionError(apiErr);
      }
    }
    void verifySession();
    return () => controller.abort();
  }, [orgSlug, pathname, basePath, router, loadMetadata]);

  useEffect(() => {
    setDrawerOpen(false);
  }, [pathname]);

  async function handleSwitchOrg(org: OrganizationOption, close: () => void) {
    close();
    if (org.slug === orgSlug) {
      return;
    }
    try {
      await apiRequest("/auth/switch-organization/", {
        method: "POST",
        body: { organization_id: org.organization_id },
      });
      clearCsrfToken();
      setBranches([]);
      setConfigurations([]);
      setNotifications([]);
      setActiveBranchId("");
      setSessionMe(null);
      notify({ tone: "success", title: `Switched to ${org.legal_name}` });
      router.push(`/workspace/${encodeURIComponent(org.slug)}`);
    } catch (err) {
      notify({ tone: "error", title: "Could not switch organization", description: toApiError(err, "Network error.").message });
    }
  }

  async function handleMarkRead(notifId: string) {
    try {
      const updated = await apiRequest<NotificationRecord>(`/operations/notifications/${notifId}/read/`, { method: "POST" });
      setNotifications((prev) => prev.map((n) => (n.id === notifId ? updated : n)));
    } catch (err) {
      notify({ tone: "error", title: "Could not mark notification read", description: toApiError(err, "Request failed.").message });
    }
  }

  async function handleLogout() {
    try {
      await apiRequest("/auth/logout/", { method: "POST" });
    } finally {
      clearCsrfToken();
      setSessionMe(null);
      router.push("/login");
    }
  }

  const activeOrg = organizations.find((o) => o.slug === orgSlug);
  const activeConfig = configurations.find((c) => c.status === "ACTIVE") ?? configurations[0];
  const unreadCount = notifications.filter((n) => !n.read_at).length;
  const initials = (sessionMe?.display_name || "U")
    .split(/\s+/)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase() ?? "")
    .join("");
  const ready = sessionMe?.active_organization_slug === orgSlug;

  function renderNavList(isCollapsed: boolean) {
    return (
      <nav aria-label="Workspace navigation" className="flex-1 overflow-y-auto px-2.5 py-3">
        {GROUPS.map((group) => {
          const items = navItems.filter((item) => item.group === group);
          return (
            <div key={group} className="mb-3.5">
              {!isCollapsed ? (
                <p className="mb-1 px-2 text-[11px] font-semibold tracking-wider text-muted/85 uppercase">
                  {group}
                </p>
              ) : (
                <div className="my-2 border-t border-line" />
              )}
              <ul className="flex flex-col gap-0.5">
                {items.map((item) => {
                  const Icon = ICON_MAP[item.icon];
                  const active =
                    item.href === basePath
                      ? pathname === item.href
                      : pathname === item.href || pathname.startsWith(`${item.href}/`);
                  return (
                    <li key={item.href}>
                      <Link
                        href={item.href}
                        title={isCollapsed ? item.label : undefined}
                        aria-current={active ? "page" : undefined}
                        className={`group flex items-center gap-2.5 rounded-[6px] px-2.5 py-1.5 text-[13px] font-medium transition-colors duration-150 ${
                          isCollapsed ? "justify-center" : ""
                        } ${
                          active
                            ? "bg-accent-soft text-accent"
                            : "text-ink/85 hover:bg-subtle hover:text-ink"
                        }`}
                      >
                        <Icon className={`h-4 w-4 ${active ? "text-accent" : "text-muted group-hover:text-ink"}`} />
                        {!isCollapsed ? <span className="truncate">{item.label}</span> : null}
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </div>
          );
        })}
      </nav>
    );
  }

  return (
    <WorkspaceSessionContext.Provider value={sessionMe}>
      <WorkspaceContext.Provider
        value={{
          me: sessionMe,
          orgSlug,
          basePath,
          organizations,
          branches,
          configurations,
          activeConfigId: activeConfig?.id ?? "",
          activeBranchId,
          setActiveBranchId,
          refreshMetadata: () => loadMetadata(),
        }}
      >
        <div className="min-h-screen bg-canvas text-ink">
          <aside
            className={`hidden md:fixed md:inset-y-0 md:left-0 md:z-30 md:flex md:flex-col md:border-r md:border-line md:bg-surface md:transition-[width] md:duration-200 ${
              collapsed ? "md:w-[64px]" : "md:w-[244px]"
            }`}
          >
            <div className={`flex h-[56px] items-center border-b border-line ${collapsed ? "justify-center px-2" : "justify-between px-4"}`}>
              <Link href={basePath} className="flex items-center gap-2.5 overflow-hidden">
                <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-[6px] bg-accent text-xs font-bold tracking-tight text-surface">
                  A
                </span>
                {!collapsed ? (
                  <span className="truncate text-[15px] font-semibold tracking-tight text-ink">Arvo ERP</span>
                ) : null}
              </Link>
              {!collapsed ? (
                <button
                  type="button"
                  onClick={() => setCollapsed(true)}
                  aria-label="Collapse sidebar"
                  className="rounded-[6px] p-1 text-muted hover:bg-subtle hover:text-ink"
                >
                  <IconPanelLeft className="h-4 w-4" />
                </button>
              ) : null}
            </div>
            {collapsed ? (
              <div className="flex justify-center border-b border-line py-2">
                <button
                  type="button"
                  onClick={() => setCollapsed(false)}
                  aria-label="Expand sidebar"
                  className="rounded-[6px] p-1.5 text-muted hover:bg-subtle hover:text-ink"
                >
                  <IconPanelLeft className="h-4 w-4" />
                </button>
              </div>
            ) : null}
            {renderNavList(collapsed)}
          </aside>

          <div className={`transition-[padding] duration-200 ${collapsed ? "md:pl-[64px]" : "md:pl-[244px]"}`}>
            <header className="sticky top-0 z-20 flex h-[56px] items-center justify-between gap-2 border-b border-line bg-surface px-3 sm:px-5">
              <div className="flex min-w-0 items-center gap-2">
                <button
                  type="button"
                  onClick={() => setDrawerOpen(true)}
                  aria-label="Open navigation menu"
                  className="inline-flex h-9 w-9 items-center justify-center rounded-[6px] border border-line text-ink hover:bg-subtle md:hidden"
                >
                  <IconMenu className="h-4 w-4" />
                </button>

                <Dropdown
                  align="left"
                  widthClass="w-72"
                  trigger={() => (
                    <button
                      type="button"
                      className="flex max-w-[180px] items-center gap-1.5 rounded-[6px] border border-line bg-subtle/60 px-2.5 py-1.5 text-xs font-medium text-ink transition-colors hover:bg-subtle sm:max-w-[260px]"
                    >
                      <IconBuilding className="h-3.5 w-3.5 text-accent" />
                      <span className="truncate">{activeOrg?.legal_name ?? sessionMe?.active_organization_slug ?? orgSlug}</span>
                      <IconChevronDown className="h-3.5 w-3.5 text-muted" />
                    </button>
                  )}
                >
                  {(close) => (
                    <div className="py-1.5">
                      <p className="px-3 py-1 text-[11px] font-semibold tracking-wider text-muted uppercase">
                        Organizations
                      </p>
                      {organizations.length === 0 ? (
                        <p className="px-3 py-2 text-xs text-muted">Active: {orgSlug}</p>
                      ) : (
                        organizations.map((org) => (
                          <button
                            key={org.organization_id}
                            type="button"
                            onClick={() => void handleSwitchOrg(org, close)}
                            className={`flex w-full items-center justify-between px-3 py-2 text-left text-xs transition-colors hover:bg-subtle ${
                              org.slug === orgSlug ? "bg-accent-soft/60 font-semibold text-accent" : "text-ink"
                            }`}
                          >
                            <div className="min-w-0">
                              <p className="truncate">{org.legal_name}</p>
                              <p className="truncate text-[11px] font-normal text-muted">{org.slug}</p>
                            </div>
                          </button>
                        ))
                      )}
                      <div className="mt-1 border-t border-line pt-1">
                        <Link
                          href="/select-organization"
                          onClick={close}
                          className="block px-3 py-1.5 text-xs font-medium text-accent hover:bg-subtle"
                        >
                          Open organization directory
                        </Link>
                      </div>
                    </div>
                  )}
                </Dropdown>

                {branches.length > 0 ? (
                  <div className="hidden items-center sm:flex">
                    <select
                      aria-label="Active branch filter"
                      value={activeBranchId}
                      onChange={(e) => setActiveBranchId(e.target.value)}
                      className="h-[32px] max-w-[180px] rounded-[6px] border border-line bg-surface px-2 text-xs text-ink focus:border-accent"
                    >
                      <option value="">All branches ({branches.length})</option>
                      {branches.map((br) => (
                        <option key={br.id} value={br.id}>
                          {br.code} — {br.name}
                        </option>
                      ))}
                    </select>
                  </div>
                ) : null}
              </div>

              <div className="flex shrink-0 items-center gap-1.5 sm:gap-2">
                <Dropdown
                  widthClass="w-80"
                  trigger={() => (
                    <button
                      type="button"
                      aria-label="Notifications"
                      className="relative inline-flex h-9 w-9 items-center justify-center rounded-[6px] text-muted transition-colors hover:bg-subtle hover:text-ink"
                    >
                      <IconBell className="h-4 w-4" />
                      {unreadCount > 0 ? (
                        <span className="absolute top-1.5 right-1.5 h-2 w-2 rounded-full bg-danger" aria-hidden="true" />
                      ) : null}
                    </button>
                  )}
                >
                  {(close) => (
                    <div className="py-1.5">
                      <div className="flex items-center justify-between border-b border-line px-3 pb-2">
                        <p className="text-xs font-semibold text-ink">Notifications</p>
                        <span className="text-[11px] tabular-nums text-muted">{unreadCount} unread</span>
                      </div>
                      <div className="max-h-72 overflow-y-auto">
                        {notifications.length === 0 ? (
                          <p className="px-3 py-6 text-center text-xs text-muted">No notifications yet.</p>
                        ) : (
                          notifications.slice(0, 6).map((n) => (
                            <div
                              key={n.id}
                              className={`border-b border-line px-3 py-2.5 last:border-b-0 ${n.read_at ? "bg-surface" : "bg-accent-soft/40"}`}
                            >
                              <div className="flex items-start justify-between gap-2">
                                <p className="text-xs font-medium text-ink">{n.title}</p>
                                {!n.read_at ? (
                                  <button
                                    type="button"
                                    onClick={() => void handleMarkRead(n.id)}
                                    className="shrink-0 text-[11px] font-medium text-accent hover:underline"
                                  >
                                    Mark read
                                  </button>
                                ) : null}
                              </div>
                              <p className="mt-0.5 text-[11px] text-muted">{n.message}</p>
                            </div>
                          ))
                        )}
                      </div>
                      <div className="border-t border-line pt-1">
                        <Link
                          href={`${basePath}/notifications`}
                          onClick={close}
                          className="block px-3 py-1.5 text-center text-xs font-medium text-accent hover:bg-subtle"
                        >
                          View all notifications
                        </Link>
                      </div>
                    </div>
                  )}
                </Dropdown>

                <Dropdown
                  widthClass="w-60"
                  trigger={() => (
                    <button
                      type="button"
                      aria-label="User menu"
                      className="flex items-center gap-2 rounded-[6px] border border-line px-2 py-1 text-left transition-colors hover:bg-subtle"
                    >
                      <span className="flex h-6 w-6 items-center justify-center rounded-full bg-accent-soft text-[11px] font-semibold text-accent">
                        {initials || "U"}
                      </span>
                      <span className="hidden max-w-[120px] truncate text-xs font-medium text-ink sm:block">
                        {sessionMe?.display_name ?? "Account"}
                      </span>
                      <IconChevronDown className="hidden h-3.5 w-3.5 text-muted sm:block" />
                    </button>
                  )}
                >
                  {(close) => (
                    <div className="py-1.5">
                      <div className="border-b border-line px-3 pb-2">
                        <p className="truncate text-xs font-semibold text-ink">{sessionMe?.display_name ?? "Account"}</p>
                        <p className="truncate text-[11px] text-muted">{sessionMe?.email ?? "Staff account"}</p>
                      </div>
                      <Link
                        href={`${basePath}/settings/organization`}
                        onClick={close}
                        className="flex items-center gap-2 px-3 py-2 text-xs text-ink hover:bg-subtle"
                      >
                        <IconUser className="h-3.5 w-3.5 text-muted" />
                        Account & Organization
                      </Link>
                      <Link
                        href={`${basePath}/settings/access`}
                        onClick={close}
                        className="flex items-center gap-2 px-3 py-2 text-xs text-ink hover:bg-subtle"
                      >
                        <IconShield className="h-3.5 w-3.5 text-muted" />
                        Access & Roles
                      </Link>
                      <div className="mt-1 border-t border-line pt-1">
                        <button
                          type="button"
                          onClick={() => {
                            close();
                            void handleLogout();
                          }}
                          className="flex w-full items-center gap-2 px-3 py-2 text-left text-xs font-medium text-danger hover:bg-danger-soft/60"
                        >
                          <IconLogOut className="h-3.5 w-3.5" />
                          Sign out
                        </button>
                      </div>
                    </div>
                  )}
                </Dropdown>
              </div>
            </header>

            <main className="mx-auto max-w-[1440px] px-4 py-5 pb-24 sm:px-6 md:pb-8">
              {ready ? (
                <div className="animate-fade-in">{children}</div>
              ) : sessionError ? (
                <ErrorBanner error={sessionError} />
              ) : (
                <LoadingSkeleton rows={6} />
              )}
            </main>
          </div>

          <nav
            aria-label="Mobile quick navigation"
            className="fixed inset-x-0 bottom-0 z-30 flex items-center justify-around border-t border-line bg-surface md:hidden"
          >
            {mobileTabs.map((item) => {
              const Icon = ICON_MAP[item.icon];
              const active = item.href === basePath ? pathname === item.href : pathname.startsWith(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`flex min-h-[54px] flex-1 flex-col items-center justify-center gap-0.5 text-[11px] font-medium ${
                    active ? "text-accent" : "text-muted"
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  <span className="truncate">{item.label.split(" ")[0]}</span>
                </Link>
              );
            })}
            <button
              type="button"
              onClick={() => setDrawerOpen(true)}
              className="flex min-h-[54px] flex-1 flex-col items-center justify-center gap-0.5 text-[11px] font-medium text-muted"
            >
              <IconMenu className="h-4 w-4" />
              <span>More</span>
            </button>
          </nav>

          {drawerOpen ? (
            <div className="animate-fade-in fixed inset-0 z-50 flex md:hidden">
              <div className="animate-slide-in-left flex h-full w-[280px] max-w-[85vw] flex-col border-r border-line bg-surface shadow-xl">
                <div className="flex h-[56px] items-center justify-between border-b border-line px-4">
                  <div className="flex items-center gap-2">
                    <span className="flex h-7 w-7 items-center justify-center rounded-[6px] bg-accent text-xs font-bold text-surface">A</span>
                    <span className="text-[15px] font-semibold text-ink">Arvo ERP</span>
                  </div>
                  <button
                    type="button"
                    onClick={() => setDrawerOpen(false)}
                    aria-label="Close navigation menu"
                    className="rounded-[6px] p-1.5 text-muted hover:bg-subtle hover:text-ink"
                  >
                    <IconX className="h-4 w-4" />
                  </button>
                </div>
                {renderNavList(false)}
                <div className="border-t border-line p-3">
                  <Button variant="secondary" className="w-full" onClick={() => void handleLogout()}>
                    <IconLogOut className="h-4 w-4" />
                    Sign out
                  </Button>
                </div>
              </div>
              <button
                type="button"
                aria-label="Dismiss menu backdrop"
                onClick={() => setDrawerOpen(false)}
                className="flex-1 bg-ink/35"
              />
            </div>
          ) : null}
        </div>
      </WorkspaceContext.Provider>
    </WorkspaceSessionContext.Provider>
  );
}
