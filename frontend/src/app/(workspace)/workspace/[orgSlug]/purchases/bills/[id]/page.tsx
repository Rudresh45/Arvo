// page.tsx - Supplier bill detail sheet supporting draft edits, lines, charges, and 3-way matches.
"use client";

import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { DocumentSheet } from "@/components/documents/DocumentSheet";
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
  BillMatchRecord,
  DocumentChargeRecord,
  PaginatedResponse,
  ProductVariantRecord,
  SupplierBillItemRecord,
  SupplierBillRecord,
  SupplierRecord,
  UnitRecord,
} from "@/lib/api/types";

export default function SupplierBillDetailPage() {
  const params = useParams<{ id: string }>();
  const { notify } = useToast();
  const { basePath, branches } = useWorkspace();

  const [bill, setBill] = useState<SupplierBillRecord | null>(null);
  const [items, setItems] = useState<SupplierBillItemRecord[]>([]);
  const [matches, setMatches] = useState<BillMatchRecord[]>([]);
  const [charges, setCharges] = useState<DocumentChargeRecord[]>([]);
  const [suppliers, setSuppliers] = useState<SupplierRecord[]>([]);
  const [variants, setVariants] = useState<ProductVariantRecord[]>([]);
  const [uoms, setUoms] = useState<UnitRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<ApiError | null>(null);
  const [editOpen, setEditOpen] = useState(false);
  const [lineOpen, setLineOpen] = useState(false);
  const [chargeOpen, setChargeOpen] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [billRes, itemRes, matchRes, chargeRes, supRes, varRes, uomRes] = await Promise.all([
        apiRequest<SupplierBillRecord>(`/finance/supplier-bills/${params.id}/`),
        apiRequest<PaginatedResponse<SupplierBillItemRecord>>("/finance/supplier-bill-items/?limit=200"),
        apiRequest<PaginatedResponse<BillMatchRecord>>("/finance/bill-matches/?limit=200"),
        apiRequest<PaginatedResponse<DocumentChargeRecord>>("/finance/document-charges/?limit=200"),
        apiRequest<PaginatedResponse<SupplierRecord>>("/masters/suppliers/?limit=200"),
        apiRequest<PaginatedResponse<ProductVariantRecord>>("/masters/variants/?limit=200"),
        apiRequest<PaginatedResponse<UnitRecord>>("/masters/uoms/?limit=200"),
      ]);
      setBill(billRes);
      const ownItems = itemRes.results.filter((i) => i.supplier_bill === billRes.id);
      const itemIds = new Set(ownItems.map((i) => i.id));
      setItems(ownItems);
      setMatches(matchRes.results.filter((m) => itemIds.has(m.supplier_bill_item)));
      setCharges(chargeRes.results.filter((c) => c.supplier_bill === billRes.id));
      setSuppliers(supRes.results);
      setVariants(varRes.results);
      setUoms(uomRes.results);
    } catch (err) {
      setError(toApiError(err, "Could not load supplier bill."));
    } finally {
      setLoading(false);
    }
  }, [params.id]);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading) return <LoadingSkeleton rows={8} />;
  if (error || !bill) return <ErrorBanner error={error ?? toApiError(null, "Supplier bill not found.")} onRetry={() => void load()} />;

  const isDraft = bill.status === "DRAFT";
  const supplier = suppliers.find((s) => s.id === bill.supplier);
  const branch = branches.find((b) => b.id === bill.branch);
  const variantMap = new Map(variants.map((v) => [v.id, v.sku]));

  async function handleEdit(values: Record<string, string | boolean>) {
    await apiRequest(`/finance/supplier-bills/${bill?.id}/`, {
      method: "PATCH",
      body: { version: bill?.version, due_date: values.due_date, notes: String(values.notes || "") },
    });
    notify({ tone: "success", title: "Supplier bill updated" });
    await load();
  }

  async function handleAddLine(values: Record<string, string | boolean>) {
    await apiRequest("/finance/supplier-bill-items/", {
      method: "POST",
      body: {
        supplier_bill: bill?.id,
        line_no: Number(values.line_no),
        variant: values.variant,
        uom: values.uom,
        quantity: String(values.quantity),
        uom_factor: String(values.uom_factor || "1"),
        unit_price: String(values.unit_price),
        discount_amount: String(values.discount_amount || "0.00"),
        description: String(values.description || ""),
      },
    });
    notify({ tone: "success", title: "Bill line added" });
    await load();
  }

  async function handleAddCharge(values: Record<string, string | boolean>) {
    await apiRequest("/finance/document-charges/", {
      method: "POST",
      body: { supplier_bill: bill?.id, charge_code: String(values.charge_code).trim().toUpperCase(), amount: String(values.amount) },
    });
    notify({ tone: "success", title: "Charge added" });
    await load();
  }

  return (
    <div>
      <PageHeader
        title={`Supplier Bill ${bill.supplier_invoice_number}`}
        status={bill.status}
        description={supplier ? `${supplier.code} — ${supplier.name}` : undefined}
        breadcrumbs={[
          { label: "Home", href: basePath },
          { label: "Supplier Bills", href: `${basePath}/purchases/bills` },
          { label: bill.supplier_invoice_number },
        ]}
        action={
          isDraft ? (
            <>
              <Button variant="secondary" size="sm" onClick={() => setEditOpen(true)}>
                <IconEdit className="h-3.5 w-3.5" />
                Edit header
              </Button>
              <Button variant="secondary" size="sm" onClick={() => setChargeOpen(true)}>Add charge</Button>
            </>
          ) : null
        }
      />

      <DocumentSheet
        timeline={[
          { label: "Draft", state: isDraft ? "current" : "done" },
          { label: "3-Way Match", state: matches.length > 0 ? "done" : "pending", detail: `${matches.length}` },
          { label: "Posted", state: bill.status === "POSTED" ? "done" : "pending" },
        ]}
        metadata={[
          { label: "Bill Date", value: <span className="tabular-nums">{bill.document_date}</span> },
          { label: "Due Date", value: <span className="tabular-nums">{bill.due_date}</span> },
          { label: "Vendor Inv Date", value: <span className="tabular-nums">{bill.supplier_invoice_date}</span> },
          { label: "Supplier", value: supplier ? supplier.name : bill.supplier.slice(0, 8) },
          { label: "Branch", value: branch ? `${branch.code} — ${branch.name}` : bill.branch.slice(0, 8) },
          { label: "Version", value: <span className="tabular-nums">v{bill.version}</span> },
        ]}
        notes={bill.notes}
        totals={[
          { label: "Subtotal", value: bill.subtotal },
          { label: "Discount", value: bill.discount_total },
          { label: "Freight & Charges", value: bill.freight_total },
          { label: "Taxable", value: bill.taxable_total },
          { label: "Tax", value: bill.tax_total },
          { label: "Round Off", value: bill.round_off },
          { label: "Grand Total", value: bill.grand_total, emphasize: true },
        ]}
      >
        <div className="rounded-[8px] border border-line bg-surface p-4">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-ink">Bill line items</h2>
            {isDraft ? (
              <Button variant="secondary" size="sm" onClick={() => setLineOpen(true)}>
                <IconPlus className="h-3.5 w-3.5" />
                Add line
              </Button>
            ) : null}
          </div>
          {items.length === 0 ? (
            <p className="py-6 text-center text-xs text-muted">No line items recorded yet.</p>
          ) : (
            <DataTable<SupplierBillItemRecord>
              dense
              rows={items}
              columns={[
                { key: "line", header: "#", render: (r) => r.line_no },
                { key: "variant", header: "Variant", render: (r) => variantMap.get(r.variant) ?? r.variant.slice(0, 8) },
                { key: "qty", header: "Qty", align: "right", render: (r) => <MoneyText kind="qty" value={r.quantity} /> },
                { key: "price", header: "Unit Price", align: "right", render: (r) => <MoneyText value={r.unit_price} /> },
                { key: "total", header: "Line Total", align: "right", render: (r) => <MoneyText value={r.line_total} className="font-medium" /> },
              ]}
            />
          )}
        </div>

        <div className="rounded-[8px] border border-line bg-surface p-4">
          <h2 className="mb-3 text-sm font-semibold text-ink">3-way goods receipt matches</h2>
          {matches.length === 0 ? (
            <p className="py-4 text-xs text-muted">No GRN matches linked yet. Server validates supplier, SKU, posted GRN state, and computes variance.</p>
          ) : (
            <DataTable<BillMatchRecord>
              dense
              rows={matches}
              columns={[
                { key: "qty", header: "Matched Qty", align: "right", render: (r) => <MoneyText kind="qty" value={r.matched_base_qty} /> },
                { key: "grn", header: "Receipt Value", align: "right", render: (r) => <MoneyText value={r.recognized_receipt_value} /> },
                { key: "bill", header: "Billed Net", align: "right", render: (r) => <MoneyText value={r.billed_net_value} /> },
                { key: "var", header: "Variance", align: "right", render: (r) => <MoneyText value={r.variance_amount} className="font-medium" /> },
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
              ]}
            />
          </div>
        ) : null}
      </DocumentSheet>

      <EntityFormModal
        open={editOpen}
        title="Edit draft supplier bill"
        submitLabel="Save changes"
        fields={[
          { name: "due_date", label: "Due date", type: "date", required: true },
          { name: "notes", label: "Notes", type: "textarea" },
        ]}
        initialValues={{ due_date: bill.due_date, notes: bill.notes }}
        onClose={() => setEditOpen(false)}
        onSubmit={handleEdit}
      />

      <EntityFormModal
        open={lineOpen}
        title="Add supplier bill line"
        submitLabel="Add line"
        size="lg"
        fields={[
          { name: "line_no", label: "Line #", type: "number", required: true },
          { name: "variant", label: "Variant", type: "select", required: true, options: variants.map((v) => ({ value: v.id, label: v.sku })) },
          { name: "uom", label: "Unit", type: "select", required: true, options: uoms.map((u) => ({ value: u.id, label: u.code })) },
          { name: "quantity", label: "Quantity", type: "number", step: "0.000001", required: true },
          { name: "uom_factor", label: "UOM Factor", type: "number", step: "0.000001", required: true },
          { name: "unit_price", label: "Unit Price (INR)", type: "number", step: "0.01", required: true },
          { name: "discount_amount", label: "Discount (INR)", type: "number", step: "0.01" },
          { name: "description", label: "Description", type: "text", fullWidth: true },
        ]}
        initialValues={{ line_no: String(items.length + 1), variant: variants[0]?.id || "", uom: uoms[0]?.id || "", quantity: "1", uom_factor: "1", unit_price: "0.00", discount_amount: "0.00", description: "" }}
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
    </div>
  );
}
