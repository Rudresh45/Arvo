// Feedback.tsx - Renders loading skeleton, empty, error, denied, and conflict states using tokens.
import { Button } from "@/components/ui/Button";
import type { ApiError } from "@/lib/api/client";

export function LoadingSkeleton({ rows = 5 }: { rows?: number }) {
  return (
    <div role="status" aria-live="polite" className="rounded-[6px] border border-line bg-surface p-4">
      <span className="sr-only">Loading</span>
      <div className="flex flex-col gap-3">
        {Array.from({ length: rows }).map((_, idx) => (
          <div key={idx} className="h-5 animate-pulse rounded-[6px] bg-canvas" />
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
    <div className="flex flex-col items-start gap-2 rounded-[6px] border border-line bg-surface p-6">
      <h2 className="text-base font-semibold text-ink">{title}</h2>
      <p className="text-sm text-muted">{description}</p>
      {actionLabel && onAction ? (
        <Button variant="primary" onClick={onAction} className="mt-2">
          {actionLabel}
        </Button>
      ) : null}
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
  const heading = isDenied
    ? "Access denied"
    : isConflict
      ? "Conflict detected"
      : "Something went wrong";
  const tone = isConflict ? "border-warning/50 bg-warning/5" : "border-danger/40 bg-danger/5";

  return (
    <div role="alert" className={`flex flex-col gap-2 rounded-[6px] border p-4 ${tone}`}>
      <p className="text-sm font-semibold text-ink">{heading}</p>
      <p className="text-sm text-ink">{error.message}</p>
      {error.requestId ? (
        <p className="text-xs text-muted">Request ID: {error.requestId}</p>
      ) : null}
      <div className="flex flex-wrap gap-2 pt-1">
        {isConflict && onReload ? (
          <Button variant="secondary" onClick={onReload}>Reload latest</Button>
        ) : null}
        {!isDenied && !isConflict && onRetry ? (
          <Button variant="secondary" onClick={onRetry}>Retry</Button>
        ) : null}
      </div>
    </div>
  );
}
