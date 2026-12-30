// page.tsx - Lists, filters, and creates supplier bills linked to detail and matching view.
"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useToast } from "@/components/feedback/Toast";
import { useWorkspace } from "@/components/layouts/AppShell";
import { Button } from "@/components/ui/Button";
import { IconPlus } from "@/components/ui/Icons";
import { MoneyText } from "@/components/ui/MoneyText";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EntityFormModal } from "@/features/shared/EntityFormModal";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import { apiRequest } from "@/lib/api/client";
import type { PaginatedResponse, SupplierBillRecord, SupplierRecord } from "@/lib/api/types";

export default function SupplierBillsPage() {
  const router = useRouter();
  const { notify } = useToast();
  const { basePath, branches, activeBranchId, activeConfigId } = useWorkspace();
  const [suppliers, setSuppliers] = useState<SupplierRecord[]>([]);
  const [createOpen, setCreateOpen] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    apiRequest<PaginatedResponse<SupplierRecord>>("/masters/suppliers/?limit=200")
      .then((res) => setSuppliers(res.results))
      .catch(() => {});
  }, []);

  async function handleCreate(values: Record<string, string | boolean>) {
    const created = await apiRequest<SupplierBillRecord>("/finance/supplier-bills/", {
      method: "POST",
      body: {
        branch: values.branch,
        supplier: values.supplier,
        configuration: activeConfigId,
        document_date: values.document_date,
        due_date: values.due_date,
        supplier_invoice_number: String(values.supplier_invoice_number).trim(),
        supplier_invoice_date: values.supplier_invoice_date,
        notes: String(values.notes || ""),
      },
    });
    notify({ tone: "success", title: "Draft supplier bill created" });
    setRefreshKey((k) => k + 1);
    router.push(`${basePath}/purchases/bills/${created.id}`);
  }

  const supplierMap = new Map(suppliers.map((s) => [s.id, s.name]));
  const today = new Date().toISOString().slice(0, 10);

  return (
    <>
      <ResourceListScreen<SupplierBillRecord>
        title="Supplier Bills"
        description="Track supplier invoices, 3-way goods receipt matches, and server-calculated totals."
        breadcrumbs={[{ label: "Home", href: basePath }, { label: "Supplier Bills" }]}
        endpoint="/finance/supplier-bills/"
        refreshKey={refreshKey}
        statusOptions={["DRAFT", "POSTED", "REVERSED"]}
        getStatus={(r) => r.status}
        getSearchText={(r) => `${r.supplier_invoice_number} ${r.number ?? ""} ${supplierMap.get(r.supplier) ?? ""}`}
        searchPlaceholder="Search supplier invoice # or vendor..."
        filterPredicate={activeBranchId ? (r) => r.branch === activeBranchId : undefined}
        onRowClick={(r) => router.push(`${basePath}/purchases/bills/${r.id}`)}
        emptyTitle="No supplier bills yet"
        emptyDescription="Create a draft supplier bill to add items and match goods receipts."
        emptyActionLabel="New supplier bill"
        onEmptyAction={() => setCreateOpen(true)}
        headerAction={
          <Button variant="primary" size="sm" onClick={() => setCreateOpen(true)}>
            <IconPlus className="h-3.5 w-3.5" />
            New supplier bill
          </Button>
        }
        columns={[
          { key: "inv_no", header: "Supplier Invoice", render: (row) => <span className="font-medium text-accent">{row.supplier_invoice_number}</span> },
          { key: "supplier", header: "Supplier", render: (row) => supplierMap.get(row.supplier) ?? row.supplier.slice(0, 8) },
          { key: "date", header: "Date", render: (row) => <span className="tabular-nums text-muted">{row.document_date}</span> },
          { key: "due", header: "Due Date", render: (row) => <span className="tabular-nums text-muted">{row.due_date}</span> },
          { key: "status", header: "Status", render: (row) => <StatusBadge status={row.status} /> },
          { key: "total", header: "Grand Total", align: "right", render: (row) => <MoneyText value={row.grand_total} className="font-medium" /> },
        ]}
      />

      <EntityFormModal
        open={createOpen}
        title="New draft supplier bill"
        submitLabel="Create bill"
        fields={[
          { name: "branch", label: "Branch", type: "select", required: true, options: branches.map((b) => ({ value: b.id, label: `${b.code} — ${b.name}` })) },
          { name: "supplier", label: "Supplier", type: "select", required: true, options: suppliers.map((s) => ({ value: s.id, label: `${s.code} — ${s.name}` })) },
          { name: "supplier_invoice_number", label: "Supplier invoice #", type: "text", required: true },
          { name: "supplier_invoice_date", label: "Supplier invoice date", type: "date", required: true },
          { name: "document_date", label: "Posting date", type: "date", required: true },
          { name: "due_date", label: "Due date", type: "date", required: true },
          { name: "notes", label: "Notes", type: "textarea" },
        ]}
        initialValues={{
          branch: activeBranchId || branches[0]?.id || "",
          supplier: suppliers[0]?.id || "",
          supplier_invoice_number: "",
          supplier_invoice_date: today,
          document_date: today,
          due_date: today,
          notes: "",
        }}
        onClose={() => setCreateOpen(false)}
        onSubmit={handleCreate}
      />
    </>
  );
}
