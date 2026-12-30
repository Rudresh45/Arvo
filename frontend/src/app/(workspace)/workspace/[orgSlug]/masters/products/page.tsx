// page.tsx - Tabbed products and SKU variants catalog with create and optimistic-version editing.
"use client";

import { useEffect, useState } from "react";
import { useToast } from "@/components/feedback/Toast";
import { useWorkspace } from "@/components/layouts/AppShell";
import { PageHeader } from "@/components/layouts/PageHeader";
import { Button } from "@/components/ui/Button";
import { IconEdit, IconPlus } from "@/components/ui/Icons";
import { MoneyText } from "@/components/ui/MoneyText";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { Tabs } from "@/components/ui/Tabs";
import { EntityFormModal } from "@/features/shared/EntityFormModal";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import { apiRequest } from "@/lib/api/client";
import type { PaginatedResponse, ProductCategoryRecord, ProductRecord, ProductVariantRecord, UnitRecord } from "@/lib/api/types";

type ProductTab = "products" | "variants";

export default function ProductsPage() {
  const { notify } = useToast();
  const { basePath } = useWorkspace();
  const [tab, setTab] = useState<ProductTab>("products");
  const [categories, setCategories] = useState<ProductCategoryRecord[]>([]);
  const [products, setProducts] = useState<ProductRecord[]>([]);
  const [uoms, setUoms] = useState<UnitRecord[]>([]);
  const [productModalOpen, setProductModalOpen] = useState(false);
  const [editingProduct, setEditingProduct] = useState<ProductRecord | null>(null);
  const [variantModalOpen, setVariantModalOpen] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    void Promise.allSettled([
      apiRequest<PaginatedResponse<ProductCategoryRecord>>("/masters/categories/?limit=200"),
      apiRequest<PaginatedResponse<ProductRecord>>("/masters/products/?limit=200"),
      apiRequest<PaginatedResponse<UnitRecord>>("/masters/uoms/?limit=200"),
    ]).then(([catRes, prodRes, uomRes]) => {
      if (catRes.status === "fulfilled") setCategories(catRes.value.results);
      if (prodRes.status === "fulfilled") setProducts(prodRes.value.results);
      if (uomRes.status === "fulfilled") setUoms(uomRes.value.results);
    });
  }, [refreshKey]);

  const categoryMap = new Map(categories.map((c) => [c.id, c.name]));
  const productMap = new Map(products.map((p) => [p.id, `${p.code} — ${p.name}`]));
  const uomMap = new Map(uoms.map((u) => [u.id, u.code]));

  async function handleSaveProduct(values: Record<string, string | boolean>) {
    const payload: Record<string, unknown> = {
      code: String(values.code).trim(),
      name: String(values.name).trim(),
      category: values.category || null,
      description: String(values.description || ""),
      item_kind: String(values.item_kind || "STOCK"),
      is_active: Boolean(values.is_active),
    };
    if (editingProduct) {
      await apiRequest(`/masters/products/${editingProduct.id}/`, {
        method: "PATCH",
        body: { ...payload, version: editingProduct.version },
      });
      notify({ tone: "success", title: "Product updated" });
    } else {
      await apiRequest("/masters/products/", { method: "POST", body: payload });
      notify({ tone: "success", title: "Product created" });
    }
    setEditingProduct(null);
    setRefreshKey((k) => k + 1);
  }

  async function handleCreateVariant(values: Record<string, string | boolean>) {
    const payload: Record<string, unknown> = {
      product: values.product,
      sku: String(values.sku).trim(),
      name: String(values.name || ""),
      barcode: values.barcode ? String(values.barcode).trim() : null,
      base_uom: values.base_uom,
      reorder_level: String(values.reorder_level || "0"),
      tracking_mode: String(values.tracking_mode || "NONE"),
      is_active: Boolean(values.is_active),
    };
    await apiRequest("/masters/variants/", { method: "POST", body: payload });
    notify({ tone: "success", title: "Variant created" });
    setRefreshKey((k) => k + 1);
  }

  return (
    <div className="flex flex-col gap-5">
      <PageHeader
        title="Products & Variants"
        description="Manage product masters, item kinds, and SKU-level base units of measure."
        breadcrumbs={[{ label: "Home", href: basePath }, { label: "Products" }]}
        action={
          tab === "products" ? (
            <Button
              variant="primary"
              size="sm"
              onClick={() => {
                setEditingProduct(null);
                setProductModalOpen(true);
              }}
            >
              <IconPlus className="h-3.5 w-3.5" />
              New product
            </Button>
          ) : (
            <Button variant="primary" size="sm" onClick={() => setVariantModalOpen(true)}>
              <IconPlus className="h-3.5 w-3.5" />
              New variant
            </Button>
          )
        }
      />

      <Tabs<ProductTab>
        activeTab={tab}
        onChange={setTab}
        ariaLabel="Product catalog views"
        tabs={[
          { id: "products", label: "Products" },
          { id: "variants", label: "SKU Variants" },
        ]}
      />

      {tab === "products" ? (
        <ResourceListScreen<ProductRecord>
          embedded
          title=""
          endpoint="/masters/products/"
          refreshKey={refreshKey}
          searchPlaceholder="Search product code or name..."
          getSearchText={(r) => `${r.code} ${r.name} ${categoryMap.get(r.category ?? "") ?? ""}`}
          statusOptions={["STOCK", "SERVICE"]}
          getStatus={(r) => r.item_kind}
          emptyTitle="No products yet"
          emptyDescription="Create product masters before adding SKU variants, price lists, or transactions."
          emptyActionLabel="New product"
          onEmptyAction={() => {
            setEditingProduct(null);
            setProductModalOpen(true);
          }}
          columns={[
            { key: "code", header: "Code", render: (r) => <span className="font-medium text-ink">{r.code}</span> },
            { key: "name", header: "Name", render: (r) => r.name },
            { key: "category", header: "Category", render: (r) => (r.category ? categoryMap.get(r.category) ?? r.category.slice(0, 8) : "—") },
            { key: "kind", header: "Kind", render: (r) => <StatusBadge status={r.item_kind} /> },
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
                    setEditingProduct(r);
                    setProductModalOpen(true);
                  }}
                >
                  <IconEdit className="h-3.5 w-3.5" />
                  Edit
                </Button>
              ),
            },
          ]}
        />
      ) : (
        <ResourceListScreen<ProductVariantRecord>
          embedded
          title=""
          endpoint="/masters/variants/"
          refreshKey={refreshKey}
          searchPlaceholder="Search SKU, barcode, or variant name..."
          getSearchText={(r) => `${r.sku} ${r.name} ${r.barcode ?? ""} ${productMap.get(r.product) ?? ""}`}
          emptyTitle="No SKU variants yet"
          emptyDescription="Add variants linked to products with a base unit of measure for stock and billing."
          emptyActionLabel="New variant"
          onEmptyAction={() => setVariantModalOpen(true)}
          columns={[
            { key: "sku", header: "SKU", render: (r) => <span className="font-medium text-ink">{r.sku}</span> },
            { key: "product", header: "Product", render: (r) => productMap.get(r.product) ?? r.product.slice(0, 8) },
            { key: "name", header: "Variant", render: (r) => r.name || "—" },
            { key: "uom", header: "Base UOM", render: (r) => uomMap.get(r.base_uom) ?? r.base_uom.slice(0, 6) },
            { key: "reorder", header: "Reorder Level", align: "right", render: (r) => <MoneyText kind="qty" value={r.reorder_level} /> },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={r.is_active ? "ACTIVE" : "INACTIVE"} /> },
          ]}
        />
      )}

      <EntityFormModal
        open={productModalOpen}
        title={editingProduct ? `Edit product ${editingProduct.code}` : "Create product"}
        submitLabel={editingProduct ? "Save changes" : "Create product"}
        fields={[
          { name: "code", label: "Code", type: "text", required: true },
          { name: "name", label: "Name", type: "text", required: true },
          { name: "category", label: "Category", type: "select", options: categories.map((c) => ({ value: c.id, label: `${c.code} — ${c.name}` })) },
          { name: "item_kind", label: "Item kind", type: "select", required: true, options: [{ value: "STOCK", label: "Stock item" }, { value: "SERVICE", label: "Service" }] },
          { name: "description", label: "Description", type: "textarea" },
          { name: "is_active", label: "Active", type: "checkbox" },
        ]}
        initialValues={
          editingProduct
            ? {
                code: editingProduct.code,
                name: editingProduct.name,
                category: editingProduct.category ?? "",
                item_kind: editingProduct.item_kind,
                description: editingProduct.description,
                is_active: editingProduct.is_active,
              }
            : { code: "", name: "", category: "", item_kind: "STOCK", description: "", is_active: true }
        }
        onClose={() => {
          setProductModalOpen(false);
          setEditingProduct(null);
        }}
        onSubmit={handleSaveProduct}
      />

      <EntityFormModal
        open={variantModalOpen}
        title="Create SKU variant"
        submitLabel="Create variant"
        size="lg"
        fields={[
          { name: "product", label: "Product", type: "select", required: true, options: products.map((p) => ({ value: p.id, label: `${p.code} — ${p.name}` })) },
          { name: "sku", label: "SKU", type: "text", required: true },
          { name: "name", label: "Variant name", type: "text" },
          { name: "barcode", label: "Barcode", type: "text" },
          { name: "base_uom", label: "Base unit", type: "select", required: true, options: uoms.map((u) => ({ value: u.id, label: `${u.code} — ${u.label}` })) },
          { name: "reorder_level", label: "Reorder level", type: "number", step: "0.000001" },
          { name: "tracking_mode", label: "Tracking mode", type: "text", placeholder: "NONE" },
          { name: "is_active", label: "Active", type: "checkbox" },
        ]}
        initialValues={{ product: products[0]?.id || "", sku: "", name: "", barcode: "", base_uom: uoms[0]?.id || "", reorder_level: "0", tracking_mode: "NONE", is_active: true }}
        onClose={() => setVariantModalOpen(false)}
        onSubmit={handleCreateVariant}
      />
    </div>
  );
}
