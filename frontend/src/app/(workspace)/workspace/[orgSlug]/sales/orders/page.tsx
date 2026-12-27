// page.tsx - Lists sales orders with workflow document trail and draft confirmation dialog.
"use client";

import { useState } from "react";
import { DocumentTrail } from "@/components/documents/DocumentTrail";
import { ConfirmDialog } from "@/components/feedback/ConfirmDialog";
import { ErrorBanner } from "@/components/feedback/Feedback";
import { Button } from "@/components/ui/Button";
import { MoneyText } from "@/components/ui/MoneyText";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import { ApiError, apiRequest } from "@/lib/api/client";
import type { SalesOrderRecord } from "@/lib/api/types";

export default function SalesOrdersPage() {
  const [selected, setSelected] = useState<SalesOrderRecord | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  async function handleConfirm() {
    if (!selected) return;
    setBusy(true);
    setError(null);
    try {
      await apiRequest<SalesOrderRecord>(`/sales/orders/${selected.id}/confirm/`, {
        method: "POST",
        body: {},
      });
      setSelected(null);
      setRefreshKey((k) => k + 1);
    } catch (err) {
      setError(err instanceof ApiError ? err : null);
      setSelected(null);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col gap-4">
      <DocumentTrail
        steps={[
          { label: "Quote", state: "done" },
          { label: "Order", state: "current" },
          { label: "Dispatch", state: "pending" },
          { label: "Invoice", state: "pending" },
          { label: "Payment", state: "pending" },
        ]}
      />
      {error ? <ErrorBanner error={error} /> : null}
      <ResourceListScreen<SalesOrderRecord>
        title="Sales orders"
        endpoint="/sales/orders/"
        refreshKey={refreshKey}
        emptyTitle="No sales orders yet"
        emptyDescription="Create draft sales orders via the API to start fulfilling orders."
        columns={[
          { key: "number", header: "Order", render: (row) => row.number ?? row.id.slice(0, 8) },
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
                  Confirm order
                </Button>
              ) : (
                "–"
              ),
          },
        ]}
      />
      <ConfirmDialog
        open={selected !== null}
        title="Confirm sales order?"
        description={
          selected
            ? `Confirm order ${selected.number ?? selected.id.slice(0, 8)}? Draft orders must contain at least one line item.`
            : ""
        }
        confirmLabel="Confirm order"
        busy={busy}
        onConfirm={() => void handleConfirm()}
        onCancel={() => setSelected(null)}
      />
    </div>
  );
}
