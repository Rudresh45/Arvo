// Feedback.tsx - Renders loading skeleton, empty, unavailable, error, denied, and conflict states.
import { Button } from "@/components/ui/Button";
import { IconAlertCircle, IconInfo, IconLock } from "@/components/ui/Icons";
import type { ApiError } from "@/lib/api/client";

export function LoadingSkeleton({ rows = 5 }: { rows?: number }) {
  return (
    <div role="status" aria-live="polite" className="rounded-[8px] border border-line bg-surface p-4">
      <span className="sr-only">Loading</span>
      <div className="flex flex-col gap-3">
        {Array.from({ length: rows }).map((_, idx) => (
          <div key={idx} className="h-5 animate-pulse rounded-[6px] bg-subtle" />
        ))}
      </div>
    </div>
  );
}

export function EmptyState({
  title,
  description,
  actionLabel,
  onAction,
}: {
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
}) {
  return (
    <div className="flex flex-col items-start gap-2 rounded-[8px] border border-line bg-surface px-6 py-8">
      <h2 className="text-sm font-semibold text-ink">{title}</h2>
      <p className="max-w-lg text-sm text-muted">{description}</p>
      {actionLabel && onAction ? (
        <Button variant="primary" size="sm" onClick={onAction} className="mt-2">
          {actionLabel}
        </Button>
      ) : null}
    </div>
  );
}

export function UnavailableNotice({ title, description }: { title: string; description: string }) {
  return (
    <div className="flex items-start gap-2.5 rounded-[8px] border border-line bg-subtle/60 px-4 py-3 text-sm">
      <IconInfo className="mt-0.5 h-4 w-4 text-muted" />
      <div className="min-w-0">
        <p className="font-medium text-ink">{title}</p>
        <p className="mt-0.5 text-xs text-muted">{description}</p>
      </div>
    </div>
  );
}

export function ErrorBanner({
  error,
  onRetry,
  onReload,
}: {
  error: ApiError;
  onRetry?: () => void;
  onReload?: () => void;
}) {
  const isDenied = error.status === 403 || error.status === 404;
  const isConflict = error.status === 409;
  const isPolicy = error.errorCode === "policy_approval_required" || error.errorCode === "tax_provider_approval_required";
  const heading = isPolicy
    ? "Approval gate active"
    : isDenied
      ? "Access denied"
      : isConflict
        ? "Conflict detected"
        : error.status === 0
          ? "Network error"
          : "Something went wrong";
  const tone = isConflict
    ? "border-warning/40 bg-warning-soft/70"
    : "border-danger/35 bg-danger-soft/80";

  return (
    <div role="alert" className={`flex items-start gap-2.5 rounded-[8px] border px-4 py-3 ${tone}`}>
      {isDenied || isPolicy ? (
        <IconLock className={`mt-0.5 h-4 w-4 ${isConflict ? "text-warning" : "text-danger"}`} />
      ) : (
        <IconAlertCircle className={`mt-0.5 h-4 w-4 ${isConflict ? "text-warning" : "text-danger"}`} />
      )}
      <div className="min-w-0 flex-1">
        <p className="text-sm font-semibold text-ink">{heading}</p>
        <p className="mt-0.5 text-sm text-ink/90">{error.message}</p>
        {error.requestId ? (
          <p className="mt-1 font-mono text-[11px] text-muted">Request ID: {error.requestId}</p>
        ) : null}
        {(isConflict && onReload) || (!isDenied && !isConflict && onRetry) ? (
          <div className="mt-2.5 flex flex-wrap gap-2">
            {isConflict && onReload ? (
              <Button variant="secondary" size="sm" onClick={onReload}>Reload latest</Button>
            ) : null}
            {!isDenied && !isConflict && onRetry ? (
              <Button variant="secondary" size="sm" onClick={onRetry}>Retry</Button>
            ) : null}
          </div>
        ) : null}
      </div>
    </div>
  );
}
