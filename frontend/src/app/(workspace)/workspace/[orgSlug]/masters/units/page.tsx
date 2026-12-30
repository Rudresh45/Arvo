// page.tsx - Units of measure and variant UOM conversions hub with create modals.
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
import type { PaginatedResponse, ProductVariantRecord, UnitRecord, UomConversionRecord } from "@/lib/api/types";

type UnitTab = "uoms" | "conversions";

export default function UnitsPage() {
  const { notify } = useToast();
  const { basePath } = useWorkspace();
  const [tab, setTab] = useState<UnitTab>("uoms");
  const [uoms, setUoms] = useState<UnitRecord[]>([]);
  const [variants, setVariants] = useState<ProductVariantRecord[]>([]);
  const [uomOpen, setUomOpen] = useState(false);
  const [convOpen, setConvOpen] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    void Promise.allSettled([
      apiRequest<PaginatedResponse<UnitRecord>>("/masters/uoms/?limit=200"),
      apiRequest<PaginatedResponse<ProductVariantRecord>>("/masters/variants/?limit=200"),
    ]).then(([uRes, vRes]) => {
      if (uRes.status === "fulfilled") setUoms(uRes.value.results);
      if (vRes.status === "fulfilled") setVariants(vRes.value.results);
    });
  }, [refreshKey]);

  const uomMap = new Map(uoms.map((u) => [u.id, u.code]));
  const variantMap = new Map(variants.map((v) => [v.id, v.sku]));
  const today = new Date().toISOString().slice(0, 10);

  async function handleCreateUom(values: Record<string, string | boolean>) {
    await apiRequest("/masters/uoms/", {
      method: "POST",
      body: {
        code: String(values.code).trim().toUpperCase(),
        label: String(values.label).trim(),
        dimension: String(values.dimension || "COUNT").trim().toUpperCase(),
        decimal_places: Number(values.decimal_places || 0),
        is_active: Boolean(values.is_active),
      },
    });
    notify({ tone: "success", title: "Unit created" });
    setRefreshKey((k) => k + 1);
  }

  async function handleCreateConversion(values: Record<string, string | boolean>) {
    await apiRequest("/masters/uom-conversions/", {
      method: "POST",
      body: {
        variant: values.variant,
        from_uom: values.from_uom,
        to_uom: values.to_uom,
        factor: String(values.factor),
        effective_from: values.effective_from,
        effective_to: values.effective_to || null,
      },
    });
    notify({ tone: "success", title: "Conversion created" });
    setRefreshKey((k) => k + 1);
  }

  return (
    <div className="flex flex-col gap-5">
      <PageHeader
        title="Units of Measure"
        description="Define base units, decimal precision, and effective-dated SKU conversion factors."
        breadcrumbs={[{ label: "Home", href: basePath }, { label: "Units" }]}
        action={
          tab === "uoms" ? (
            <Button variant="primary" size="sm" onClick={() => setUomOpen(true)}>
              <IconPlus className="h-3.5 w-3.5" />
              New unit
            </Button>
          ) : (
            <Button variant="primary" size="sm" onClick={() => setConvOpen(true)}>
              <IconPlus className="h-3.5 w-3.5" />
              New conversion
            </Button>
          )
        }
      />

      <Tabs<UnitTab>
        activeTab={tab}
        onChange={setTab}
        ariaLabel="Units sections"
        tabs={[
          { id: "uoms", label: "Units" },
          { id: "conversions", label: "Conversions" },
        ]}
      />

      {tab === "uoms" ? (
        <ResourceListScreen<UnitRecord>
          embedded
          title=""
          endpoint="/masters/uoms/"
          refreshKey={refreshKey}
          searchPlaceholder="Search unit code or label..."
          getSearchText={(r) => `${r.code} ${r.label} ${r.dimension}`}
          emptyTitle="No units yet"
          emptyDescription="Add units like PCS, KG, BOX, or LTR before creating SKU variants."
          emptyActionLabel="New unit"
          onEmptyAction={() => setUomOpen(true)}
          columns={[
            { key: "code", header: "Code", render: (r) => <span className="font-medium text-ink">{r.code}</span> },
            { key: "label", header: "Label", render: (r) => r.label },
            { key: "dim", header: "Dimension", render: (r) => r.dimension },
            { key: "dp", header: "Decimals", align: "right", render: (r) => <span className="tabular-nums">{r.decimal_places}</span> },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={r.is_active ? "ACTIVE" : "INACTIVE"} /> },
          ]}
        />
      ) : (
        <ResourceListScreen<UomConversionRecord>
          embedded
          title=""
          endpoint="/masters/uom-conversions/"
          refreshKey={refreshKey}
          emptyTitle="No conversions yet"
          emptyDescription="Define pack-to-base conversion ratios (e.g., 1 BOX = 12 PCS) for variants."
          emptyActionLabel="New conversion"
          onEmptyAction={() => setConvOpen(true)}
          columns={[
            { key: "variant", header: "Variant", render: (r) => variantMap.get(r.variant) ?? r.variant.slice(0, 8) },
            { key: "from", header: "From", render: (r) => uomMap.get(r.from_uom) ?? r.from_uom.slice(0, 6) },
            { key: "to", header: "To", render: (r) => uomMap.get(r.to_uom) ?? r.to_uom.slice(0, 6) },
            { key: "factor", header: "Factor", align: "right", render: (r) => <MoneyText kind="qty" value={r.factor} /> },
            { key: "eff", header: "Effective From", render: (r) => <span className="tabular-nums">{r.effective_from}</span> },
            { key: "end", header: "Effective To", render: (r) => <span className="tabular-nums">{r.effective_to ?? "—"}</span> },
          ]}
        />
      )}

      <EntityFormModal
        open={uomOpen}
        title="Create unit of measure"
        submitLabel="Create unit"
        fields={[
          { name: "code", label: "Code", type: "text", required: true, placeholder: "PCS" },
          { name: "label", label: "Label", type: "text", required: true, placeholder: "Pieces" },
          { name: "dimension", label: "Dimension", type: "text", placeholder: "COUNT" },
          { name: "decimal_places", label: "Decimal places", type: "number" },
          { name: "is_active", label: "Active", type: "checkbox" },
        ]}
        initialValues={{ code: "", label: "", dimension: "COUNT", decimal_places: "0", is_active: true }}
        onClose={() => setUomOpen(false)}
        onSubmit={handleCreateUom}
      />

      <EntityFormModal
        open={convOpen}
        title="Create UOM conversion"
        submitLabel="Create conversion"
        fields={[
          { name: "variant", label: "Variant", type: "select", required: true, options: variants.map((v) => ({ value: v.id, label: v.sku })) },
          { name: "from_uom", label: "From UOM", type: "select", required: true, options: uoms.map((u) => ({ value: u.id, label: u.code })) },
          { name: "to_uom", label: "To UOM", type: "select", required: true, options: uoms.map((u) => ({ value: u.id, label: u.code })) },
          { name: "factor", label: "Factor", type: "number", step: "0.000001", required: true },
          { name: "effective_from", label: "Effective From", type: "date", required: true },
          { name: "effective_to", label: "Effective To", type: "date" },
        ]}
        initialValues={{ variant: variants[0]?.id || "", from_uom: uoms[0]?.id || "", to_uom: uoms[0]?.id || "", factor: "1", effective_from: today, effective_to: "" }}
        onClose={() => setConvOpen(false)}
        onSubmit={handleCreateConversion}
      />
    </div>
  );
}
