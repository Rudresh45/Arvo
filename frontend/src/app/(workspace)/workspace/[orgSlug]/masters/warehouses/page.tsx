// page.tsx - Warehouses register scoped to branches with create and versioned edit modal.
"use client";

import { useState } from "react";
import { useToast } from "@/components/feedback/Toast";
import { useWorkspace } from "@/components/layouts/AppShell";
import { Button } from "@/components/ui/Button";
import { IconEdit, IconPlus } from "@/components/ui/Icons";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EntityFormModal } from "@/features/shared/EntityFormModal";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import { apiRequest } from "@/lib/api/client";
import type { WarehouseRecord } from "@/lib/api/types";

const WAREHOUSE_TYPES = [
  { value: "MAIN", label: "Main warehouse" },
  { value: "YARD", label: "Yard" },
  { value: "TRANSIT", label: "Transit" },
  { value: "DAMAGE", label: "Damage / quarantine" },
];

export default function WarehousesPage() {
  const { notify } = useToast();
  const { basePath, branches, activeBranchId } = useWorkspace();
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<WarehouseRecord | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  const branchMap = new Map(branches.map((b) => [b.id, `${b.code} — ${b.name}`]));

  async function handleSave(values: Record<string, string | boolean>) {
    const payload = {
      branch: values.branch,
      code: String(values.code).trim().toUpperCase(),
      name: String(values.name).trim(),
      warehouse_type: String(values.warehouse_type || "MAIN"),
      is_active: Boolean(values.is_active),
    };
    if (editing) {
      await apiRequest(`/tenancy/warehouses/${editing.id}/`, {
        method: "PATCH",
        body: { ...payload, version: editing.version },
      });
      notify({ tone: "success", title: "Warehouse updated" });
    } else {
      await apiRequest("/tenancy/warehouses/", { method: "POST", body: payload });
      notify({ tone: "success", title: "Warehouse created" });
    }
    setEditing(null);
    setRefreshKey((k) => k + 1);
  }

  return (
    <>
      <ResourceListScreen<WarehouseRecord>
        title="Warehouses"
        description="Manage branch-scoped storage locations for receipts, dispatches, counts, and transfers."
        breadcrumbs={[{ label: "Home", href: basePath }, { label: "Warehouses" }]}
        endpoint="/tenancy/warehouses/"
        refreshKey={refreshKey}
        searchPlaceholder="Search warehouse code or name..."
        getSearchText={(r) => `${r.code} ${r.name} ${branchMap.get(r.branch) ?? ""}`}
        statusOptions={["MAIN", "YARD", "TRANSIT", "DAMAGE"]}
        getStatus={(r) => r.warehouse_type}
        filterPredicate={(r) => !activeBranchId || r.branch === activeBranchId}
        emptyTitle="No warehouses yet"
        emptyDescription="Create at least one warehouse under an active branch to track stock."
        emptyActionLabel="New warehouse"
        onEmptyAction={() => {
          setEditing(null);
          setFormOpen(true);
        }}
        headerAction={
          <Button
            variant="primary"
            size="sm"
            onClick={() => {
              setEditing(null);
              setFormOpen(true);
            }}
          >
            <IconPlus className="h-3.5 w-3.5" />
            New warehouse
          </Button>
        }
        columns={[
          { key: "code", header: "Code", render: (r) => <span className="font-medium text-ink">{r.code}</span> },
          { key: "name", header: "Name", render: (r) => r.name },
          { key: "branch", header: "Branch", render: (r) => branchMap.get(r.branch) ?? r.branch.slice(0, 8) },
          { key: "type", header: "Type", render: (r) => <StatusBadge status={r.warehouse_type} /> },
          { key: "status", header: "Status", render: (r) => <StatusBadge status={r.is_active ? "ACTIVE" : "INACTIVE"} /> },
          {
            key: "actions",
            header: "",
            align: "right",
            render: (r) => (
              <Button
                variant="ghost"
                size="sm"
                onClick={(e) => {
                  e.stopPropagation();
                  setEditing(r);
                  setFormOpen(true);
                }}
              >
                <IconEdit className="h-3.5 w-3.5" />
                Edit
              </Button>
            ),
          },
        ]}
      />

      <EntityFormModal
        open={formOpen}
        title={editing ? `Edit warehouse ${editing.code}` : "Create warehouse"}
        submitLabel={editing ? "Save changes" : "Create warehouse"}
        fields={[
          { name: "branch", label: "Branch", type: "select", required: true, options: branches.map((b) => ({ value: b.id, label: `${b.code} — ${b.name}` })) },
          { name: "code", label: "Code", type: "text", required: true, placeholder: "WH-MAIN" },
          { name: "name", label: "Name", type: "text", required: true },
          { name: "warehouse_type", label: "Type", type: "select", required: true, options: WAREHOUSE_TYPES },
          { name: "is_active", label: "Active", type: "checkbox" },
        ]}
        initialValues={
          editing
            ? { branch: editing.branch, code: editing.code, name: editing.name, warehouse_type: editing.warehouse_type, is_active: editing.is_active }
            : { branch: activeBranchId || branches[0]?.id || "", code: "", name: "", warehouse_type: "MAIN", is_active: true }
        }
        onClose={() => {
          setFormOpen(false);
          setEditing(null);
        }}
        onSubmit={handleSave}
      />
    </>
  );
}
