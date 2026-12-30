// page.tsx - Price lists and variant pricing rules hub with create modals.
"use client";

import { useEffect, useState } from "react";
import { useToast } from "@/components/feedback/Toast";
import { useWorkspace } from "@/components/layouts/AppShell";
import { PageHeader } from "@/components/layouts/PageHeader";
import { Button } from "@/components/ui/Button";
import { IconPlus } from "@/components/ui/Icons";
import { MoneyText } from "@/components/ui/MoneyText";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { Tabs } from "@/components/ui/Tabs";
import { EntityFormModal } from "@/features/shared/EntityFormModal";
import { ResourceListScreen } from "@/features/shared/ResourceListScreen";
import { apiRequest } from "@/lib/api/client";
import type { PaginatedResponse, PriceListItemRecord, PriceListRecord, ProductVariantRecord, UnitRecord } from "@/lib/api/types";

type PriceTab = "lists" | "items";

export default function PriceListsPage() {
  const { notify } = useToast();
  const { basePath } = useWorkspace();
  const [tab, setTab] = useState<PriceTab>("lists");
  const [lists, setLists] = useState<PriceListRecord[]>([]);
  const [variants, setVariants] = useState<ProductVariantRecord[]>([]);
  const [uoms, setUoms] = useState<UnitRecord[]>([]);
  const [listOpen, setListOpen] = useState(false);
  const [itemOpen, setItemOpen] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    void Promise.allSettled([
      apiRequest<PaginatedResponse<PriceListRecord>>("/masters/price-lists/?limit=200"),
      apiRequest<PaginatedResponse<ProductVariantRecord>>("/masters/variants/?limit=200"),
      apiRequest<PaginatedResponse<UnitRecord>>("/masters/uoms/?limit=200"),
    ]).then(([pRes, vRes, uRes]) => {
      if (pRes.status === "fulfilled") setLists(pRes.value.results);
      if (vRes.status === "fulfilled") setVariants(vRes.value.results);
      if (uRes.status === "fulfilled") setUoms(uRes.value.results);
    });
  }, [refreshKey]);

  const listMap = new Map(lists.map((p) => [p.id, `${p.code} — ${p.name}`]));
  const variantMap = new Map(variants.map((v) => [v.id, v.sku]));
  const uomMap = new Map(uoms.map((u) => [u.id, u.code]));
  const today = new Date().toISOString().slice(0, 10);

  async function handleCreateList(values: Record<string, string | boolean>) {
    await apiRequest("/masters/price-lists/", {
      method: "POST",
      body: {
        code: String(values.code).trim().toUpperCase(),
        name: String(values.name).trim(),
        currency: String(values.currency || "INR").toUpperCase(),
        valid_from: values.valid_from,
        valid_to: values.valid_to || null,
        is_active: Boolean(values.is_active),
      },
    });
    notify({ tone: "success", title: "Price list created" });
    setRefreshKey((k) => k + 1);
  }

  async function handleCreateItem(values: Record<string, string | boolean>) {
    await apiRequest("/masters/price-list-items/", {
      method: "POST",
      body: {
        price_list: values.price_list,
        variant: values.variant,
        uom: values.uom,
        min_quantity: String(values.min_quantity || "1"),
        unit_price: String(values.unit_price),
        valid_from: values.valid_from,
        valid_to: values.valid_to || null,
      },
    });
    notify({ tone: "success", title: "Price list item added" });
    setRefreshKey((k) => k + 1);
  }

  return (
    <div className="flex flex-col gap-5">
      <PageHeader
        title="Price Lists"
        description="Manage effective-dated selling price lists and quantity-tier SKU pricing rules."
        breadcrumbs={[{ label: "Home", href: basePath }, { label: "Price Lists" }]}
        action={
          tab === "lists" ? (
            <Button variant="primary" size="sm" onClick={() => setListOpen(true)}>
              <IconPlus className="h-3.5 w-3.5" />
              New price list
            </Button>
          ) : (
            <Button variant="primary" size="sm" onClick={() => setItemOpen(true)}>
              <IconPlus className="h-3.5 w-3.5" />
              Add price rule
            </Button>
          )
        }
      />

      <Tabs<PriceTab>
        activeTab={tab}
        onChange={setTab}
        ariaLabel="Price lists sections"
        tabs={[
          { id: "lists", label: "Price Lists" },
          { id: "items", label: "Price Rules" },
        ]}
      />

      {tab === "lists" ? (
        <ResourceListScreen<PriceListRecord>
          embedded
          title=""
          endpoint="/masters/price-lists/"
          refreshKey={refreshKey}
          searchPlaceholder="Search price list code or name..."
          getSearchText={(r) => `${r.code} ${r.name}`}
          emptyTitle="No price lists yet"
          emptyDescription="Create price lists to standardize wholesale and regional selling prices."
          emptyActionLabel="New price list"
          onEmptyAction={() => setListOpen(true)}
          columns={[
            { key: "code", header: "Code", render: (r) => <span className="font-medium text-ink">{r.code}</span> },
            { key: "name", header: "Name", render: (r) => r.name },
            { key: "currency", header: "Currency", render: (r) => r.currency },
            { key: "from", header: "Valid From", render: (r) => <span className="tabular-nums">{r.valid_from}</span> },
            { key: "to", header: "Valid To", render: (r) => <span className="tabular-nums">{r.valid_to ?? "—"}</span> },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={r.is_active ? "ACTIVE" : "INACTIVE"} /> },
          ]}
        />
      ) : (
        <ResourceListScreen<PriceListItemRecord>
          embedded
          title=""
          endpoint="/masters/price-list-items/"
          refreshKey={refreshKey}
          emptyTitle="No price rules yet"
          emptyDescription="Assign unit prices per SKU, UOM, and minimum order quantity."
          emptyActionLabel="Add price rule"
          onEmptyAction={() => setItemOpen(true)}
          columns={[
            { key: "list", header: "Price List", render: (r) => listMap.get(r.price_list) ?? r.price_list.slice(0, 8) },
            { key: "variant", header: "Variant", render: (r) => variantMap.get(r.variant) ?? r.variant.slice(0, 8) },
            { key: "uom", header: "UOM", render: (r) => uomMap.get(r.uom) ?? r.uom.slice(0, 6) },
            { key: "min", header: "Min Qty", align: "right", render: (r) => <MoneyText kind="qty" value={r.min_quantity} /> },
            { key: "price", header: "Unit Price", align: "right", render: (r) => <MoneyText value={r.unit_price} className="font-medium" /> },
            { key: "from", header: "Valid From", render: (r) => <span className="tabular-nums">{r.valid_from}</span> },
          ]}
        />
      )}

      <EntityFormModal
        open={listOpen}
        title="Create price list"
        submitLabel="Create price list"
        fields={[
          { name: "code", label: "Code", type: "text", required: true, placeholder: "WHOLESALE" },
          { name: "name", label: "Name", type: "text", required: true },
          { name: "currency", label: "Currency", type: "text", required: true },
          { name: "valid_from", label: "Valid From", type: "date", required: true },
          { name: "valid_to", label: "Valid To", type: "date" },
          { name: "is_active", label: "Active", type: "checkbox" },
        ]}
        initialValues={{ code: "", name: "", currency: "INR", valid_from: today, valid_to: "", is_active: true }}
        onClose={() => setListOpen(false)}
        onSubmit={handleCreateList}
      />

      <EntityFormModal
        open={itemOpen}
        title="Add price list rule"
        submitLabel="Add rule"
        size="lg"
        fields={[
          { name: "price_list", label: "Price List", type: "select", required: true, options: lists.map((p) => ({ value: p.id, label: `${p.code} — ${p.name}` })) },
          { name: "variant", label: "Variant", type: "select", required: true, options: variants.map((v) => ({ value: v.id, label: v.sku })) },
          { name: "uom", label: "Unit", type: "select", required: true, options: uoms.map((u) => ({ value: u.id, label: u.code })) },
          { name: "min_quantity", label: "Min Quantity", type: "number", step: "0.000001" },
          { name: "unit_price", label: "Unit Price (INR)", type: "number", step: "0.01", required: true },
          { name: "valid_from", label: "Valid From", type: "date", required: true },
          { name: "valid_to", label: "Valid To", type: "date" },
        ]}
        initialValues={{ price_list: lists[0]?.id || "", variant: variants[0]?.id || "", uom: uoms[0]?.id || "", min_quantity: "1", unit_price: "0.00", valid_from: today, valid_to: "" }}
        onClose={() => setItemOpen(false)}
        onSubmit={handleCreateItem}
      />
    </div>
  );
}
