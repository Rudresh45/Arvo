// StatusBadge.tsx - Maps API status strings to subtle non-color-only pill badges.
interface StatusMeta {
  label: string;
  classes: string;
  dot: string;
}

const STATUS_MAP: Record<string, StatusMeta> = {
  DRAFT: { label: "Draft", classes: "border-line bg-subtle text-muted", dot: "bg-muted" },
  READY: { label: "Ready", classes: "border-info/30 bg-info-soft text-info", dot: "bg-info" },
  PENDING: { label: "Pending", classes: "border-warning/35 bg-warning-soft text-warning", dot: "bg-warning" },
  PARTIAL: { label: "Partial", classes: "border-warning/35 bg-warning-soft text-warning", dot: "bg-warning" },
  OPEN: { label: "Open", classes: "border-info/30 bg-info-soft text-info", dot: "bg-info" },
  VALIDATED: { label: "Validated", classes: "border-info/30 bg-info-soft text-info", dot: "bg-info" },
  CONFIRMED: { label: "Confirmed", classes: "border-success/35 bg-success-soft text-success", dot: "bg-success" },
  APPROVED: { label: "Approved", classes: "border-success/35 bg-success-soft text-success", dot: "bg-success" },
  POSTED: { label: "Posted", classes: "border-success/35 bg-success-soft text-success", dot: "bg-success" },
  FULFILLED: { label: "Fulfilled", classes: "border-success/35 bg-success-soft text-success", dot: "bg-success" },
  RECEIVED: { label: "Received", classes: "border-success/35 bg-success-soft text-success", dot: "bg-success" },
  SETTLED: { label: "Settled", classes: "border-success/35 bg-success-soft text-success", dot: "bg-success" },
  ACTIVE: { label: "Active", classes: "border-success/35 bg-success-soft text-success", dot: "bg-success" },
  COMPLETED: { label: "Balanced", classes: "border-success/35 bg-success-soft text-success", dot: "bg-success" },
  BALANCED: { label: "Balanced", classes: "border-success/35 bg-success-soft text-success", dot: "bg-success" },
  RETIRED: { label: "Retired", classes: "border-line bg-subtle text-muted", dot: "bg-muted" },
  INACTIVE: { label: "Inactive", classes: "border-line bg-subtle text-muted", dot: "bg-muted" },
  CREDITED: { label: "Credited", classes: "border-warning/35 bg-warning-soft text-warning", dot: "bg-warning" },
  REVERSED: { label: "Reversed", classes: "border-danger/35 bg-danger-soft text-danger", dot: "bg-danger" },
  REJECTED: { label: "Rejected", classes: "border-danger/35 bg-danger-soft text-danger", dot: "bg-danger" },
  CANCELLED: { label: "Cancelled", classes: "border-danger/35 bg-danger-soft text-danger", dot: "bg-danger" },
  REVOKED: { label: "Revoked", classes: "border-danger/35 bg-danger-soft text-danger", dot: "bg-danger" },
  INBOUND: { label: "Inbound", classes: "border-success/35 bg-success-soft text-success", dot: "bg-success" },
  OUTBOUND: { label: "Outbound", classes: "border-info/30 bg-info-soft text-info", dot: "bg-info" },
};

export function StatusBadge({ status, label }: { status: string; label?: string }) {
  const key = status.toUpperCase();
  const meta = STATUS_MAP[key] ?? {
    label: status.replaceAll("_", " ").replace(/^\w/, (c) => c.toUpperCase()),
    classes: "border-line bg-subtle text-muted",
    dot: "bg-muted",
  };
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-[6px] border px-2 py-0.5 text-xs font-medium whitespace-nowrap ${meta.classes}`}>
      <span className={`h-1.5 w-1.5 rounded-full ${meta.dot}`} aria-hidden="true" />
      {label ?? meta.label}
    </span>
  );
}
