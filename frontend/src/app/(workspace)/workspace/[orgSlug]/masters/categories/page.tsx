// page.tsx - Product categories register with optional parent hierarchy and create modal.
"use client";

import { useEffect, useState } from "react";
import { useToast } from "@/components/feedback/Toast";
import { useWorkspace } from "@/components/layouts/AppShell";
import { Button } from "@/components/ui/Button";
import { IconPlus } from "@/components/ui/Icons";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EntityFormModal } from "@/features/shared/EntityFormModal";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import { apiRequest } from "@/lib/api/client";
import type { PaginatedResponse, ProductCategoryRecord } from "@/lib/api/types";

export default function CategoriesPage() {
  const { notify } = useToast();
  const { basePath } = useWorkspace();
  const [categories, setCategories] = useState<ProductCategoryRecord[]>([]);
  const [createOpen, setCreateOpen] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    void apiRequest<PaginatedResponse<ProductCategoryRecord>>("/masters/categories/?limit=200")
      .then((res) => setCategories(res.results))
      .catch(() => setCategories([]));
  }, [refreshKey]);

  const parentMap = new Map(categories.map((c) => [c.id, `${c.code} — ${c.name}`]));

  async function handleCreate(values: Record<string, string | boolean>) {
    await apiRequest("/masters/categories/", {
      method: "POST",
      body: {
        code: String(values.code).trim(),
        name: String(values.name).trim(),
        parent: values.parent || null,
        is_active: Boolean(values.is_active),
      },
    });
    notify({ tone: "success", title: "Category created" });
    setRefreshKey((k) => k + 1);
  }

  return (
    <>
      <ResourceListScreen<ProductCategoryRecord>
        title="Product Categories"
        description="Organize products into hierarchical categories for catalog management."
        breadcrumbs={[{ label: "Home", href: basePath }, { label: "Categories" }]}
        endpoint="/masters/categories/"
        refreshKey={refreshKey}
        searchPlaceholder="Search category code or name..."
        getSearchText={(r) => `${r.code} ${r.name}`}
        emptyTitle="No categories yet"
        emptyDescription="Create categories to group products across procurement and sales."
        emptyActionLabel="New category"
        onEmptyAction={() => setCreateOpen(true)}
        headerAction={
          <Button variant="primary" size="sm" onClick={() => setCreateOpen(true)}>
            <IconPlus className="h-3.5 w-3.5" />
            New category
          </Button>
        }
        columns={[
          { key: "code", header: "Code", render: (r) => <span className="font-medium text-ink">{r.code}</span> },
          { key: "name", header: "Name", render: (r) => r.name },
          { key: "parent", header: "Parent Category", render: (r) => (r.parent ? parentMap.get(r.parent) ?? r.parent.slice(0, 8) : "—") },
          { key: "status", header: "Status", render: (r) => <StatusBadge status={r.is_active ? "ACTIVE" : "INACTIVE"} /> },
        ]}
      />

      <EntityFormModal
        open={createOpen}
        title="Create product category"
        submitLabel="Create category"
        fields={[
          { name: "code", label: "Code", type: "text", required: true },
          { name: "name", label: "Name", type: "text", required: true },
          { name: "parent", label: "Parent category", type: "select", options: categories.map((c) => ({ value: c.id, label: `${c.code} — ${c.name}` })) },
          { name: "is_active", label: "Active", type: "checkbox" },
        ]}
        initialValues={{ code: "", name: "", parent: "", is_active: true }}
        onClose={() => setCreateOpen(false)}
        onSubmit={handleCreate}
      />
    </>
  );
}
