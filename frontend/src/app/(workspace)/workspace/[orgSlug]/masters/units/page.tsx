// page.tsx - Displays server-paginated units of measure and precision settings.
"use client";

import { StatusBadge } from "@/components/ui/StatusBadge";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import type { UnitRecord } from "@/lib/api/types";

export default function UnitsPage() {
  return (
    <ResourceListScreen<UnitRecord>
      title="Units of measure"
      endpoint="/masters/uoms/"
      emptyTitle="No units yet"
      emptyDescription="Configure base and selling units for catalog products."
      columns={[
        { key: "code", header: "Code", render: (row) => <span className="font-medium">{row.code}</span> },
        { key: "label", header: "Label", render: (row) => row.label },
        { key: "dimension", header: "Dimension", render: (row) => row.dimension },
        { key: "precision", header: "Decimals", align: "right", render: (row) => row.decimal_places },
        { key: "status", header: "Status", render: (row) => <StatusBadge status={row.is_active ? "ACTIVE" : "INACTIVE"} /> },
      ]}
    />
  );
}
