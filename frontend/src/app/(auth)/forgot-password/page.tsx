// page.tsx - Displays honest unavailable status for self-service password reset pending email API.
import Link from "next/link";
import { IconInfo } from "@/components/ui/Icons";

export default function ForgotPasswordPage() {
  return (
    <main className="flex min-h-screen items-center justify-center bg-canvas px-4 py-12">
      <div className="w-full max-w-[420px] rounded-[8px] border border-line bg-surface p-6">
        <div className="flex items-center gap-2">
          <span className="flex h-7 w-7 items-center justify-center rounded-[6px] bg-accent text-xs font-bold text-surface">
            A
          </span>
          <span className="text-sm font-semibold text-ink">Arvo ERP</span>
        </div>

        <h1 className="mt-5 text-[20px] font-semibold tracking-tight text-ink">Password reset</h1>
        <div className="mt-3 flex items-start gap-2.5 rounded-[8px] border border-line bg-subtle/60 p-3.5 text-sm">
          <IconInfo className="mt-0.5 h-4 w-4 text-muted" />
          <div className="space-y-1.5">
            <p className="font-medium text-ink">Self-service email reset is not yet enabled</p>
            <p className="text-xs leading-relaxed text-muted">
              The password reset API and transactional email adapter are pending infrastructure approval. Contact your organization administrator to reset your password safely.
            </p>
          </div>
        </div>

        <div className="mt-6 flex justify-between text-xs">
          <Link href="/login" className="font-medium text-accent hover:underline">
            Back to sign in
          </Link>
        </div>
      </div>
    </main>
  );
}
