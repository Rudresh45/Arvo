// page.tsx - Shows live AR/AP aging buckets and posted-ledger trial balance from backend APIs.
"use client";

import { useCallback, useEffect, useState } from "react";
import { PageHeader } from "@/components/layouts/PageHeader";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "@/components/feedback/Feedback";
import { Button } from "@/components/ui/Button";
import { MoneyText } from "@/components/ui/MoneyText";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { ApiError, apiRequest } from "@/lib/api/client";
import type { AgingReportResponse, TrialBalanceResponse } from "@/lib/api/types";

export default function ReportsPage() {
  const [direction, setDirection] = useState<"AR" | "AP">("AR");
  const [aging, setAging] = useState<AgingReportResponse | null>(null);
  const [tb, setTb] = useState<TrialBalanceResponse | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async (dir: "AR" | "AP", signal?: AbortSignal) => {
    setLoading(true);
    setError(null);
    try {
      const [agingRes, tbRes] = await Promise.all([
        apiRequest<AgingReportResponse>(`/finance/reports/aging/?direction=${dir}`, { signal }),
        apiRequest<TrialBalanceResponse>("/finance/reports/trial-balance/", { signal }),
      ]);
      setAging(agingRes);
      setTb(tbRes);
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") {
        return;
      }
      setError(
        err instanceof ApiError
          ? err
          : new ApiError(0, {
              error_code: "network_error",
              message: "Could not load financial reports.",
              field_errors: {},
              request_id: "",
            })
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void load(direction, controller.signal);
    return () => controller.abort();
  }, [direction, load]);

  return (
    <section className="flex flex-col gap-6">
      <PageHeader
        title="Reports"
        description="Calculated exclusively from posted journal entries and live open items."
        action={
          <div className="flex gap-2">
            <Button variant={direction === "AR" ? "primary" : "secondary"} onClick={() => setDirection("AR")}>
              AR aging
            </Button>
            <Button variant={direction === "AP" ? "primary" : "secondary"} onClick={() => setDirection("AP")}>
              AP aging
            </Button>
          </div>
        }
      />
      {loading ? (
        <LoadingSkeleton rows={6} />
      ) : error ? (
        <ErrorBanner error={error} onRetry={() => void load(direction)} />
      ) : (
        <>
          {aging ? (
            <div className="rounded-[6px] border border-line bg-surface p-4">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="text-base font-semibold text-ink">
                  {aging.direction} aging as of {aging.as_of}
                </h2>
                <span className="text-sm font-semibold text-ink">
                  Total: <MoneyText value={aging.total_outstanding} />
                </span>
              </div>
              <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
                {[
                  ["Current", aging.buckets.current],
                  ["1–30 days", aging.buckets.days_1_30],
                  ["31–60 days", aging.buckets.days_31_60],
                  ["61–90 days", aging.buckets.days_61_90],
                  ["90+ days", aging.buckets.days_90_plus],
                ].map(([label, amount]) => (
                  <div key={label} className="rounded-[6px] border border-line bg-canvas p-3">
                    <p className="text-xs text-muted">{label}</p>
                    <p className="mt-1 text-sm font-semibold text-ink">
                      <MoneyText value={amount} />
                    </p>
                  </div>
                ))}
              </div>
            </div>
          ) : null}

          <div className="rounded-[6px] border border-line bg-surface p-4">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-base font-semibold text-ink">Trial balance</h2>
              {tb ? <StatusBadge status={tb.balanced ? "COMPLETED" : "REJECTED"} /> : null}
            </div>
            {!tb || tb.accounts.length === 0 ? (
              <EmptyState
                title="No posted journal lines"
                description="Posted entries appear here once CA-approved accounting posting is enabled."
              />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full border-collapse text-left text-sm">
                  <thead>
                    <tr className="h-[40px] border-b border-line bg-canvas text-xs font-medium text-muted">
                      <th className="px-3">Code</th>
                      <th className="px-3">Account</th>
                      <th className="px-3 text-right">Debit</th>
                      <th className="px-3 text-right">Credit</th>
                      <th className="px-3 text-right">Net</th>
                    </tr>
                  </thead>
                  <tbody>
                    {tb.accounts.map((row) => (
                      <tr key={row.account_code} className="h-[40px] border-b border-line last:border-b-0">
                        <td className="px-3 font-medium">{row.account_code}</td>
                        <td className="px-3">{row.account_name}</td>
                        <td className="px-3 text-right"><MoneyText value={row.debit} /></td>
                        <td className="px-3 text-right"><MoneyText value={row.credit} /></td>
                        <td className="px-3 text-right"><MoneyText value={row.net} /></td>
                      </tr>
                    ))}
                  </tbody>
                  <tfoot>
                    <tr className="h-[40px] border-t border-control font-semibold">
                      <td className="px-3" colSpan={2}>Total</td>
                      <td className="px-3 text-right"><MoneyText value={tb.total_debit} /></td>
                      <td className="px-3 text-right"><MoneyText value={tb.total_credit} /></td>
                      <td className="px-3 text-right">–</td>
                    </tr>
                  </tfoot>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </section>
  );
}
