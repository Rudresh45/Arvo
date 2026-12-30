// page.tsx - Sales invoice register with page filters, draft creation, and detail navigation.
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
import type { CustomerRecord, InvoiceRecord, PaginatedResponse, SalesOrderRecord } from "@/lib/api/types";

const INVOICE_STATUSES = ["DRAFT", "POSTED", "CANCELLED"];

export default function InvoicesPage() {
  const router = useRouter();
  const { notify } = useToast();
  const { basePath, branches, activeBranchId, activeConfigId } = useWorkspace();
  const [customers, setCustomers] = useState<CustomerRecord[]>([]);
  const [orders, setOrders] = useState<SalesOrderRecord[]>([]);
  const [createOpen, setCreateOpen] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    void Promise.allSettled([
      apiRequest<PaginatedResponse<CustomerRecord>>("/masters/customers/?limit=200"),
      apiRequest<PaginatedResponse<SalesOrderRecord>>("/sales/orders/?limit=200"),
    ]).then(([custRes, ordRes]) => {
      if (custRes.status === "fulfilled") setCustomers(custRes.value.results);
      if (ordRes.status === "fulfilled") setOrders(ordRes.value.results);
    });
  }, []);

  const customerMap = new Map(customers.map((c) => [c.id, `${c.code} — ${c.name}`]));
  const branchMap = new Map(branches.map((b) => [b.id, b.name]));
  const today = new Date().toISOString().slice(0, 10);

  async function handleCreate(values: Record<string, string | boolean>) {
    const payload: Record<string, unknown> = {
      branch: values.branch,
      customer: values.customer,
      configuration: activeConfigId,
      document_date: values.document_date,
      due_date: values.due_date,
      currency: "INR",
      notes: String(values.notes || ""),
    };
    if (values.sales_order) payload.sales_order = values.sales_order;
    const created = await apiRequest<InvoiceRecord>("/finance/invoices/", { method: "POST", body: payload });
    notify({ tone: "success", title: "Draft invoice created", description: created.number ?? created.id.slice(0, 8) });
    setRefreshKey((k) => k + 1);
    router.push(`${basePath}/finance/invoices/${created.id}`);
  }

  return (
    <>
      <ResourceListScreen<InvoiceRecord>
        title="Sales Invoices"
        description="Draft and posted customer invoices. Final GL posting remains gated on M0-003 CA accounting signoff."
        breadcrumbs={[{ label: "Home", href: basePath }, { label: "Invoices" }]}
        endpoint="/finance/invoices/"
        refreshKey={refreshKey}
        searchPlaceholder="Search invoice number or customer..."
        getSearchText={(row) => `${row.number ?? row.id} ${customerMap.get(row.customer) ?? row.customer}`}
        statusOptions={INVOICE_STATUSES}
        getStatus={(row) => row.status}
        filterPredicate={(row) => !activeBranchId || row.branch === activeBranchId}
        emptyTitle="No invoices yet"
        emptyDescription="Create a draft sales invoice to record customer line items and server-calculated totals."
        emptyActionLabel="New invoice"
        onEmptyAction={() => setCreateOpen(true)}
        onRowClick={(row) => router.push(`${basePath}/finance/invoices/${row.id}`)}
        headerAction={
          <Button variant="primary" size="sm" onClick={() => setCreateOpen(true)}>
            <IconPlus className="h-3.5 w-3.5" />
            New invoice
          </Button>
        }
        columns={[
          { key: "number", header: "Invoice", render: (row) => <span className="font-medium text-accent">{row.number ?? row.id.slice(0, 8)}</span> },
          { key: "customer", header: "Customer", render: (row) => customerMap.get(row.customer) ?? row.customer.slice(0, 8) },
          { key: "branch", header: "Branch", render: (row) => branchMap.get(row.branch) ?? row.branch.slice(0, 8) },
          { key: "date", header: "Date", render: (row) => <span className="tabular-nums">{row.document_date}</span> },
          { key: "due", header: "Due date", render: (row) => <span className="tabular-nums">{row.due_date}</span> },
          { key: "status", header: "Status", render: (row) => <StatusBadge status={row.status} /> },
          { key: "total", header: "Grand total", align: "right", render: (row) => <MoneyText value={row.grand_total} className="font-medium" /> },
        ]}
      />

      <EntityFormModal
        open={createOpen}
        title="Create draft sales invoice"
        description="Totals and tax lines are calculated on the server when items and charges are added."
        submitLabel="Create draft"
        fields={[
          { name: "branch", label: "Branch", type: "select", required: true, options: branches.map((b) => ({ value: b.id, label: `${b.code} — ${b.name}` })) },
          { name: "customer", label: "Customer", type: "select", required: true, options: customers.map((c) => ({ value: c.id, label: `${c.code} — ${c.name}` })) },
          { name: "sales_order", label: "Sales order (optional)", type: "select", options: orders.map((o) => ({ value: o.id, label: o.number ?? o.id.slice(0, 8) })) },
          { name: "document_date", label: "Invoice date", type: "date", required: true },
          { name: "due_date", label: "Due date", type: "date", required: true },
          { name: "notes", label: "Notes", type: "textarea" },
        ]}
        initialValues={{
          branch: activeBranchId || branches[0]?.id || "",
          customer: customers[0]?.id || "",
          sales_order: "",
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
