// page.tsx - Displays server-paginated warehouses scoped to the user's granted locations.
"use client";

import { StatusBadge } from "@/components/ui/StatusBadge";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import type { WarehouseRecord } from "@/lib/api/types";

export default function WarehousesPage() {
  return (
    <ResourceListScreen<WarehouseRecord>
      title="Warehouses"
      endpoint="/tenancy/warehouses/"
      emptyTitle="No warehouses yet"
      emptyDescription="Add a warehouse under a branch to track inventory balances."
      columns={[
        { key: "code", header: "Code", render: (row) => <span className="font-medium">{row.code}</span> },
        { key: "name", header: "Name", render: (row) => row.name },
        { key: "type", header: "Type", render: (row) => row.warehouse_type },
        { key: "status", header: "Status", render: (row) => <StatusBadge status={row.is_active ? "ACTIVE" : "INACTIVE"} /> },
      ]}
    />
  );
}
