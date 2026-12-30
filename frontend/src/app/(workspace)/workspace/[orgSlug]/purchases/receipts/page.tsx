// page.tsx - Lists, creates, and inspects goods receipts linked to approved purchase orders.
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
  GoodsReceiptItemRecord,
  GoodsReceiptRecord,
  PaginatedResponse,
  PurchaseOrderRecord,
  WarehouseRecord,
} from "@/lib/api/types";

export default function GoodsReceiptsPage() {
  const { notify } = useToast();
  const { basePath, branches, activeBranchId, activeConfigId } = useWorkspace();
  const [pos, setPos] = useState<PurchaseOrderRecord[]>([]);
  const [warehouses, setWarehouses] = useState<WarehouseRecord[]>([]);
  const [createOpen, setCreateOpen] = useState(false);
  const [active, setActive] = useState<GoodsReceiptRecord | null>(null);
  const [items, setItems] = useState<GoodsReceiptItemRecord[]>([]);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    Promise.allSettled([
      apiRequest<PaginatedResponse<PurchaseOrderRecord>>("/procurement/orders/?limit=200"),
      apiRequest<PaginatedResponse<WarehouseRecord>>("/tenancy/warehouses/?limit=200"),
    ]).then(([p, w]) => {
      if (p.status === "fulfilled") setPos(p.value.results);
      if (w.status === "fulfilled") setWarehouses(w.value.results);
    });
  }, []);

  async function openDetail(row: GoodsReceiptRecord) {
    setActive(row);
    const res = await apiRequest<PaginatedResponse<GoodsReceiptItemRecord>>("/procurement/goods-receipt-items/?limit=200");
    setItems(res.results.filter((i) => i.goods_receipt === row.id));
  }

  async function handleCreate(values: Record<string, string | boolean>) {
    await apiRequest("/procurement/goods-receipts/", {
      method: "POST",
      body: {
        branch: values.branch,
        warehouse: values.warehouse,
        purchase_order: values.purchase_order,
        configuration: activeConfigId,
        document_date: values.document_date,
        number: String(values.number || "").trim() || null,
      },
    });
    notify({ tone: "success", title: "Draft goods receipt created" });
    setRefreshKey((k) => k + 1);
  }

  const approvedPos = pos.filter((p) => ["APPROVED", "PARTIAL"].includes(p.status));
  const whMap = new Map(warehouses.map((w) => [w.id, `${w.code} — ${w.name}`]));

  return (
    <>
      <ResourceListScreen<GoodsReceiptRecord>
        title="Goods Receipts"
        description="Inbound stock receipts linked to approved purchase orders and warehouses."
        breadcrumbs={[{ label: "Home", href: basePath }, { label: "Goods Receipts" }]}
        endpoint="/procurement/goods-receipts/"
        refreshKey={refreshKey}
        statusOptions={["DRAFT", "POSTED", "CANCELLED"]}
        getStatus={(r) => r.status}
        getSearchText={(r) => `${r.number ?? ""} ${r.purchase_order} ${whMap.get(r.warehouse) ?? ""}`}
        searchPlaceholder="Search GRN #, PO, or warehouse..."
        filterPredicate={activeBranchId ? (r) => r.branch === activeBranchId : undefined}
        onRowClick={(r) => void openDetail(r)}
        emptyTitle="No goods receipts yet"
        emptyDescription="Create a draft goods receipt against an approved purchase order."
        emptyActionLabel="New goods receipt"
        onEmptyAction={() => setCreateOpen(true)}
        headerAction={
          <Button variant="primary" size="sm" onClick={() => setCreateOpen(true)}>
            <IconPlus className="h-3.5 w-3.5" />
            New goods receipt
          </Button>
        }
        columns={[
          { key: "number", header: "GRN #", render: (row) => <span className="font-medium text-accent">{row.number ?? row.id.slice(0, 8)}</span> },
          { key: "date", header: "Date", render: (row) => <span className="tabular-nums text-muted">{row.document_date}</span> },
          { key: "wh", header: "Warehouse", render: (row) => whMap.get(row.warehouse) ?? row.warehouse.slice(0, 8) },
          { key: "po", header: "PO", render: (row) => <span className="font-mono text-xs">{row.purchase_order.slice(0, 8)}</span> },
          { key: "status", header: "Status", render: (row) => <StatusBadge status={row.status} /> },
        ]}
      />

      <Modal open={active !== null} variant="drawer" size="lg" title={`Goods Receipt ${active?.number ?? active?.id.slice(0, 8) ?? ""}`} onClose={() => setActive(null)}>
        {active ? (
          <div className="flex flex-col gap-4">
            <StatusBadge status={active.status} />
            <UnavailableNotice
              title="GRN posting is gated pending M0-003 accounting approval"
              description="Inventory receipts and GRNI journal entries are created only through approved server posting commands."
            />
            <h3 className="text-sm font-semibold text-ink">Received lines</h3>
            {items.length === 0 ? (
              <p className="py-6 text-center text-xs text-muted">No receipt lines recorded yet.</p>
            ) : (
              <DataTable<GoodsReceiptItemRecord>
                dense
                rows={items}
                columns={[
                  { key: "line", header: "#", render: (r) => r.line_no },
                  { key: "accepted", header: "Accepted", align: "right", render: (r) => <MoneyText kind="qty" value={r.accepted_base_qty} /> },
                  { key: "rejected", header: "Rejected", align: "right", render: (r) => <MoneyText kind="qty" value={r.rejected_base_qty} /> },
                  { key: "cost", header: "Unit Cost", align: "right", render: (r) => <MoneyText value={r.recognized_unit_cost} /> },
                ]}
              />
            )}
          </div>
        ) : null}
      </Modal>

      <EntityFormModal
        open={createOpen}
        title="New draft goods receipt"
        description="Backend requires an APPROVED or PARTIAL purchase order."
        submitLabel="Create GRN"
        fields={[
          { name: "branch", label: "Branch", type: "select", required: true, options: branches.map((b) => ({ value: b.id, label: `${b.code} — ${b.name}` })) },
          { name: "warehouse", label: "Warehouse", type: "select", required: true, options: warehouses.map((w) => ({ value: w.id, label: `${w.code} — ${w.name}` })) },
          { name: "purchase_order", label: "Purchase order", type: "select", required: true, options: (approvedPos.length ? approvedPos : pos).map((p) => ({ value: p.id, label: `${p.number ?? p.id.slice(0, 8)} (${p.status})` })) },
          { name: "document_date", label: "Receipt date", type: "date", required: true },
          { name: "number", label: "GRN number", type: "text" },
        ]}
        initialValues={{
          branch: activeBranchId || branches[0]?.id || "",
          warehouse: warehouses[0]?.id || "",
          purchase_order: approvedPos[0]?.id || pos[0]?.id || "",
          document_date: new Date().toISOString().slice(0, 10),
          number: "",
        }}
        onClose={() => setCreateOpen(false)}
        onSubmit={handleCreate}
      />
    </>
  );
}
