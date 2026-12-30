// AgingBarChart.tsx - Renders proportional AR or AP aging buckets from real backend decimal strings.
import { MoneyText } from "@/components/ui/MoneyText";
import type { AgingReportResponse } from "@/lib/api/types";

const BUCKET_META: { key: keyof AgingReportResponse["buckets"]; label: string; color: string }[] = [
  { key: "current", label: "Current", color: "bg-success" },
  { key: "days_1_30", label: "1–30 days", color: "bg-info" },
  { key: "days_31_60", label: "31–60 days", color: "bg-warning" },
  { key: "days_61_90", label: "61–90 days", color: "bg-warning/80" },
  { key: "days_90_plus", label: "90+ days", color: "bg-danger" },
];

export function AgingBarChart({ report }: { report: AgingReportResponse }) {
  const total = Number(report.total_outstanding);
  const hasAmounts = Number.isFinite(total) && total > 0;

  if (!hasAmounts) {
    return (
      <p className="rounded-[6px] border border-dashed border-line bg-subtle/40 px-3 py-5 text-center text-xs text-muted">
        No outstanding {report.direction} balances as of {report.as_of}.
      </p>
    );
  }

  return (
    <div className="flex flex-col gap-3">
      <div className="flex h-2.5 w-full overflow-hidden rounded-[4px] bg-subtle" role="img" aria-label={`${report.direction} aging distribution`}>
        {BUCKET_META.map((b) => {
          const val = Number(report.buckets[b.key]);
          const pct = val > 0 ? Math.max(2, (val / total) * 100) : 0;
          if (pct === 0) {
            return null;
          }
          return <div key={b.key} className={`${b.color} transition-all duration-200`} style={{ width: `${pct}%` }} />;
        })}
      </div>
      <ul className="flex flex-col gap-2">
        {BUCKET_META.map((b) => {
          const raw = report.buckets[b.key];
          const val = Number(raw);
          const pct = val > 0 ? Math.round((val / total) * 100) : 0;
          return (
            <li key={b.key} className="flex items-center justify-between gap-2 text-xs">
              <span className="flex items-center gap-2 text-muted">
                <span className={`h-2 w-2 rounded-full ${b.color}`} aria-hidden="true" />
                <span>{b.label}</span>
              </span>
              <span className="flex items-center gap-2 font-medium text-ink tabular-nums">
                <MoneyText value={raw} />
                <span className="w-8 text-right text-[11px] font-normal text-muted">{pct}%</span>
              </span>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
