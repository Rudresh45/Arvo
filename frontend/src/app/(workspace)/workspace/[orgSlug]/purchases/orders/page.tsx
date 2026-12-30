// page.tsx - Lists purchase orders with separation-of-duties approval confirmation dialog.
"use client";

import { useState } from "react";
import { ConfirmDialog } from "@/components/feedback/ConfirmDialog";
import { ErrorBanner } from "@/components/feedback/Feedback";
import { Button } from "@/components/ui/Button";
import { MoneyText } from "@/components/ui/MoneyText";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import { ApiError, apiRequest, toApiError } from "@/lib/api/client";
import type { PurchaseOrderRecord } from "@/lib/api/types";

export default function PurchaseOrdersPage() {
  const [selected, setSelected] = useState<PurchaseOrderRecord | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  async function handleApprove() {
    if (!selected) return;
    setBusy(true);
    setError(null);
    try {
      await apiRequest<PurchaseOrderRecord>(`/procurement/orders/${selected.id}/approve/`, {
        method: "POST",
        body: {},
      });
      setSelected(null);
      setRefreshKey((k) => k + 1);
    } catch (err) {
      setError(toApiError(err, "Could not approve purchase order."));
      setSelected(null);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col gap-4">
      {error ? <ErrorBanner error={error} /> : null}
      <ResourceListScreen<PurchaseOrderRecord>
        title="Purchase orders"
        endpoint="/procurement/orders/"
        refreshKey={refreshKey}
        emptyTitle="No purchase orders yet"
        emptyDescription="Draft purchase orders awaiting approval or receipt appear here."
        columns={[
          { key: "number", header: "PO", render: (row) => row.number ?? row.id.slice(0, 8) },
          { key: "date", header: "Date", render: (row) => row.document_date },
          { key: "status", header: "Status", render: (row) => <StatusBadge status={row.status} /> },
          { key: "total", header: "Grand total", align: "right", render: (row) => <MoneyText value={row.grand_total} /> },
          {
            key: "action",
            header: "Action",
            align: "right",
            render: (row) =>
              row.status === "DRAFT" ? (
                <Button variant="secondary" onClick={() => setSelected(row)}>
                  Approve PO
                </Button>
              ) : (
                "–"
              ),
          },
        ]}
      />
      <ConfirmDialog
        open={selected !== null}
        title="Approve purchase order?"
        description={
          selected
            ? `Approve PO ${selected.number ?? selected.id.slice(0, 8)}? The creator cannot approve their own order.`
            : ""
        }
        confirmLabel="Approve PO"
        busy={busy}
        onConfirm={() => void handleApprove()}
        onCancel={() => setSelected(null)}
      />
    </div>
  );
}
