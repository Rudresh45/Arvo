// StatusBadge.tsx - Maps API record states to sentence-case text and design token colors.
interface StatusMeta {
  label: string;
  classes: string;
}

const STATUS_MAP: Record<string, StatusMeta> = {
  DRAFT: { label: "Draft", classes: "border-line bg-canvas text-muted" },
  READY: { label: "Ready", classes: "border-accent/40 bg-accent/10 text-accent" },
  PENDING: { label: "Pending", classes: "border-warning/40 bg-warning/10 text-warning" },
  PARTIAL: { label: "Partial", classes: "border-warning/40 bg-warning/10 text-warning" },
  OPEN: { label: "Open", classes: "border-accent/40 bg-accent/10 text-accent" },
  CONFIRMED: { label: "Confirmed", classes: "border-success/40 bg-success/10 text-success" },
  APPROVED: { label: "Approved", classes: "border-success/40 bg-success/10 text-success" },
  POSTED: { label: "Posted", classes: "border-success/40 bg-success/10 text-success" },
  SETTLED: { label: "Settled", classes: "border-success/40 bg-success/10 text-success" },
  ACTIVE: { label: "Active", classes: "border-success/40 bg-success/10 text-success" },
  COMPLETED: { label: "Completed", classes: "border-success/40 bg-success/10 text-success" },
  REVERSED: { label: "Reversed", classes: "border-danger/40 bg-danger/10 text-danger" },
  REJECTED: { label: "Rejected", classes: "border-danger/40 bg-danger/10 text-danger" },
  CANCELLED: { label: "Cancelled", classes: "border-danger/40 bg-danger/10 text-danger" },
  CREDITED: { label: "Credited", classes: "border-warning/40 bg-warning/10 text-warning" },
  INACTIVE: { label: "Inactive", classes: "border-line bg-canvas text-muted" },
};

export function StatusBadge({ status }: { status: string }) {
  const key = status.toUpperCase();
  const meta = STATUS_MAP[key] ?? {
    label: status.charAt(0).toUpperCase() + status.slice(1).toLowerCase(),
    classes: "border-line bg-canvas text-muted",
  };
  return (
    <span
      className={`inline-flex items-center rounded-[6px] border px-2 py-0.5 text-xs font-medium ${meta.classes}`}
    >
      {meta.label}
    </span>
  );
}
