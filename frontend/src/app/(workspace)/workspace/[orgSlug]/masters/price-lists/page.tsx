// page.tsx - Displays server-paginated price lists and effective validity dates.
"use client";

import { StatusBadge } from "@/components/ui/StatusBadge";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import type { PriceListRecord } from "@/lib/api/types";

export default function PriceListsPage() {
  return (
    <ResourceListScreen<PriceListRecord>
      title="Price lists"
      endpoint="/masters/price-lists/"
      emptyTitle="No price lists yet"
      emptyDescription="Create price lists to apply structured selling rates."
      columns={[
        { key: "code", header: "Code", render: (row) => <span className="font-medium">{row.code}</span> },
        { key: "name", header: "Name", render: (row) => row.name },
        { key: "currency", header: "Currency", render: (row) => row.currency },
        { key: "valid_from", header: "Valid from", render: (row) => row.valid_from },
        { key: "status", header: "Status", render: (row) => <StatusBadge status={row.is_active ? "ACTIVE" : "INACTIVE"} /> },
      ]}
    />
  );
}
