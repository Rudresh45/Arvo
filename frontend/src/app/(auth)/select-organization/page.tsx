// page.tsx - Lists authorized organizations and switches the session into a selected workspace.
"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "@/components/feedback/Feedback";
import { Button } from "@/components/ui/Button";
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

  return (
    <main className="flex min-h-screen items-center justify-center bg-canvas px-4 py-12">
      <div className="w-full max-w-md rounded-[6px] border border-line bg-surface p-6">
        <h1 className="text-[22px] font-semibold text-ink">Select organization</h1>
        <p className="mt-1 text-sm text-muted">Choose an active organization workspace to open.</p>

        <div className="mt-5 flex flex-col gap-3">
          {loading ? (
            <LoadingSkeleton rows={3} />
          ) : error ? (
            <ErrorBanner error={error} />
          ) : organizations.length === 0 ? (
            <EmptyState
              title="No active memberships"
              description="Your account does not belong to any active organization yet."
              actionLabel="Back to sign in"
              onAction={() => router.push("/login")}
            />
          ) : (
            organizations.map((org) => (
              <div
                key={org.organization_id}
                className="flex items-center justify-between gap-3 rounded-[6px] border border-line bg-canvas p-3"
              >
                <div className="min-w-0">
                  <p className="truncate text-sm font-semibold text-ink">{org.legal_name}</p>
                  <p className="truncate text-xs text-muted">{org.slug}</p>
                </div>
                <Button
                  variant="primary"
                  busy={busyId === org.organization_id}
                  disabled={busyId !== null}
                  onClick={() => void handleSelect(org)}
                >
                  Open
                </Button>
              </div>
            ))
          )}
        </div>
      </div>
    </main>
  );
}
