// page.tsx - Lists, filters, creates, and confirms sales orders with links to document detail.
"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { ConfirmDialog } from "@/components/feedback/ConfirmDialog";
import { ErrorBanner } from "@/components/feedback/Feedback";
import { useToast } from "@/components/feedback/Toast";
import { useWorkspace } from "@/components/layouts/AppShell";
import { Button } from "@/components/ui/Button";
import { IconPlus } from "@/components/ui/Icons";
import { MoneyText } from "@/components/ui/MoneyText";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EntityFormModal, type FieldSpec } from "@/features/shared/EntityFormModal";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import { ApiError, apiRequest, toApiError } from "@/lib/api/client";
import type { CustomerRecord, PaginatedResponse, SalesOrderRecord } from "@/lib/api/types";

export default function SalesOrdersPage() {
  const router = useRouter();
  const { notify } = useToast();
  const { basePath, branches, activeBranchId, activeConfigId } = useWorkspace();
  const [customers, setCustomers] = useState<CustomerRecord[]>([]);
  const [createOpen, setCreateOpen] = useState(false);
  const [selected, setSelected] = useState<SalesOrderRecord | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    apiRequest<PaginatedResponse<CustomerRecord>>("/masters/customers/?limit=200")
      .then((res) => setCustomers(res.results))
      .catch(() => {});
  }, []);

  const fields: FieldSpec[] = [
    { name: "branch", label: "Branch", type: "select", required: true, options: branches.map((b) => ({ value: b.id, label: `${b.code} — ${b.name}` })) },
    { name: "customer", label: "Customer", type: "select", required: true, options: customers.map((c) => ({ value: c.id, label: `${c.code} — ${c.name}` })) },
    { name: "document_date", label: "Order date", type: "date", required: true },
    { name: "number", label: "Order number", type: "text", placeholder: "Optional draft reference" },
    { name: "notes", label: "Notes", type: "textarea", placeholder: "Delivery or payment terms..." },
  ];

  async function handleCreate(values: Record<string, string | boolean>) {
    const created = await apiRequest<SalesOrderRecord>("/sales/orders/", {
      method: "POST",
      body: {
        branch: values.branch,
        customer: values.customer,
        configuration: activeConfigId,
        document_date: values.document_date,
        number: String(values.number || "").trim() || null,
        notes: String(values.notes || ""),
      },
    });
    notify({ tone: "success", title: "Draft sales order created" });
    setRefreshKey((k) => k + 1);
    router.push(`${basePath}/sales/orders/${created.id}`);
  }

  async function handleConfirm() {
    if (!selected) return;
    setBusy(true);
    setError(null);
    try {
      await apiRequest<SalesOrderRecord>(`/sales/orders/${selected.id}/confirm/`, { method: "POST", body: {} });
      notify({ tone: "success", title: "Sales order confirmed" });
      setSelected(null);
      setRefreshKey((k) => k + 1);
    } catch (err) {
      setError(toApiError(err, "Could not confirm sales order."));
      setSelected(null);
    } finally {
      setBusy(false);
    }
  }

  const customerMap = new Map(customers.map((c) => [c.id, c.name]));

  return (
    <div className="flex flex-col gap-4">
      {error ? <ErrorBanner error={error} /> : null}
      <ResourceListScreen<SalesOrderRecord>
        title="Sales Orders"
        description="Manage draft and confirmed customer sales orders with server-calculated totals."
        breadcrumbs={[{ label: "Home", href: basePath }, { label: "Sales Orders" }]}
        endpoint="/sales/orders/"
        refreshKey={refreshKey}
        statusOptions={["DRAFT", "CONFIRMED", "PARTIAL", "FULFILLED", "CANCELLED"]}
        getStatus={(r) => r.status}
        getSearchText={(r) => `${r.number ?? ""} ${r.id} ${customerMap.get(r.customer) ?? ""} ${r.document_date}`}
        searchPlaceholder="Search order #, customer, or date..."
        filterPredicate={activeBranchId ? (r) => r.branch === activeBranchId : undefined}
        onRowClick={(row) => router.push(`${basePath}/sales/orders/${row.id}`)}
        emptyTitle="No sales orders yet"
        emptyDescription="Create a draft sales order to add line items and confirm fulfillment."
        emptyActionLabel="New sales order"
        onEmptyAction={() => setCreateOpen(true)}
        headerAction={
          <Button variant="primary" size="sm" onClick={() => setCreateOpen(true)}>
            <IconPlus className="h-3.5 w-3.5" />
            New sales order
          </Button>
        }
        columns={[
          { key: "number", header: "Order #", render: (row) => <span className="font-medium text-accent">{row.number ?? row.id.slice(0, 8)}</span> },
          { key: "customer", header: "Customer", render: (row) => customerMap.get(row.customer) ?? row.customer.slice(0, 8) },
          { key: "date", header: "Date", render: (row) => <span className="tabular-nums text-muted">{row.document_date}</span> },
          { key: "status", header: "Status", render: (row) => <StatusBadge status={row.status} /> },
          { key: "total", header: "Grand Total", align: "right", render: (row) => <MoneyText value={row.grand_total} className="font-medium" /> },
          {
            key: "action",
            header: "Action",
            align: "right",
            render: (row) =>
              row.status === "DRAFT" ? (
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={(e) => {
                    e.stopPropagation();
                    setSelected(row);
                  }}
                >
                  Confirm
                </Button>
              ) : (
                <span className="text-xs text-muted">View</span>
              ),
          },
        ]}
      />

      <EntityFormModal
        open={createOpen}
        title="New draft sales order"
        description="Server computes line amounts and grand totals after you add line items."
        submitLabel="Create draft order"
        fields={fields}
        initialValues={{
          branch: activeBranchId || branches[0]?.id || "",
          customer: customers[0]?.id || "",
          document_date: new Date().toISOString().slice(0, 10),
          number: "",
          notes: "",
        }}
        onClose={() => setCreateOpen(false)}
        onSubmit={handleCreate}
      />

      <ConfirmDialog
        open={selected !== null}
        title="Confirm sales order?"
        description={
          selected
            ? `Confirm order ${selected.number ?? selected.id.slice(0, 8)}? Draft orders must contain at least one line item and lock edits once confirmed.`
            : ""
        }
        confirmLabel="Confirm order"
        busy={busy}
        onConfirm={() => void handleConfirm()}
        onCancel={() => setSelected(null)}
      />
    </div>
  );
}
