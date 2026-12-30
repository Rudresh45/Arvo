// page.tsx - Sales order detail sheet supporting draft edits, lines, charges, and confirmation.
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
import { EntityFormModal, type FieldSpec } from "@/features/shared/EntityFormModal";
import { ApiError, apiRequest, toApiError } from "@/lib/api/client";
import type {
  CustomerRecord,
  DocumentChargeRecord,
  PaginatedResponse,
  ProductVariantRecord,
  SalesOrderItemRecord,
  SalesOrderRecord,
  UnitRecord,
  WarehouseRecord,
} from "@/lib/api/types";

export default function SalesOrderDetailPage() {
  const params = useParams<{ id: string }>();
  const { notify } = useToast();
  const { basePath, branches } = useWorkspace();

  const [order, setOrder] = useState<SalesOrderRecord | null>(null);
  const [items, setItems] = useState<SalesOrderItemRecord[]>([]);
  const [charges, setCharges] = useState<DocumentChargeRecord[]>([]);
  const [customers, setCustomers] = useState<CustomerRecord[]>([]);
  const [variants, setVariants] = useState<ProductVariantRecord[]>([]);
  const [uoms, setUoms] = useState<UnitRecord[]>([]);
  const [warehouses, setWarehouses] = useState<WarehouseRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<ApiError | null>(null);
  const [editOpen, setEditOpen] = useState(false);
  const [lineOpen, setLineOpen] = useState(false);
  const [chargeOpen, setChargeOpen] = useState(false);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [orderRes, itemsRes, chargesRes, custRes, varRes, uomRes, whRes] = await Promise.all([
        apiRequest<SalesOrderRecord>(`/sales/orders/${params.id}/`),
        apiRequest<PaginatedResponse<SalesOrderItemRecord>>("/sales/order-items/?limit=200"),
        apiRequest<PaginatedResponse<DocumentChargeRecord>>("/finance/document-charges/?limit=200"),
        apiRequest<PaginatedResponse<CustomerRecord>>("/masters/customers/?limit=200"),
        apiRequest<PaginatedResponse<ProductVariantRecord>>("/masters/variants/?limit=200"),
        apiRequest<PaginatedResponse<UnitRecord>>("/masters/uoms/?limit=200"),
        apiRequest<PaginatedResponse<WarehouseRecord>>("/tenancy/warehouses/?limit=200"),
      ]);
      setOrder(orderRes);
      setItems(itemsRes.results.filter((i) => i.sales_order === orderRes.id));
      setCharges(chargesRes.results.filter((c) => c.sales_order === orderRes.id));
      setCustomers(custRes.results);
      setVariants(varRes.results);
      setUoms(uomRes.results);
      setWarehouses(whRes.results);
    } catch (err) {
      setError(toApiError(err, "Could not load sales order."));
    } finally {
      setLoading(false);
    }
  }, [params.id]);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading) {
    return <LoadingSkeleton rows={8} />;
  }
  if (error || !order) {
    return <ErrorBanner error={error ?? toApiError(null, "Sales order not found.")} onRetry={() => void load()} />;
  }

  const isDraft = order.status === "DRAFT";
  const customer = customers.find((c) => c.id === order.customer);
  const branch = branches.find((b) => b.id === order.branch);
  const variantMap = new Map(variants.map((v) => [v.id, `${v.sku}${v.name ? ` — ${v.name}` : ""}`]));
  const uomMap = new Map(uoms.map((u) => [u.id, u.code]));
  const whMap = new Map(warehouses.map((w) => [w.id, `${w.code} — ${w.name}`]));

  const lineFields: FieldSpec[] = [
    { name: "line_no", label: "Line #", type: "number", required: true },
    { name: "variant", label: "Variant", type: "select", required: true, options: variants.map((v) => ({ value: v.id, label: `${v.sku}${v.name ? ` — ${v.name}` : ""}` })) },
    { name: "fulfillment_warehouse", label: "Warehouse", type: "select", required: true, options: warehouses.map((w) => ({ value: w.id, label: `${w.code} — ${w.name}` })) },
    { name: "uom", label: "Unit", type: "select", required: true, options: uoms.map((u) => ({ value: u.id, label: `${u.code} — ${u.label}` })) },
    { name: "quantity", label: "Quantity", type: "number", step: "0.000001", required: true },
    { name: "uom_factor", label: "UOM Factor", type: "number", step: "0.000001", required: true },
    { name: "unit_price", label: "Unit Price (INR)", type: "number", step: "0.01", required: true },
    { name: "discount_amount", label: "Discount (INR)", type: "number", step: "0.01" },
    { name: "description", label: "Description", type: "text", fullWidth: true },
  ];

  async function handleAddLine(values: Record<string, string | boolean>) {
    await apiRequest("/sales/order-items/", {
      method: "POST",
      body: {
        sales_order: order?.id,
        line_no: Number(values.line_no),
        variant: values.variant,
        fulfillment_warehouse: values.fulfillment_warehouse,
        uom: values.uom,
        quantity: String(values.quantity),
        uom_factor: String(values.uom_factor || "1.000000"),
        unit_price: String(values.unit_price),
        discount_amount: String(values.discount_amount || "0.00"),
        description: String(values.description || ""),
      },
    });
    notify({ tone: "success", title: "Line item added" });
    await load();
  }

  async function handleAddCharge(values: Record<string, string | boolean>) {
    await apiRequest("/finance/document-charges/", {
      method: "POST",
      body: {
        sales_order: order?.id,
        charge_code: String(values.charge_code).trim().toUpperCase(),
        amount: String(values.amount),
      },
    });
    notify({ tone: "success", title: "Document charge added" });
    await load();
  }

  async function handleEdit(values: Record<string, string | boolean>) {
    await apiRequest(`/sales/orders/${order?.id}/`, {
      method: "PATCH",
      body: {
        version: order?.version,
        number: String(values.number || "").trim() || null,
        document_date: values.document_date,
        notes: String(values.notes || ""),
      },
    });
    notify({ tone: "success", title: "Sales order updated" });
    await load();
  }

  async function handleConfirm() {
    setBusy(true);
    try {
      await apiRequest(`/sales/orders/${order?.id}/confirm/`, { method: "POST", body: {} });
      notify({ tone: "success", title: "Sales order confirmed" });
      setConfirmOpen(false);
      await load();
    } catch (err) {
      setError(toApiError(err, "Could not confirm order."));
      setConfirmOpen(false);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <PageHeader
        title={`Sales Order ${order.number ?? order.id.slice(0, 8)}`}
        status={order.status}
        description={customer ? `${customer.code} — ${customer.name}` : undefined}
        breadcrumbs={[
          { label: "Home", href: basePath },
          { label: "Sales Orders", href: `${basePath}/sales/orders` },
          { label: order.number ?? order.id.slice(0, 8) },
        ]}
        action={
          isDraft ? (
            <>
              <Button variant="secondary" size="sm" onClick={() => setEditOpen(true)}>
                <IconEdit className="h-3.5 w-3.5" />
                Edit header
              </Button>
              <Button variant="secondary" size="sm" onClick={() => setChargeOpen(true)}>
                Add charge
              </Button>
              <Button variant="primary" size="sm" onClick={() => setConfirmOpen(true)}>
                Confirm order
              </Button>
            </>
          ) : null
        }
      />

      <DocumentSheet
        timeline={[
          { label: "Draft", state: isDraft ? "current" : "done" },
          { label: "Confirmed", state: order.status === "CONFIRMED" ? "current" : ["PARTIAL", "FULFILLED"].includes(order.status) ? "done" : "pending" },
          { label: "Fulfilled", state: order.status === "FULFILLED" ? "done" : order.status === "PARTIAL" ? "partial" : "pending" },
        ]}
        metadata={[
          { label: "Document Date", value: <span className="tabular-nums">{order.document_date}</span> },
          { label: "Customer", value: customer ? customer.name : order.customer.slice(0, 8) },
          { label: "Branch", value: branch ? `${branch.code} — ${branch.name}` : order.branch.slice(0, 8) },
          { label: "Currency", value: order.currency },
          { label: "Version", value: <span className="tabular-nums">v{order.version}</span> },
          { label: "Line Items", value: <span className="tabular-nums">{items.length}</span> },
        ]}
        notes={order.notes}
        totals={[{ label: "Grand Total", value: order.grand_total, emphasize: true }]}
      >
        <div className="rounded-[8px] border border-line bg-surface p-4">
          <div className="mb-3 flex items-center justify-between gap-2">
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
            <DataTable<SalesOrderItemRecord>
              dense
              rows={items}
              columns={[
                { key: "line", header: "#", render: (r) => <span className="tabular-nums">{r.line_no}</span> },
                { key: "variant", header: "Variant", render: (r) => variantMap.get(r.variant) ?? r.variant.slice(0, 8) },
                { key: "wh", header: "Warehouse", render: (r) => whMap.get(r.fulfillment_warehouse) ?? r.fulfillment_warehouse.slice(0, 8) },
                { key: "qty", header: "Qty", align: "right", render: (r) => <span className="tabular-nums"><MoneyText kind="qty" value={r.quantity} /> {uomMap.get(r.uom) ?? ""}</span> },
                { key: "base", header: "Base Qty", align: "right", render: (r) => <MoneyText kind="qty" value={r.base_qty} /> },
                { key: "price", header: "Unit Price", align: "right", render: (r) => <MoneyText value={r.unit_price} /> },
                { key: "disc", header: "Discount", align: "right", render: (r) => <MoneyText value={r.discount_amount} /> },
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
                { key: "code", header: "Charge Code", render: (r) => <span className="font-medium">{r.charge_code}</span> },
                { key: "amount", header: "Amount", align: "right", render: (r) => <MoneyText value={r.amount} /> },
                { key: "tax", header: "Tax", align: "right", render: (r) => <MoneyText value={r.tax_amount} /> },
              ]}
            />
          </div>
        ) : null}
      </DocumentSheet>

      <EntityFormModal
        open={editOpen}
        title="Edit draft sales order"
        description={`Optimistic lock version v${order.version}. Only DRAFT orders can be modified.`}
        submitLabel="Save changes"
        fields={[
          { name: "number", label: "Order number", type: "text" },
          { name: "document_date", label: "Order date", type: "date", required: true },
          { name: "notes", label: "Notes", type: "textarea" },
        ]}
        initialValues={{ number: order.number ?? "", document_date: order.document_date, notes: order.notes }}
        onClose={() => setEditOpen(false)}
        onSubmit={handleEdit}
      />

      <EntityFormModal
        open={lineOpen}
        title="Add sales order line"
        description="Server calculates base quantity, taxable amount, and line total."
        submitLabel="Add line"
        size="lg"
        fields={lineFields}
        initialValues={{
          line_no: String(items.length + 1),
          variant: variants[0]?.id || "",
          fulfillment_warehouse: warehouses[0]?.id || "",
          uom: uoms[0]?.id || "",
          quantity: "1",
          uom_factor: "1",
          unit_price: "0.00",
          discount_amount: "0.00",
          description: "",
        }}
        onClose={() => setLineOpen(false)}
        onSubmit={handleAddLine}
      />

      <EntityFormModal
        open={chargeOpen}
        title="Add document charge"
        description="Charges automatically recalculate freight total and grand total on the server."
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
        open={confirmOpen}
        title="Confirm sales order?"
        description="Once confirmed, header edits and new line items are locked by the server."
        confirmLabel="Confirm order"
        busy={busy}
        onConfirm={() => void handleConfirm()}
        onCancel={() => setConfirmOpen(false)}
      />
    </div>
  );
}
