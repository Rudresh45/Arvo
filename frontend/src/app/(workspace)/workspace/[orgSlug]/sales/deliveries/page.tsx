// page.tsx - Lists, creates, and inspects outbound deliveries linked to confirmed sales orders.
"use client";

import { useEffect, useState } from "react";
import { Modal } from "@/components/feedback/Modal";
import { UnavailableNotice } from "@/components/feedback/Feedback";
import { useToast } from "@/components/feedback/Toast";
import { useWorkspace } from "@/components/layouts/AppShell";
import { DataTable } from "@/components/tables/DataTable";
import { Button } from "@/components/ui/Button";
import { IconPlus } from "@/components/ui/Icons";
import { MoneyText } from "@/components/ui/MoneyText";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EntityFormModal } from "@/features/shared/EntityFormModal";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import { apiRequest } from "@/lib/api/client";
import type {
  DeliveryItemRecord,
  DeliveryRecord,
  PaginatedResponse,
  SalesOrderRecord,
  WarehouseRecord,
} from "@/lib/api/types";

export default function DeliveriesPage() {
  const { notify } = useToast();
  const { basePath, branches, activeBranchId, activeConfigId } = useWorkspace();
  const [orders, setOrders] = useState<SalesOrderRecord[]>([]);
  const [warehouses, setWarehouses] = useState<WarehouseRecord[]>([]);
  const [createOpen, setCreateOpen] = useState(false);
  const [active, setActive] = useState<DeliveryRecord | null>(null);
  const [items, setItems] = useState<DeliveryItemRecord[]>([]);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    Promise.allSettled([
      apiRequest<PaginatedResponse<SalesOrderRecord>>("/sales/orders/?limit=200"),
      apiRequest<PaginatedResponse<WarehouseRecord>>("/tenancy/warehouses/?limit=200"),
    ]).then(([o, w]) => {
      if (o.status === "fulfilled") setOrders(o.value.results);
      if (w.status === "fulfilled") setWarehouses(w.value.results);
    });
  }, []);

  async function openDetail(row: DeliveryRecord) {
    setActive(row);
    const res = await apiRequest<PaginatedResponse<DeliveryItemRecord>>("/sales/delivery-items/?limit=200");
    setItems(res.results.filter((i) => i.delivery === row.id));
  }

  async function handleCreate(values: Record<string, string | boolean>) {
    await apiRequest("/sales/deliveries/", {
      method: "POST",
      body: {
        branch: values.branch,
        warehouse: values.warehouse,
        sales_order: values.sales_order,
        configuration: activeConfigId,
        document_date: values.document_date,
        number: String(values.number || "").trim() || null,
      },
    });
    notify({ tone: "success", title: "Draft delivery created" });
    setRefreshKey((k) => k + 1);
  }

  const confirmedOrders = orders.filter((o) => ["CONFIRMED", "PARTIAL"].includes(o.status));
  const whMap = new Map(warehouses.map((w) => [w.id, `${w.code} — ${w.name}`]));

  return (
    <>
      <ResourceListScreen<DeliveryRecord>
        title="Deliveries"
        description="Outbound dispatches linked to confirmed sales orders and granted warehouses."
        breadcrumbs={[{ label: "Home", href: basePath }, { label: "Deliveries" }]}
        endpoint="/sales/deliveries/"
        refreshKey={refreshKey}
        statusOptions={["DRAFT", "PICKING", "READY", "DISPATCHED", "DELIVERED", "CANCELLED"]}
        getStatus={(r) => r.status}
        getSearchText={(r) => `${r.number ?? ""} ${r.sales_order} ${whMap.get(r.warehouse) ?? ""}`}
        searchPlaceholder="Search delivery #, SO, or warehouse..."
        filterPredicate={activeBranchId ? (r) => r.branch === activeBranchId : undefined}
        onRowClick={(r) => void openDetail(r)}
        emptyTitle="No deliveries yet"
        emptyDescription="Create a draft delivery against a confirmed sales order."
        emptyActionLabel="New delivery"
        onEmptyAction={() => setCreateOpen(true)}
        headerAction={
          <Button variant="primary" size="sm" onClick={() => setCreateOpen(true)}>
            <IconPlus className="h-3.5 w-3.5" />
            New delivery
          </Button>
        }
        columns={[
          { key: "number", header: "Delivery #", render: (row) => <span className="font-medium text-accent">{row.number ?? row.id.slice(0, 8)}</span> },
          { key: "date", header: "Date", render: (row) => <span className="tabular-nums text-muted">{row.document_date}</span> },
          { key: "warehouse", header: "Warehouse", render: (row) => whMap.get(row.warehouse) ?? row.warehouse.slice(0, 8) },
          { key: "order", header: "Sales Order", render: (row) => <span className="font-mono text-xs">{row.sales_order.slice(0, 8)}</span> },
          { key: "status", header: "Status", render: (row) => <StatusBadge status={row.status} /> },
        ]}
      />

      <Modal open={active !== null} variant="drawer" size="lg" title={`Delivery ${active?.number ?? active?.id.slice(0, 8) ?? ""}`} onClose={() => setActive(null)}>
        {active ? (
          <div className="flex flex-col gap-4">
            <StatusBadge status={active.status} />
            <UnavailableNotice
              title="Dispatch posting is gated pending M0-003 accounting approval"
              description="Inventory deductions and COGS postings occur only on server-side dispatch commands."
            />
            <h3 className="text-sm font-semibold text-ink">Delivery lines</h3>
            {items.length === 0 ? (
              <p className="py-6 text-center text-xs text-muted">No delivery lines recorded yet.</p>
            ) : (
              <DataTable<DeliveryItemRecord>
                dense
                rows={items}
                columns={[
                  { key: "line", header: "#", render: (r) => r.line_no },
                  { key: "variant", header: "Variant", render: (r) => <span className="font-mono text-xs">{r.variant.slice(0, 8)}</span> },
                  { key: "qty", header: "Base Qty", align: "right", render: (r) => <MoneyText kind="qty" value={r.base_qty} /> },
                  { key: "cost", header: "Unit Cost", align: "right", render: (r) => r.unit_cost ? <MoneyText value={r.unit_cost} /> : "—" },
                ]}
              />
            )}
          </div>
        ) : null}
      </Modal>

      <EntityFormModal
        open={createOpen}
        title="New draft delivery"
        description="Backend requires a CONFIRMED or PARTIAL sales order and matching branch warehouse."
        submitLabel="Create delivery"
        fields={[
          { name: "branch", label: "Branch", type: "select", required: true, options: branches.map((b) => ({ value: b.id, label: `${b.code} — ${b.name}` })) },
          { name: "warehouse", label: "Warehouse", type: "select", required: true, options: warehouses.map((w) => ({ value: w.id, label: `${w.code} — ${w.name}` })) },
          { name: "sales_order", label: "Sales order", type: "select", required: true, options: (confirmedOrders.length ? confirmedOrders : orders).map((o) => ({ value: o.id, label: `${o.number ?? o.id.slice(0, 8)} (${o.status})` })) },
          { name: "document_date", label: "Delivery date", type: "date", required: true },
          { name: "number", label: "Delivery number", type: "text" },
        ]}
        initialValues={{
          branch: activeBranchId || branches[0]?.id || "",
          warehouse: warehouses[0]?.id || "",
          sales_order: confirmedOrders[0]?.id || orders[0]?.id || "",
          document_date: new Date().toISOString().slice(0, 10),
          number: "",
        }}
        onClose={() => setCreateOpen(false)}
        onSubmit={handleCreate}
      />
    </>
  );
}
