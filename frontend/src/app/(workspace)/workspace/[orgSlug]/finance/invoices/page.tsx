// page.tsx - Displays server-paginated sales invoices with due dates, states, and totals.
"use client";

import { MoneyText } from "@/components/ui/MoneyText";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import type { InvoiceRecord } from "@/lib/api/types";

export default function InvoicesPage() {
  return (
    <ResourceListScreen<InvoiceRecord>
      title="Invoices"
      description="Live sales invoice list. Posting remains gated on approved M0-003 CA accounting policy."
      endpoint="/finance/invoices/"
      emptyTitle="No invoices yet"
      emptyDescription="Draft and posted invoices appear here once created."
      columns={[
        { key: "number", header: "Invoice", render: (row) => row.number ?? row.id.slice(0, 8) },
        { key: "date", header: "Date", render: (row) => row.document_date },
        { key: "due", header: "Due date", render: (row) => row.due_date },
        { key: "status", header: "Status", render: (row) => <StatusBadge status={row.status} /> },
        { key: "total", header: "Grand total", align: "right", render: (row) => <MoneyText value={row.grand_total} /> },
      ]}
    />
  );
}
