// page.tsx - Displays warehouse stock balances with tabular quantities and average inventory value.
"use client";

import { MoneyText } from "@/components/ui/MoneyText";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import type { StockBalanceRecord } from "@/lib/api/types";

export default function InventoryPage() {
  return (
    <ResourceListScreen<StockBalanceRecord>
      title="Stock balances"
      description="Live inventory projection from immutable stock movements."
      endpoint="/inventory/balances/"
      emptyTitle="No stock balances yet"
      emptyDescription="Stock rows appear once goods receipts or opening balances are posted."
      columns={[
        { key: "variant", header: "Variant ID", render: (row) => <span className="font-mono text-xs">{row.variant.slice(0, 8)}</span> },
        { key: "warehouse", header: "Warehouse ID", render: (row) => <span className="font-mono text-xs">{row.warehouse.slice(0, 8)}</span> },
        { key: "on_hand", header: "On hand", align: "right", render: (row) => <MoneyText kind="qty" value={row.on_hand} /> },
        { key: "reserved", header: "Reserved", align: "right", render: (row) => <MoneyText kind="qty" value={row.reserved} /> },
        { key: "avg_cost", header: "Avg unit cost", align: "right", render: (row) => <MoneyText value={row.avg_unit_cost} /> },
        { key: "value", header: "Inventory value", align: "right", render: (row) => <MoneyText value={row.inventory_value} /> },
      ]}
    />
  );
}
