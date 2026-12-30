// page.tsx - Approvals queue with separation-of-duties decision dialog and required reason capture.
"use client";

import { useState } from "react";
import { ConfirmDialog } from "@/components/feedback/ConfirmDialog";
import { ErrorBanner } from "@/components/feedback/Feedback";
import { useToast } from "@/components/feedback/Toast";
import { FormField } from "@/components/forms/FormField";
import { useWorkspace } from "@/components/layouts/AppShell";
import { Button } from "@/components/ui/Button";
import { Textarea } from "@/components/ui/Controls";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import { ApiError, apiRequest, toApiError } from "@/lib/api/client";
import type { ApprovalRecord } from "@/lib/api/types";

function describeTarget(row: ApprovalRecord): string {
  if (row.purchase_order) return `PO · ${row.purchase_order.slice(0, 8)}`;
  if (row.sales_order) return `SO · ${row.sales_order.slice(0, 8)}`;
  if (row.stock_adjustment) return `ADJ · ${row.stock_adjustment.slice(0, 8)}`;
  if (row.stock_transfer) return `TRF · ${row.stock_transfer.slice(0, 8)}`;
  return "General request";
}

export default function ApprovalsPage() {
  const { notify } = useToast();
  const { basePath } = useWorkspace();
  const [target, setTarget] = useState<{ row: ApprovalRecord; action: "APPROVE" | "REJECT" } | null>(null);
  const [decisionReason, setDecisionReason] = useState("");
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
        body: { step_no: 1, action: target.action, reason: decisionReason.trim() },
      });
      notify({ tone: "success", title: target.action === "APPROVE" ? "Request approved" : "Request rejected" });
      setTarget(null);
      setDecisionReason("");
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
        description="Maker-checker queue. Requesters cannot approve or reject their own submissions."
        breadcrumbs={[{ label: "Home", href: basePath }, { label: "Approvals" }]}
        endpoint="/workflow/approvals/"
        refreshKey={refreshKey}
        statusOptions={["PENDING", "APPROVED", "REJECTED"]}
        getStatus={(r) => r.state}
        searchPlaceholder="Search reason or request ID..."
        getSearchText={(r) => `${r.id} ${r.reason} ${describeTarget(r)}`}
        emptyTitle="No approval requests"
        emptyDescription="Pending approval requests requiring separation-of-duties review appear here."
        columns={[
          { key: "id", header: "Request", render: (row) => <span className="font-mono text-xs font-medium">{row.id.slice(0, 8)}</span> },
          { key: "target", header: "Document", render: (row) => describeTarget(row) },
          { key: "reason", header: "Reason", render: (row) => row.reason || "—" },
          { key: "created", header: "Requested", render: (row) => <span className="tabular-nums text-xs">{row.created_at.slice(0, 10)}</span> },
          { key: "state", header: "State", render: (row) => <StatusBadge status={row.state} /> },
          {
            key: "actions",
            header: "Decision",
            align: "right",
            render: (row) =>
              row.state === "PENDING" ? (
                <div className="flex justify-end gap-2">
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => {
                      setDecisionReason("");
                      setTarget({ row, action: "APPROVE" });
                    }}
                  >
                    Approve
                  </Button>
                  <Button
                    variant="danger"
                    size="sm"
                    onClick={() => {
                      setDecisionReason("");
                      setTarget({ row, action: "REJECT" });
                    }}
                  >
                    Reject
                  </Button>
                </div>
              ) : (
                "—"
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
      >
        <FormField id="decision-reason" label="Decision note (optional)">
          <Textarea
            id="decision-reason"
            rows={2}
            placeholder="Record review context for audit history..."
            value={decisionReason}
            onChange={(e) => setDecisionReason(e.target.value)}
          />
        </FormField>
      </ConfirmDialog>
    </div>
  );
}
