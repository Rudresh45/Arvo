// page.tsx - Purchase order detail sheet with draft edits, line items, charges, and SoD approval.
"use client";

import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { DocumentSheet } from "@/components/documents/DocumentSheet";
import { ConfirmDialog } from "@/components/feedback/ConfirmDialog";
import { ErrorBanner, LoadingSkeleton } from "@/components/feedback/Feedback";
import { useToast } from "@/components/feedback/Toast";
import { useWorkspace } from "@/components/layouts/AppShell";
import { PageHeader } from "@/components/layouts/PageHeader";
import { DataTable } from "@/components/tables/DataTable";
import { Button } from "@/components/ui/Button";
import { IconEdit, IconPlus } from "@/components/ui/Icons";
import { MoneyText } from "@/components/ui/MoneyText";
import { EntityFormModal } from "@/features/shared/EntityFormModal";
import { ApiError, apiRequest, toApiError } from "@/lib/api/client";
import type {
  DocumentChargeRecord,
  PaginatedResponse,
  ProductVariantRecord,
  PurchaseOrderItemRecord,
  PurchaseOrderRecord,
  SupplierRecord,
  UnitRecord,
  WarehouseRecord,
} from "@/lib/api/types";

export default function PurchaseOrderDetailPage() {
  const params = useParams<{ id: string }>();
  const { notify } = useToast();
  const { basePath, branches } = useWorkspace();

  const [po, setPo] = useState<PurchaseOrderRecord | null>(null);
  const [items, setItems] = useState<PurchaseOrderItemRecord[]>([]);
  const [charges, setCharges] = useState<DocumentChargeRecord[]>([]);
  const [suppliers, setSuppliers] = useState<SupplierRecord[]>([]);
  const [variants, setVariants] = useState<ProductVariantRecord[]>([]);
  const [uoms, setUoms] = useState<UnitRecord[]>([]);
  const [warehouses, setWarehouses] = useState<WarehouseRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<ApiError | null>(null);
  const [editOpen, setEditOpen] = useState(false);
  const [lineOpen, setLineOpen] = useState(false);
  const [chargeOpen, setChargeOpen] = useState(false);
  const [approveOpen, setApproveOpen] = useState(false);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [poRes, itemsRes, chargesRes, supRes, varRes, uomRes, whRes] = await Promise.all([
        apiRequest<PurchaseOrderRecord>(`/procurement/orders/${params.id}/`),
        apiRequest<PaginatedResponse<PurchaseOrderItemRecord>>("/procurement/order-items/?limit=200"),
        apiRequest<PaginatedResponse<DocumentChargeRecord>>("/finance/document-charges/?limit=200"),
        apiRequest<PaginatedResponse<SupplierRecord>>("/masters/suppliers/?limit=200"),
        apiRequest<PaginatedResponse<ProductVariantRecord>>("/masters/variants/?limit=200"),
        apiRequest<PaginatedResponse<UnitRecord>>("/masters/uoms/?limit=200"),
        apiRequest<PaginatedResponse<WarehouseRecord>>("/tenancy/warehouses/?limit=200"),
      ]);
      setPo(poRes);
      setItems(itemsRes.results.filter((i) => i.purchase_order === poRes.id));
      setCharges(chargesRes.results.filter((c) => c.purchase_order === poRes.id));
      setSuppliers(supRes.results);
      setVariants(varRes.results);
      setUoms(uomRes.results);
      setWarehouses(whRes.results);
    } catch (err) {
      setError(toApiError(err, "Could not load purchase order."));
    } finally {
      setLoading(false);
    }
  }, [params.id]);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading) return <LoadingSkeleton rows={8} />;
  if (error || !po) return <ErrorBanner error={error ?? toApiError(null, "Purchase order not found.")} onRetry={() => void load()} />;

  const isDraft = po.status === "DRAFT";
  const supplier = suppliers.find((s) => s.id === po.supplier);
  const branch = branches.find((b) => b.id === po.branch);
  const variantMap = new Map(variants.map((v) => [v.id, `${v.sku}${v.name ? ` — ${v.name}` : ""}`]));
  const whMap = new Map(warehouses.map((w) => [w.id, `${w.code} — ${w.name}`]));

  async function handleEdit(values: Record<string, string | boolean>) {
    await apiRequest(`/procurement/orders/${po?.id}/`, {
      method: "PATCH",
      body: { version: po?.version, number: String(values.number || "").trim() || null, document_date: values.document_date, notes: String(values.notes || "") },
    });
    notify({ tone: "success", title: "Purchase order updated" });
    await load();
  }

  async function handleAddLine(values: Record<string, string | boolean>) {
    await apiRequest("/procurement/order-items/", {
      method: "POST",
      body: {
        purchase_order: po?.id,
        line_no: Number(values.line_no),
        variant: values.variant,
        destination_warehouse: values.destination_warehouse,
        uom: values.uom,
        quantity: String(values.quantity),
        uom_factor: String(values.uom_factor || "1"),
        unit_price: String(values.unit_price),
        discount_amount: String(values.discount_amount || "0.00"),
        description: String(values.description || ""),
      },
    });
    notify({ tone: "success", title: "PO line added" });
    await load();
  }

  async function handleAddCharge(values: Record<string, string | boolean>) {
    await apiRequest("/finance/document-charges/", {
      method: "POST",
      body: { purchase_order: po?.id, charge_code: String(values.charge_code).trim().toUpperCase(), amount: String(values.amount) },
    });
    notify({ tone: "success", title: "Charge added" });
    await load();
  }

  async function handleApprove() {
    setBusy(true);
    try {
      await apiRequest(`/procurement/orders/${po?.id}/approve/`, { method: "POST", body: {} });
      notify({ tone: "success", title: "Purchase order approved" });
      setApproveOpen(false);
      await load();
    } catch (err) {
      setError(toApiError(err, "Could not approve purchase order."));
      setApproveOpen(false);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <PageHeader
        title={`Purchase Order ${po.number ?? po.id.slice(0, 8)}`}
        status={po.status}
        description={supplier ? `${supplier.code} — ${supplier.name}` : undefined}
        breadcrumbs={[
          { label: "Home", href: basePath },
          { label: "Purchase Orders", href: `${basePath}/purchases/orders` },
          { label: po.number ?? po.id.slice(0, 8) },
        ]}
        action={
          isDraft ? (
            <>
              <Button variant="secondary" size="sm" onClick={() => setEditOpen(true)}>
                <IconEdit className="h-3.5 w-3.5" />
                Edit header
              </Button>
              <Button variant="secondary" size="sm" onClick={() => setChargeOpen(true)}>Add charge</Button>
              <Button variant="primary" size="sm" onClick={() => setApproveOpen(true)}>Approve PO</Button>
            </>
          ) : null
        }
      />

      <DocumentSheet
        timeline={[
          { label: "Draft", state: isDraft ? "current" : "done" },
          { label: "Approved", state: po.status === "APPROVED" ? "current" : ["PARTIAL", "RECEIVED"].includes(po.status) ? "done" : "pending" },
          { label: "Received", state: po.status === "RECEIVED" ? "done" : po.status === "PARTIAL" ? "partial" : "pending" },
        ]}
        metadata={[
          { label: "Document Date", value: <span className="tabular-nums">{po.document_date}</span> },
          { label: "Supplier", value: supplier ? supplier.name : po.supplier.slice(0, 8) },
          { label: "Branch", value: branch ? `${branch.code} — ${branch.name}` : po.branch.slice(0, 8) },
          { label: "Currency", value: po.currency },
          { label: "Version", value: <span className="tabular-nums">v{po.version}</span> },
          { label: "Line Items", value: <span className="tabular-nums">{items.length}</span> },
        ]}
        notes={po.notes}
        totals={[{ label: "Grand Total", value: po.grand_total, emphasize: true }]}
      >
        <div className="rounded-[8px] border border-line bg-surface p-4">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-ink">Line items</h2>
            {isDraft ? (
              <Button variant="secondary" size="sm" onClick={() => setLineOpen(true)}>
                <IconPlus className="h-3.5 w-3.5" />
                Add line
              </Button>
            ) : null}
          </div>
          {items.length === 0 ? (
            <p className="py-6 text-center text-xs text-muted">No line items added yet.</p>
          ) : (
            <DataTable<PurchaseOrderItemRecord>
              dense
              rows={items}
              columns={[
                { key: "line", header: "#", render: (r) => r.line_no },
                { key: "variant", header: "Variant", render: (r) => variantMap.get(r.variant) ?? r.variant.slice(0, 8) },
                { key: "wh", header: "Destination WH", render: (r) => whMap.get(r.destination_warehouse) ?? r.destination_warehouse.slice(0, 8) },
                { key: "qty", header: "Qty", align: "right", render: (r) => <MoneyText kind="qty" value={r.quantity} /> },
                { key: "price", header: "Unit Price", align: "right", render: (r) => <MoneyText value={r.unit_price} /> },
                { key: "total", header: "Line Total", align: "right", render: (r) => <MoneyText value={r.line_total} className="font-medium" /> },
              ]}
            />
          )}
        </div>

        {charges.length > 0 ? (
          <div className="rounded-[8px] border border-line bg-surface p-4">
            <h2 className="mb-3 text-sm font-semibold text-ink">Document charges</h2>
            <DataTable<DocumentChargeRecord>
              dense
              rows={charges}
              columns={[
                { key: "code", header: "Code", render: (r) => r.charge_code },
                { key: "amount", header: "Amount", align: "right", render: (r) => <MoneyText value={r.amount} /> },
                { key: "tax", header: "Tax", align: "right", render: (r) => <MoneyText value={r.tax_amount} /> },
              ]}
            />
          </div>
        ) : null}
      </DocumentSheet>

      <EntityFormModal
        open={editOpen}
        title="Edit draft purchase order"
        submitLabel="Save changes"
        fields={[
          { name: "number", label: "PO number", type: "text" },
          { name: "document_date", label: "PO date", type: "date", required: true },
          { name: "notes", label: "Notes", type: "textarea" },
        ]}
        initialValues={{ number: po.number ?? "", document_date: po.document_date, notes: po.notes }}
        onClose={() => setEditOpen(false)}
        onSubmit={handleEdit}
      />

      <EntityFormModal
        open={lineOpen}
        title="Add purchase order line"
        submitLabel="Add line"
        size="lg"
        fields={[
          { name: "line_no", label: "Line #", type: "number", required: true },
          { name: "variant", label: "Variant", type: "select", required: true, options: variants.map((v) => ({ value: v.id, label: v.sku })) },
          { name: "destination_warehouse", label: "Warehouse", type: "select", required: true, options: warehouses.map((w) => ({ value: w.id, label: `${w.code} — ${w.name}` })) },
          { name: "uom", label: "Unit", type: "select", required: true, options: uoms.map((u) => ({ value: u.id, label: u.code })) },
          { name: "quantity", label: "Quantity", type: "number", step: "0.000001", required: true },
          { name: "uom_factor", label: "UOM Factor", type: "number", step: "0.000001", required: true },
          { name: "unit_price", label: "Unit Price (INR)", type: "number", step: "0.01", required: true },
          { name: "discount_amount", label: "Discount (INR)", type: "number", step: "0.01" },
          { name: "description", label: "Description", type: "text", fullWidth: true },
        ]}
        initialValues={{ line_no: String(items.length + 1), variant: variants[0]?.id || "", destination_warehouse: warehouses[0]?.id || "", uom: uoms[0]?.id || "", quantity: "1", uom_factor: "1", unit_price: "0.00", discount_amount: "0.00", description: "" }}
        onClose={() => setLineOpen(false)}
        onSubmit={handleAddLine}
      />

      <EntityFormModal
        open={chargeOpen}
        title="Add document charge"
        submitLabel="Add charge"
        fields={[
          { name: "charge_code", label: "Charge code", type: "text", required: true, placeholder: "FREIGHT" },
          { name: "amount", label: "Amount (INR)", type: "number", step: "0.01", required: true },
        ]}
        initialValues={{ charge_code: "FREIGHT", amount: "0.00" }}
        onClose={() => setChargeOpen(false)}
        onSubmit={handleAddCharge}
      />

      <ConfirmDialog
        open={approveOpen}
        title="Approve purchase order?"
        description="The creator cannot approve their own purchase order (separation of duties)."
        confirmLabel="Approve PO"
        busy={busy}
        onConfirm={() => void handleApprove()}
        onCancel={() => setApproveOpen(false)}
      />
    </div>
  );
}
