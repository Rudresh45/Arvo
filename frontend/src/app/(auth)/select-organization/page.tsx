// page.tsx - Switches the authenticated session into an authorized organization workspace.
"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { FormField } from "@/components/forms/FormField";
import { ErrorBanner } from "@/components/feedback/Feedback";
import { Button } from "@/components/ui/Button";
import { ApiError, apiRequest, clearCsrfToken, fieldErrorText } from "@/lib/api/client";

export default function SelectOrganizationPage() {
  const router = useRouter();
  const [organizationId, setOrganizationId] = useState("");
  const [workspaceSlug, setWorkspaceSlug] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await apiRequest<{ active_organization_id: string }>("/auth/switch-organization/", {
        method: "POST",
        body: { organization_id: organizationId.trim() },
      });
      clearCsrfToken();
      const targetSlug = (workspaceSlug.trim() || organizationId.trim()).toLowerCase();
      router.push(`/workspace/${encodeURIComponent(targetSlug)}`);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err
          : new ApiError(0, {
              error_code: "network_error",
              message: "Could not switch organization.",
              field_errors: {},
              request_id: "",
            })
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-canvas px-4 py-12">
      <div className="w-full max-w-sm rounded-[6px] border border-line bg-surface p-6">
        <h1 className="text-[22px] font-semibold text-ink">Select organization</h1>
        <p className="mt-1 text-sm text-muted">
          Enter an organization ID you hold an active membership for.
        </p>

        <form onSubmit={handleSubmit} className="mt-5 flex flex-col gap-4">
          <FormField
            id="organization-id"
            label="Organization ID"
            helper="UUID assigned to your organization."
            error={fieldErrorText(error, "organization_id")}
            required
          >
            <input
              id="organization-id"
              type="text"
              required
              value={organizationId}
              onChange={(e) => setOrganizationId(e.target.value)}
              className="min-h-[44px] md:min-h-[36px] rounded-[6px] border border-control bg-surface px-3 text-ink"
            />
          </FormField>

          <FormField
            id="workspace-slug"
            label="Workspace label (optional)"
            helper="Shown in the URL and top bar."
          >
            <input
              id="workspace-slug"
              type="text"
              value={workspaceSlug}
              onChange={(e) => setWorkspaceSlug(e.target.value)}
              className="min-h-[44px] md:min-h-[36px] rounded-[6px] border border-control bg-surface px-3 text-ink"
            />
          </FormField>

          {error ? <ErrorBanner error={error} /> : null}

          <Button type="submit" variant="primary" busy={busy} className="w-full">
            {busy ? "Opening workspace..." : "Open workspace"}
          </Button>
        </form>
      </div>
    </main>
  );
}
