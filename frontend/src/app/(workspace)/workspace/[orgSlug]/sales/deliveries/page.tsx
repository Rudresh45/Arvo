// page.tsx - Displays server-paginated outbound deliveries scoped to granted warehouses.
"use client";

import { StatusBadge } from "@/components/ui/StatusBadge";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";

interface DeliveryRow {
  id: string;
  number: string | null;
  document_date: string;
  status: string;
  sales_order: string;
}

export default function DeliveriesPage() {
  return (
    <ResourceListScreen<DeliveryRow>
      title="Deliveries"
      endpoint="/sales/deliveries/"
      emptyTitle="No deliveries yet"
      emptyDescription="Dispatched deliveries linked to sales orders appear here."
      columns={[
        { key: "number", header: "Delivery", render: (row) => row.number ?? row.id.slice(0, 8) },
        { key: "date", header: "Date", render: (row) => row.document_date },
        { key: "order", header: "Sales order", render: (row) => <span className="font-mono text-xs">{row.sales_order.slice(0, 8)}</span> },
        { key: "status", header: "Status", render: (row) => <StatusBadge status={row.status} /> },
      ]}
    />
  );
}
