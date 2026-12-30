// page.tsx - Lists and creates draft sales returns linked to customers and warehouses.
"use client";

import { useEffect, useState } from "react";
import { Modal } from "@/components/feedback/Modal";
import { UnavailableNotice } from "@/components/feedback/Feedback";
import { useToast } from "@/components/feedback/Toast";
import { useWorkspace } from "@/components/layouts/AppShell";
import { Button } from "@/components/ui/Button";
import { IconPlus } from "@/components/ui/Icons";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EntityFormModal } from "@/features/shared/EntityFormModal";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import { apiRequest } from "@/lib/api/client";
import type { CustomerRecord, PaginatedResponse, SalesReturnRecord, WarehouseRecord } from "@/lib/api/types";

export default function SalesReturnsPage() {
  const { notify } = useToast();
  const { basePath, branches, activeBranchId, activeConfigId } = useWorkspace();
  const [customers, setCustomers] = useState<CustomerRecord[]>([]);
  const [warehouses, setWarehouses] = useState<WarehouseRecord[]>([]);
  const [createOpen, setCreateOpen] = useState(false);
  const [active, setActive] = useState<SalesReturnRecord | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    Promise.allSettled([
      apiRequest<PaginatedResponse<CustomerRecord>>("/masters/customers/?limit=200"),
      apiRequest<PaginatedResponse<WarehouseRecord>>("/tenancy/warehouses/?limit=200"),
    ]).then(([c, w]) => {
      if (c.status === "fulfilled") setCustomers(c.value.results);
      if (w.status === "fulfilled") setWarehouses(w.value.results);
    });
  }, []);

  async function handleCreate(values: Record<string, string | boolean>) {
    await apiRequest("/sales/returns/", {
      method: "POST",
      body: {
        branch: values.branch,
        warehouse: values.warehouse,
        customer: values.customer,
        configuration: activeConfigId,
        document_date: values.document_date,
        number: String(values.number || "").trim() || null,
        reason: String(values.reason || "").trim(),
      },
    });
    notify({ tone: "success", title: "Draft sales return created" });
    setRefreshKey((k) => k + 1);
  }

  const customerMap = new Map(customers.map((c) => [c.id, c.name]));

  return (
    <>
      <ResourceListScreen<SalesReturnRecord>
        title="Sales Returns"
        description="Customer return drafts linked to receiving warehouses."
        breadcrumbs={[{ label: "Home", href: basePath }, { label: "Sales Returns" }]}
        endpoint="/sales/returns/"
        refreshKey={refreshKey}
        statusOptions={["DRAFT", "POSTED", "CANCELLED"]}
        getStatus={(r) => r.status}
        getSearchText={(r) => `${r.number ?? ""} ${r.reason} ${customerMap.get(r.customer) ?? ""}`}
        searchPlaceholder="Search return #, customer, or reason..."
        filterPredicate={activeBranchId ? (r) => r.branch === activeBranchId : undefined}
        onRowClick={(r) => setActive(r)}
        emptyTitle="No sales returns yet"
        emptyDescription="Draft customer returns recorded against deliveries appear here."
        emptyActionLabel="New sales return"
        onEmptyAction={() => setCreateOpen(true)}
        headerAction={
          <Button variant="primary" size="sm" onClick={() => setCreateOpen(true)}>
            <IconPlus className="h-3.5 w-3.5" />
            New sales return
          </Button>
        }
        columns={[
          { key: "number", header: "Return #", render: (r) => <span className="font-medium text-accent">{r.number ?? r.id.slice(0, 8)}</span> },
          { key: "customer", header: "Customer", render: (r) => customerMap.get(r.customer) ?? r.customer.slice(0, 8) },
          { key: "date", header: "Date", render: (r) => <span className="tabular-nums text-muted">{r.document_date}</span> },
          { key: "reason", header: "Reason", render: (r) => <span className="truncate">{r.reason}</span> },
          { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
        ]}
      />

      <Modal open={active !== null} variant="drawer" title={`Sales Return ${active?.number ?? active?.id.slice(0, 8) ?? ""}`} onClose={() => setActive(null)}>
        {active ? (
          <div className="flex flex-col gap-4 text-sm">
            <StatusBadge status={active.status} />
            <dl className="grid grid-cols-2 gap-3 rounded-[8px] border border-line bg-subtle/40 p-3.5 text-xs">
              <div><dt className="text-muted">Date</dt><dd className="mt-0.5 font-medium tabular-nums">{active.document_date}</dd></div>
              <div><dt className="text-muted">Customer</dt><dd className="mt-0.5 font-medium">{customerMap.get(active.customer) ?? active.customer}</dd></div>
              <div className="col-span-2"><dt className="text-muted">Reason</dt><dd className="mt-0.5 font-medium">{active.reason}</dd></div>
            </dl>
            <UnavailableNotice
              title="Return posting and detail editing are not yet enabled"
              description="Current API supports listing and creating sales returns only; posting awaits approved M0-003 accounting rules."
            />
          </div>
        ) : null}
      </Modal>

      <EntityFormModal
        open={createOpen}
        title="New draft sales return"
        submitLabel="Create return"
        fields={[
          { name: "branch", label: "Branch", type: "select", required: true, options: branches.map((b) => ({ value: b.id, label: `${b.code} — ${b.name}` })) },
          { name: "warehouse", label: "Warehouse", type: "select", required: true, options: warehouses.map((w) => ({ value: w.id, label: `${w.code} — ${w.name}` })) },
          { name: "customer", label: "Customer", type: "select", required: true, options: customers.map((c) => ({ value: c.id, label: `${c.code} — ${c.name}` })) },
          { name: "document_date", label: "Return date", type: "date", required: true },
          { name: "number", label: "Return number", type: "text" },
          { name: "reason", label: "Reason", type: "textarea", required: true },
        ]}
        initialValues={{
          branch: activeBranchId || branches[0]?.id || "",
          warehouse: warehouses[0]?.id || "",
          customer: customers[0]?.id || "",
          document_date: new Date().toISOString().slice(0, 10),
          number: "",
          reason: "",
        }}
        onClose={() => setCreateOpen(false)}
        onSubmit={handleCreate}
      />
    </>
  );
}
