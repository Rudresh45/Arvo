// page.tsx - Displays server-paginated goods receipts linked to purchase orders.
"use client";

import { StatusBadge } from "@/components/ui/StatusBadge";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";

interface GoodsReceiptRow {
  id: string;
  number: string | null;
  document_date: string;
  purchase_order: string;
  status: string;
}

export default function GoodsReceiptsPage() {
  return (
    <ResourceListScreen<GoodsReceiptRow>
      title="Goods receipts"
      endpoint="/procurement/goods-receipts/"
      emptyTitle="No goods receipts yet"
      emptyDescription="Inbound receipts against approved purchase orders appear here."
      columns={[
        { key: "number", header: "GRN", render: (row) => row.number ?? row.id.slice(0, 8) },
        { key: "date", header: "Date", render: (row) => row.document_date },
        { key: "po", header: "PO", render: (row) => <span className="font-mono text-xs">{row.purchase_order.slice(0, 8)}</span> },
        { key: "status", header: "Status", render: (row) => <StatusBadge status={row.status} /> },
      ]}
    />
  );
}
