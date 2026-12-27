// page.tsx - Displays server-paginated supplier bills with supplier invoice reference and totals.
"use client";

import { MoneyText } from "@/components/ui/MoneyText";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import type { SupplierBillRecord } from "@/lib/api/types";

export default function SupplierBillsPage() {
  return (
    <ResourceListScreen<SupplierBillRecord>
      title="Supplier bills"
      endpoint="/finance/supplier-bills/"
      emptyTitle="No supplier bills yet"
      emptyDescription="Supplier bills matched to receipts appear here."
      columns={[
        { key: "inv_no", header: "Supplier invoice", render: (row) => row.supplier_invoice_number },
        { key: "date", header: "Date", render: (row) => row.document_date },
        { key: "due", header: "Due date", render: (row) => row.due_date },
        { key: "status", header: "Status", render: (row) => <StatusBadge status={row.status} /> },
        { key: "total", header: "Grand total", align: "right", render: (row) => <MoneyText value={row.grand_total} /> },
      ]}
    />
  );
}
