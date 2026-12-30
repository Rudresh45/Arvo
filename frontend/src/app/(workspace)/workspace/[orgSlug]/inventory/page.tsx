// page.tsx - Tabbed inventory workspace for balances, movements, transfers, adjustments, and counts.
"use client";

import { useEffect, useState } from "react";
import { useToast } from "@/components/feedback/Toast";
import { useWorkspace } from "@/components/layouts/AppShell";
import { PageHeader } from "@/components/layouts/PageHeader";
import { Button } from "@/components/ui/Button";
import { IconPlus } from "@/components/ui/Icons";
import { MoneyText } from "@/components/ui/MoneyText";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { Tabs } from "@/components/ui/Tabs";
import { EntityFormModal } from "@/features/shared/EntityFormModal";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import { apiRequest } from "@/lib/api/client";
import type {
  PaginatedResponse,
  ProductVariantRecord,
  StockAdjustmentRecord,
  StockBalanceRecord,
  StockCountRecord,
  StockMovementRecord,
  StockTransferRecord,
  WarehouseRecord,
} from "@/lib/api/types";

type InventoryTab = "balances" | "movements" | "transfers" | "adjustments" | "counts";

export default function InventoryPage() {
  const { notify } = useToast();
  const { basePath } = useWorkspace();
  const [tab, setTab] = useState<InventoryTab>("balances");
  const [warehouses, setWarehouses] = useState<WarehouseRecord[]>([]);
  const [variants, setVariants] = useState<ProductVariantRecord[]>([]);
  const [modalKind, setModalKind] = useState<"transfer" | "adjustment" | "count" | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    Promise.allSettled([
      apiRequest<PaginatedResponse<WarehouseRecord>>("/tenancy/warehouses/?limit=200"),
      apiRequest<PaginatedResponse<ProductVariantRecord>>("/masters/variants/?limit=200"),
    ]).then(([w, v]) => {
      if (w.status === "fulfilled") setWarehouses(w.value.results);
      if (v.status === "fulfilled") setVariants(v.value.results);
    });
  }, []);

  const whMap = new Map(warehouses.map((w) => [w.id, `${w.code} — ${w.name}`]));
  const varMap = new Map(variants.map((v) => [v.id, `${v.sku}${v.name ? ` — ${v.name}` : ""}`]));

  async function handleCreateTransfer(values: Record<string, string | boolean>) {
    await apiRequest("/inventory/transfers/", {
      method: "POST",
      body: {
        from_warehouse: values.from_warehouse,
        to_warehouse: values.to_warehouse,
        number: String(values.number).trim(),
        transfer_date: values.transfer_date,
      },
    });
    notify({ tone: "success", title: "Draft stock transfer created" });
    setRefreshKey((k) => k + 1);
  }

  async function handleCreateAdjustment(values: Record<string, string | boolean>) {
    await apiRequest("/inventory/adjustments/", {
      method: "POST",
      body: {
        warehouse: values.warehouse,
        number: String(values.number).trim(),
        adjustment_date: values.adjustment_date,
        reason: String(values.reason).trim(),
      },
    });
    notify({ tone: "success", title: "Draft stock adjustment created" });
    setRefreshKey((k) => k + 1);
  }

  async function handleCreateCount(values: Record<string, string | boolean>) {
    await apiRequest("/inventory/counts/", {
      method: "POST",
      body: {
        warehouse: values.warehouse,
        number: String(values.number).trim(),
        count_date: values.count_date,
      },
    });
    notify({ tone: "success", title: "Draft stock count created" });
    setRefreshKey((k) => k + 1);
  }

  const today = new Date().toISOString().slice(0, 10);

  return (
    <div className="flex flex-col gap-5">
      <PageHeader
        title="Inventory & Stock"
        description="Server-maintained balances, immutable movements, transfers, adjustments, and counts."
        breadcrumbs={[{ label: "Home", href: basePath }, { label: "Inventory" }]}
        action={
          tab === "transfers" ? (
            <Button variant="primary" size="sm" onClick={() => setModalKind("transfer")}>
              <IconPlus className="h-3.5 w-3.5" />
              New transfer
            </Button>
          ) : tab === "adjustments" ? (
            <Button variant="primary" size="sm" onClick={() => setModalKind("adjustment")}>
              <IconPlus className="h-3.5 w-3.5" />
              New adjustment
            </Button>
          ) : tab === "counts" ? (
            <Button variant="primary" size="sm" onClick={() => setModalKind("count")}>
              <IconPlus className="h-3.5 w-3.5" />
              New count
            </Button>
          ) : undefined
        }
      />

      <Tabs<InventoryTab>
        activeTab={tab}
        onChange={setTab}
        ariaLabel="Inventory sections"
        tabs={[
          { id: "balances", label: "Balances" },
          { id: "movements", label: "Movements Ledger" },
          { id: "transfers", label: "Transfers" },
          { id: "adjustments", label: "Adjustments" },
          { id: "counts", label: "Stock Counts" },
        ]}
      />

      {tab === "balances" ? (
        <ResourceListScreen<StockBalanceRecord>
          embedded
          dense
          title=""
          endpoint="/inventory/balances/"
          refreshKey={refreshKey}
          getSearchText={(r) => `${varMap.get(r.variant) ?? r.variant} ${whMap.get(r.warehouse) ?? r.warehouse}`}
          searchPlaceholder="Filter by SKU or warehouse..."
          emptyTitle="No stock balances yet"
          emptyDescription="Stock balances appear once opening stock or goods receipts are posted by the server."
          columns={[
            { key: "variant", header: "Variant", render: (r) => <span className="font-medium">{varMap.get(r.variant) ?? r.variant.slice(0, 8)}</span> },
            { key: "warehouse", header: "Warehouse", render: (r) => whMap.get(r.warehouse) ?? r.warehouse.slice(0, 8) },
            { key: "on_hand", header: "On Hand", align: "right", render: (r) => <MoneyText kind="qty" value={r.on_hand} /> },
            { key: "reserved", header: "Reserved", align: "right", render: (r) => <MoneyText kind="qty" value={r.reserved} /> },
            { key: "avg_cost", header: "Avg Unit Cost", align: "right", render: (r) => <MoneyText value={r.avg_unit_cost} /> },
            { key: "value", header: "Inventory Value", align: "right", render: (r) => <MoneyText value={r.inventory_value} className="font-medium" /> },
          ]}
        />
      ) : tab === "movements" ? (
        <ResourceListScreen<StockMovementRecord>
          embedded
          dense
          title=""
          endpoint="/inventory/movements/"
          statusOptions={["OPENING", "RECEIPT", "ISSUE", "TRANSFER_OUT", "TRANSFER_IN", "SALES_RETURN", "PURCHASE_RETURN", "ADJUSTMENT", "VALUE_ADJUST"]}
          getStatus={(r) => r.movement_kind}
          getSearchText={(r) => `${varMap.get(r.variant) ?? r.variant} ${whMap.get(r.warehouse) ?? r.warehouse} ${r.movement_kind}`}
          searchPlaceholder="Filter movements..."
          emptyTitle="No stock movements recorded"
          emptyDescription="Every posted receipt, issue, transfer, or adjustment appends an immutable ledger row here."
          columns={[
            { key: "date", header: "Effective Date", render: (r) => <span className="tabular-nums text-muted">{r.effective_date}</span> },
            { key: "kind", header: "Kind", render: (r) => <StatusBadge status={r.movement_kind} /> },
            { key: "variant", header: "Variant", render: (r) => varMap.get(r.variant) ?? r.variant.slice(0, 8) },
            { key: "warehouse", header: "Warehouse", render: (r) => whMap.get(r.warehouse) ?? r.warehouse.slice(0, 8) },
            { key: "qty", header: "Qty Delta", align: "right", render: (r) => <MoneyText kind="qty" value={r.base_qty_delta} /> },
            { key: "value", header: "Value Delta", align: "right", render: (r) => <MoneyText value={r.value_delta} /> },
          ]}
        />
      ) : tab === "transfers" ? (
        <ResourceListScreen<StockTransferRecord>
          embedded
          title=""
          endpoint="/inventory/transfers/"
          refreshKey={refreshKey}
          statusOptions={["DRAFT", "APPROVED", "IN_TRANSIT", "RECEIVED", "CANCELLED"]}
          getStatus={(r) => r.status}
          getSearchText={(r) => `${r.number} ${whMap.get(r.from_warehouse) ?? ""} ${whMap.get(r.to_warehouse) ?? ""}`}
          searchPlaceholder="Search transfer # or warehouse..."
          emptyTitle="No stock transfers"
          emptyDescription="Create a draft transfer between two distinct warehouses."
          columns={[
            { key: "number", header: "Transfer #", render: (r) => <span className="font-medium text-accent">{r.number}</span> },
            { key: "from", header: "From", render: (r) => whMap.get(r.from_warehouse) ?? r.from_warehouse.slice(0, 8) },
            { key: "to", header: "To", render: (r) => whMap.get(r.to_warehouse) ?? r.to_warehouse.slice(0, 8) },
            { key: "date", header: "Date", render: (r) => <span className="tabular-nums text-muted">{r.transfer_date}</span> },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
          ]}
        />
      ) : tab === "adjustments" ? (
        <ResourceListScreen<StockAdjustmentRecord>
          embedded
          title=""
          endpoint="/inventory/adjustments/"
          refreshKey={refreshKey}
          statusOptions={["DRAFT", "APPROVED", "POSTED", "CANCELLED"]}
          getStatus={(r) => r.status}
          getSearchText={(r) => `${r.number} ${r.reason} ${whMap.get(r.warehouse) ?? ""}`}
          searchPlaceholder="Search adjustment # or reason..."
          emptyTitle="No stock adjustments"
          emptyDescription="Create a draft adjustment when physical variance requires approval."
          columns={[
            { key: "number", header: "Adjustment #", render: (r) => <span className="font-medium text-accent">{r.number}</span> },
            { key: "wh", header: "Warehouse", render: (r) => whMap.get(r.warehouse) ?? r.warehouse.slice(0, 8) },
            { key: "date", header: "Date", render: (r) => <span className="tabular-nums text-muted">{r.adjustment_date}</span> },
            { key: "reason", header: "Reason", render: (r) => <span className="truncate">{r.reason}</span> },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
          ]}
        />
      ) : (
        <ResourceListScreen<StockCountRecord>
          embedded
          title=""
          endpoint="/inventory/counts/"
          refreshKey={refreshKey}
          statusOptions={["DRAFT", "COUNTING", "REVIEWED", "POSTED", "CANCELLED"]}
          getStatus={(r) => r.status}
          getSearchText={(r) => `${r.number} ${whMap.get(r.warehouse) ?? ""}`}
          searchPlaceholder="Search count # or warehouse..."
          emptyTitle="No stock counts"
          emptyDescription="Start a cycle count draft for a specific warehouse."
          columns={[
            { key: "number", header: "Count #", render: (r) => <span className="font-medium text-accent">{r.number}</span> },
            { key: "wh", header: "Warehouse", render: (r) => whMap.get(r.warehouse) ?? r.warehouse.slice(0, 8) },
            { key: "date", header: "Date", render: (r) => <span className="tabular-nums text-muted">{r.count_date}</span> },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
          ]}
        />
      )}

      <EntityFormModal
        open={modalKind === "transfer"}
        title="New stock transfer"
        submitLabel="Create transfer"
        fields={[
          { name: "number", label: "Transfer number", type: "text", required: true, placeholder: "TRF-001" },
          { name: "transfer_date", label: "Transfer date", type: "date", required: true },
          { name: "from_warehouse", label: "From warehouse", type: "select", required: true, options: warehouses.map((w) => ({ value: w.id, label: `${w.code} — ${w.name}` })) },
          { name: "to_warehouse", label: "To warehouse", type: "select", required: true, options: warehouses.map((w) => ({ value: w.id, label: `${w.code} — ${w.name}` })) },
        ]}
        initialValues={{ number: "", transfer_date: today, from_warehouse: warehouses[0]?.id || "", to_warehouse: warehouses[1]?.id || "" }}
        onClose={() => setModalKind(null)}
        onSubmit={handleCreateTransfer}
      />

      <EntityFormModal
        open={modalKind === "adjustment"}
        title="New stock adjustment"
        submitLabel="Create adjustment"
        fields={[
          { name: "number", label: "Adjustment number", type: "text", required: true, placeholder: "ADJ-001" },
          { name: "adjustment_date", label: "Adjustment date", type: "date", required: true },
          { name: "warehouse", label: "Warehouse", type: "select", required: true, options: warehouses.map((w) => ({ value: w.id, label: `${w.code} — ${w.name}` })) },
          { name: "reason", label: "Reason", type: "textarea", required: true },
        ]}
        initialValues={{ number: "", adjustment_date: today, warehouse: warehouses[0]?.id || "", reason: "" }}
        onClose={() => setModalKind(null)}
        onSubmit={handleCreateAdjustment}
      />

      <EntityFormModal
        open={modalKind === "count"}
        title="New stock count"
        submitLabel="Create count"
        fields={[
          { name: "number", label: "Count number", type: "text", required: true, placeholder: "CNT-001" },
          { name: "count_date", label: "Count date", type: "date", required: true },
          { name: "warehouse", label: "Warehouse", type: "select", required: true, options: warehouses.map((w) => ({ value: w.id, label: `${w.code} — ${w.name}` })) },
        ]}
        initialValues={{ number: "", count_date: today, warehouse: warehouses[0]?.id || "" }}
        onClose={() => setModalKind(null)}
        onSubmit={handleCreateCount}
      />
    </div>
  );
}
