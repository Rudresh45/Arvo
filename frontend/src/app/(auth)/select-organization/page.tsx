// page.tsx - Displays active organization directory for switching authenticated tenant workspace.
"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "@/components/feedback/Feedback";
import { Button } from "@/components/ui/Button";
import { IconArrowRight, IconLogOut } from "@/components/ui/Icons";
import { ApiError, apiRequest, clearCsrfToken, toApiError } from "@/lib/api/client";
import type { OrganizationOption } from "@/lib/api/types";

export default function SelectOrganizationPage() {
  const router = useRouter();
  const [organizations, setOrganizations] = useState<OrganizationOption[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<ApiError | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const res = await apiRequest<{ results: OrganizationOption[] }>("/auth/organizations/", {
          signal: controller.signal,
        });
        setOrganizations(res.results);
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") {
          return;
        }
        const apiErr = toApiError(err, "Could not load your organizations.");
        if (apiErr.status === 401 || apiErr.status === 403) {
          clearCsrfToken();
          router.replace("/login");
          return;
        }
        setError(apiErr);
      } finally {
        setLoading(false);
      }
    }
    void load();
    return () => controller.abort();
  }, [router]);

  async function handleSelect(org: OrganizationOption) {
    setBusyId(org.organization_id);
    setError(null);
    try {
      await apiRequest<{ active_organization_id: string }>("/auth/switch-organization/", {
        method: "POST",
        body: { organization_id: org.organization_id },
      });
      clearCsrfToken();
      router.push(`/workspace/${encodeURIComponent(org.slug)}`);
    } catch (err) {
      setError(toApiError(err, "Could not switch organization."));
    } finally {
      setBusyId(null);
    }
  }

  async function handleLogout() {
    try {
      await apiRequest("/auth/logout/", { method: "POST" });
    } finally {
      clearCsrfToken();
      router.push("/login");
    }
  }

  return (
    <main className="flex min-h-screen flex-col items-center justify-center bg-canvas px-4 py-12">
      <div className="w-full max-w-lg rounded-[8px] border border-line bg-surface p-6">
        <div className="flex items-start justify-between gap-4 border-b border-line pb-4">
          <div>
            <h1 className="text-[20px] font-semibold tracking-tight text-ink">Select organization</h1>
            <p className="mt-1 text-sm text-muted">Choose an active company workspace to continue.</p>
          </div>
          <Button variant="ghost" size="sm" onClick={() => void handleLogout()}>
            <IconLogOut className="h-3.5 w-3.5" />
            Sign out
          </Button>
        </div>

        <div className="mt-5 flex flex-col gap-2.5">
          {loading ? (
            <LoadingSkeleton rows={3} />
          ) : error ? (
            <ErrorBanner error={error} />
          ) : organizations.length === 0 ? (
            <EmptyState
              title="No active memberships"
              description="Your account does not belong to any active organization yet. Contact your organization administrator."
              actionLabel="Back to sign in"
              onAction={() => router.push("/login")}
            />
          ) : (
            organizations.map((org) => {
              const monogram = org.legal_name
                .split(/\s+/)
                .slice(0, 2)
                .map((w) => w[0]?.toUpperCase() ?? "")
                .join("");
              return (
                <button
                  key={org.organization_id}
                  type="button"
                  disabled={busyId !== null}
                  onClick={() => void handleSelect(org)}
                  className="flex w-full items-center justify-between gap-3 rounded-[8px] border border-line bg-surface p-3.5 text-left transition-colors duration-150 hover:border-accent/50 hover:bg-accent-soft/35 disabled:opacity-60"
                >
                  <div className="flex min-w-0 items-center gap-3">
                    <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-[6px] bg-accent-soft text-xs font-semibold text-accent">
                      {monogram || "O"}
                    </span>
                    <div className="min-w-0">
                      <p className="truncate text-sm font-semibold text-ink">{org.legal_name}</p>
                      <p className="truncate font-mono text-xs text-muted">{org.slug}</p>
                    </div>
                  </div>
                  <span className="flex shrink-0 items-center gap-1 text-xs font-medium text-accent">
                    {busyId === org.organization_id ? "Opening..." : "Open"}
                    <IconArrowRight className="h-3.5 w-3.5" />
                  </span>
                </button>
              );
            })
          )}
        </div>
      </div>
    </main>
  );
}
