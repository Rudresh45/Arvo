// page.tsx - Sales invoice detail sheet with draft edits, lines, charges, and policy-gated posting.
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
  CustomerRecord,
  DocumentChargeRecord,
  InvoiceItemRecord,
  InvoiceRecord,
  PaginatedResponse,
  ProductVariantRecord,
  UnitRecord,
} from "@/lib/api/types";

export default function InvoiceDetailPage() {
  const params = useParams<{ id: string }>();
  const { notify } = useToast();
  const { basePath, branches } = useWorkspace();

  const [invoice, setInvoice] = useState<InvoiceRecord | null>(null);
  const [items, setItems] = useState<InvoiceItemRecord[]>([]);
  const [charges, setCharges] = useState<DocumentChargeRecord[]>([]);
  const [customers, setCustomers] = useState<CustomerRecord[]>([]);
  const [variants, setVariants] = useState<ProductVariantRecord[]>([]);
  const [uoms, setUoms] = useState<UnitRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<ApiError | null>(null);
  const [actionError, setActionError] = useState<ApiError | null>(null);
  const [editOpen, setEditOpen] = useState(false);
  const [lineOpen, setLineOpen] = useState(false);
  const [chargeOpen, setChargeOpen] = useState(false);
  const [postOpen, setPostOpen] = useState(false);
  const [posting, setPosting] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [invRes, itemRes, chargeRes, custRes, varRes, uomRes] = await Promise.all([
        apiRequest<InvoiceRecord>(`/finance/invoices/${params.id}/`),
        apiRequest<PaginatedResponse<InvoiceItemRecord>>("/finance/invoice-items/?limit=200"),
        apiRequest<PaginatedResponse<DocumentChargeRecord>>("/finance/document-charges/?limit=200"),
        apiRequest<PaginatedResponse<CustomerRecord>>("/masters/customers/?limit=200"),
        apiRequest<PaginatedResponse<ProductVariantRecord>>("/masters/variants/?limit=200"),
        apiRequest<PaginatedResponse<UnitRecord>>("/masters/uoms/?limit=200"),
      ]);
      setInvoice(invRes);
      setItems(itemRes.results.filter((i) => i.invoice === invRes.id));
      setCharges(chargeRes.results.filter((c) => c.invoice === invRes.id));
      setCustomers(custRes.results);
      setVariants(varRes.results);
      setUoms(uomRes.results);
    } catch (err) {
      setError(toApiError(err, "Could not load invoice details."));
    } finally {
      setLoading(false);
    }
  }, [params.id]);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading) return <LoadingSkeleton rows={8} />;
  if (error || !invoice) return <ErrorBanner error={error ?? toApiError(null, "Invoice not found.")} onRetry={() => void load()} />;

  const isDraft = invoice.status === "DRAFT";
  const customer = customers.find((c) => c.id === invoice.customer);
  const branch = branches.find((b) => b.id === invoice.branch);
  const variantMap = new Map(variants.map((v) => [v.id, v.sku]));
  const uomMap = new Map(uoms.map((u) => [u.id, u.code]));

  async function handleEdit(values: Record<string, string | boolean>) {
    await apiRequest(`/finance/invoices/${invoice?.id}/`, {
      method: "PATCH",
      body: { version: invoice?.version, due_date: values.due_date, notes: String(values.notes || "") },
    });
    notify({ tone: "success", title: "Draft invoice updated" });
    await load();
  }

  async function handleAddLine(values: Record<string, string | boolean>) {
    await apiRequest("/finance/invoice-items/", {
      method: "POST",
      body: {
        invoice: invoice?.id,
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
    notify({ tone: "success", title: "Invoice line added" });
    await load();
  }

  async function handleAddCharge(values: Record<string, string | boolean>) {
    await apiRequest("/finance/document-charges/", {
      method: "POST",
      body: { invoice: invoice?.id, charge_code: String(values.charge_code).trim().toUpperCase(), amount: String(values.amount) },
    });
    notify({ tone: "success", title: "Document charge added" });
    await load();
  }

  async function handlePost() {
    setPosting(true);
    setActionError(null);
    try {
      await apiRequest(`/finance/invoices/${invoice?.id}/post/`, { method: "POST", body: {} });
      notify({ tone: "success", title: "Invoice posted" });
      setPostOpen(false);
      await load();
    } catch (err) {
      setActionError(toApiError(err, "Could not post invoice."));
      setPostOpen(false);
    } finally {
      setPosting(false);
    }
  }

  return (
    <div className="flex flex-col gap-4">
      <PageHeader
        title={`Invoice ${invoice.number ?? invoice.id.slice(0, 8)}`}
        status={invoice.status}
        description={customer ? `${customer.code} — ${customer.name}` : undefined}
        breadcrumbs={[
          { label: "Home", href: basePath },
          { label: "Invoices", href: `${basePath}/finance/invoices` },
          { label: invoice.number ?? invoice.id.slice(0, 8) },
        ]}
        action={
          isDraft ? (
            <>
              <Button variant="secondary" size="sm" onClick={() => setEditOpen(true)}>
                <IconEdit className="h-3.5 w-3.5" />
                Edit header
              </Button>
              <Button variant="secondary" size="sm" onClick={() => setChargeOpen(true)}>Add charge</Button>
              <Button variant="primary" size="sm" onClick={() => setPostOpen(true)}>Post invoice</Button>
            </>
          ) : null
        }
      />

      {actionError ? <ErrorBanner error={actionError} onReload={() => void load()} /> : null}

      <DocumentSheet
        timeline={[
          { label: "Draft", state: isDraft ? "current" : "done" },
          { label: "Posted", state: invoice.status === "POSTED" ? "done" : "pending", detail: invoice.posted_at ? invoice.posted_at.slice(0, 10) : undefined },
        ]}
        metadata={[
          { label: "Invoice Date", value: <span className="tabular-nums">{invoice.document_date}</span> },
          { label: "Due Date", value: <span className="tabular-nums">{invoice.due_date}</span> },
          { label: "Customer", value: customer ? customer.name : invoice.customer.slice(0, 8) },
          { label: "Branch", value: branch ? `${branch.code} — ${branch.name}` : invoice.branch.slice(0, 8) },
          { label: "Currency", value: invoice.currency },
          { label: "Version", value: <span className="tabular-nums">v{invoice.version}</span> },
        ]}
        notes={invoice.notes}
        totals={[
          { label: "Subtotal", value: invoice.subtotal },
          { label: "Discount", value: invoice.discount_total },
          { label: "Freight & Charges", value: invoice.freight_total },
          { label: "Taxable", value: invoice.taxable_total },
          { label: "Tax", value: invoice.tax_total },
          { label: "Round Off", value: invoice.round_off },
          { label: "Grand Total", value: invoice.grand_total, emphasize: true },
        ]}
      >
        <div className="rounded-[8px] border border-line bg-surface p-4">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-ink">Invoice line items</h2>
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
            <DataTable<InvoiceItemRecord>
              dense
              rows={items}
              columns={[
                { key: "line", header: "#", render: (r) => r.line_no },
                { key: "variant", header: "Variant", render: (r) => variantMap.get(r.variant) ?? r.variant.slice(0, 8) },
                { key: "qty", header: "Qty", align: "right", render: (r) => <MoneyText kind="qty" value={r.quantity} /> },
                { key: "uom", header: "UOM", render: (r) => uomMap.get(r.uom) ?? r.uom.slice(0, 6) },
                { key: "price", header: "Unit Price", align: "right", render: (r) => <MoneyText value={r.unit_price} /> },
                { key: "tax", header: "Tax", align: "right", render: (r) => <MoneyText value={r.tax_amount} /> },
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
        title="Edit draft invoice"
        submitLabel="Save changes"
        fields={[
          { name: "due_date", label: "Due date", type: "date", required: true },
          { name: "notes", label: "Notes", type: "textarea" },
        ]}
        initialValues={{ due_date: invoice.due_date, notes: invoice.notes }}
        onClose={() => setEditOpen(false)}
        onSubmit={handleEdit}
      />

      <EntityFormModal
        open={lineOpen}
        title="Add invoice line"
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

      <ConfirmDialog
        open={postOpen}
        title="Post sales invoice"
        description="Requests server GL posting for this invoice. Until M0-003 CA accounting signoff is recorded, the backend responds with 409 Approval gate active."
        confirmLabel="Request posting"
        busy={posting}
        onConfirm={() => void handlePost()}
        onCancel={() => setPostOpen(false)}
      />
    </div>
  );
}
