// page.tsx - Displays server-paginated sales quotations scoped to granted branches.
"use client";

import { MoneyText } from "@/components/ui/MoneyText";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";

interface QuotationRow {
  id: string;
  number: string | null;
  document_date: string;
  valid_until: string | null;
  status: string;
  grand_total: string;
}

export default function QuotationsPage() {
  return (
    <ResourceListScreen<QuotationRow>
      title="Quotations"
      endpoint="/sales/quotations/"
      emptyTitle="No quotations yet"
      emptyDescription="Quotations prepared for customers appear here."
      columns={[
        { key: "number", header: "Quotation", render: (row) => row.number ?? row.id.slice(0, 8) },
        { key: "date", header: "Date", render: (row) => row.document_date },
        { key: "valid", header: "Valid until", render: (row) => row.valid_until ?? "–" },
        { key: "status", header: "Status", render: (row) => <StatusBadge status={row.status} /> },
        { key: "total", header: "Grand total", align: "right", render: (row) => <MoneyText value={row.grand_total} /> },
      ]}
    />
  );
}
