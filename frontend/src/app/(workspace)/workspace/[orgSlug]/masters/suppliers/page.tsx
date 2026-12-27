// page.tsx - Displays server-paginated suppliers with payment terms and GST metadata.
"use client";

import { StatusBadge } from "@/components/ui/StatusBadge";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import type { SupplierRecord } from "@/lib/api/types";

export default function SuppliersPage() {
  return (
    <ResourceListScreen<SupplierRecord>
      title="Suppliers"
      endpoint="/masters/suppliers/"
      emptyTitle="No suppliers yet"
      emptyDescription="Add suppliers before recording purchase orders or bills."
      columns={[
        { key: "code", header: "Code", render: (row) => <span className="font-medium">{row.code}</span> },
        { key: "name", header: "Name", render: (row) => row.name },
        { key: "gstin", header: "GSTIN", render: (row) => row.gstin ?? "–" },
        { key: "terms", header: "Terms (days)", align: "right", render: (row) => row.payment_terms_days },
        { key: "status", header: "Status", render: (row) => <StatusBadge status={row.is_active ? "ACTIVE" : "INACTIVE"} /> },
      ]}
    />
  );
}
