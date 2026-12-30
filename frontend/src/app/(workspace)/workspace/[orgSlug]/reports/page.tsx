// page.tsx - Financial reports hub showing AR/AP aging charts and posted trial balance.
"use client";

import { useCallback, useEffect, useState } from "react";
import { AgingBarChart } from "@/components/charts/AgingBarChart";
import { EmptyState, ErrorBanner, LoadingSkeleton, UnavailableNotice } from "@/components/feedback/Feedback";
import { useWorkspace } from "@/components/layouts/AppShell";
import { PageHeader } from "@/components/layouts/PageHeader";
import { Button } from "@/components/ui/Button";
import { DatePicker } from "@/components/ui/Controls";
import { MoneyText } from "@/components/ui/MoneyText";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { Tabs } from "@/components/ui/Tabs";
import { ApiError, apiRequest, toApiError } from "@/lib/api/client";
import type { AgingReportResponse, TrialBalanceResponse } from "@/lib/api/types";

type ReportTab = "aging" | "trial_balance" | "statements";

export default function ReportsPage() {
  const { basePath } = useWorkspace();
  const [tab, setTab] = useState<ReportTab>("aging");
  const [direction, setDirection] = useState<"AR" | "AP">("AR");
  const [asOf, setAsOf] = useState(() => new Date().toISOString().slice(0, 10));
  const [aging, setAging] = useState<AgingReportResponse | null>(null);
  const [tb, setTb] = useState<TrialBalanceResponse | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async (dir: "AR" | "AP", date: string, signal?: AbortSignal) => {
    setLoading(true);
    setError(null);
    try {
      const qs = new URLSearchParams({ direction: dir, as_of: date }).toString();
      const [agingRes, tbRes] = await Promise.all([
        apiRequest<AgingReportResponse>(`/finance/reports/aging/?${qs}`, { signal }),
        apiRequest<TrialBalanceResponse>("/finance/reports/trial-balance/", { signal }),
      ]);
      setAging(agingRes);
      setTb(tbRes);
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") {
        return;
      }
      setError(toApiError(err, "Could not load financial reports."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void load(direction, asOf, controller.signal);
    return () => controller.abort();
  }, [direction, asOf, load]);

  return (
    <section className="flex flex-col gap-5">
      <PageHeader
        title="Financial Reports"
        description="Calculated exclusively on the server from posted journal entries and live open items."
        breadcrumbs={[{ label: "Home", href: basePath }, { label: "Reports" }]}
      />

      <Tabs<ReportTab>
        activeTab={tab}
        onChange={setTab}
        ariaLabel="Report views"
        tabs={[
          { id: "aging", label: "AR / AP Aging" },
          { id: "trial_balance", label: "Trial Balance", count: tb?.accounts.length },
          { id: "statements", label: "P&L / Balance Sheet" },
        ]}
      />

      {loading ? (
        <LoadingSkeleton rows={6} />
      ) : error ? (
        <ErrorBanner error={error} onRetry={() => void load(direction, asOf)} />
      ) : null}

      {!loading && !error && tab === "aging" ? (
        <div className="flex flex-col gap-4">
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-[8px] border border-line bg-surface p-3.5">
            <div className="flex items-center gap-2">
              <Button variant={direction === "AR" ? "primary" : "secondary"} size="sm" onClick={() => setDirection("AR")}>
                Receivables (AR)
              </Button>
              <Button variant={direction === "AP" ? "primary" : "secondary"} size="sm" onClick={() => setDirection("AP")}>
                Payables (AP)
              </Button>
            </div>
            <div className="flex items-center gap-2">
              <label htmlFor="report-as-of" className="text-xs font-medium text-muted">
                As of
              </label>
              <div className="w-40">
                <DatePicker id="report-as-of" value={asOf} onChange={(e) => setAsOf(e.target.value)} />
              </div>
            </div>
          </div>

          {aging ? (
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
              <div className="rounded-[8px] border border-line bg-surface p-4 lg:col-span-2">
                <div className="mb-3 flex items-center justify-between gap-3">
                  <h2 className="text-sm font-semibold text-ink">
                    {aging.direction} aging as of {aging.as_of}
                  </h2>
                  <span className="text-sm font-semibold text-ink">
                    Total: <MoneyText value={aging.total_outstanding} />
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
                  {[
                    ["Current", aging.buckets.current],
                    ["1–30 days", aging.buckets.days_1_30],
                    ["31–60 days", aging.buckets.days_31_60],
                    ["61–90 days", aging.buckets.days_61_90],
                    ["90+ days", aging.buckets.days_90_plus],
                  ].map(([label, amount]) => (
                    <div key={label} className="rounded-[6px] border border-line bg-canvas p-3">
                      <p className="text-[11px] font-medium text-muted">{label}</p>
                      <p className="mt-1 text-sm font-semibold text-ink tabular-nums">
                        <MoneyText value={amount} />
                      </p>
                    </div>
                  ))}
                </div>
              </div>

              <div className="rounded-[8px] border border-line bg-surface p-4">
                <h2 className="mb-3 text-sm font-semibold text-ink">Distribution</h2>
                <AgingBarChart report={aging} />
              </div>
            </div>
          ) : null}
        </div>
      ) : null}

      {!loading && !error && tab === "trial_balance" ? (
        <div className="rounded-[8px] border border-line bg-surface p-4">
          <div className="mb-3 flex items-center justify-between gap-3">
            <div>
              <h2 className="text-sm font-semibold text-ink">Trial Balance</h2>
              <p className="text-xs text-muted">Aggregated directly from posted journal lines.</p>
            </div>
            {tb ? (
              <StatusBadge status={tb.balanced ? "COMPLETED" : "REJECTED"} label={tb.balanced ? "Balanced" : "Out of balance"} />
            ) : null}
          </div>
          {!tb || tb.accounts.length === 0 ? (
            <EmptyState
              title="No posted journal lines"
              description="Posted entries appear here once CA-approved accounting posting (M0-003) is enabled."
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-sm">
                <thead>
                  <tr className="h-[38px] border-b border-line bg-subtle/60 text-xs font-medium text-muted">
                    <th className="px-3">Code</th>
                    <th className="px-3">Account</th>
                    <th className="px-3">Type</th>
                    <th className="px-3 text-right">Debit</th>
                    <th className="px-3 text-right">Credit</th>
                    <th className="px-3 text-right">Net</th>
                  </tr>
                </thead>
                <tbody>
                  {tb.accounts.map((row) => (
                    <tr key={row.account_code} className="h-[38px] border-b border-line last:border-b-0 hover:bg-subtle/40">
                      <td className="px-3 font-medium tabular-nums">{row.account_code}</td>
                      <td className="px-3">{row.account_name}</td>
                      <td className="px-3 text-xs text-muted">{row.account_type}</td>
                      <td className="px-3 text-right"><MoneyText value={row.debit} /></td>
                      <td className="px-3 text-right"><MoneyText value={row.credit} /></td>
                      <td className="px-3 text-right"><MoneyText value={row.net} /></td>
                    </tr>
                  ))}
                </tbody>
                <tfoot>
                  <tr className="h-[40px] border-t border-control bg-subtle/40 font-semibold">
                    <td className="px-3" colSpan={3}>Total</td>
                    <td className="px-3 text-right"><MoneyText value={tb.total_debit} /></td>
                    <td className="px-3 text-right"><MoneyText value={tb.total_credit} /></td>
                    <td className="px-3 text-right">—</td>
                  </tr>
                </tfoot>
              </table>
            </div>
          )}
        </div>
      ) : null}

      {tab === "statements" ? (
        <UnavailableNotice
          title="Profit & Loss, Balance Sheet, and sales trend reports pending"
          description="No verified backend endpoints exist yet for time-series sales performance, P&L, or Balance Sheet statements. They are scheduled after M0-003 accounting policy approval."
        />
      ) : null}
    </section>
  );
}
