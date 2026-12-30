// page.tsx - Shows live authenticated workspace status, AR/AP aging summary, and pending approvals.
"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useWorkspaceSession } from "@/components/layouts/AppShell";
import { PageHeader } from "@/components/layouts/PageHeader";
import { ErrorBanner, LoadingSkeleton } from "@/components/feedback/Feedback";
import { MoneyText } from "@/components/ui/MoneyText";
import { ApiError, apiRequest, toApiError } from "@/lib/api/client";
import type { AgingReportResponse, ApprovalRecord, PaginatedResponse } from "@/lib/api/types";

export default function WorkspaceHomePage() {
  const router = useRouter();
  const me = useWorkspaceSession();
  const [arAging, setArAging] = useState<AgingReportResponse | null>(null);
  const [apAging, setApAging] = useState<AgingReportResponse | null>(null);
  const [approvals, setApprovals] = useState<ApprovalRecord[]>([]);
  const [error, setError] = useState<ApiError | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!me) {
      return;
    }
    const controller = new AbortController();
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const [arRes, apRes, appRes] = await Promise.allSettled([
          apiRequest<AgingReportResponse>("/finance/reports/aging/?direction=AR", { signal: controller.signal }),
          apiRequest<AgingReportResponse>("/finance/reports/aging/?direction=AP", { signal: controller.signal }),
          apiRequest<PaginatedResponse<ApprovalRecord>>("/workflow/approvals/?limit=10", { signal: controller.signal }),
        ]);
        for (const result of [arRes, apRes, appRes]) {
          if (result.status === "rejected") {
            const reason = result.reason;
            if (reason instanceof DOMException && reason.name === "AbortError") {
              return;
            }
            const apiErr = toApiError(reason, "Could not load workspace summary.");
            if (apiErr.status === 401) {
              router.replace("/login");
              return;
            }
            if (apiErr.status !== 403) {
              setError(apiErr);
            }
          }
        }
        if (arRes.status === "fulfilled") setArAging(arRes.value);
        if (apRes.status === "fulfilled") setApAging(apRes.value);
        if (appRes.status === "fulfilled") setApprovals(appRes.value.results);
      } finally {
        setLoading(false);
      }
    }
    void load();
    return () => controller.abort();
  }, [me, router]);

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
