// page.tsx - Displays server-paginated customers with credit limit and GST metadata.
"use client";

import { MoneyText } from "@/components/ui/MoneyText";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import type { CustomerRecord } from "@/lib/api/types";

export default function CustomersPage() {
  return (
    <ResourceListScreen<CustomerRecord>
      title="Customers"
      endpoint="/masters/customers/"
      emptyTitle="No customers yet"
      emptyDescription="Create customer records via the API or import CSV."
      columns={[
        { key: "code", header: "Code", render: (row) => <span className="font-medium">{row.code}</span> },
        { key: "name", header: "Name", render: (row) => row.name },
        { key: "gstin", header: "GSTIN", render: (row) => row.gstin ?? "–" },
        { key: "credit_limit", header: "Credit limit", align: "right", render: (row) => (row.credit_limit ? <MoneyText value={row.credit_limit} /> : "–") },
        { key: "status", header: "Status", render: (row) => <StatusBadge status={row.is_active ? "ACTIVE" : "INACTIVE"} /> },
      ]}
    />
  );
}
