// page.tsx - Enterprise sign-up UI matching login with real password validation and honest API gate.
"use client";

import Link from "next/link";
import { useMemo, useState, type FormEvent } from "react";
import { UnavailableNotice } from "@/components/feedback/Feedback";
import { FormField } from "@/components/forms/FormField";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Controls";
import { IconBarChart, IconBox, IconCheckCircle, IconEye, IconEyeOff, IconShoppingCart } from "@/components/ui/Icons";
import { evaluatePassword, slugifyOrganization } from "@/lib/auth/passwordPolicy";

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const SLUG_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;

const STRENGTH_BAR_CLASSES: Record<number, string> = {
  1: "bg-danger",
  2: "bg-warning",
  3: "bg-info",
  4: "bg-success",
};

export default function SignUpPage() {
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [businessName, setBusinessName] = useState("");
  const [slug, setSlug] = useState("");
  const [slugEdited, setSlugEdited] = useState(false);
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [touched, setTouched] = useState<Record<string, boolean>>({});
  const [submitNotice, setSubmitNotice] = useState(false);

  const effectiveSlug = slugEdited ? slug : slugifyOrganization(businessName);
  const pwEval = useMemo(() => evaluatePassword(password, email, fullName), [password, email, fullName]);

  const errors = useMemo(() => {
    const next: Record<string, string> = {};
    if (touched.fullName && !fullName.trim()) next.fullName = "Enter your full name.";
    if (touched.email && !EMAIL_RE.test(email.trim())) next.email = "Enter a valid work email address.";
    if (touched.businessName && !businessName.trim()) next.businessName = "Enter your business legal name.";
    if (touched.slug && !SLUG_RE.test(effectiveSlug)) {
      next.slug = "Use lowercase letters, numbers, and single hyphens only.";
    }
    if (touched.password && !pwEval.valid) {
      next.password = "Password must meet all requirements below.";
    }
    if (touched.confirmPassword && confirmPassword !== password) {
      next.confirmPassword = "Passwords do not match.";
    }
    return next;
  }, [touched, fullName, email, businessName, effectiveSlug, pwEval.valid, confirmPassword, password]);

  const markTouched = (field: string) => setTouched((prev) => ({ ...prev, [field]: true }));

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setTouched({
      fullName: true,
      email: true,
      businessName: true,
      slug: true,
      password: true,
      confirmPassword: true,
    });
    setSubmitNotice(true);
  }

  return (
    <main className="grid min-h-screen grid-cols-1 bg-canvas lg:grid-cols-12">
      <aside className="animate-fade-in relative hidden flex-col justify-between overflow-hidden bg-accent p-10 text-surface lg:col-span-5 lg:flex xl:p-14">
        <svg
          aria-hidden="true"
          viewBox="0 0 400 400"
          className="pointer-events-none absolute -right-24 -bottom-24 h-[420px] w-[420px] text-surface/10"
          fill="none"
          stroke="currentColor"
          strokeWidth="1"
        >
          <rect x="40" y="40" width="140" height="140" rx="8" />
          <rect x="196" y="40" width="140" height="140" rx="8" />
          <rect x="40" y="196" width="140" height="140" rx="8" />
          <rect x="196" y="196" width="140" height="140" rx="8" />
          <path d="M110 110h156M110 266h156M110 110v156M266 110v156" />
        </svg>

        <div className="relative z-10 flex items-center gap-2.5">
          <span className="flex h-8 w-8 items-center justify-center rounded-[6px] border border-surface/25 bg-surface/10 text-sm font-bold">
            A
          </span>
          <span className="text-base font-semibold tracking-tight">Arvo ERP</span>
        </div>

        <div className="relative z-10 max-w-md">
          <h2 className="text-2xl leading-snug font-semibold tracking-tight">
            Start managing your business smarter.
          </h2>
          <p className="mt-3 text-sm leading-relaxed text-surface/80">
            Arvo ERP unifies distribution workflows, stock integrity, and financial controls in one multi-tenant workspace built for growing teams.
          </p>
          <ul className="mt-8 flex flex-col gap-3.5 border-t border-surface/20 pt-6 text-sm text-surface/90">
            <li className="flex items-center gap-3">
              <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-[6px] border border-surface/20 bg-surface/10">
                <IconShoppingCart className="h-4 w-4" />
              </span>
              <span>Manage sales and purchases.</span>
            </li>
            <li className="flex items-center gap-3">
              <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-[6px] border border-surface/20 bg-surface/10">
                <IconBox className="h-4 w-4" />
              </span>
              <span>Control inventory across branches.</span>
            </li>
            <li className="flex items-center gap-3">
              <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-[6px] border border-surface/20 bg-surface/10">
                <IconBarChart className="h-4 w-4" />
              </span>
              <span>Monitor business performance.</span>
            </li>
          </ul>
        </div>

        <p className="relative z-10 text-xs text-surface/65">Arvo ERP — Distribution &amp; Wholesale Edition</p>
      </aside>

      <section className="flex flex-col items-center justify-center px-4 py-8 sm:px-8 lg:col-span-7">
        <div className="animate-slide-up w-full max-w-[460px]">
          <div className="mb-5 flex items-center gap-2 lg:hidden">
            <span className="flex h-7 w-7 items-center justify-center rounded-[6px] bg-accent text-xs font-bold text-surface">
              A
            </span>
            <span className="text-base font-semibold text-ink">Arvo ERP</span>
          </div>

          <div className="rounded-[8px] border border-line bg-surface p-6 sm:p-7">
            <h1 className="text-[20px] font-semibold tracking-tight text-ink">Create your Arvo account</h1>
            <p className="mt-1 text-sm text-muted">
              Set up your business workspace and get started with Arvo ERP.
            </p>

            <div className="mt-4">
              <UnavailableNotice
                title="Self-service registration is not yet connected"
                description="No backend registration API exists yet (auth currently supports login, org switching, and session management). You can validate the fields supported by the user and organization models below, but account creation is disabled until the registration endpoint is approved."
              />
            </div>

            <form onSubmit={handleSubmit} noValidate className="mt-5 flex flex-col gap-4">
              <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
                <FormField id="signup-name" label="Full name" error={errors.fullName} required>
                  <Input
                    id="signup-name"
                    type="text"
                    autoComplete="name"
                    placeholder="Ravi Kumar"
                    maxLength={160}
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    onBlur={() => markTouched("fullName")}
                  />
                </FormField>

                <FormField id="signup-email" label="Work email" error={errors.email} required>
                  <Input
                    id="signup-email"
                    type="email"
                    autoComplete="email"
                    placeholder="name@company.com"
                    maxLength={254}
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    onBlur={() => markTouched("email")}
                  />
                </FormField>
              </div>

              <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
                <FormField id="signup-business" label="Business legal name" error={errors.businessName} required>
                  <Input
                    id="signup-business"
                    type="text"
                    autoComplete="organization"
                    placeholder="Kaveri Traders Pvt. Ltd."
                    maxLength={250}
                    required
                    value={businessName}
                    onChange={(e) => setBusinessName(e.target.value)}
                    onBlur={() => markTouched("businessName")}
                  />
                </FormField>

                <FormField
                  id="signup-slug"
                  label="Workspace slug"
                  helper="Used in your workspace URL."
                  error={errors.slug}
                  required
                >
                  <Input
                    id="signup-slug"
                    type="text"
                    placeholder="kaveri-traders"
                    maxLength={100}
                    required
                    value={effectiveSlug}
                    onChange={(e) => {
                      setSlugEdited(true);
                      setSlug(e.target.value.toLowerCase());
                    }}
                    onBlur={() => markTouched("slug")}
                  />
                </FormField>
              </div>

              <FormField id="signup-password" label="Password" error={errors.password} required>
                <div className="relative">
                  <Input
                    id="signup-password"
                    type={showPassword ? "text" : "password"}
                    autoComplete="new-password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    onBlur={() => markTouched("password")}
                    className="pr-11"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((prev) => !prev)}
                    aria-label={showPassword ? "Hide password" : "Show password"}
                    className="absolute top-1/2 right-0 flex h-[42px] w-[42px] -translate-y-1/2 items-center justify-center rounded-[6px] text-muted transition-colors duration-150 hover:text-ink"
                  >
                    {showPassword ? <IconEyeOff className="h-4 w-4" /> : <IconEye className="h-4 w-4" />}
                  </button>
                </div>

                <div className="mt-2 flex items-center gap-2" aria-live="polite">
                  <div className="grid flex-1 grid-cols-4 gap-1">
                    {[1, 2, 3, 4].map((step) => (
                      <span
                        key={step}
                        className={`h-1.5 rounded-[4px] transition-colors duration-200 ${
                          pwEval.score >= step ? STRENGTH_BAR_CLASSES[pwEval.score] : "bg-subtle"
                        }`}
                      />
                    ))}
                  </div>
                  <span className="w-16 text-right text-[11px] font-medium text-muted">
                    {password.length > 0 ? pwEval.label : "Strength"}
                  </span>
                </div>

                <ul className="mt-2 grid grid-cols-1 gap-1 sm:grid-cols-2">
                  {pwEval.rules.map((rule) => (
                    <li
                      key={rule.id}
                      className={`flex items-center gap-1.5 text-[11px] transition-colors duration-150 ${
                        rule.passed ? "text-success" : "text-muted"
                      }`}
                    >
                      <IconCheckCircle className="h-3.5 w-3.5" />
                      <span>{rule.label}</span>
                    </li>
                  ))}
                </ul>
              </FormField>

              <FormField id="signup-confirm" label="Confirm password" error={errors.confirmPassword} required>
                <div className="relative">
                  <Input
                    id="signup-confirm"
                    type={showConfirm ? "text" : "password"}
                    autoComplete="new-password"
                    required
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    onBlur={() => markTouched("confirmPassword")}
                    className="pr-11"
                  />
                  <button
                    type="button"
                    onClick={() => setShowConfirm((prev) => !prev)}
                    aria-label={showConfirm ? "Hide confirm password" : "Show confirm password"}
                    className="absolute top-1/2 right-0 flex h-[42px] w-[42px] -translate-y-1/2 items-center justify-center rounded-[6px] text-muted transition-colors duration-150 hover:text-ink"
                  >
                    {showConfirm ? <IconEyeOff className="h-4 w-4" /> : <IconEye className="h-4 w-4" />}
                  </button>
                </div>
              </FormField>

              <p className="text-[11px] leading-relaxed text-muted">
                V1 organizations default to INR currency and Asia/Kolkata timezone. Mobile number, business type, address, and terms/privacy pages are omitted until supported by the onboarding API.
              </p>

              {submitNotice ? (
                <p role="alert" className="animate-fade-in rounded-[6px] border border-warning/40 bg-warning-soft/70 px-3 py-2 text-xs text-ink">
                  Registration cannot be submitted yet because the backend does not expose a signup endpoint.
                </p>
              ) : null}

              <Button type="submit" variant="primary" disabled aria-describedby="signup-api-note" className="w-full">
                Create account (API pending)
              </Button>
              <p id="signup-api-note" className="sr-only">
                Account creation is disabled until the backend registration endpoint is approved and implemented.
              </p>
            </form>

            <div className="mt-5 border-t border-line pt-4 text-center text-xs text-muted">
              Already have an account?{" "}
              <Link href="/login" className="font-medium text-accent hover:underline">
                Sign in
              </Link>
            </div>
          </div>
        </div>
      </section>
    </main>
  );
}
