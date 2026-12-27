// page.tsx - Shows live authenticated workspace status, AR/AP aging summary, and pending approvals.
"use client";

import { useEffect, useState } from "react";
import { PageHeader } from "@/components/layouts/PageHeader";
import { ErrorBanner, LoadingSkeleton } from "@/components/feedback/Feedback";
import { MoneyText } from "@/components/ui/MoneyText";
import { ApiError, apiRequest } from "@/lib/api/client";
import type { AgingReportResponse, ApprovalRecord, MeResponse, PaginatedResponse } from "@/lib/api/types";

export default function WorkspaceHomePage() {
  const [me, setMe] = useState<MeResponse | null>(null);
  const [arAging, setArAging] = useState<AgingReportResponse | null>(null);
  const [apAging, setApAging] = useState<AgingReportResponse | null>(null);
  const [approvals, setApprovals] = useState<ApprovalRecord[]>([]);
  const [error, setError] = useState<ApiError | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const meRes = await apiRequest<MeResponse>("/auth/me/", { signal: controller.signal });
        setMe(meRes);
        const [arRes, apRes, appRes] = await Promise.allSettled([
          apiRequest<AgingReportResponse>("/finance/reports/aging/?direction=AR", { signal: controller.signal }),
          apiRequest<AgingReportResponse>("/finance/reports/aging/?direction=AP", { signal: controller.signal }),
          apiRequest<PaginatedResponse<ApprovalRecord>>("/workflow/approvals/?limit=10", { signal: controller.signal }),
        ]);
        if (arRes.status === "fulfilled") setArAging(arRes.value);
        if (apRes.status === "fulfilled") setApAging(apRes.value);
        if (appRes.status === "fulfilled") setApprovals(appRes.value.results);
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") {
          return;
        }
        setError(
          err instanceof ApiError
            ? err
            : new ApiError(0, {
                error_code: "network_error",
                message: "Could not load workspace summary.",
                field_errors: {},
                request_id: "",
              })
        );
      } finally {
        setLoading(false);
      }
    }
    void load();
    return () => controller.abort();
  }, []);

  return (
    <section>
      <PageHeader
        title={me ? `Welcome, ${me.display_name}` : "Workspace"}
        description="Live summary pulled from the Arvo ERP backend API."
      />
      {loading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorBanner error={error} />
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <div className="rounded-[6px] border border-line bg-surface p-4">
            <p className="text-xs font-medium text-muted">Receivables outstanding</p>
            <p className="mt-2 text-lg font-semibold text-ink">
              {arAging ? <MoneyText value={arAging.total_outstanding} /> : "No access"}
            </p>
          </div>
          <div className="rounded-[6px] border border-line bg-surface p-4">
            <p className="text-xs font-medium text-muted">Payables outstanding</p>
            <p className="mt-2 text-lg font-semibold text-ink">
              {apAging ? <MoneyText value={apAging.total_outstanding} /> : "No access"}
            </p>
          </div>
          <div className="rounded-[6px] border border-line bg-surface p-4">
            <p className="text-xs font-medium text-muted">Approval items loaded</p>
            <p className="mt-2 text-lg font-semibold tabular-nums text-ink">{approvals.length}</p>
          </div>
        </div>
      )}
    </section>
  );
}
