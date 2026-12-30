// page.tsx - Lists pending approval requests with approve and reject confirmation dialogs.
"use client";

import { useState } from "react";
import { ConfirmDialog } from "@/components/feedback/ConfirmDialog";
import { ErrorBanner } from "@/components/feedback/Feedback";
import { Button } from "@/components/ui/Button";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import { ApiError, apiRequest, toApiError } from "@/lib/api/client";
import type { ApprovalRecord } from "@/lib/api/types";

export default function ApprovalsPage() {
  const [target, setTarget] = useState<{ row: ApprovalRecord; action: "APPROVE" | "REJECT" } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  async function handleDecide() {
    if (!target) return;
    setBusy(true);
    setError(null);
    try {
      await apiRequest(`/workflow/approvals/${target.row.id}/decide/`, {
        method: "POST",
        body: { step_no: 1, action: target.action, reason: "" },
      });
      setTarget(null);
      setRefreshKey((k) => k + 1);
    } catch (err) {
      setError(toApiError(err, "Could not record approval decision."));
      setTarget(null);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col gap-4">
      {error ? <ErrorBanner error={error} /> : null}
      <ResourceListScreen<ApprovalRecord>
        title="Approvals"
        endpoint="/workflow/approvals/"
        refreshKey={refreshKey}
        emptyTitle="No approval requests"
        emptyDescription="Pending approval requests requiring separation-of-duties review appear here."
        columns={[
          { key: "id", header: "Request", render: (row) => <span className="font-mono text-xs">{row.id.slice(0, 8)}</span> },
          { key: "reason", header: "Reason", render: (row) => row.reason || "–" },
          { key: "state", header: "State", render: (row) => <StatusBadge status={row.state} /> },
          {
            key: "actions",
            header: "Decision",
            align: "right",
            render: (row) =>
              row.state === "PENDING" ? (
                <div className="flex justify-end gap-2">
                  <Button variant="secondary" onClick={() => setTarget({ row, action: "APPROVE" })}>Approve</Button>
                  <Button variant="danger" onClick={() => setTarget({ row, action: "REJECT" })}>Reject</Button>
                </div>
              ) : (
                "–"
              ),
          },
        ]}
      />
      <ConfirmDialog
        open={target !== null}
        title={target?.action === "REJECT" ? "Reject request?" : "Approve request?"}
        description="The backend enforces separation of duties: requesters cannot decide their own request."
        confirmLabel={target?.action === "REJECT" ? "Reject request" : "Approve request"}
        destructive={target?.action === "REJECT"}
        busy={busy}
        onConfirm={() => void handleDecide()}
        onCancel={() => setTarget(null)}
      />
    </div>
  );
}
