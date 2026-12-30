// page.tsx - Lists, creates, and inspects quotations with line items and honest API availability notes.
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
  CustomerRecord,
  PaginatedResponse,
  ProductVariantRecord,
  QuotationItemRecord,
  QuotationRecord,
  UnitRecord,
} from "@/lib/api/types";

export default function QuotationsPage() {
  const { notify } = useToast();
  const { basePath, branches, activeBranchId, activeConfigId } = useWorkspace();
  const [customers, setCustomers] = useState<CustomerRecord[]>([]);
  const [variants, setVariants] = useState<ProductVariantRecord[]>([]);
  const [uoms, setUoms] = useState<UnitRecord[]>([]);
  const [createOpen, setCreateOpen] = useState(false);
  const [active, setActive] = useState<QuotationRecord | null>(null);
  const [items, setItems] = useState<QuotationItemRecord[]>([]);
  const [lineOpen, setLineOpen] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    Promise.allSettled([
      apiRequest<PaginatedResponse<CustomerRecord>>("/masters/customers/?limit=200"),
      apiRequest<PaginatedResponse<ProductVariantRecord>>("/masters/variants/?limit=200"),
      apiRequest<PaginatedResponse<UnitRecord>>("/masters/uoms/?limit=200"),
    ]).then(([c, v, u]) => {
      if (c.status === "fulfilled") setCustomers(c.value.results);
      if (v.status === "fulfilled") setVariants(v.value.results);
      if (u.status === "fulfilled") setUoms(u.value.results);
    });
  }, []);

  async function openDetail(row: QuotationRecord) {
    setActive(row);
    const res = await apiRequest<PaginatedResponse<QuotationItemRecord>>("/sales/quotation-items/?limit=200");
    setItems(res.results.filter((i) => i.quotation === row.id));
  }

  async function handleCreate(values: Record<string, string | boolean>) {
    const created = await apiRequest<QuotationRecord>("/sales/quotations/", {
      method: "POST",
      body: {
        branch: values.branch,
        customer: values.customer,
        configuration: activeConfigId,
        document_date: values.document_date,
        valid_until: String(values.valid_until || "") || null,
        number: String(values.number || "").trim() || null,
        notes: String(values.notes || ""),
      },
    });
    notify({ tone: "success", title: "Draft quotation created" });
    setRefreshKey((k) => k + 1);
    await openDetail(created);
  }

  async function handleAddLine(values: Record<string, string | boolean>) {
    if (!active) return;
    await apiRequest("/sales/quotation-items/", {
      method: "POST",
      body: {
        quotation: active.id,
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
    notify({ tone: "success", title: "Quotation line added" });
    setRefreshKey((k) => k + 1);
    await openDetail(active);
  }

  const customerMap = new Map(customers.map((c) => [c.id, c.name]));

  return (
    <>
      <ResourceListScreen<QuotationRecord>
        title="Quotations"
        description="Draft sales quotes prepared for customers."
        breadcrumbs={[{ label: "Home", href: basePath }, { label: "Quotations" }]}
        endpoint="/sales/quotations/"
        refreshKey={refreshKey}
        statusOptions={["DRAFT", "SENT", "ACCEPTED", "EXPIRED", "CANCELLED"]}
        getStatus={(r) => r.status}
        getSearchText={(r) => `${r.number ?? ""} ${r.id} ${customerMap.get(r.customer) ?? ""}`}
        searchPlaceholder="Search quote # or customer..."
        filterPredicate={activeBranchId ? (r) => r.branch === activeBranchId : undefined}
        onRowClick={(r) => void openDetail(r)}
        emptyTitle="No quotations yet"
        emptyDescription="Create a quotation to record pricing proposals for customers."
        emptyActionLabel="New quotation"
        onEmptyAction={() => setCreateOpen(true)}
        headerAction={
          <Button variant="primary" size="sm" onClick={() => setCreateOpen(true)}>
            <IconPlus className="h-3.5 w-3.5" />
            New quotation
          </Button>
        }
        columns={[
          { key: "number", header: "Quotation #", render: (row) => <span className="font-medium text-accent">{row.number ?? row.id.slice(0, 8)}</span> },
          { key: "customer", header: "Customer", render: (row) => customerMap.get(row.customer) ?? row.customer.slice(0, 8) },
          { key: "date", header: "Date", render: (row) => <span className="tabular-nums text-muted">{row.document_date}</span> },
          { key: "valid", header: "Valid until", render: (row) => <span className="tabular-nums text-muted">{row.valid_until ?? "—"}</span> },
          { key: "status", header: "Status", render: (row) => <StatusBadge status={row.status} /> },
          { key: "total", header: "Grand Total", align: "right", render: (row) => <MoneyText value={row.grand_total} className="font-medium" /> },
        ]}
      />

      <Modal open={active !== null} variant="drawer" size="lg" title={`Quotation ${active?.number ?? active?.id.slice(0, 8) ?? ""}`} onClose={() => setActive(null)}>
        {active ? (
          <div className="flex flex-col gap-4">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line pb-3">
              <div className="flex items-center gap-2">
                <StatusBadge status={active.status} />
                <span className="text-xs text-muted tabular-nums">Valid until {active.valid_until ?? "unspecified"}</span>
              </div>
              <span className="text-sm font-semibold text-ink"><MoneyText value={active.grand_total} /></span>
            </div>

            <UnavailableNotice
              title="Header edit, revision history, and convert-to-order are not yet available"
              description="Current backend API supports quotation creation, listing, and line items only. Use Sales Orders to create a confirmed order manually."
            />

            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-ink">Line items</h3>
              {active.status === "DRAFT" ? (
                <Button variant="secondary" size="sm" onClick={() => setLineOpen(true)}>
                  <IconPlus className="h-3.5 w-3.5" />
                  Add line
                </Button>
              ) : null}
            </div>
            {items.length === 0 ? (
              <p className="py-6 text-center text-xs text-muted">No line items recorded yet.</p>
            ) : (
              <DataTable<QuotationItemRecord>
                dense
                rows={items}
                columns={[
                  { key: "line", header: "#", render: (r) => r.line_no },
                  { key: "qty", header: "Qty", align: "right", render: (r) => <MoneyText kind="qty" value={r.quantity} /> },
                  { key: "price", header: "Price", align: "right", render: (r) => <MoneyText value={r.unit_price} /> },
                  { key: "total", header: "Line Total", align: "right", render: (r) => <MoneyText value={r.line_total} className="font-medium" /> },
                ]}
              />
            )}
          </div>
        ) : null}
      </Modal>

      <EntityFormModal
        open={createOpen}
        title="New draft quotation"
        submitLabel="Create quotation"
        fields={[
          { name: "branch", label: "Branch", type: "select", required: true, options: branches.map((b) => ({ value: b.id, label: `${b.code} — ${b.name}` })) },
          { name: "customer", label: "Customer", type: "select", required: true, options: customers.map((c) => ({ value: c.id, label: `${c.code} — ${c.name}` })) },
          { name: "document_date", label: "Quote date", type: "date", required: true },
          { name: "valid_until", label: "Valid until", type: "date" },
          { name: "number", label: "Quote number", type: "text" },
          { name: "notes", label: "Notes", type: "textarea" },
        ]}
        initialValues={{
          branch: activeBranchId || branches[0]?.id || "",
          customer: customers[0]?.id || "",
          document_date: new Date().toISOString().slice(0, 10),
          valid_until: "",
          number: "",
          notes: "",
        }}
        onClose={() => setCreateOpen(false)}
        onSubmit={handleCreate}
      />

      <EntityFormModal
        open={lineOpen}
        title="Add quotation line"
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
    </>
  );
}
