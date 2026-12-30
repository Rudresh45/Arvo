// page.tsx - Provides dual-mode owner email and staff username cookie-session sign-in.
"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { FormField } from "@/components/forms/FormField";
import { ErrorBanner } from "@/components/feedback/Feedback";
import { Button } from "@/components/ui/Button";
import { ApiError, apiRequest, clearCsrfToken, fieldErrorText, toApiError } from "@/lib/api/client";
import type { OrganizationOption } from "@/lib/api/types";

type LoginMode = "email" | "staff";

interface LoginResult {
  user_id: string;
  display_name: string;
  active_organization_id: string | null;
}

export default function LoginPage() {
  const router = useRouter();
  const [mode, setMode] = useState<LoginMode>("email");
  const [email, setEmail] = useState("");
  const [organizationSlug, setOrganizationSlug] = useState("");
  const [staffUsername, setStaffUsername] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const payload =
        mode === "email"
          ? { email: email.trim(), password }
          : {
              organization_slug: organizationSlug.trim(),
              staff_username: staffUsername.trim(),
              password,
            };
      const result = await apiRequest<LoginResult>("/auth/login/", {
        method: "POST",
        body: payload,
      });
      clearCsrfToken();
      if (mode === "staff" && result.active_organization_id) {
        router.push(`/workspace/${encodeURIComponent(organizationSlug.trim().toLowerCase())}`);
        return;
      }
      const orgs = await apiRequest<{ results: OrganizationOption[] }>("/auth/organizations/");
      const onlyOrg = orgs.results[0];
      if (orgs.results.length === 1 && onlyOrg) {
        await apiRequest<{ active_organization_id: string }>("/auth/switch-organization/", {
          method: "POST",
          body: { organization_id: onlyOrg.organization_id },
        });
        clearCsrfToken();
        router.push(`/workspace/${encodeURIComponent(onlyOrg.slug)}`);
      } else {
        router.push("/select-organization");
      }
    } catch (err) {
      setError(toApiError(err, "Could not reach the authentication server."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-canvas px-4 py-12">
      <div className="w-full max-w-sm rounded-[6px] border border-line bg-surface p-6">
        <h1 className="text-[22px] font-semibold text-ink">Sign in to Arvo ERP</h1>
        <p className="mt-1 text-sm text-muted">Use your owner email or organization staff account.</p>

        <div role="tablist" aria-label="Sign-in method" className="mt-5 grid grid-cols-2 gap-1 rounded-[6px] border border-line bg-canvas p-1">
          <button
            type="button"
            role="tab"
            aria-selected={mode === "email"}
            onClick={() => setMode("email")}
            className={`min-h-[36px] rounded-[6px] text-sm font-medium ${mode === "email" ? "bg-surface text-ink border border-line" : "text-muted"}`}
          >
            Owner email
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={mode === "staff"}
            onClick={() => setMode("staff")}
            className={`min-h-[36px] rounded-[6px] text-sm font-medium ${mode === "staff" ? "bg-surface text-ink border border-line" : "text-muted"}`}
          >
            Staff login
          </button>
        </div>

        <form onSubmit={handleSubmit} className="mt-5 flex flex-col gap-4">
          {mode === "email" ? (
            <FormField id="email" label="Email" error={fieldErrorText(error, "email")} required>
              <input
                id="email"
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="min-h-[44px] md:min-h-[36px] rounded-[6px] border border-control bg-surface px-3 text-ink"
              />
            </FormField>
          ) : (
            <>
              <FormField id="org-slug" label="Organization slug" error={fieldErrorText(error, "organization_slug")} required>
                <input
                  id="org-slug"
                  type="text"
                  required
                  value={organizationSlug}
                  onChange={(e) => setOrganizationSlug(e.target.value)}
                  className="min-h-[44px] md:min-h-[36px] rounded-[6px] border border-control bg-surface px-3 text-ink"
                />
              </FormField>
              <FormField id="staff-user" label="Staff username" error={fieldErrorText(error, "staff_username")} required>
                <input
                  id="staff-user"
                  type="text"
                  autoComplete="username"
                  required
                  value={staffUsername}
                  onChange={(e) => setStaffUsername(e.target.value)}
                  className="min-h-[44px] md:min-h-[36px] rounded-[6px] border border-control bg-surface px-3 text-ink"
                />
              </FormField>
            </>
          )}

          <FormField id="password" label="Password" error={fieldErrorText(error, "password")} required>
            <input
              id="password"
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="min-h-[44px] md:min-h-[36px] rounded-[6px] border border-control bg-surface px-3 text-ink"
            />
          </FormField>

          {error ? <ErrorBanner error={error} /> : null}

          <Button type="submit" variant="primary" busy={busy} className="w-full">
            {busy ? "Signing in..." : "Sign in"}
          </Button>
        </form>
      </div>
    </main>
  );
}
