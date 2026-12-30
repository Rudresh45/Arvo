// page.tsx - Lists, filters, creates, and approves purchase orders with SoD enforcement.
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
import { EntityFormModal } from "@/features/shared/EntityFormModal";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import { ApiError, apiRequest, toApiError } from "@/lib/api/client";
import type { PaginatedResponse, PurchaseOrderRecord, SupplierRecord } from "@/lib/api/types";

export default function PurchaseOrdersPage() {
  const router = useRouter();
  const { notify } = useToast();
  const { basePath, branches, activeBranchId, activeConfigId } = useWorkspace();
  const [suppliers, setSuppliers] = useState<SupplierRecord[]>([]);
  const [createOpen, setCreateOpen] = useState(false);
  const [selected, setSelected] = useState<PurchaseOrderRecord | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    apiRequest<PaginatedResponse<SupplierRecord>>("/masters/suppliers/?limit=200")
      .then((res) => setSuppliers(res.results))
      .catch(() => {});
  }, []);

  async function handleCreate(values: Record<string, string | boolean>) {
    const created = await apiRequest<PurchaseOrderRecord>("/procurement/orders/", {
      method: "POST",
      body: {
        branch: values.branch,
        supplier: values.supplier,
        configuration: activeConfigId,
        document_date: values.document_date,
        number: String(values.number || "").trim() || null,
        notes: String(values.notes || ""),
      },
    });
    notify({ tone: "success", title: "Draft purchase order created" });
    setRefreshKey((k) => k + 1);
    router.push(`${basePath}/purchases/orders/${created.id}`);
  }

  async function handleApprove() {
    if (!selected) return;
    setBusy(true);
    setError(null);
    try {
      await apiRequest<PurchaseOrderRecord>(`/procurement/orders/${selected.id}/approve/`, { method: "POST", body: {} });
      notify({ tone: "success", title: "Purchase order approved" });
      setSelected(null);
      setRefreshKey((k) => k + 1);
    } catch (err) {
      setError(toApiError(err, "Could not approve purchase order."));
      setSelected(null);
    } finally {
      setBusy(false);
    }
  }

  const supplierMap = new Map(suppliers.map((s) => [s.id, s.name]));

  return (
    <div className="flex flex-col gap-4">
      {error ? <ErrorBanner error={error} /> : null}
      <ResourceListScreen<PurchaseOrderRecord>
        title="Purchase Orders"
        description="Draft and approved supplier purchase orders enforcing separation-of-duties approval."
        breadcrumbs={[{ label: "Home", href: basePath }, { label: "Purchase Orders" }]}
        endpoint="/procurement/orders/"
        refreshKey={refreshKey}
        statusOptions={["DRAFT", "APPROVED", "PARTIAL", "RECEIVED", "CANCELLED"]}
        getStatus={(r) => r.status}
        getSearchText={(r) => `${r.number ?? ""} ${r.id} ${supplierMap.get(r.supplier) ?? ""}`}
        searchPlaceholder="Search PO # or supplier..."
        filterPredicate={activeBranchId ? (r) => r.branch === activeBranchId : undefined}
        onRowClick={(row) => router.push(`${basePath}/purchases/orders/${row.id}`)}
        emptyTitle="No purchase orders yet"
        emptyDescription="Create a draft purchase order before adding items and requesting approval."
        emptyActionLabel="New purchase order"
        onEmptyAction={() => setCreateOpen(true)}
        headerAction={
          <Button variant="primary" size="sm" onClick={() => setCreateOpen(true)}>
            <IconPlus className="h-3.5 w-3.5" />
            New purchase order
          </Button>
        }
        columns={[
          { key: "number", header: "PO #", render: (row) => <span className="font-medium text-accent">{row.number ?? row.id.slice(0, 8)}</span> },
          { key: "supplier", header: "Supplier", render: (row) => supplierMap.get(row.supplier) ?? row.supplier.slice(0, 8) },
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
                  Approve
                </Button>
              ) : (
                <span className="text-xs text-muted">View</span>
              ),
          },
        ]}
      />

      <EntityFormModal
        open={createOpen}
        title="New draft purchase order"
        submitLabel="Create draft PO"
        fields={[
          { name: "branch", label: "Branch", type: "select", required: true, options: branches.map((b) => ({ value: b.id, label: `${b.code} — ${b.name}` })) },
          { name: "supplier", label: "Supplier", type: "select", required: true, options: suppliers.map((s) => ({ value: s.id, label: `${s.code} — ${s.name}` })) },
          { name: "document_date", label: "PO date", type: "date", required: true },
          { name: "number", label: "PO number", type: "text" },
          { name: "notes", label: "Notes", type: "textarea" },
        ]}
        initialValues={{
          branch: activeBranchId || branches[0]?.id || "",
          supplier: suppliers[0]?.id || "",
          document_date: new Date().toISOString().slice(0, 10),
          number: "",
          notes: "",
        }}
        onClose={() => setCreateOpen(false)}
        onSubmit={handleCreate}
      />

      <ConfirmDialog
        open={selected !== null}
        title="Approve purchase order?"
        description={
          selected
            ? `Approve PO ${selected.number ?? selected.id.slice(0, 8)}? The server enforces separation of duties: creators cannot approve their own PO.`
            : ""
        }
        confirmLabel="Approve PO"
        busy={busy}
        onConfirm={() => void handleApprove()}
        onCancel={() => setSelected(null)}
      />
    </div>
  );
}
