// DocumentSheet.tsx - Provides reusable ERP document layout with metadata grid, timeline, and totals panel.
import type { ReactNode } from "react";
import { DocumentTrail, type TrailStep } from "@/components/documents/DocumentTrail";
import { MoneyText } from "@/components/ui/MoneyText";

export interface DocumentMetaItem {
  label: string;
  value: ReactNode;
}

export interface DocumentTotalRow {
  label: string;
  value: string;
  emphasize?: boolean;
}

export function DocumentSheet({
  timeline,
  metadata,
  notes,
  totals,
  children,
}: {
  timeline?: TrailStep[];
  metadata: DocumentMetaItem[];
  notes?: string;
  totals?: DocumentTotalRow[];
  children: ReactNode;
}) {
  return (
    <div className="flex flex-col gap-5">
      {timeline && timeline.length > 0 ? (
        <div className="rounded-[8px] border border-line bg-surface px-4 py-3">
          <p className="mb-1 text-[11px] font-semibold tracking-wider text-muted uppercase">Workflow Timeline</p>
          <DocumentTrail steps={timeline} />
        </div>
      ) : null}

      <div className="rounded-[8px] border border-line bg-surface p-4">
        <dl className="grid grid-cols-2 gap-x-6 gap-y-3.5 sm:grid-cols-3 lg:grid-cols-4">
          {metadata.map((item) => (
            <div key={item.label} className="min-w-0">
              <dt className="text-[11px] font-medium tracking-wide text-muted uppercase">{item.label}</dt>
              <dd className="mt-0.5 truncate text-sm font-medium text-ink">{item.value}</dd>
            </div>
          ))}
        </dl>
      </div>

      {children}

      {notes || (totals && totals.length > 0) ? (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
          <div className="rounded-[8px] border border-line bg-surface p-4 lg:col-span-2">
            <p className="text-[11px] font-semibold tracking-wider text-muted uppercase">Notes & References</p>
            <p className="mt-1.5 text-sm whitespace-pre-wrap text-ink/90">{notes?.trim() || "No notes recorded."}</p>
          </div>
          {totals && totals.length > 0 ? (
            <div className="rounded-[8px] border border-line bg-surface p-4">
              <p className="mb-2 text-[11px] font-semibold tracking-wider text-muted uppercase">Server-Calculated Totals</p>
              <dl className="flex flex-col gap-2">
                {totals.map((row) => (
                  <div
                    key={row.label}
                    className={`flex items-center justify-between gap-3 ${
                      row.emphasize ? "border-t border-line pt-2 text-sm font-semibold text-ink" : "text-sm text-muted"
                    }`}
                  >
                    <dt>{row.label}</dt>
                    <dd className={row.emphasize ? "text-ink" : "text-ink/90"}>
                      <MoneyText value={row.value} />
                    </dd>
                  </div>
                ))}
              </dl>
            </div>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
