// page.tsx - Redesigned dual-mode owner email and staff username cookie-session sign-in screen.
"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { FormField } from "@/components/forms/FormField";
import { ErrorBanner } from "@/components/feedback/Feedback";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Controls";
import { IconEye, IconEyeOff, IconLock, IconShield } from "@/components/ui/Icons";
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
  const [showPassword, setShowPassword] = useState(false);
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
    <main className="grid min-h-screen grid-cols-1 bg-canvas lg:grid-cols-12">
      <aside className="hidden flex-col justify-between bg-accent p-10 text-surface lg:col-span-5 lg:flex xl:p-14">
        <div className="flex items-center gap-2.5">
          <span className="flex h-8 w-8 items-center justify-center rounded-[6px] border border-surface/25 bg-surface/10 text-sm font-bold">
            A
          </span>
          <span className="text-base font-semibold tracking-tight">Arvo ERP</span>
        </div>

        <div className="max-w-md">
          <h2 className="text-2xl font-semibold leading-snug tracking-tight">
            Operations, stock, and accounting built for multi-branch distribution.
          </h2>
          <p className="mt-3 text-sm leading-relaxed text-surface/80">
            Role-scoped access, auditable approvals, and real-time tenant isolation across warehouses, sales orders, procurement, and finance.
          </p>
          <div className="mt-8 grid grid-cols-2 gap-4 border-t border-surface/20 pt-6 text-xs text-surface/85">
            <div className="flex items-start gap-2">
              <IconShield className="mt-0.5 h-4 w-4 text-surface/90" />
              <span>PostgreSQL row-level tenant isolation</span>
            </div>
            <div className="flex items-start gap-2">
              <IconLock className="mt-0.5 h-4 w-4 text-surface/90" />
              <span>CSRF-protected HttpOnly cookie sessions</span>
            </div>
          </div>
        </div>

        <p className="text-xs text-surface/65">Arvo ERP — Distribution & Wholesale Edition</p>
      </aside>

      <section className="flex flex-col items-center justify-center px-4 py-10 sm:px-8 lg:col-span-7">
        <div className="w-full max-w-[400px]">
          <div className="mb-6 flex items-center gap-2 lg:hidden">
            <span className="flex h-7 w-7 items-center justify-center rounded-[6px] bg-accent text-xs font-bold text-surface">
              A
            </span>
            <span className="text-base font-semibold text-ink">Arvo ERP</span>
          </div>

          <div className="rounded-[8px] border border-line bg-surface p-6 sm:p-7">
            <h1 className="text-[20px] font-semibold tracking-tight text-ink">Sign in to your workspace</h1>
            <p className="mt-1 text-sm text-muted">Choose owner email or organization staff credentials.</p>

            <div
              role="tablist"
              aria-label="Sign-in method"
              className="mt-5 grid grid-cols-2 gap-1 rounded-[6px] border border-line bg-subtle p-1"
            >
              <button
                type="button"
                role="tab"
                aria-selected={mode === "email"}
                onClick={() => {
                  setMode("email");
                  setError(null);
                }}
                className={`min-h-[34px] rounded-[5px] text-xs font-medium transition-colors duration-150 ${
                  mode === "email" ? "border border-line bg-surface text-ink shadow-xs" : "text-muted hover:text-ink"
                }`}
              >
                Owner email
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={mode === "staff"}
                onClick={() => {
                  setMode("staff");
                  setError(null);
                }}
                className={`min-h-[34px] rounded-[5px] text-xs font-medium transition-colors duration-150 ${
                  mode === "staff" ? "border border-line bg-surface text-ink shadow-xs" : "text-muted hover:text-ink"
                }`}
              >
                Staff login
              </button>
            </div>

            <form onSubmit={(e) => void handleSubmit(e)} className="mt-5 flex flex-col gap-4">
              {mode === "email" ? (
                <FormField id="email" label="Work email" error={fieldErrorText(error, "email")} required>
                  <Input
                    id="email"
                    type="email"
                    autoComplete="email"
                    placeholder="name@company.com"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                  />
                </FormField>
              ) : (
                <>
                  <FormField
                    id="org-slug"
                    label="Organization slug"
                    error={fieldErrorText(error, "organization_slug")}
                    required
                  >
                    <Input
                      id="org-slug"
                      type="text"
                      placeholder="demo-distributors"
                      required
                      value={organizationSlug}
                      onChange={(e) => setOrganizationSlug(e.target.value)}
                    />
                  </FormField>
                  <FormField
                    id="staff-user"
                    label="Staff username"
                    error={fieldErrorText(error, "staff_username")}
                    required
                  >
                    <Input
                      id="staff-user"
                      type="text"
                      autoComplete="username"
                      placeholder="demo.owner"
                      required
                      value={staffUsername}
                      onChange={(e) => setStaffUsername(e.target.value)}
                    />
                  </FormField>
                </>
              )}

              <FormField id="password" label="Password" error={fieldErrorText(error, "password")} required>
                <div className="relative">
                  <Input
                    id="password"
                    type={showPassword ? "text" : "password"}
                    autoComplete="current-password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="pr-10"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((prev) => !prev)}
                    aria-label={showPassword ? "Hide password" : "Show password"}
                    className="absolute top-1/2 right-2.5 -translate-y-1/2 rounded p-1 text-muted hover:text-ink"
                  >
                    {showPassword ? <IconEyeOff className="h-4 w-4" /> : <IconEye className="h-4 w-4" />}
                  </button>
                </div>
              </FormField>

              <div className="flex justify-end">
                <Link href="/forgot-password" className="text-xs font-medium text-accent hover:underline">
                  Forgot password?
                </Link>
              </div>

              {error ? <ErrorBanner error={error} /> : null}

              <Button type="submit" variant="primary" busy={busy} className="w-full">
                {busy ? "Signing in..." : "Sign in"}
              </Button>
            </form>

            <div className="mt-5 border-t border-line pt-4 text-center text-xs text-muted">
              New to Arvo?{" "}
              <Link href="/signup" className="font-medium text-accent hover:underline">
                Create an account
              </Link>
            </div>
          </div>
        </div>
      </section>
    </main>
  );
}
